#!/usr/bin/env python3
# Author: elvis. Governed host-side runner for agent-autoloop (openspec-superpower-change).
# Enforces:
#   1. Per-event batch isolation via AGENT_AUTOLOOP_CONTEXT deduplicated non-empty `events[*].subject` ->
#      `<batches_dir>/<subject>.json`; fails closed if multiple distinct subjects are merged
#      (backward-compatible with `--batch <file>`).
#   2. Persistent attempt/session ledger checked before any CLI launch:
#      a) second turn in same run-attempt (worker triedFresh) or resume mismatch (settleSession) -> report-abort.md, exit 0;
#      b) attempt >= 2 when batch forbids re-run (kernel retryLater) -> report-abort.md, `agent-autoloop stop <run>`, exit 0.
#   3. Deterministic local-ref Git baseline capture (`fast` vs `pre-mr`), 2MB patch ceiling, portable commit check,
#      pre/post-Pi fail-closed vetoes, and pre/post read-only Pi workspace fingerprint verification.
from __future__ import annotations

import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

ABORT_RESUME = "执行中止：会话续接被拦截，已生成中止报告，禁止重跑"
ABORT_RERUN = "执行中止：重派被拦截，已调用 stop 并生成中止报告，禁止重跑"
SAFE_BATCH_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
MAX_PATCH_BYTES = 2_000_000
MAX_FAST_REFLOG_COMMITS = 50

POSITIVE_TEST_COUNT_RE = re.compile(
    r"(?:\bRan\s+[1-9]\d*\s+tests?\b|\bTests\s+run:\s*[1-9]\d*\b|\b[1-9]\d*\s+passed\b)"
)
ZERO_TEST_EXEC_RE = re.compile(
    r"(?:\bRan\s+0\s+tests?\s+in\b|\bcollected\s+0\s+items\b|\bTests\s+run:\s*0\s*,|"
    r"===\s*no\s+tests\s+ran\b|\bNO\s+TESTS\s+RAN\b|\bThere\s+are\s+no\s+tests\s+to\s+run\b)",
    re.I,
)
PYTEST_DESELECTED_EXIT5_RE = re.compile(r"(?:\b0\s+selected\b|\b\d+\s+deselected\b)", re.I)
SHELL_CMD_MISSING_RE = re.compile(
    r"(?:^(?:(?:/bin/)?(?:ba|z|da|k|c)?sh|cmd(?:\.exe)?)\b[^\r\n]*command\s+not\s+found\b"
    r"|:\s+command\s+not\s+found(?::\s*\S+)?\s*$"
    r"|not\s+recognized\s+as\s+an\s+internal\s+or\s+external\s+command)",
    re.I | re.M,
)
PRIVATE_KEY_BLOCK_REDACT_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*" + r"PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*" + r"PRIVATE KEY-----"
    r"|-----BEGIN [A-Z0-9 ]*" + r"PRIVATE KEY-----(?:(?:\r?\n)(?:(?:Proc-Type|DEK-Info):[ \t]*[^\r\n]+|(?:[A-Za-z0-9+/=]{16,}|[A-Za-z0-9+/]{2,}={1,2})(?=\r?\n|$)))*"
)
QUOTED_SECRET_REDACT_RE = re.compile(
    r"(?i)(\b[A-Za-z0-9_.-]{0,64}(?:token|secret|password|passwd|authorization|api[_-]?key)\b[\"\']?\s*[:=]\s*)"
    r"([\"\'])(?:(?:Bearer|Basic|Token)\s+)?([^\"\'\r\n]+)(\2)"
)
SECRET_REDACT_RE = re.compile(
    r"(?i)(\b[A-Za-z0-9_.-]{0,64}(?:token|secret|password|passwd|authorization|api[_-]?key)\b[\"\']?\s*[:=]\s*"
    r"(?:(?:Bearer|Basic|Token)\s+)?)([^\s\"\',;}\r\n]+)"
)
URL_CRED_REDACT_RE = re.compile(r"(://[^/\s:@]*:)([^\s/?#]+)(@[^@\s/]+)")
RAW_TOKEN_REDACT_RE = re.compile(
    r"\b(?:"
    + "glpat" + r"-[A-Za-z0-9_-]{10,}|"
    + "ghp" + r"_[A-Za-z0-9]{20,}|"
    + "github_pat" + r"_[A-Za-z0-9_]{20,}|"
    + "sk" + r"-[A-Za-z0-9_-]{20,}|"
    + "xox[baprs]" + r"-[A-Za-z0-9-]{10,})\b"
)
FAILED_ID_PATTERNS = (
    re.compile(r"^(?:FAIL|ERROR):\s+(\S+(?:\s+\([^)]+\))?)", re.M),
    re.compile(r"^FAILED\s+(?!\()(\S+)", re.M),
    re.compile(r"^\[ERROR\]\s+([A-Za-z0-9_.$]+(?:#\S+|\(\S+\)|:\d+))", re.M),
)
TEST_HEADER_LINE_RE = re.compile(r"^(?:FAIL|ERROR):\s+\S+\s+\([^)]+\)\s*$")
MODEL_HEADER_LINE_RE = re.compile(
    r"^(?:>\s*)?(?:\*\*)?模型(?:信息|名称)?(?:\*\*)?\s*[:：]|^model\s*:", re.I
)
VERDICT_HEADER_LINE_RE = re.compile(r"^[`*\s]*(?:AUTOLOOP_VERDICT|VERIFY)\s*:", re.I)
VERDICT_PASS_RE = re.compile(r"^[`*\s]*(?:AUTOLOOP_VERDICT|VERIFY)\s*:\s*PASS[`*\s]*$")
FINDING_PATH_LINE_RE = re.compile(r"[A-Za-z0-9_./-]+\.[A-Za-z0-9]+:\d+")
SUMMARY_FOOTER_RE = re.compile(
    r"^(?:FAILED\s+\(|=+\s+.*failed|\[ERROR\]\s+BUILD\s+FAILURE\b)", re.I
)
HIGH_RISK_SEGMENTS = frozenset(
    {
        "migration",
        "migrations",
        "changelog",
        "auth",
        "authn",
        "authz",
        "oauth",
        "security",
        "permission",
        "permissions",
        "mapper",
        "mappers",
        "dao",
        "daos",
        "repository",
        "repositories",
        "connector",
        "connectors",
        "transaction",
        "transactions",
        "snapshot",
        "snapshots",
        "idempotency",
        "context",
        "query",
    }
)
# Conservative prefix/suffix trade-off: e.g. author_profile.py or generic *dao/*mapper stems may also escalate to -high (safe extra compute, zero false-PASS risk).
HIGH_RISK_STEM_PREFIXES = ("auth", "security", "permission", "migration")
HIGH_RISK_STEM_SUFFIXES = (
    "mapper",
    "dao",
    "repository",
    "connector",
    "gateway",
    "executor",
    "transaction",
    "snapshot",
    "guard",
    "worker",
    "scheduler",
)
HIGH_RISK_DIFF_SIGNAL_RE = re.compile(
    r"(?:@Transactional\b|\bTransactionTemplate\b|\bREPEATABLE_READ\b|\bSERIALIZABLE\b"
    r"|\bFOR\s+UPDATE\b|\bidempotency\b|\bwatermark\b|\bsnapshot[_]?[Vv]ersion\b"
    r"|\bSELECT\b[^\n]{0,120}\bFROM\b)",
    re.IGNORECASE,
)
NON_BUSINESS_SEGMENTS = frozenset({"docs", "doc", "test", "tests", "__tests__", "fixtures"})
MODEL_FALLBACK_ERR_RE = re.compile(
    r"(quota|\b429\b|RESOURCE_EXHAUSTED|unavailable|\b503\b|capacity"
    r"|model not found|not supported|invalid model selection|not recognized as a known model)",
    re.IGNORECASE,
)
GUARD_DENY_ERR_RE = re.compile(
    r"(readonly-review-guard|readonly-review allowlist|in readonly review|BLOCKED \(agy-readonly-review\))",
    re.IGNORECASE,
)
HOLLOW_VERIFY_CMD_RE = re.compile(r"^\s*(?:true|:|(?:echo|printf)\b[^|&;]*)\s*$")
MOCK_ONLY_CMD_RE = re.compile(
    r"(?:(?:-k|--filter)\s+['\"]?mock\b|-Dtest=[^\s]*Mock[^\s]*|--mock\b|\bmock_only\b)",
    re.I,
)
MOCK_ONLY_OUT_RE = re.compile(
    r"(?:\bMOCK_ONLY\b|using\s+mock\s+data\s*source|skipped\s+real\s+data\s*source|mock\s+fallback\s+active)",
    re.I,
)
REAL_CHAIN_VERIFIED_RE = re.compile(r"(?m)^[-*>`\s]*REAL_CHAIN_EVIDENCE\s*[:：]\s*VERIFIED\b")
REAL_CHAIN_MISSING_RE = re.compile(r"(?m)^[-*>`\s]*REAL_CHAIN_EVIDENCE\s*[:：]\s*MISSING\b")
REAL_CHAIN_REVIEW_ADDENDUM = (
    "\n\n强制真实链路验收核查（require_real_chain=true）：\n"
    "- 本需求明确要求真实数据源/端到端/真机链路验收；你必须核查 `verify.stdout`/`verify.stderr` 与相关测试 Diff，"
    "确认未用 Mock/Stub 替代被测核心 Service/Mapper/Connector/数据源。\n"
    "- 你必须在报告中单独输出一行结构化结论：`REAL_CHAIN_EVIDENCE: VERIFIED (<具体实测命令/数据源/结果摘要>)` 或 "
    "`REAL_CHAIN_EVIDENCE: MISSING (<缺失原因>)`；若缺失或为 `MISSING`，治理层将强制否决 `PASS`。"
)

FAST_HUNT_ESCALATION_ADDENDUM = (
    "\n\n补充材料（高敏业务路径自动升档核查）：\n"
    "5. 条件猎杀清单：`{HUNT_REF}`\n"
    "升档附加规则：\n"
    "- 第 2 行起除 Findings First 外，必须附带 `hunt:` 适用性摘要；严格按条件猎杀清单核查本次变更触及的路径，未触及的类别记录 `hunt: n/a`，严禁因“未加无依据防御代码”、命名/格式偏好或目标分支未触碰旧问题判 `FAIL`。\n"
    "- 每个 `FAIL` 发现必须同时给出本次 Diff 内的准确 `path:line`，以及仓库内真实消费者或可达的重试/分页/崩溃重入/异常黑盒触发路径。"
)


def _redact_sensitive_text(text: str, limit: int = 1200) -> str:
    masked = PRIVATE_KEY_BLOCK_REDACT_RE.sub("***PRIVATE_KEY_REDACTED***", text or "")
    masked = URL_CRED_REDACT_RE.sub(r"\1***\3", masked)
    masked = QUOTED_SECRET_REDACT_RE.sub(r"\1\2***\4", masked)
    masked = SECRET_REDACT_RE.sub(r"\1***", masked)
    masked = RAW_TOKEN_REDACT_RE.sub("***", masked)
    return masked[-limit:] if len(masked) > limit else masked


def _compute_failure_signature(failure_kind: str, v_code: int, raw_output: str) -> str:
    failed_ids = sorted(
        {m.strip() for pat in FAILED_ID_PATTERNS for m in pat.findall(raw_output or "")}
    )
    meaningful: list[str] = []
    for ln in (x.strip() for x in (raw_output or "").splitlines() if x.strip()):
        if (
            SUMMARY_FOOTER_RE.match(ln)
            or MODEL_HEADER_LINE_RE.match(ln)
            or VERDICT_HEADER_LINE_RE.match(ln)
            or re.fullmatch(r"[-=]{3,}", ln)
        ):
            continue
        meaningful.append(ln)

    key_line = ""
    if failure_kind == "review_rejected":
        for ln in meaningful:
            if FINDING_PATH_LINE_RE.search(ln):
                key_line = ln
                break
        if not key_line:
            for ln in meaningful:
                if ln.startswith(("-", "*", "1.", "1)")):
                    key_line = ln
                    break
        if not key_line and meaningful:
            key_line = meaningful[0]
    else:
        for ln in meaningful:
            if TEST_HEADER_LINE_RE.match(ln):
                continue
            if any(
                tok in ln
                for tok in ("AssertionError", "Error", "Exception", "FAILED", "ERROR", "command not found", "exit", "<<< FAILURE!")
            ):
                key_line = ln
                break
        if not key_line and meaningful:
            key_line = meaningful[0]
    norm = re.sub(r"\b\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b", "<ts>", key_line)
    norm = re.sub(r"\b\d+(?:\.\d+)?\s*(?:ms|s)\b", "<dur>", norm)
    norm = re.sub(r"0x[0-9a-fA-F]+", "<addr>", norm)
    norm = re.sub(r"(?:/private)?/(?:tmp|var/folders)/\S+", "<tmp>", norm)
    joined_ids = ";".join(failed_ids)
    return hashlib.sha256(f"{failure_kind}|{v_code}|{joined_ids}|{norm}".encode("utf-8")).hexdigest()[:16]


def _classify_verify_failure(v_code: int, timed_out: bool, combined_output: str) -> str:
    if timed_out or v_code == 124:
        return "timeout"
    if v_code in (126, 127) or SHELL_CMD_MISSING_RE.search(combined_output or ""):
        return "setup_or_env_error"
    if v_code == 5 and (
        ZERO_TEST_EXEC_RE.search(combined_output or "")
        or PYTEST_DESELECTED_EXIT5_RE.search(combined_output or "")
    ):
        return "empty_test_execution"
    return "verification_failed"


def _detect_escalated_paths_from_changed_file(changed_txt: Path) -> list[str]:
    if not changed_txt.is_file():
        return []
    matched: list[str] = []
    for raw_line in changed_txt.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = raw_line.split("\t")
        candidates = parts[1:] if len(parts) > 1 else parts
        for raw_rel in candidates:
            rel = raw_rel.strip()
            if not rel or ("/" not in rel and rel.lower().endswith(".md")):
                continue
            norm_rel = rel.replace("\\", "/")
            segs = [s.lower() for s in norm_rel.split("/") if s]
            if any(s in NON_BUSINESS_SEGMENTS for s in segs):
                continue
            stem = Path(norm_rel).stem.lower()
            core_stem = stem[:-4] if stem.endswith("impl") else stem
            if (
                norm_rel.lower().endswith(".sql")
                or any(s in HIGH_RISK_SEGMENTS for s in segs)
                or stem.startswith(HIGH_RISK_STEM_PREFIXES)
                or core_stem.endswith(HIGH_RISK_STEM_SUFFIXES)
            ):
                matched.append(rel)
    return sorted(set(matched))


def _detect_escalated_paths_from_diff(raw: Path) -> list[str]:
    """Detect high-risk business paths via diff content signals (SQL, tx isolation, idempotency keys)."""
    matched: set[str] = set()
    for fname in ("git.diff.patch", "git.working_diff.patch", "git.branch_diff.patch"):
        pf = raw / fname
        if not pf.is_file():
            continue
        cur_file = ""
        cur_is_business = False
        for line in pf.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("diff --git "):
                parts = line.split()
                cur_file = parts[-1][2:] if len(parts) >= 4 and parts[-1].startswith("b/") else ""
                segs = [s.lower() for s in cur_file.replace("\\", "/").split("/") if s]
                cur_is_business = (
                    bool(cur_file)
                    and not cur_file.lower().endswith((".md", ".txt", ".rst"))
                    and not any(s in NON_BUSINESS_SEGMENTS for s in segs)
                )
                continue
            if not cur_is_business or not line.startswith("+") or line.startswith("+++"):
                continue
            if HIGH_RISK_DIFF_SIGNAL_RE.search(line[1:]):
                matched.add(cur_file)
    return sorted(matched)


def _load_pre_mr_engine(batch: dict | None = None):
    candidates: list[Path] = []
    if isinstance(batch, dict):
        cand = str(batch.get("pre_mr_engine") or "").strip()
        if cand:
            candidates.append(Path(cand).expanduser())
    candidates.append(Path(__file__).resolve().parent / "pre_mr_review.py")
    for engine_path in candidates:
        if not engine_path.is_file():
            continue
        spec = importlib.util.spec_from_file_location("autoloop_pre_mr_review", engine_path)
        if spec is None or spec.loader is None:
            continue
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    return None


def _path_glob_match(path: str, pattern: str) -> bool:
    pat = f"{pattern}**" if pattern.endswith("/") else pattern
    segs = pat.split("/")
    parts: list[str] = ["^"]
    last = len(segs) - 1
    for idx, seg in enumerate(segs):
        if seg == "**":
            parts.append(".*" if idx == last else "(?:[^/]+/)*")
        else:
            seg_re: list[str] = []
            for ch in seg:
                if ch == "*":
                    seg_re.append("[^/]*")
                elif ch == "?":
                    seg_re.append("[^/]")
                else:
                    seg_re.append(re.escape(ch))
            parts.append("".join(seg_re))
            if idx < last:
                parts.append("/")
    parts.append("$")
    return re.fullmatch("".join(parts), path) is not None


def _extract_model_arg(cmd: list[str]) -> str:
    for idx in range(len(cmd) - 1):
        if cmd[idx] == "--model":
            return cmd[idx + 1]
    return ""


def _model_family(model_id: str) -> str:
    low = (model_id or "").strip().lower()
    if not low:
        return ""
    if any(tok in low for tok in ("claude", "opus", "sonnet", "haiku")):
        return "claude"
    if any(tok in low for tok in ("gemini", "neon", "carbon", "hydrogen")):
        return "gemini"
    if any(tok in low for tok in ("gpt", "codex")) or re.match(r"^o[134](?:\b|-)", low):
        return "openai"
    if "grok" in low:
        return "grok"
    return low.split("-", 1)[0]


def _select_dedup_fallback_cmd(
    base_cmd: list[str],
    candidates: list[list[str] | None],
) -> list[str] | None:
    """Return the first fallback command whose --model differs from base_cmd, preferring cross-family first."""
    base_model = _extract_model_arg(base_cmd).lower()
    base_fam = _model_family(base_model)
    seen: set[str] = {base_model} if base_model else set()
    unique_cands: list[tuple[str, list[str]]] = []
    for cand in candidates:
        if not isinstance(cand, list) or not cand:
            continue
        cand_model = _extract_model_arg(cand).lower()
        if not cand_model or cand_model in seen:
            continue
        seen.add(cand_model)
        unique_cands.append((cand_model, list(cand)))
    if not unique_cands:
        return None
    if base_fam:
        for cand_model, cand_cmd in unique_cands:
            if _model_family(cand_model) != base_fam:
                return cand_cmd
    return unique_cands[0][1]


def _upgrade_cmd_model_to_high(pi_cmd: list[str], escalated_cmd: list[str] | None = None) -> list[str]:
    if escalated_cmd:
        return list(escalated_cmd)
    upgraded = list(pi_cmd)
    for idx in range(len(upgraded) - 1):
        flag = upgraded[idx]
        val = upgraded[idx + 1]
        if flag == "--model" and val.lower().endswith("-medium"):
            upgraded[idx + 1] = val[:-7] + "-high"
        elif flag in ("--thinking", "--effort") and val.lower() == "medium":
            upgraded[idx + 1] = "high"
    return upgraded


def _kill_proc_group(proc: subprocess.Popen) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        try:
            proc.kill()
        except OSError:
            pass


def _safe_parse_json_line(line: str) -> dict:
    if not line or not line.startswith("{"):
        return {}
    try:
        obj = json.loads(line)
    except json.JSONDecodeError:
        return {}
    return obj if isinstance(obj, dict) else {}


def _run_verify_command(v_cmd, work_cwd: str, timeout_sec: int, verify_env_path: str, v_out, v_err) -> tuple[int, bool]:
    env = dict(os.environ)
    if (verify_env_path or "").strip():
        env["PATH"] = verify_env_path.strip()
    try:
        proc = subprocess.Popen(
            v_cmd,
            shell=isinstance(v_cmd, str),
            cwd=work_cwd,
            env=env,
            stdout=v_out,
            stderr=v_err,
            text=True,
            start_new_session=True,
        )
    except OSError as exc:
        v_err.write(f"{exc}\n")
        v_err.flush()
        return (127 if isinstance(exc, FileNotFoundError) else 126), False
    prev_sigterm = signal.getsignal(signal.SIGTERM)

    def _forward_sigterm(signum, _frame):
        _kill_proc_group(proc)
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, _forward_sigterm)
    try:
        return proc.wait(timeout=timeout_sec), False
    except subprocess.TimeoutExpired:
        _kill_proc_group(proc)
        proc.wait()
        return 124, True
    finally:
        signal.signal(signal.SIGTERM, prev_sigterm)


def meta(**fields):
    print("META:" + json.dumps(fields, ensure_ascii=False), flush=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def resolve_batch_file(a) -> Path:
    if a.batch:
        return Path(a.batch)
    ctx_path = Path(a.context_file or os.environ.get("AGENT_AUTOLOOP_CONTEXT", ""))
    if not ctx_path.is_file():
        raise SystemExit(f"BLOCKED: context.json missing at {ctx_path}")
    ctx = json.loads(ctx_path.read_text(encoding="utf-8"))
    events = ctx.get("events") or []
    distinct_subjects: list[str] = []
    for ev in events:
        if not isinstance(ev, dict):
            continue
        raw_subj = ev.get("subject")
        subj = raw_subj if isinstance(raw_subj, str) else ""
        if subj.strip() and subj not in distinct_subjects:
            distinct_subjects.append(subj)
    if len(distinct_subjects) > 1:
        merged = ", ".join(distinct_subjects)
        raise SystemExit(
            f"BLOCKED: multiple distinct batch subjects merged in context.json ({merged}); "
            "refusing to silently execute only events[-1] — check rules.json `parallel` configuration "
            '(set "parallel": 1 on the rule for per-subject lane isolation)'
        )
    subject = distinct_subjects[0] if distinct_subjects else ""
    if not SAFE_BATCH_ID.match(subject):
        raise SystemExit(f"BLOCKED: invalid or empty batch subject {subject!r} in context.json")
    batch_file = (Path(a.batches_dir) / f"{subject}.json").resolve()
    if batch_file.parent != Path(a.batches_dir).resolve() or not batch_file.is_file():
        raise SystemExit(f"BLOCKED: batch contract missing at {batch_file}")
    return batch_file


def git_fingerprint(cwd: str) -> str:
    root = Path(cwd).resolve()
    h = hashlib.sha256()
    if subprocess.run(["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"], capture_output=True).returncode == 0:
        hd = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "HEAD"], capture_output=True).stdout
        st = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "-z"], capture_output=True).stdout
        df = subprocess.run(["git", "-C", str(root), "diff", "HEAD"], capture_output=True).stdout
        h.update(b"GIT\0" + hd + b"\0" + st + b"\0" + df + b"\0")
        others = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--others", "--exclude-standard", "-z"],
            capture_output=True,
        ).stdout.split(b"\0")
        for raw_rel in sorted(filter(None, others)):
            rel = raw_rel.decode("utf-8", errors="surrogateescape")
            fp = root / rel
            h.update(raw_rel + b"\0")
            if fp.is_symlink():
                h.update(b"L:" + os.readlink(fp).encode("utf-8", errors="surrogateescape") + b"\0")
            elif fp.is_file():
                h.update(b"F:" + hashlib.sha256(fp.read_bytes()).digest() + b"\0")
        return h.hexdigest()

    skip_dirs = {".git", "__pycache__", ".pytest_cache", "node_modules", ".mypy_cache", ".ruff_cache"}
    h.update(b"DIR\0")
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
        for fn in sorted(files):
            if fn == ".DS_Store":
                continue
            fp = Path(base) / fn
            rel = str(fp.relative_to(root)).encode("utf-8", errors="surrogateescape")
            h.update(rel + b"\0")
            if fp.is_symlink():
                h.update(b"L:" + os.readlink(fp).encode("utf-8", errors="surrogateescape") + b"\0")
            elif fp.is_file():
                h.update(b"F:" + hashlib.sha256(fp.read_bytes()).digest() + b"\0")
    return h.hexdigest()


def _git_run(cwd: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", cwd, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _git_run_bytes(cwd: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True)


def _parse_name_status_z(raw_bytes: bytes) -> dict[str, str]:
    text = raw_bytes.decode("utf-8", errors="replace")
    tokens = text.split("\0")
    if tokens and tokens[-1] == "":
        tokens.pop()
    entries: dict[str, str] = {}
    i = 0
    while i < len(tokens):
        status = tokens[i]
        i += 1
        if not status or i >= len(tokens):
            break
        first = tokens[i]
        i += 1
        if status.startswith(("R", "C")) and i < len(tokens):
            second = tokens[i]
            i += 1
            entries[second] = f"{status}\t{first}\t{second}"
        else:
            entries[first] = f"{status}\t{first}"
    return entries


def _write_bounded_patch(path: Path, raw_bytes: bytes) -> tuple[int, bool]:
    total = len(raw_bytes)
    if total > MAX_PATCH_BYTES:
        path.write_bytes(raw_bytes[:MAX_PATCH_BYTES])
        return total, True
    path.write_bytes(raw_bytes)
    return total, False


def _resolve_commit(cwd: str, ref: str) -> str:
    if not ref or ref.startswith("-"):
        return ""
    p = _git_run(cwd, "rev-parse", "--verify", "-q", f"{ref}^{{commit}}")
    return p.stdout.strip() if p.returncode == 0 else ""


def _commit_count(cwd: str, rev_range: str) -> int | None:
    p = _git_run(cwd, "rev-list", "--count", rev_range)
    if p.returncode == 0 and p.stdout.strip().isdigit():
        return int(p.stdout.strip())
    return None


def capture_git_snapshot(
    work_cwd: str,
    raw: Path,
    base_ref: str = "",
    review_profile: str = "fast",
) -> dict:
    profile = (review_profile or "fast").strip() or "fast"
    req_base = (base_ref or "").strip()

    if _git_run(work_cwd, "rev-parse", "--is-inside-work-tree").returncode != 0:
        meta_obj = {
            "base_status": "not_git_repo",
            "requested_base_ref": req_base,
            "resolved_base_sha": "",
            "merge_base_sha": "",
            "head_sha": "",
            "detached": False,
            "branch_commit_count": 0,
            "working_dirty": False,
            "untracked_count": 0,
            "changed_file_count": 0,
            "branch_diff_bytes": 0,
            "working_diff_bytes": 0,
            "truncated": False,
        }
        (raw / "git.meta.json").write_text(json.dumps(meta_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return meta_obj

    st = _git_run(work_cwd, "status", "-sb")
    (raw / "git.status.txt").write_text(st.stdout, encoding="utf-8")

    top_res = _git_run(work_cwd, "rev-parse", "--show-toplevel")
    git_top = top_res.stdout.strip() if top_res.returncode == 0 and top_res.stdout.strip() else work_cwd

    head_sha = _resolve_commit(work_cwd, "HEAD")
    sym = _git_run(work_cwd, "symbolic-ref", "-q", "--short", "HEAD")
    branch_name = sym.stdout.strip() if sym.returncode == 0 else ""
    detached = not bool(branch_name)

    working_ns_raw = _git_run_bytes(work_cwd, "diff", "--name-status", "-z", "--find-renames", "HEAD").stdout if head_sha else b""
    working_entries = _parse_name_status_z(working_ns_raw)
    untracked_raw = _git_run_bytes(git_top, "ls-files", "--others", "--exclude-standard", "-z").stdout
    untracked_paths = [
        p.decode("utf-8", errors="replace")
        for p in untracked_raw.split(b"\0")
        if p
    ]
    working_diff_raw = _git_run_bytes(work_cwd, "diff", "--find-renames", "HEAD").stdout if head_sha else b""
    working_dirty = bool(working_entries) or bool(untracked_paths)

    base_status = "unresolved"
    resolved_base_sha = ""
    merge_base_sha = ""

    if profile == "pre-mr" and not req_base:
        base_status = "missing_base_ref"
    elif req_base:
        cand_sha = _resolve_commit(work_cwd, req_base)
        if not cand_sha or not head_sha:
            base_status = "invalid_base_ref"
        else:
            mb = _git_run(work_cwd, "merge-base", cand_sha, head_sha)
            if mb.returncode != 0 or not mb.stdout.strip():
                base_status = "invalid_base_ref"
            else:
                resolved_base_sha = cand_sha
                merge_base_sha = mb.stdout.strip()
                base_status = "resolved"
    elif head_sha and not detached:
        # Tier 2 (fast only): @{upstream}..HEAD first, else branch `Created from <ref>` reflog within 50 commits
        up_sha = _resolve_commit(work_cwd, "@{upstream}")
        if up_sha:
            mb = _git_run(work_cwd, "merge-base", head_sha, up_sha)
            mb_sha = mb.stdout.strip() if mb.returncode == 0 else ""
            if mb_sha and mb_sha != head_sha:
                resolved_base_sha = up_sha
                merge_base_sha = mb_sha
                base_status = "resolved"
        if base_status != "resolved":
            rl = _git_run(work_cwd, "reflog", "show", "--format=%H\t%gs", branch_name)
            if rl.returncode == 0:
                for line in rl.stdout.splitlines():
                    if "\t" not in line:
                        continue
                    entry_sha, subject = line.split("\t", 1)
                    m = re.match(r"^branch:\s+Created from\s+(.+)$", subject.strip())
                    if not m:
                        continue
                    raw_ref = m.group(1).strip()
                    cand_sha = entry_sha.strip() if raw_ref == "HEAD" else (_resolve_commit(work_cwd, raw_ref) or entry_sha.strip())
                    if not cand_sha:
                        continue
                    mb = _git_run(work_cwd, "merge-base", head_sha, cand_sha)
                    mb_sha = mb.stdout.strip() if mb.returncode == 0 else ""
                    if not mb_sha or mb_sha == head_sha:
                        continue
                    cnt = _commit_count(work_cwd, f"{mb_sha}..{head_sha}")
                    if cnt is not None and 1 <= cnt <= MAX_FAST_REFLOG_COMMITS:
                        resolved_base_sha = cand_sha
                        merge_base_sha = mb_sha
                        base_status = "resolved"
                        break
    elif head_sha and detached:
        # Tier 3 (fast only): detached HEAD reflog (`checkout: moving from <ref>` / `reset: moving to <ref>`)
        rl = _git_run(work_cwd, "log", "-g", "--format=%gs", "HEAD")
        if rl.returncode == 0:
            for subject in rl.stdout.splitlines():
                subj = subject.strip()
                m = re.match(r"^checkout:\s+moving from\s+(\S+)\s+to\s+", subj) or re.match(
                    r"^reset:\s+moving to\s+(\S+)$", subj
                )
                if not m:
                    continue
                cand_sha = _resolve_commit(work_cwd, m.group(1))
                if not cand_sha or cand_sha == head_sha:
                    continue
                if _git_run(work_cwd, "merge-base", "--is-ancestor", cand_sha, head_sha).returncode != 0:
                    continue
                cnt = _commit_count(work_cwd, f"{cand_sha}..{head_sha}")
                if cnt is not None and 1 <= cnt <= MAX_FAST_REFLOG_COMMITS:
                    resolved_base_sha = cand_sha
                    merge_base_sha = cand_sha
                    base_status = "resolved"
                    break

    branch_entries: dict[str, str] = {}
    branch_diff_raw = b""
    compat_diff_raw = working_diff_raw
    log_text = ""
    branch_commit_count = 0

    if base_status == "resolved" and resolved_base_sha and merge_base_sha:
        branch_ns_raw = _git_run_bytes(
            work_cwd, "diff", "--name-status", "-z", "--find-renames", f"{resolved_base_sha}...HEAD"
        ).stdout
        branch_entries = _parse_name_status_z(branch_ns_raw)
        branch_diff_raw = _git_run_bytes(
            work_cwd, "diff", "--find-renames", f"{resolved_base_sha}...HEAD"
        ).stdout
        lg = _git_run(work_cwd, "log", "--no-decorate", "--no-show-signature", "--format=full", f"{merge_base_sha}..HEAD")
        log_text = lg.stdout if lg.returncode == 0 else ""
        branch_commit_count = _commit_count(work_cwd, f"{merge_base_sha}..HEAD") or 0
        if working_dirty:
            compat_diff_raw = _git_run_bytes(work_cwd, "diff", "--find-renames", merge_base_sha).stdout
        else:
            compat_diff_raw = branch_diff_raw

    union_map: dict[str, str] = {}
    union_map.update(branch_entries)
    union_map.update(working_entries)
    for dest, entry in branch_entries.items():
        if dest in working_entries:
            parts = entry.split("\t")
            if len(parts) >= 3 and parts[0].startswith(("R", "C")):
                source = parts[1]
                union_map.setdefault(source, f"D\t{source}")
    for up in untracked_paths:
        union_map.setdefault(up, f"?\t{up}")
    changed_lines = [union_map[k] for k in sorted(union_map)]
    (raw / "git.changed_files.txt").write_text(
        ("\n".join(changed_lines) + "\n") if changed_lines else "",
        encoding="utf-8",
    )
    (raw / "git.log.txt").write_text(log_text, encoding="utf-8")

    b_bytes, b_trunc = _write_bounded_patch(raw / "git.branch_diff.patch", branch_diff_raw)
    w_bytes, w_trunc = _write_bounded_patch(raw / "git.working_diff.patch", working_diff_raw)
    _, c_trunc = _write_bounded_patch(raw / "git.diff.patch", compat_diff_raw)
    truncated = b_trunc or w_trunc or c_trunc

    meta_obj = {
        "base_status": base_status,
        "requested_base_ref": req_base,
        "resolved_base_sha": resolved_base_sha,
        "merge_base_sha": merge_base_sha,
        "head_sha": head_sha,
        "detached": detached,
        "branch_commit_count": branch_commit_count,
        "working_dirty": working_dirty,
        "untracked_count": len(untracked_paths),
        "changed_file_count": len(changed_lines),
        "branch_diff_bytes": b_bytes,
        "working_diff_bytes": w_bytes,
        "truncated": truncated,
    }
    (raw / "git.meta.json").write_text(json.dumps(meta_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return meta_obj


def _load_commit_checker(batch: dict):
    cand = batch.get("commit_checker")
    checker_path = Path(cand) if cand else (Path(__file__).resolve().parent / "check_commit_text.py")
    if not checker_path.is_file():
        raise RuntimeError(f"check_commit_text.py missing at {checker_path}")
    spec = importlib.util.spec_from_file_location("autoloop_check_commit_text", checker_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"unable to load {checker_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _strip_non_semantic_contract_text(text: str) -> str:
    """Normalize only task progress checkboxes and explicit audit-header timestamps.

    Preserves all semantic business dates, deadlines, effective dates, and requirement prose.
    """
    normalized = (text or "").replace("\r\n", "\n")
    normalized = re.sub(r"(?m)^([ \t]*[-*][ \t]+)\[[xX \t]\]", r"\1[ ]", normalized)
    if normalized.startswith("---\n"):
        end = normalized.find("\n---\n", 4)
        body_offset = 5
        if end == -1 and normalized.endswith("\n---"):
            end = len(normalized) - 4
            body_offset = 4
        if end != -1:
            fm_lines = [
                ln for ln in normalized[4:end].splitlines()
                if not re.match(r"^(?:approved_at|updated_at)[ \t]*:", ln.strip(), re.IGNORECASE)
            ]
            normalized = "---\n" + "\n".join(fm_lines) + "\n---\n" + normalized[end + body_offset:]
    return normalized


def _extract_track3_verify_cmds_from_dir(change_dir: Path) -> list[str]:
    prop = change_dir / "proposal.md"
    if prop.is_file():
        txt = prop.read_text(encoding="utf-8").replace("\r\n", "\n")
        if txt.startswith("---\n"):
            end = txt.find("\n---\n", 4)
            if end != -1:
                for line in txt[4:end].splitlines():
                    if line.strip().startswith("verify_cmd:"):
                        val = line.split(":", 1)[1].strip()
                        if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
                            try:
                                val = json.loads(val)
                            except json.JSONDecodeError:
                                val = val[1:-1]
                        elif len(val) >= 2 and val[0] == "'" and val[-1] == "'":
                            val = val[1:-1].replace("''", "'")
                        if val:
                            return [val]
    cmd_re = re.compile(
        r"^(?:PYTHONDONTWRITEBYTECODE=1[ \t]+)?"
        r"(?:python3?[ \t]+(?:-m[ \t]+(?:unittest|pytest)\b|scripts/(?:validate_[A-Za-z0-9_]+|check_[A-Za-z0-9_]+)\.py\b)"
        r"|pytest\b|npm[ \t]+test\b|pnpm[ \t]+(?:test|typecheck|build)\b|cargo[ \t]+test\b|go[ \t]+test\b"
        r"|(?:/[^\s]+/)?mvn\b[A-Za-z0-9_./: \t=-]*\btest\b)"
        r"[A-Za-z0-9_./: \t=-]*$"
    )
    found: list[str] = []
    for doc_name in ("tasks.md", "design.md"):
        doc_path = change_dir / doc_name
        if not doc_path.is_file():
            continue
        raw_text = doc_path.read_text(encoding="utf-8")
        candidates = [m.group(1).strip() for m in re.finditer(r"`([^`\n]+)`", raw_text)]
        for block in re.finditer(r"```(?:bash|sh)\n([\s\S]*?)```", raw_text):
            candidates.extend(line.strip() for line in block.group(1).splitlines() if line.strip())
        for cand in candidates:
            for seg in (part.strip() for part in cand.split("&&")):
                if not seg or "<" in seg or ">" in seg or "..." in seg:
                    continue
                if seg.startswith("openspec validate"):
                    continue
                if cmd_re.match(seg) and seg not in found:
                    found.append(seg)
        if found:
            break
    return found


def _compute_track3_contract_digest(
    change_dir: Path,
    *,
    allowed_paths: list[str],
    verify_mode: str,
    real_evidence_pattern: str,
    verify_cmds: list[str],
    accept_text: str,
    user_constraints: str,
) -> str:
    delta_specs: dict[str, str] = {}
    specs_root = change_dir / "specs"
    if specs_root.is_dir():
        for sp in sorted(specs_root.glob("*/spec.md")):
            if sp.is_file():
                rel = sp.relative_to(change_dir).as_posix()
                delta_specs[rel] = _strip_non_semantic_contract_text(sp.read_text(encoding="utf-8"))
    prop_p = change_dir / "proposal.md"
    design_p = change_dir / "design.md"
    payload = {
        "proposal_md": _strip_non_semantic_contract_text(prop_p.read_text(encoding="utf-8")) if prop_p.is_file() else "",
        "design_md": _strip_non_semantic_contract_text(design_p.read_text(encoding="utf-8")) if design_p.is_file() else "",
        "delta_specs": delta_specs,
        "verify_cmds": list(verify_cmds),
        "allowed_paths": list(allowed_paths),
        "verify_mode": (verify_mode or "").strip().lower(),
        "real_evidence_pattern": (real_evidence_pattern or "").strip(),
        "accept_text": _strip_non_semantic_contract_text(accept_text).strip(),
        "user_constraints": _strip_non_semantic_contract_text(user_constraints).strip(),
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _parse_derived_req_frontmatter(req_path: Path) -> dict[str, str]:
    """Minimal pure-Python YAML frontmatter scalar parser for derived Track 3 req re-verification."""
    txt = req_path.read_text(encoding="utf-8", errors="replace")
    if not txt.startswith("---\n"):
        return {}
    end = txt.find("\n---\n", 4)
    if end == -1 and txt.endswith("\n---"):
        end = len(txt) - 4
    if end == -1:
        return {}
    out: dict[str, str] = {}
    for line in txt[4:end].splitlines():
        m = re.match(
            r"^(contract_kind|parent_change_id|approval_reference|contract_digest|verify_cmd|verify_mode|real_evidence_pattern|allowed_paths)\s*:\s*(.*)$",
            line.strip(),
        )
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip()
        if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
            try:
                v = str(json.loads(v))
            except json.JSONDecodeError:
                v = v[1:-1]
        elif len(v) >= 2 and v[0] == "'" and v[-1] == "'":
            v = v[1:-1].replace("''", "'")
        out[k] = v
    return out


def _resolve_track3_parent_steps(batch: dict) -> list[str] | None:
    """Single-source validator/resolver for Track 3 required_verify_steps.

    Returns None when the field is missing, null, non-list, or contains any blank/non-string item.
    """
    if "required_verify_steps" not in batch:
        return None
    raw_steps = batch.get("required_verify_steps")
    if not isinstance(raw_steps, list):
        return None
    out: list[str] = []
    for item in raw_steps:
        if not isinstance(item, str) or not item.strip():
            return None
        out.append(item.strip())
    return out


def _verify_track3_approval_checkpoint(batch: dict, stage: str) -> list[str]:
    """Fail-closed Track 3 approval check executed at pre-verification and pre-signoff."""
    if not batch.get("is_track3_contract"):
        return []
    approval_path_str = str(batch.get("approval_path") or "").strip()
    expected_digest = str(batch.get("approval_contract_digest") or "").strip()
    expected_approval_sha = str(batch.get("approval_sha256") or "").strip()
    change_dir_str = str(batch.get("track3_change_dir") or "").strip()
    if not approval_path_str or not expected_digest or not change_dir_str:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：缺少必填审批摘要或契约目录"]
    ap = Path(approval_path_str)
    if not ap.is_file():
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：审批记录不存在（{ap}）"]
    try:
        actual_sha = sha(ap)
        if expected_approval_sha and actual_sha != expected_approval_sha:
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：审批记录文件 SHA-256 已变化"]
        rec = json.loads(ap.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：审批记录读取失败（{exc}）"]
    if not isinstance(rec, dict):
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：审批记录格式非法"]
    if rec.get("invalidated_reason"):
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：审批已失效（{rec.get('invalidated_reason')}）"]
    if str(rec.get("contract_digest") or "") != expected_digest:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：审批记录摘要与批次不匹配"]
    change_dir = Path(change_dir_str)
    if not change_dir.is_dir():
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：契约目录不存在（{change_dir}）"]
    is_ext_wb = change_dir.parent.name == "specs"
    extra_cmds = _extract_track3_verify_cmds_from_dir(change_dir)
    if is_ext_wb:
        live_verify_cmds = list(extra_cmds)
    else:
        base_val = f"openspec validate {change_dir.name} --strict"
        live_verify_cmds = [base_val, *extra_cmds] if extra_cmds else [base_val]
    expected_cmds = list(batch.get("track3_verify_cmds") or [])
    if "track3_verify_cmds" in batch and isinstance(batch.get("track3_verify_cmds"), list) and live_verify_cmds != expected_cmds:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：tasks/design 验证命令已变更"]
    elif expected_cmds and live_verify_cmds != expected_cmds:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：tasks/design 验证命令已变更"]
    # Verify actual execution plan binds to approved Track 3 policy (P1-01/P1-02/P1-R7-01)
    if str(batch.get("track3_verify_mode") or "").strip().lower() == "real" and not batch.get("require_real_chain"):
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：父契约要求 verify_mode=real 但 require_real_chain 未开启"]
    req_steps = _resolve_track3_parent_steps(batch)
    if req_steps is None or req_steps != live_verify_cmds:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：缺少合法 required_verify_steps 或与已批准验证命令不一致"]
    exec_steps = batch.get("verify_steps")
    is_derived = bool(batch.get("is_track3_derived"))
    if (
        not isinstance(exec_steps, list)
        or not exec_steps
        or any(not isinstance(s, str) or not s.strip() for s in exec_steps)
    ):
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：Track 3 契约必须提供合法非空的 verify_steps，禁止回退至 verify_command"]
    if exec_steps[: len(live_verify_cmds)] != live_verify_cmds:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：实际执行 verify_steps 缺少或篡改了已批准验证顺序"]
    if not is_derived and exec_steps != live_verify_cmds:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：非派生 Track 3 契约禁止追加未批准的 verify_steps"]
    parent_pat_chk = str(
        batch.get("track3_real_evidence_pattern")
        if batch.get("track3_real_evidence_pattern") is not None
        else (batch.get("real_evidence_pattern") or "")
    ).strip()
    req_pats = [str(p).strip() for p in (batch.get("required_real_evidence_patterns") or []) if str(p).strip()]
    if parent_pat_chk:
        if not live_verify_cmds:
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：父契约声明 real_evidence_pattern 但缺少已批准父验证命令"]
        child_pat = str(batch.get("real_evidence_pattern") or "").strip()
        if "required_real_evidence_patterns" in batch:
            if parent_pat_chk not in req_pats:
                return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：required_real_evidence_patterns 缺少父契约 real_evidence_pattern"]
        elif child_pat != parent_pat_chk:
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：有效验证策略缺少父契约 real_evidence_pattern"]
    eff_pol = batch.get("effective_verification_policy")
    if not isinstance(eff_pol, dict):
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：缺少合法 effective_verification_policy"]
    eff_pats = [str(p).strip() for p in (eff_pol.get("required_real_evidence_patterns") or []) if str(p).strip()]
    if parent_pat_chk and parent_pat_chk not in eff_pats:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：effective_verification_policy 缺少父契约 real_evidence_pattern"]
    if not isinstance(eff_pol.get("required_verify_steps"), list) or eff_pol.get("required_verify_steps") != live_verify_cmds:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：effective_verification_policy.required_verify_steps 与已批准验证命令不一致"]
    if not isinstance(eff_pol.get("verify_steps"), list) or eff_pol.get("verify_steps") != exec_steps:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：effective_verification_policy.verify_steps 与实际执行步骤不一致"]
    if str(batch.get("track3_verify_mode") or "").strip().lower() == "real":
        if str(eff_pol.get("verify_mode") or "").strip().lower() != "real" or not eff_pol.get("require_real_chain"):
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：effective_verification_policy 削弱了父契约 verify_mode=real"]
    if is_derived:
        d_req_str = str(batch.get("derived_req_path") or batch.get("req_path") or "").strip()
        if not d_req_str or not Path(d_req_str).is_file():
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：派生需求文件不存在（{d_req_str}）"]
        d_req_p = Path(d_req_str)
        expected_d_sha = str(batch.get("derived_req_sha256") or batch.get("canonical_sha256") or "").strip()
        if not expected_d_sha or sha(d_req_p) != expected_d_sha:
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：派生需求文件 SHA-256 已变化"]
        d_fm = _parse_derived_req_frontmatter(d_req_p)
        if d_fm.get("contract_kind") != "track3_derived":
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：派生需求 contract_kind 非 track3_derived"]
        expected_pid = str(batch.get("track3_change_id") or change_dir.name)
        if d_fm.get("parent_change_id") != expected_pid:
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：派生需求 parent_change_id 不匹配"]
        if d_fm.get("contract_digest") != expected_digest:
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：派生需求 contract_digest 与父契约不匹配"]
        live_ref = d_fm.get("approval_reference", "").strip()
        rec_ref = str(rec.get("approval_reference") or "").strip()
        batch_ref = str(batch.get("derived_approval_reference") or "").strip()
        if not live_ref:
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：派生需求缺少 approval_reference"]
        if rec_ref and live_ref != rec_ref:
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：派生需求 approval_reference 与审批记录不匹配"]
        if batch_ref and live_ref != batch_ref:
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：派生需求 approval_reference 已在派发后变化"]
        live_child_cmd = d_fm.get("verify_cmd", "").strip()
        if "derived_verify_cmd" in batch and live_child_cmd != str(batch.get("derived_verify_cmd") or "").strip():
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：派生需求 verify_cmd 已在派发后变化"]
        expected_exec_steps = list(live_verify_cmds)
        if live_child_cmd and live_child_cmd not in expected_exec_steps:
            expected_exec_steps.append(live_child_cmd)
        if not isinstance(exec_steps, list) or exec_steps != expected_exec_steps:
            return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：实际执行 verify_steps 与父+派生有效验证策略不一致"]
        live_child_pat = d_fm.get("real_evidence_pattern", "").strip()
        if live_child_pat:
            if live_child_pat not in req_pats:
                return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：required_real_evidence_patterns 缺少派生需求 real_evidence_pattern"]
            if isinstance(eff_pol, dict):
                eff_pats = [str(p).strip() for p in (eff_pol.get("required_real_evidence_patterns") or []) if str(p).strip()]
                if live_child_pat not in eff_pats:
                    return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：effective_verification_policy 缺少派生需求 real_evidence_pattern"]
    live_digest = _compute_track3_contract_digest(
        change_dir,
        allowed_paths=list(batch.get("track3_allowed_paths") if batch.get("track3_allowed_paths") is not None else (batch.get("allowed_paths") or [])),
        verify_mode=str(batch.get("track3_verify_mode") or ""),
        real_evidence_pattern=str(
            batch.get("track3_real_evidence_pattern")
            if batch.get("track3_real_evidence_pattern") is not None
            else (batch.get("real_evidence_pattern") or "")
        ),
        verify_cmds=live_verify_cmds,
        accept_text=str(batch.get("track3_accept_text") or batch.get("accept_text") or ""),
        user_constraints=str(batch.get("track3_user_constraints") or batch.get("user_constraints") or ""),
    )
    if live_digest != expected_digest:
        return [f"Track 3 审批校验未通过（approval_drift @ {stage}）：契约文件语义内容已漂移，需重新批准"]
    return []


def evaluate_deterministic_vetoes(batch: dict, snap_meta: dict | None, raw: Path) -> list[str]:
    errors: list[str] = []
    profile = (batch.get("review_profile") or "fast").strip() or "fast"
    commit_msg_file = (batch.get("commit_msg_file") or "").strip()

    exit_file = raw / "verify.exit"
    v_exit_code = 0
    if exit_file.is_file():
        try:
            v_exit_code = int(exit_file.read_text(encoding="utf-8", errors="replace").strip() or "0")
        except ValueError:
            v_exit_code = 0

    combined_verify = ""
    if v_exit_code == 0:
        out_parts: list[str] = []
        for fname in ("verify.stdout", "verify.stderr"):
            fp = raw / fname
            if fp.is_file():
                try:
                    out_parts.append(fp.read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    pass
        combined_verify = "\n".join(out_parts)
        if combined_verify and not POSITIVE_TEST_COUNT_RE.search(combined_verify) and ZERO_TEST_EXEC_RE.search(combined_verify):
            errors.append("固定验证命令检测到零测试执行（empty_test_execution），拒绝空跑假绿签收 PASS")

        if batch.get("require_real_chain"):
            v_cmd_raw = batch.get("verify_command")
            v_cmd_str = " ".join(v_cmd_raw) if isinstance(v_cmd_raw, list) else str(v_cmd_raw or "")
            if HOLLOW_VERIFY_CMD_RE.match(v_cmd_str):
                errors.append("真实链路验收未通过（mock_only_verification）：验证命令为空壳输出（true/echo/printf），未执行真实链路测试")
            elif MOCK_ONLY_CMD_RE.search(v_cmd_str):
                errors.append(f"真实链路验收未通过（mock_only_verification）：验证命令显式指定仅跑 Mock（{v_cmd_str[:120]}）")
            elif MOCK_ONLY_OUT_RE.search(combined_verify):
                errors.append("真实链路验收未通过（mock_only_verification）：验证输出包含仅 Mock/跳过真实数据源标记")
            req_pats_eval = [
                str(p).strip()
                for p in (batch.get("required_real_evidence_patterns") or [])
                if str(p).strip()
            ]
            fallback_pat = (batch.get("real_evidence_pattern") or "").strip()
            if fallback_pat and fallback_pat not in req_pats_eval:
                req_pats_eval.append(fallback_pat)
            parent_pat = str(batch.get("track3_real_evidence_pattern") or "").strip()
            req_steps_ev = _resolve_track3_parent_steps(batch)
            exec_steps_ev = [str(s).strip() for s in (batch.get("verify_steps") or []) if str(s).strip()]
            parent_verify_out: str | None = combined_verify
            if batch.get("is_track3_contract") and parent_pat:
                if req_steps_ev is None or not req_steps_ev:
                    parent_verify_out = None
                    errors.append(
                        "真实链路验收未通过（mock_only_verification）：Track 3 载荷缺少合法 required_verify_steps，无法归属父契约 real_evidence_pattern"
                    )
                else:
                    n_parent = len(req_steps_ev)
                    steps_meta_p = raw / "verify.steps.json"
                    parent_parts: list[str] = []
                    loaded_parent_step_files = False
                    if steps_meta_p.is_file():
                        try:
                            steps_meta = json.loads(steps_meta_p.read_text(encoding="utf-8"))
                        except (OSError, json.JSONDecodeError):
                            steps_meta = None
                        if isinstance(steps_meta, list):
                            for rec in steps_meta:
                                if not isinstance(rec, dict):
                                    continue
                                idx_val = rec.get("index")
                                if not isinstance(idx_val, int) or idx_val > n_parent or not rec.get("is_parent_step", True):
                                    continue
                                for key in ("stdout_file", "stderr_file"):
                                    fn = str(rec.get(key) or "").strip()
                                    if fn and (raw / fn).is_file():
                                        loaded_parent_step_files = True
                                        try:
                                            parent_parts.append((raw / fn).read_text(encoding="utf-8", errors="replace"))
                                        except OSError:
                                            pass
                    if not loaded_parent_step_files:
                        for i_p in range(1, n_parent + 1):
                            for suffix in ("stdout", "stderr"):
                                sfp = raw / f"verify.step-{i_p}.{suffix}"
                                if sfp.is_file():
                                    loaded_parent_step_files = True
                                    try:
                                        parent_parts.append(sfp.read_text(encoding="utf-8", errors="replace"))
                                    except OSError:
                                        pass
                    if loaded_parent_step_files:
                        parent_verify_out = "\n".join(parent_parts)
                    elif len(exec_steps_ev) > n_parent:
                        parent_verify_out = None
                        errors.append(
                            "真实链路验收未通过（mock_only_verification）：缺少父验证步骤独立输出证据，无法归属父契约 real_evidence_pattern"
                        )
            for real_pat in req_pats_eval:
                target_out = combined_verify
                if parent_pat and real_pat == parent_pat:
                    if parent_verify_out is None:
                        continue
                    target_out = parent_verify_out
                try:
                    if not re.search(real_pat, target_out):
                        scope_note = "（仅检查已批准父验证步骤输出）" if (parent_pat and real_pat == parent_pat and target_out is not combined_verify) else ""
                        errors.append(
                            f"真实链路验收未通过（mock_only_verification）：验证输出未命中 real_evidence_pattern ({real_pat!r}){scope_note}"
                        )
                except re.error as exc:
                    errors.append(f"真实链路验收未通过（mock_only_verification）：无效 real_evidence_pattern ({exc})")

    if snap_meta is not None:
        bs = snap_meta.get("base_status")
        if bs == "missing_base_ref":
            errors.append("pre-mr 模式必须显式传入 --base-ref（base_status=missing_base_ref）")
        elif bs == "invalid_base_ref":
            errors.append(f"--base-ref={snap_meta.get('requested_base_ref')!r} 无法解析为本地提交（base_status=invalid_base_ref）")
        elif bs == "not_git_repo" and profile == "pre-mr":
            errors.append("pre-mr 模式要求目标目录为有效 Git 仓库")

        if snap_meta.get("truncated"):
            errors.append(f"Git Diff 超过 {MAX_PATCH_BYTES} 字节上限（truncated=true），拒绝在残缺补丁上签收")

        if profile == "pre-mr" and bs not in ("resolved", "missing_base_ref", "invalid_base_ref"):
            errors.append(f"pre-mr 基线未解析（base_status={bs}）")

        clean_worktree = not snap_meta.get("working_dirty") and int(snap_meta.get("untracked_count") or 0) == 0
        if bs != "not_git_repo" and clean_worktree and (bs != "resolved" or int(snap_meta.get("branch_diff_bytes") or 0) == 0):
            errors.append(f"工作区干净且无可见分支净 Diff（base_status={bs}），拒绝空变更签收 PASS")

    allowed_paths = [p for p in (batch.get("allowed_paths") or []) if isinstance(p, str) and p]
    lock_path_str = (batch.get("scope_lock_path") or "").strip()
    lock_sha_expected = (batch.get("scope_lock_sha256") or "").strip()
    if lock_path_str or lock_sha_expected:
        lp = Path(lock_path_str) if lock_path_str else None
        if lp is None or not lp.is_file():
            errors.append("越界修改（scope_lock_tampered）：缺少范围锁文件，拒绝签收")
        else:
            try:
                lock_obj = json.loads(lp.read_text(encoding="utf-8"))
                locked_paths = list(lock_obj.get("locked_allowed_paths") or [])
                canonical_sha = hashlib.sha256(
                    json.dumps(locked_paths, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                ).hexdigest()
                if lock_sha_expected and (lock_obj.get("locked_sha256") != lock_sha_expected or canonical_sha != lock_sha_expected):
                    errors.append("越界修改（scope_lock_tampered）：范围锁 SHA-256 校验不匹配")
                elif locked_paths and (not allowed_paths or not set(allowed_paths).issubset(set(locked_paths))):
                    errors.append("越界修改（scope_lock_tampered）：batch allowed_paths 越出已锁定白名单")
            except (OSError, json.JSONDecodeError, TypeError) as exc:
                errors.append(f"越界修改（scope_lock_tampered）：范围锁解析失败（{exc}）")

    if allowed_paths:
        changed_file = raw / "git.changed_files.txt"
        if (
            snap_meta is None
            or snap_meta.get("base_status") == "not_git_repo"
            or not changed_file.is_file()
        ):
            errors.append("越界修改（allowed_paths）：缺少 git.changed_files.txt 变更清单，无法核验范围")
        else:
            exempt = {
                p.replace("\\", "/")
                for p in (batch.get("allowed_paths_exempt") or [])
                if isinstance(p, str) and p
            }
            disallowed: set[str] = set()
            for raw_line in changed_file.read_text(encoding="utf-8", errors="replace").splitlines():
                parts = raw_line.split("\t")
                candidates = parts[1:] if len(parts) > 1 else parts
                for raw_rel in candidates:
                    rel = raw_rel.strip().replace("\\", "/")
                    if not rel or rel in exempt:
                        continue
                    if not any(_path_glob_match(rel, pat) for pat in allowed_paths):
                        disallowed.add(rel)
            if disallowed:
                ordered = sorted(disallowed)
                shown = ", ".join(ordered[:20])
                suffix = f" 等 {len(ordered)} 个" if len(ordered) > 20 else ""
                errors.append(f"越界修改（allowed_paths）：{shown}{suffix}")

    log_file = raw / "git.log.txt"
    log_text = ""
    if log_file.is_file():
        try:
            log_text = log_file.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            errors.append(f"无法读取 git.log.txt：{exc}")

    if profile == "pre-mr" and (commit_msg_file or log_text.strip()):
        commit_text: str | None = None
        can_validate_commit = True
        if commit_msg_file:
            cp = Path(commit_msg_file).expanduser()
            if not cp.is_file():
                errors.append(f"--commit-msg-file 文件不存在：{cp}")
                can_validate_commit = False
            else:
                try:
                    commit_text = cp.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError) as exc:
                    errors.append(f"--commit-msg-file 读取失败（{cp}）：{exc}")
                    can_validate_commit = False
        if can_validate_commit:
            try:
                checker = _load_commit_checker(batch)
                diff_parts: list[str] = []
                for name in ("git.branch_diff.patch", "git.working_diff.patch"):
                    pf = raw / name
                    if pf.is_file():
                        diff_parts.append(pf.read_text(encoding="utf-8", errors="replace"))
                c_res = checker.validate_commit_text(
                    commit_text=commit_text,
                    diff_text="\n".join(diff_parts),
                    policy_path=batch.get("commit_policy") or None,
                    profile=batch.get("commit_profile") or "initial",
                    git_log_text="" if commit_text is not None else log_text,
                )
                (raw / "commit_check.json").write_text(
                    json.dumps(c_res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )
                if not c_res.get("ok"):
                    for item in c_res.get("errors") or []:
                        errors.append(f"Commit 门禁未通过：{item}")
            except Exception as exc:
                errors.append(f"Commit 检查器异常：{exc}")

    return errors


def _is_pass_verdict_line(line: str) -> bool:
    return bool(VERDICT_PASS_RE.match((line or "").strip()))


def _has_verified_real_chain_evidence(text: str) -> bool:
    return bool(REAL_CHAIN_VERIFIED_RE.search(text or "") and not REAL_CHAIN_MISSING_RE.search(text or ""))


def _extract_verdict_line(text: str) -> str:
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        return "空"
    first = lines[0]
    if VERDICT_HEADER_LINE_RE.match(first):
        return first
    is_model_header = (
        bool(MODEL_HEADER_LINE_RE.match(first))
        or first.startswith(("> **模型", "**模型"))
        or "模型信息" in first
        or "模型名称" in first
    )
    if is_model_header and len(lines) > 1:
        return lines[1]
    return first


def _write_report_and_receipt(
    *,
    batch: dict,
    ev: Path,
    raw: Path,
    run: str,
    attempt: int,
    session: str | None,
    v_code: int,
    readonly_ok: bool,
    passed: bool,
    text: str,
    cli_launched: bool = True,
    veto_errors: list[str] | None = None,
    failure_kind: str | None = None,
    failure_signature: str | None = None,
    verify_error_excerpt: str = "",
    risk_escalated_paths: list[str] | None = None,
    real_chain_evidence_verified: bool | None = None,
    pre_mr_execution: dict | None = None,
    unresolved_high_severity_count: int = 0,
    auto_repair_allowed: bool | None = None,
) -> None:
    ev_result = "pass" if passed else "fail"
    first_line = _extract_verdict_line(text)
    agent_prod = "antigravity-cli" if batch.get("reviewer_driver") == "agy" else "pi"
    if batch["mode"] in ("pi-verify", "pi-accept"):
        c_sha = batch.get("canonical_sha256", "0" * 64)
        c_rev = batch.get("contract_revision", 1)
        is_review = batch["mode"] == "pi-accept"
        ev_role = "batch-review" if is_review else "attempt-report"
        ag_role = "independent-reviewer" if is_review else "executor"
        cap_prof = "control-plane-high" if is_review else "cohesive-medium"
        manifest = (
            "<!-- COOP_EVIDENCE_MANIFEST_START -->\n```yaml\n"
            f"evidence_schema_version: 2\nevidence_role: {ev_role}\nevidence_result: {ev_result}\n"
            f"change_id: {batch.get('change_id', batch['batch_id'])}\n"
            f"current_batch: {batch.get('current_batch', 1)}\nattempt: {attempt}\n"
            f"contract_revision: {c_rev}\ncanonical_sha256: {c_sha}\n"
            f"agent_product: {agent_prod}\nagent_instance_id: {session or 'pre-cli-deterministic-gate'}\n"
            f"agent_role: {ag_role}\ncapability_profile: {cap_prof}\n```\n"
            "<!-- COOP_EVIDENCE_MANIFEST_END -->\n\n"
        )
        (ev / "report.md").write_text(manifest + text + "\n", encoding="utf-8")
    else:
        (ev / "report.md").write_text(text + "\n", encoding="utf-8")

    receipt = {
        "evidence_schema_version": 2,
        "batch_id": batch["batch_id"],
        "verdict": "PASS" if passed else "FAIL",
        "run": run,
        "attempt": attempt,
        "native_session": session,
        "cli_launched": cli_launched,
        "verify_exit_code": v_code,
        "reviewer_readonly_verified": readonly_ok,
        "failure_kind": failure_kind,
        "failure_signature": failure_signature,
        "verify_error_excerpt": verify_error_excerpt,
        "risk_escalated_paths": risk_escalated_paths or [],
        "allowed_paths": batch.get("allowed_paths") or [],
        "scope_lock_status": batch.get("scope_lock_status") or "unlocked",
        "scope_lock_origin": batch.get("scope_lock_origin") or "",
        "scope_lock_sha256": batch.get("scope_lock_sha256") or "",
        "require_real_chain": bool(batch.get("require_real_chain", False)),
        "real_chain_evidence_verified": real_chain_evidence_verified,
        "veto_errors": veto_errors or [],
        "pre_mr_execution": pre_mr_execution,
        "unresolved_high_severity_count": int(unresolved_high_severity_count or 0),
        "auto_repair_allowed": bool(
            (not passed)
            and failure_kind not in ("needs_human_verify", "approval_drift")
        ) if auto_repair_allowed is None else bool(auto_repair_allowed),
        "first_line": first_line,
        "report_path": str(ev / "report.md"),
        "report_sha256": sha(ev / "report.md"),
        "raw_sha256": {p.name: sha(p) for p in sorted(raw.glob("*")) if p.is_file()},
    }
    (ev / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", default="")
    ap.add_argument("--batches-dir", default="")
    ap.add_argument("--context-file", default="")
    for name in ("folder", "session", "resume", "cwd"):
        ap.add_argument("--" + name, required=True)
    a = ap.parse_args()
    if not a.batch and not a.batches_dir:
        raise SystemExit("BLOCKED: either --batch or --batches-dir is required")

    batch = json.loads(resolve_batch_file(a).read_text(encoding="utf-8"))
    run = os.environ["AGENT_AUTOLOOP_RUN"]
    folder_run, attempt = Path(a.folder).name.rsplit("-", 1)
    if folder_run != run:
        raise SystemExit(f"BLOCKED: folder {a.folder} does not belong to run {run}")
    attempt = int(attempt)
    resume = a.resume or None
    ev = Path(batch["evidence_dir"]) / f"run-{run}"
    ev.mkdir(parents=True, exist_ok=True)
    ledger_dir = Path(batch["ledger_dir"])
    ledger_dir.mkdir(parents=True, exist_ok=True)
    ledger_file = ledger_dir / f"{batch['batch_id']}.json"
    with open(ledger_dir / ".lock", "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ledger = json.loads(ledger_file.read_text()) if ledger_file.exists() else {"batch_id": batch["batch_id"], "launches": []}
        same_attempt = [x for x in ledger["launches"] if x["run"] == run and x["attempt"] == attempt]
        action, reason = "launch", None
        if attempt >= 2 and not batch.get("allow_rerun", False):
            action, reason = "stop", f"attempt {attempt} is a kernel re-dispatch; batch forbids re-run"
        elif same_attempt:
            action, reason = "abort", "second turn in the same run-attempt (worker triedFresh); prior session not reused"
        elif resume != batch.get("expected_resume"):
            action, reason = "abort", f"resume {resume!r} != contract expected_resume {batch.get('expected_resume')!r}"
        record = {"run": run, "attempt": attempt, "turn": len(same_attempt) + 1, "folder": a.folder,
                  "session_arg": a.session, "resume_arg": resume, "pid": os.getpid(),
                  "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "action": action, "reason": reason}
        ledger["launches"].append(record)
        tmp = ledger_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n")
        tmp.replace(ledger_file)
    if action != "launch":
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        with open(ev / "report-abort.md", "a") as f:
            f.write(f"# 执行中止报告\n\n- batch: `{batch['batch_id']}`\n- run/attempt/turn: {run}/{attempt}/{record['turn']}\n"
                    f"- action: `{action}`\n- reason: {reason}\n- resume_arg: `{resume}`\n- CLI launched: no\n"
                    f"- 治理结论: BLOCKED（禁止重跑，不转 FIX）\n")
            f.flush()
        meta(session=a.session, started=True, finished=True)
        print(ABORT_RERUN if action == "stop" else ABORT_RESUME, flush=True)
        if action == "stop":
            p = subprocess.run(batch["stop_cmd"] + [run], capture_output=True, text=True, timeout=30)
            stop = {"cmd": batch["stop_cmd"] + [run], "exit": p.returncode, "stdout": p.stdout, "stderr": p.stderr}
            with open(ev / "report-abort.md", "a") as f:
                f.write(f"- stop: `{json.dumps(stop, ensure_ascii=False)}`\n\n")
                f.flush()
        return 0
    return launch(batch, a, run, attempt, resume, ev)


def launch(batch, a, run, attempt, resume, ev):
    raw = ev / f"attempt-{attempt}"
    raw.mkdir(exist_ok=True)
    v_code = 0
    snap_meta: dict | None = None
    veto_errors: list[str] = []
    risk_escalated_paths: list[str] = []
    failure_kind: str | None = None
    failure_signature: str | None = None
    verify_error_excerpt: str = ""
    fallback_cmd: list[str] | None = None
    effective_pi_cmd: list[str] = []
    unresolved_high_severity_count = 0
    auto_repair_allowed: bool | None = None
    work_cwd = batch.get("verify_cwd") or a.cwd
    if batch["mode"] == "stub":
        cmd = batch["cli_cmd"] + [batch["stub_mode"], resume or "NULL_RESUME"]
        fp_before_pi = "stub"
    else:
        pre_verify_approval_errs = _verify_track3_approval_checkpoint(batch, "pre_verification")
        if pre_verify_approval_errs:
            failure_kind = "approval_drift"
            failure_signature = _compute_failure_signature(failure_kind, 1, "\n".join(pre_verify_approval_errs))
            fail_text = "\n".join([
                "AUTOLOOP_VERDICT: FAIL",
                "",
                "Track 3 审批校验未通过（未执行验证命令与审查 CLI）：",
                *[f"- {e}" for e in pre_verify_approval_errs],
            ])
            _write_report_and_receipt(
                batch=batch,
                ev=ev,
                raw=raw,
                run=run,
                attempt=attempt,
                session=None,
                v_code=1,
                readonly_ok=True,
                passed=False,
                text=fail_text,
                cli_launched=False,
                veto_errors=pre_verify_approval_errs,
                failure_kind=failure_kind,
                failure_signature=failure_signature,
                auto_repair_allowed=False,
            )
            meta(session=a.session, started=True, finished=True)
            print("报告已交付：治理结论见 report.md（AUTOLOOP_VERDICT: FAIL）", flush=True)
            return 0
        v_steps_raw = batch.get("verify_steps")
        v_steps = [str(s).strip() for s in v_steps_raw if str(s).strip()] if isinstance(v_steps_raw, list) else []
        v_cmd = batch.get("verify_command")
        if batch.get("is_track3_contract") and not v_steps:
            with open(ev / "report-abort.md", "a") as f:
                f.write("# 执行中止报告\n\n- reason: Track 3 contract requires non-empty verify_steps (verify_command fallback forbidden)\n- 治理结论: BLOCKED（禁止回退执行未批准命令）\n\n")
            meta(session=a.session, started=True, finished=True)
            print("执行中止：Track 3 缺少非空 verify_steps，禁止回退执行 verify_command", flush=True)
            return 0
        if not v_steps and (not v_cmd or (isinstance(v_cmd, str) and not v_cmd.strip())):
            with open(ev / "report-abort.md", "a") as f:
                f.write("# 执行中止报告\n\n- reason: empty verify_command is forbidden\n- 治理结论: BLOCKED（禁止空命令验收）\n\n")
            meta(session=a.session, started=True, finished=True)
            print("执行中止：验证命令为空，禁止无命令验收", flush=True)
            return 0
        with open(raw / "verify.stdout", "w") as v_out, open(raw / "verify.stderr", "w") as v_err:
            if v_steps:
                total_timeout = int(batch.get("verify_timeout", 600))
                deadline_ts = time.monotonic() + total_timeout
                step_records: list[dict] = []
                v_code = 0
                timed_out = False
                req_steps_for_run = _resolve_track3_parent_steps(batch) or []
                with open(raw / "verify.steps.log", "w", encoding="utf-8") as step_log:
                    for s_idx, step_cmd in enumerate(v_steps, start=1):
                        remaining = max(1, int(deadline_ts - time.monotonic()))
                        step_log.write(f"=== verify_step {s_idx}/{len(v_steps)}: {step_cmd} ===\n")
                        step_log.flush()
                        step_out_p = raw / f"verify.step-{s_idx}.stdout"
                        step_err_p = raw / f"verify.step-{s_idx}.stderr"
                        with open(step_out_p, "w", encoding="utf-8") as s_out, open(step_err_p, "w", encoding="utf-8") as s_err:
                            s_code, s_to = _run_verify_command(
                                step_cmd,
                                work_cwd,
                                remaining,
                                batch.get("verify_env_path", ""),
                                s_out,
                                s_err,
                            )
                        v_out.write(step_out_p.read_text(encoding="utf-8", errors="replace"))
                        v_out.flush()
                        v_err.write(step_err_p.read_text(encoding="utf-8", errors="replace"))
                        v_err.flush()
                        step_records.append({
                            "index": s_idx,
                            "command": step_cmd,
                            "exit_code": s_code,
                            "timed_out": s_to,
                            "stdout_file": step_out_p.name,
                            "stderr_file": step_err_p.name,
                            "is_parent_step": (s_idx <= len(req_steps_for_run)) if req_steps_for_run else True,
                        })
                        v_code = s_code
                        timed_out = s_to
                        if s_code != 0:
                            break
                (raw / "verify.steps.json").write_text(json.dumps(step_records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            else:
                v_code, timed_out = _run_verify_command(
                    v_cmd,
                    work_cwd,
                    int(batch.get("verify_timeout", 600)),
                    batch.get("verify_env_path", ""),
                    v_out,
                    v_err,
                )
        (raw / "verify.exit").write_text(f"{v_code}\n", encoding="utf-8")
        v_stdout_txt = (raw / "verify.stdout").read_text(encoding="utf-8", errors="replace")
        v_stderr_txt = (raw / "verify.stderr").read_text(encoding="utf-8", errors="replace")
        combined_verify_out = (v_stdout_txt + "\n" + v_stderr_txt).strip()

        review_profile = (batch.get("review_profile") or "fast").strip() or "fast"
        if batch.get("capture_git_diff") or review_profile == "pre-mr":
            snap_meta = capture_git_snapshot(
                work_cwd,
                raw,
                base_ref=batch.get("base_ref", ""),
                review_profile=review_profile,
            )

        if v_code != 0:
            failure_kind = _classify_verify_failure(v_code, timed_out, combined_verify_out)
            verify_error_excerpt = _redact_sensitive_text(combined_verify_out)
            failure_signature = _compute_failure_signature(failure_kind, v_code, combined_verify_out)
            veto_errors = [f"固定验证命令未通过（exit={v_code}, failure_kind={failure_kind}）"]
            body_lines = [
                "AUTOLOOP_VERDICT: FAIL",
                "",
                "确定性固定验证命令未通过（未启动只读审查 CLI）：",
                f"- failure_kind: `{failure_kind}`",
                f"- verify_exit_code: `{v_code}`",
                f"- failure_signature: `{failure_signature}`",
            ]
            if verify_error_excerpt:
                body_lines.extend(["", "```text", verify_error_excerpt, "```"])
            text = "\n".join(body_lines)
            _write_report_and_receipt(
                batch=batch,
                ev=ev,
                raw=raw,
                run=run,
                attempt=attempt,
                session=None,
                v_code=v_code,
                readonly_ok=True,
                passed=False,
                text=text,
                cli_launched=False,
                veto_errors=veto_errors,
                failure_kind=failure_kind,
                failure_signature=failure_signature,
                verify_error_excerpt=verify_error_excerpt,
                risk_escalated_paths=[],
            )
            meta(session=a.session, started=True, finished=True)
            print("报告已交付：治理结论见 report.md（AUTOLOOP_VERDICT: FAIL）", flush=True)
            return 0

        veto_errors = evaluate_deterministic_vetoes(batch, snap_meta, raw)
        if veto_errors:
            if any("empty_test_execution" in err for err in veto_errors):
                failure_kind = "empty_test_execution"
            elif any("mock_only_verification" in err for err in veto_errors):
                failure_kind = "mock_only_verification"
            elif any(
                err.startswith(("越界修改（allowed_paths）", "越界修改（scope_lock_tampered）"))
                for err in veto_errors
            ):
                failure_kind = "scope_violation"
            else:
                failure_kind = "deterministic_veto"
            verify_error_excerpt = _redact_sensitive_text(combined_verify_out)
            failure_signature = _compute_failure_signature(
                failure_kind, v_code, "\n".join(veto_errors) + "\n" + combined_verify_out
            )
            body_lines = [
                "AUTOLOOP_VERDICT: FAIL",
                "",
                "确定性前置门禁未通过（未启动只读审查 CLI）：",
                f"- failure_kind: `{failure_kind}`",
                f"- failure_signature: `{failure_signature}`",
                *[f"- {err}" for err in veto_errors],
            ]
            text = "\n".join(body_lines)
            _write_report_and_receipt(
                batch=batch,
                ev=ev,
                raw=raw,
                run=run,
                attempt=attempt,
                session=None,
                v_code=v_code,
                readonly_ok=True,
                passed=False,
                text=text,
                cli_launched=False,
                veto_errors=veto_errors,
                failure_kind=failure_kind,
                failure_signature=failure_signature,
                verify_error_excerpt=verify_error_excerpt,
                risk_escalated_paths=[],
            )
            meta(session=a.session, started=True, finished=True)
            print("报告已交付：治理结论见 report.md（AUTOLOOP_VERDICT: FAIL）", flush=True)
            return 0

        fp_before_pi = git_fingerprint(work_cwd)
        prompt = batch["pi_prompt"].replace("{RAW}", str(raw)).replace("{CWD}", str(work_cwd))
        effective_pi_cmd = list(batch["pi_cmd"])
        effective_read_dirs = list(batch.get("extra_read_dirs") or [])
        require_real_chain = bool(batch.get("require_real_chain", False))
        if review_profile == "fast":
            risk_escalated_paths = sorted(
                set(_detect_escalated_paths_from_changed_file(raw / "git.changed_files.txt"))
                | set(_detect_escalated_paths_from_diff(raw))
            )
            if risk_escalated_paths or require_real_chain:
                if not batch.get("model_explicit", False):
                    effective_pi_cmd = _upgrade_cmd_model_to_high(
                        effective_pi_cmd,
                        batch.get("escalated_pi_cmd") or None,
                    )
                default_hunt = Path(__file__).resolve().parent.parent / "references" / "autoloop-review-hunt.md"
                if not default_hunt.is_file():
                    default_hunt = Path(__file__).resolve().parent / "review-hunt.md"
                hunt_ref_str = (batch.get("hunt_ref") or "").strip() or str(default_hunt)
                hunt_dir_str = (batch.get("hunt_dir") or "").strip() or str(Path(hunt_ref_str).parent)
                if hunt_dir_str and os.path.isdir(hunt_dir_str) and hunt_dir_str not in effective_read_dirs:
                    effective_read_dirs.append(hunt_dir_str)
                prompt += FAST_HUNT_ESCALATION_ADDENDUM.format(HUNT_REF=hunt_ref_str)
        if require_real_chain:
            prompt += REAL_CHAIN_REVIEW_ADDENDUM

        if batch.get("reviewer_driver") == "agy":
            add_dirs: list[str] = []
            work_real = os.path.realpath(work_cwd)
            for cand_dir in [str(raw), *effective_read_dirs]:
                if not cand_dir:
                    continue
                real_d = os.path.realpath(cand_dir)
                if os.path.isdir(real_d) and os.path.commonpath([real_d, work_real]) != work_real and real_d not in add_dirs:
                    add_dirs.append(real_d)
            dir_flags: list[str] = []
            for d in add_dirs:
                dir_flags.extend(["--add-dir", d])
            tail_flags = dir_flags + (["--conversation", resume] if resume else []) + ["-p", prompt]
            cmd = effective_pi_cmd + tail_flags
            raw_fb = batch.get("fallback_pi_cmd")
            if (
                isinstance(raw_fb, list)
                and raw_fb
                and not batch.get("model_explicit", False)
                and _extract_model_arg(raw_fb).lower() != _extract_model_arg(effective_pi_cmd).lower()
            ):
                fallback_cmd = list(raw_fb) + tail_flags
        else:
            dir_flags = []
            cmd = (
                effective_pi_cmd
                + ["--session-dir", str(raw / "pi-sessions")]
                + (["--session", resume] if resume else [])
                + [prompt]
            )

    def _extract_response_from_lines(loc_lines: list[str], loc_session: str | None) -> tuple[bool, str | None, str, str]:
        if batch["mode"] == "stub":
            return True, loc_session, "\n".join(l for l in loc_lines if not l.startswith(("STARTED", "SESSION:"))), ""
        events = [ev_obj for ev_obj in (_safe_parse_json_line(l) for l in loc_lines) if ev_obj]
        res_events = [e for e in events if e.get("event") == "result"]
        if batch.get("reviewer_driver") == "agy" or res_events:
            res_ev = res_events[-1] if res_events else {}
            res_obj = res_ev.get("result") or {}
            if res_obj.get("conversation_id"):
                loc_session = res_obj["conversation_id"]
            if not res_ev or res_obj.get("status") != "SUCCESS":
                err_msg = res_obj.get("error") or f"status={res_obj.get('status')!r}"
                return False, loc_session, "", err_msg
            return True, loc_session, (res_obj.get("response") or "").strip(), ""
        finals = [e["message"] for e in events if e.get("type") == "message_end" and e.get("message", {}).get("role") == "assistant"]
        last = finals[-1] if finals else {}
        if last.get("stopReason") != "stop":
            err_msg = last.get("errorMessage") or f"stopReason={last.get('stopReason')!r}"
            return False, loc_session, "", err_msg
        return True, loc_session, "".join(c.get("text", "") for c in last.get("content", []) if c.get("type") == "text").strip(), ""

    active_procs: set[subprocess.Popen] = set()
    active_procs_lock = threading.Lock()
    meta_started_lock = threading.Lock()
    meta_started_emitted = False

    def _run_cli_cmd(
        run_cmd: list[str],
        *,
        argv_file: Path,
        stdout_file: Path,
        stderr_file: Path,
        emit_meta_on_start: bool = True,
    ) -> tuple[int, str | None, bool, list[str], str]:
        nonlocal meta_started_emitted
        argv_file.write_text(json.dumps(run_cmd, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        loc_session, loc_started, loc_lines = None, False, []
        in_main_thread = threading.current_thread() is threading.main_thread()
        with open(stdout_file, "w", encoding="utf-8") as out, open(stderr_file, "w", encoding="utf-8") as err_f:
            try:
                proc = subprocess.Popen(
                    run_cmd,
                    cwd=work_cwd,
                    stdout=subprocess.PIPE,
                    stderr=err_f,
                    text=True,
                    start_new_session=True,
                )
            except OSError as exc:
                err_f.write(f"{exc}\n")
                err_f.flush()
                loc_code = 127 if isinstance(exc, FileNotFoundError) else 126
            else:
                with active_procs_lock:
                    active_procs.add(proc)
                prev_cli_sigterm = None
                if in_main_thread:
                    prev_cli_sigterm = signal.getsignal(signal.SIGTERM)

                    def _forward_cli_sigterm(signum, _frame):
                        with active_procs_lock:
                            procs_snap = list(active_procs)
                        for p_item in procs_snap:
                            _kill_proc_group(p_item)
                        raise SystemExit(128 + signum)

                    signal.signal(signal.SIGTERM, _forward_cli_sigterm)
                try:
                    for line in proc.stdout:
                        out.write(line)
                        out.flush()
                        loc_lines.append(line.rstrip("\n"))
                        if batch["mode"] == "stub":
                            if line.startswith("SESSION:"):
                                loc_session = line.split(":", 1)[1].strip()
                            hit = line.startswith("STARTED")
                        else:
                            event = _safe_parse_json_line(line)
                            if event.get("type") == "session":
                                loc_session = event.get("id")
                                hit = True
                            elif event.get("event") == "init":
                                loc_session = event.get("conversation_id") or (event.get("init") or {}).get("conversation_id")
                                hit = True
                            else:
                                hit = False
                        if hit and not loc_started:
                            loc_started = True
                            if emit_meta_on_start:
                                with meta_started_lock:
                                    if not meta_started_emitted:
                                        meta_started_emitted = True
                                        meta(session=loc_session or a.session, started=True)
                    loc_code = proc.wait()
                finally:
                    with active_procs_lock:
                        active_procs.discard(proc)
                    if in_main_thread and prev_cli_sigterm is not None:
                        signal.signal(signal.SIGTERM, prev_cli_sigterm)
        loc_err = stderr_file.read_text(encoding="utf-8", errors="replace")
        return loc_code, loc_session, loc_started, loc_lines, loc_err

    def _run_reviewer_once(run_cmd: list[str]) -> tuple[int, str | None, bool, list[str], str]:
        return _run_cli_cmd(
            run_cmd,
            argv_file=raw / "cli.argv.json",
            stdout_file=raw / "cli.stdout",
            stderr_file=raw / "cli.stderr",
            emit_meta_on_start=True,
        )

    pre_mr_execution: dict | None = None
    use_dual_pre_mr = False
    pre_mr_engine = None
    if batch["mode"] != "stub" and review_profile == "pre-mr":
        req_pre_mr_mode = str(batch.get("pre_mr_mode") or "").strip().lower()
        pre_mr_engine = _load_pre_mr_engine(batch)
        if pre_mr_engine is None and req_pre_mr_mode in ("auto", "dual", "single", ""):
            missing_err = (
                f"Pre-MR 审查引擎缺失（pre_mr_mode={req_pre_mr_mode or 'legacy_single'}，未找到 pre_mr_review.py），"
                "按 Fail-Closed 策略中止，禁止绕过高风险分档校验或静默降级为单路审查"
            )
            fail_sig = _compute_failure_signature("setup_or_env_error", 127, missing_err)
            fail_text = "\n".join(
                [
                    "AUTOLOOP_VERDICT: FAIL",
                    "",
                    "Pre-MR 引擎部署校验未通过（未启动只读审查 CLI）：",
                    "- failure_kind: `setup_or_env_error`",
                    f"- failure_signature: `{fail_sig}`",
                    f"- {missing_err}",
                ]
            )
            _write_report_and_receipt(
                batch=batch,
                ev=ev,
                raw=raw,
                run=run,
                attempt=attempt,
                session=None,
                v_code=v_code,
                readonly_ok=True,
                passed=False,
                text=fail_text,
                cli_launched=False,
                veto_errors=[missing_err],
                failure_kind="setup_or_env_error",
                failure_signature=fail_sig,
                risk_escalated_paths=risk_escalated_paths,
                pre_mr_execution={
                    "requested_mode": req_pre_mr_mode or "legacy_single",
                    "effective_mode": "engine_missing_fail_closed",
                    "reason": "pre_mr_review.py_not_found",
                },
            )
            meta(session=a.session, started=True, finished=True)
            print("报告已交付：治理结论见 report.md（AUTOLOOP_VERDICT: FAIL）", flush=True)
            return 0
        if pre_mr_engine is not None:
            manifest_files = pre_mr_engine.parse_changed_files_manifest(raw / "git.changed_files.txt")
            diff_parts_tier: list[str] = []
            for p_name in ("git.branch_diff.patch", "git.working_diff.patch"):
                pf = raw / p_name
                if pf.is_file():
                    try:
                        diff_parts_tier.append(pf.read_text(encoding="utf-8", errors="replace"))
                    except OSError:
                        pass
            use_dual_pre_mr, dual_reason = pre_mr_engine.should_use_dual_pre_mr(
                req_pre_mr_mode, manifest_files, diff_text="\n".join(diff_parts_tier)
            )
            pre_mr_execution = {
                "requested_mode": req_pre_mr_mode or "legacy_single",
                "effective_mode": "dual-arbiter" if use_dual_pre_mr else "single",
                "reason": dual_reason,
                "changed_file_count": len(manifest_files),
            }

    if use_dual_pre_mr and pre_mr_engine is not None:
        pre_mr_dir = raw / "pre-mr"
        pre_mr_dir.mkdir(parents=True, exist_ok=True)
        reviewer_base_cmd = list(batch.get("pre_mr_reviewer_pi_cmd") or effective_pi_cmd)
        reviewer_a_base_cmd = list(batch.get("pre_mr_reviewer_a_pi_cmd") or reviewer_base_cmd)
        reviewer_b_base_cmd = list(batch.get("pre_mr_reviewer_b_pi_cmd") or reviewer_base_cmd)
        arbiter_base_cmd = list(batch.get("pre_mr_arbiter_pi_cmd") or effective_pi_cmd)
        raw_fb_base = batch.get("fallback_pi_cmd") if isinstance(batch.get("fallback_pi_cmd"), list) else None
        last_role_argv: list[str] = []
        last_role_argv_lock = threading.Lock()
        role_effective_base: dict[str, list[str]] = {}
        role_models: dict[str, dict[str, object]] = {}

        prev_dual_sigterm = signal.getsignal(signal.SIGTERM)

        def _forward_dual_sigterm(signum, _frame):
            with active_procs_lock:
                procs_snap = list(active_procs)
            for p_item in procs_snap:
                _kill_proc_group(p_item)
            raise SystemExit(128 + signum)

        signal.signal(signal.SIGTERM, _forward_dual_sigterm)

        def _build_role_cmd(base_cmd: list[str], role_prompt: str, role_resume: str | None) -> list[str]:
            if batch.get("reviewer_driver") == "agy":
                has_timeout = any(x == "--print-timeout" or x.startswith("--print-timeout=") for x in base_cmd)
                timeout_flags = [] if has_timeout else ["--print-timeout", "900s"]
                return (
                    list(base_cmd)
                    + timeout_flags
                    + list(dir_flags)
                    + (["--conversation", role_resume] if role_resume else [])
                    + ["-p", role_prompt]
                )
            return (
                list(base_cmd)
                + ["--session-dir", str(pre_mr_dir / "pi-sessions")]
                + (["--session", role_resume] if role_resume else [])
                + [role_prompt]
            )

        def _invoke_role(
            role: str,
            role_prompt: str,
            role_resume: str | None,
            is_arbiter: bool,
            fallback_prompt: str | None = None,
        ) -> tuple[int, str | None, str, str]:
            nonlocal last_role_argv
            role_root = role.split("_supplement_", 1)[0]
            if is_arbiter or role_root == "arbiter":
                default_base = arbiter_base_cmd
            elif role_root == "reviewer_a":
                default_base = reviewer_a_base_cmd
            elif role_root == "reviewer_b":
                default_base = reviewer_b_base_cmd
            else:
                default_base = reviewer_base_cmd
            with last_role_argv_lock:
                base_cmd = list(role_effective_base.get(role_root) or default_base)
            role_cmd = _build_role_cmd(base_cmd, role_prompt, role_resume)
            argv_p = pre_mr_dir / f"{role}.argv.json"
            out_p = pre_mr_dir / f"{role}.stdout"
            err_p = pre_mr_dir / f"{role}.stderr"
            r_code, r_sess, _r_started, r_lines, r_err = _run_cli_cmd(
                role_cmd, argv_file=argv_p, stdout_file=out_p, stderr_file=err_p, emit_meta_on_start=True
            )
            used_cmd = role_cmd
            used_fb = False
            ok_resp, parsed_sess, resp_text, resp_err = (
                _extract_response_from_lines(r_lines, r_sess) if r_code == 0 else (False, r_sess, "", r_err)
            )
            err_signal = r_err if r_code != 0 else resp_err
            chosen_fb_base = (
                _select_dedup_fallback_cmd(base_cmd, [raw_fb_base, effective_pi_cmd])
                if (
                    not batch.get("model_explicit", False)
                    and not GUARD_DENY_ERR_RE.search(err_signal)
                    and bool(MODEL_FALLBACK_ERR_RE.search(err_signal))
                )
                else None
            )
            if (r_code != 0 or not ok_resp) and chosen_fb_base:
                (pre_mr_dir / f"{role}.primary.stderr").write_text(err_signal, encoding="utf-8")
                fb_prompt_eff = fallback_prompt or role_prompt
                fb_role_cmd = _build_role_cmd(chosen_fb_base, fb_prompt_eff, None)
                r_code, r_sess, _r_started, r_lines, r_err = _run_cli_cmd(
                    fb_role_cmd, argv_file=argv_p, stdout_file=out_p, stderr_file=err_p, emit_meta_on_start=True
                )
                used_cmd = fb_role_cmd
                used_fb = True
                with last_role_argv_lock:
                    role_effective_base[role_root] = list(chosen_fb_base)
                ok_resp, parsed_sess, resp_text, resp_err = (
                    _extract_response_from_lines(r_lines, r_sess) if r_code == 0 else (False, r_sess, "", r_err)
                )
            (pre_mr_dir / f"{role}.exit").write_text(f"{r_code}\n", encoding="utf-8")
            with last_role_argv_lock:
                prev_rm = role_models.get(role_root)
                configured_model = (prev_rm or {}).get("configured") or _extract_model_arg(default_base)
                prev_fb = bool((prev_rm or {}).get("fallback_used", False))
                role_models[role_root] = {
                    "configured": configured_model,
                    "effective": _extract_model_arg(used_cmd),
                    "fallback_used": prev_fb or used_fb,
                }
                if is_arbiter or not last_role_argv:
                    last_role_argv = list(used_cmd)
            if r_code != 0:
                return r_code, r_sess, "", r_err
            if not ok_resp:
                return 4, parsed_sess, "", f"assistant error: {resp_err}"
            return 0, parsed_sess, resp_text, ""

        default_hunt = Path(__file__).resolve().parent.parent / "references" / "autoloop-review-hunt.md"
        if not default_hunt.is_file():
            default_hunt = Path(__file__).resolve().parent / "review-hunt.md"
        hunt_ref_str = (batch.get("hunt_ref") or "").strip() or str(default_hunt)

        try:
            dual_res = pre_mr_engine.run_dual_pre_mr_review(
                batch_id=batch["batch_id"],
                raw=raw,
                work_cwd=Path(work_cwd),
                req_path=str(batch.get("req_path") or ""),
                accept_text=str(batch.get("accept_text") or ""),
                hunt_ref=hunt_ref_str,
                snap_meta=snap_meta,
                require_real_chain=require_real_chain,
                invoke_role=_invoke_role,
                user_constraints=str(batch.get("user_constraints") or ""),
                agent_assumptions=str(batch.get("agent_assumptions") or ""),
                scope_update_note=str(batch.get("scope_update_note") or ""),
            )
        finally:
            signal.signal(signal.SIGTERM, prev_dual_sigterm)

        # Keep attempt-1/cli.argv.json and cli.exit populated for Review Model Router & existing telemetry
        summary_argv = last_role_argv or _build_role_cmd(arbiter_base_cmd, "(dual-arbiter pre-mr review)", None)
        (raw / "cli.argv.json").write_text(json.dumps(summary_argv, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        code = int(dual_res.get("cli_code") or 0)
        err = str(dual_res.get("cli_err") or "")
        session = dual_res.get("session")
        started = meta_started_emitted
        text = str(dual_res.get("text") or "").strip()
        (raw / "cli.exit").write_text(f"{code}\n", encoding="utf-8")
        (raw / "cli.stderr").write_text(err, encoding="utf-8")
        if pre_mr_execution is not None:
            pre_mr_execution["coverage_summary"] = dual_res.get("coverage_summary")
            pre_mr_execution["role_models"] = role_models
        unresolved_high_severity_count = int(dual_res.get("unresolved_high_severity_count") or 0)
        if unresolved_high_severity_count > 0:
            auto_repair_allowed = False
        if code != 0:
            if started and not batch.get("allow_rerun", False):
                with open(ev / "report-abort.md", "a", encoding="utf-8") as f:
                    f.write(f"# 执行中止报告\n\n- pre-mr dual cli exit {code}: `{err.strip()[:500]}`\n- 治理结论: BLOCKED（禁止重跑）\n\n")
                meta(session=session or a.session, started=True, finished=True)
                print("执行中止：Pre-MR 双路审查 CLI 异常退出，已生成中止报告，禁止重跑", flush=True)
                return 0
            meta(session=session or a.session, started=started)
            sys.stderr.write(err or f"pre-mr cli exit {code}")
            return code
    else:
        single_configured = _extract_model_arg(effective_pi_cmd)
        single_effective = single_configured
        single_used_fb = False
        code, session, started, lines, err = _run_reviewer_once(cmd)
        ok_resp, session, text, err_msg = (
            _extract_response_from_lines(lines, session) if code == 0 else (False, session, "", err)
        )
        err_signal = err if code != 0 else err_msg
        if (
            (code != 0 or not ok_resp)
            and fallback_cmd is not None
            and not GUARD_DENY_ERR_RE.search(err_signal)
            and MODEL_FALLBACK_ERR_RE.search(err_signal)
        ):
            (raw / "cli.primary.stderr").write_text(err_signal, encoding="utf-8")
            code, session, started, lines, err = _run_reviewer_once(fallback_cmd)
            single_effective = _extract_model_arg(fallback_cmd)
            single_used_fb = True
            if code == 0:
                ok_resp, session, text, err_msg = _extract_response_from_lines(lines, session)
        if pre_mr_execution is not None:
            pre_mr_execution["role_models"] = {
                "single": {
                    "configured": single_configured,
                    "effective": single_effective,
                    "fallback_used": single_used_fb,
                }
            }
        (raw / "cli.exit").write_text(f"{code}\n")
        if code != 0:
            if started and not batch.get("allow_rerun", False):
                with open(ev / "report-abort.md", "a") as f:
                    f.write(f"# 执行中止报告\n\n- cli exit {code}: `{err.strip()[:500]}`\n- 治理结论: BLOCKED（禁止重跑）\n\n")
                meta(session=session or a.session, started=True, finished=True)
                print("执行中止：CLI 异常退出，已生成中止报告，禁止重跑", flush=True)
                return 0
            meta(session=session or a.session, started=started)
            sys.stderr.write(err or f"cli exit {code}")
            return code
        if not ok_resp:
            if not batch.get("allow_rerun", False):
                with open(ev / "report-abort.md", "a") as f:
                    f.write(f"# 执行中止报告\n\n- assistant error: `{err_msg}`\n- 治理结论: BLOCKED（禁止重跑）\n\n")
                meta(session=session or a.session, started=True, finished=True)
                print(f"执行中止：模型未正常完成（{err_msg[:120]}），禁止重跑", flush=True)
                return 0
            meta(session=session, started=started)
            sys.stderr.write(f"BLOCKED: assistant error ({err_msg})")
            return 4
    expected = batch.get("expected_resume")
    if expected and session != expected:
        with open(ev / "report-abort.md", "a") as f:
            f.write(f"# 执行中止报告\n\n- post-output session {session!r} != expected {expected!r}\n- 治理结论: BLOCKED\n\n")
        meta(session=session, started=True, finished=True)
        print("执行中止：结果后会话身份不符，已生成中止报告，禁止重跑", flush=True)
        return 0

    fp_after_pi = "stub" if batch["mode"] == "stub" else git_fingerprint(work_cwd)
    readonly_ok = (fp_before_pi == fp_after_pi)
    if not readonly_ok:
        with open(ev / "report-abort.md", "a") as f:
            f.write("# 执行中止报告\n\n- reason: Workspace mutated during read-only review\n- 治理结论: BLOCKED\n\n")
        meta(session=session, started=True, finished=True)
        print("执行中止：只读审查期间工作区发生变化，结果作废", flush=True)
        return 0

    first_line = _extract_verdict_line(text)
    require_real_chain = bool(batch.get("require_real_chain", False))
    real_chain_verified: bool | None = None
    if require_real_chain:
        real_chain_verified = _has_verified_real_chain_evidence(text)
        if _is_pass_verdict_line(first_line) and not real_chain_verified:
            veto_errors.append(
                "真实链路验收未通过（mock_only_verification）：独立审查报告未给出有效 `REAL_CHAIN_EVIDENCE: VERIFIED` 实测证据行，已强制改判 FAIL"
            )
    if batch["mode"] != "stub":
        post_approval_errs = _verify_track3_approval_checkpoint(batch, "pre_signoff")
        if post_approval_errs:
            veto_errors.extend(post_approval_errs)
    passed = (
        (v_code == 0)
        and not veto_errors
        and unresolved_high_severity_count == 0
        and _is_pass_verdict_line(first_line)
    )
    if not passed:
        if any("approval_drift" in e for e in veto_errors):
            failure_kind = "approval_drift"
            auto_repair_allowed = False
            failure_signature = _compute_failure_signature(failure_kind, v_code, "\n".join(veto_errors))
        elif unresolved_high_severity_count > 0:
            failure_kind = "needs_human_verify"
            auto_repair_allowed = False
            failure_signature = _compute_failure_signature(failure_kind, v_code, text)
        elif any("mock_only_verification" in e for e in veto_errors):
            failure_kind = "mock_only_verification"
            failure_signature = _compute_failure_signature(failure_kind, v_code, "\n".join(veto_errors) + "\n" + text)
        else:
            failure_kind = "review_rejected"
            failure_signature = _compute_failure_signature(failure_kind, v_code, text)
    _write_report_and_receipt(
        batch=batch,
        ev=ev,
        raw=raw,
        run=run,
        attempt=attempt,
        session=session,
        v_code=v_code,
        readonly_ok=readonly_ok,
        passed=passed,
        text=text,
        cli_launched=True,
        veto_errors=veto_errors,
        failure_kind=failure_kind,
        failure_signature=failure_signature,
        verify_error_excerpt=verify_error_excerpt,
        risk_escalated_paths=risk_escalated_paths,
        real_chain_evidence_verified=real_chain_verified,
        pre_mr_execution=pre_mr_execution,
        unresolved_high_severity_count=unresolved_high_severity_count,
        auto_repair_allowed=auto_repair_allowed,
    )
    meta(session=session, started=True, finished=True)
    print("报告已交付：治理结论见 report.md（" + first_line + "）", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
