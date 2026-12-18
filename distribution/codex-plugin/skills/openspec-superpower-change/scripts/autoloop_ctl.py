#!/usr/bin/env python3
"""Built-in governed agent-autoloop controller: auto-generate/match `docs/req/*.md` + `验收标准` and run closed-loop verification.

Author: elvis
"""
from __future__ import annotations

import argparse, fcntl, hashlib, json, os, re, shutil, socket, subprocess, sys, time, uuid
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
RUNNER_SRC = SCRIPTS_DIR / "gov_runner.py"
PRE_MR_SRC = SCRIPTS_DIR / "pre_mr_review.py"
CHECKER_SRC = SCRIPTS_DIR / "check_commit_text.py"
_DEFAULT_HUNT = SCRIPTS_DIR.parent / "references" / "autoloop-review-hunt.md"
HUNT_REF = _DEFAULT_HUNT if _DEFAULT_HUNT.is_file() else (SCRIPTS_DIR / "review-hunt.md")
_LINK_PARENT = Path(__file__).parent
DEFAULT_MODELS = {
    "fast": "antigravity/gemini-4-neon:high",
    "fast_escalated": "antigravity/claude-opus-5-5:high",
    "pre_mr": "antigravity/claude-opus-5-5:high",
    "fallback": "antigravity/gemini-4-neon:xhigh",
}


def _resolve_models_config_path() -> Path:
    env_cfg = (os.environ.get("HARNESS_MODELS_CONFIG") or "").strip()
    if env_cfg:
        return Path(env_cfg).expanduser()
    sibling_cfg = _LINK_PARENT.parent / "config" / "models.json"
    if sibling_cfg.is_file():
        return sibling_cfg
    return Path.home() / ".gemini" / "harness" / "config" / "models.json"


def load_models_config() -> dict[str, str]:
    merged = dict(DEFAULT_MODELS)
    cfg_path = _resolve_models_config_path()
    if cfg_path.is_file():
        try:
            raw = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key in (*DEFAULT_MODELS, "pre_mr_reviewer", "pre_mr_reviewer_a", "pre_mr_reviewer_b", "pre_mr_arbiter"):
                    val = raw.get(key)
                    if isinstance(val, str) and val.strip():
                        merged[key] = val.strip()
        except (OSError, json.JSONDecodeError):
            pass
    return merged


def resolve_pre_mr_role_models(models_cfg: dict[str, str], explicit_model: str = "") -> dict[str, str]:
    """Resolve pre-mr role specs with strict precedence and uniform explicit --model override."""
    override = (explicit_model or "").strip()
    if override:
        return {
            "reviewer_legacy": override,
            "reviewer_a": override,
            "reviewer_b": override,
            "arbiter": override,
        }
    base_pre_mr = str(models_cfg.get("pre_mr") or DEFAULT_MODELS["pre_mr"]).strip()
    legacy_rev = str(models_cfg.get("pre_mr_reviewer") or "").strip() or base_pre_mr
    return {
        "reviewer_legacy": legacy_rev,
        "reviewer_a": str(models_cfg.get("pre_mr_reviewer_a") or "").strip() or legacy_rev,
        "reviewer_b": str(models_cfg.get("pre_mr_reviewer_b") or "").strip() or legacy_rev,
        "arbiter": str(models_cfg.get("pre_mr_arbiter") or "").strip() or base_pre_mr,
    }


AL_HOME = Path.home() / ".agent-autoloop"
RULES_FILE = AL_HOME / "rules.json"
PLUG_DIR = AL_HOME / "plugins" / "govpi"
STATE_ROOT = Path(os.environ.get("AUTOLOOP_STATE_ROOT") or (Path.home() / ".local/state/governed-cli-autoloop/runtime"))
BATCHES_DIR = STATE_ROOT / "batches"
LEDGER_DIR = STATE_ROOT / "ledger"
EVIDENCE_DIR = STATE_ROOT / "evidence"
BACKUPS_DIR = STATE_ROOT / "backups"
SCOPE_LOCKS_DIR = STATE_ROOT / "scope-locks"
INDEX_FILE = STATE_ROOT / "project-index.json"


def _resolve_ai_app_req_dir() -> Path:
    env_dir = (os.environ.get("AUTOLOOP_AI_APP_REQ_DIR") or "").strip()
    if env_dir:
        return Path(env_dir).expanduser()
    local_cfg = AL_HOME / "local-paths.json"
    if local_cfg.is_file():
        try:
            configured = (json.loads(local_cfg.read_text(encoding="utf-8")).get("ai_app_req_dir") or "").strip()
            if configured:
                return Path(configured).expanduser()
        except (OSError, json.JSONDecodeError, AttributeError):
            pass
    return Path.home() / "file" / "develop" / "notes" / "Typora" / "10_Projects" / "ai-app-docs" / "模型开发工作台" / "docs" / "req"


def _resolve_node_bin() -> str:
    env_bin = (os.environ.get("AUTOLOOP_NODE_BIN") or "").strip()
    if env_bin:
        return env_bin
    found = shutil.which("node")
    if found:
        return found
    nvm_root = Path.home() / ".nvm" / "versions" / "node"
    if nvm_root.is_dir():
        for cand in sorted(nvm_root.glob("v*/bin/node"), reverse=True):
            if cand.is_file() and os.access(cand, os.X_OK):
                return str(cand)
    for fallback in ("/opt/homebrew/bin/node", "/usr/local/bin/node"):
        if os.path.isfile(fallback) and os.access(fallback, os.X_OK):
            return fallback
    return "node"


AI_APP_WORKBENCH_REQ_DIR = _resolve_ai_app_req_dir()
NODE_BIN = _resolve_node_bin()
AL_CMD = [NODE_BIN, "--disable-warning=ExperimentalWarning", str(AL_HOME / "app/bin/agent-autoloop.ts")]
PI_BIN = (os.environ.get("AUTOLOOP_PI_BIN") or "").strip() or shutil.which("pi") or str(Path.home() / ".local" / "bin" / "pi")
PI_ANTIGRAVITY_EXT = Path.home() / ".pi/agent/npm/node_modules/pi-antigravity/src/index.ts"
AGY_REVIEW_BIN = Path(
    (os.environ.get("AUTOLOOP_AGY_REVIEW_BIN") or "").strip()
    or shutil.which("agy-readonly-review")
    or (Path.home() / ".gemini" / "antigravity-cli" / "bin" / "agy-readonly-review")
)
LAUNCHD_LABEL = f"gui/{os.getuid()}/agent-autoloop"
SAFE_SLUG = re.compile(r"[^a-zA-Z0-9\u4e00-\u9fff_-]+")
SAFE_CHANGE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,127}$")
TERMINAL_REQ_STATUSES = frozenset({"passed", "done", "archived", "cancelled", "canceled"})
DEFAULT_MATCH_STALE_DAYS = 7.0
CD_ABS_PATH_RE = re.compile(
    r"""(?:^|[;&|]\s*)cd\s+(?:"(/[^"\n]+)"|'(/[^'\n]+)'|(/[^\s;&|"'()]+))"""
)
IGNORED_REQ_FILENAMES = frozenset({"readme.md", "index.md", "template.md"})
VALID_VERIFY_MODES = frozenset({"", "auto", "real", "unit"})
REAL_CHAIN_DEMAND_RE = re.compile(
    r"(?:真实数据源|真实数据库|真实链路|真机验收|端到端实测|真实环境回归|Kingbase\s*实查|RClaw\s*实测|"
    r"\breal\s+data\s*source\b|\breal\s+database\b|\breal-source\b|\blive\s+e2e\b|\breal\s+e2e\b)",
    re.I,
)
REAL_CHAIN_WAIVER_RE = re.compile(
    r"(?:(?:不要求|无需|不需要|不用|不涉及|暂不|免于|不连|不依赖|先不用连?)(?:连接|接入|依赖|访问|走)?\s*"
    r"(?:真实|线上|生产)?(?:数据源|数据库|链路|环境|真机|端到端|实测|Kingbase|RClaw)"
    r"|Mock\s*临时验证|临时使用\s*Mock|仅需单测|仅跑单测|纯\s*Mock"
    r"|\b(?:no|without|not\s+requiring)\s+real\s+(?:data\s*source|database|db|chain|e2e|environment)\b"
    r"|\bmock\s+allowed\b|\bunit\s+tests?\s+only\b)",
    re.I,
)
OPENSPEC_TEST_CMD_RE = re.compile(
    r"^(?:PYTHONDONTWRITEBYTECODE=1[ \t]+)?"
    r"(?:python3?[ \t]+(?:-m[ \t]+(?:unittest|pytest)\b|scripts/(?:validate_[A-Za-z0-9_]+|check_[A-Za-z0-9_]+)\.py\b)"
    r"|pytest\b|npm[ \t]+test\b|pnpm[ \t]+(?:test|typecheck|build)\b|cargo[ \t]+test\b|go[ \t]+test\b|mvn\b[A-Za-z0-9_./: \t=-]*\btest\b)"
    r"[A-Za-z0-9_./: \t=-]*$"
)

AGENT_TS_CODE = """// Author: elvis. Governed host-side adapter for agent-autoloop (change integrate-governed-cli-autoloop).
// Passes turn.contextFile so gov_runner.py resolves per-event isolated batch contracts (<batches_dir>/<subject>.json)
// without shared single-file overwrite; stays backward-compatible with static `c.batch` for mechanism fixtures.
import { readFileSync } from "node:fs";
import { join } from "node:path";

const install = () => JSON.parse(readFileSync(join(import.meta.dirname, "install.json"), "utf8"));

export default {
  command(turn) {
    const c = install();
    const batchArgs = c.batches_dir ? ["--batches-dir", c.batches_dir] : ["--batch", c.batch];
    return [
      c.python,
      c.runner,
      ...batchArgs,
      "--context-file",
      turn.contextFile ?? "",
      "--folder",
      turn.folder,
      "--session",
      turn.session,
      "--resume",
      turn.resume ?? "",
      "--cwd",
      turn.cwd,
    ];
  },
  read(stdout, code, stderr) {
    const lines = stdout.split("\\n").filter(Boolean);
    const metaLine = lines.findLast((l) => l.startsWith("META:"));
    const meta = metaLine ? JSON.parse(metaLine.slice(5)) : {};
    const text = lines.filter((l) => !l.startsWith("META:")).join("\\n");
    const base = { session: meta.session, started: Boolean(meta.started) };
    if (code === null) return { ...base, finished: Boolean(meta.finished) };
    if (code !== 0) return { ...base, error: stderr.trim() || "exit " + code };
    return { ...base, finished: true, text };
  },
  link: (s) => "gov://" + s,
};
"""


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _has_ai_app_marker(path: Path) -> bool:
    return any(
        p == "ai_app" or p.startswith(("ai_app-", "ai_app_"))
        for p in (part.lower() for part in path.parts)
    )


def _is_ai_app_repo(cwd: Path) -> bool:
    resolved = cwd.resolve()
    if _has_ai_app_marker(resolved):
        return True
    p = subprocess.run(
        ["git", "-C", str(resolved), "rev-parse", "--git-common-dir"],
        capture_output=True,
        text=True,
    )
    if p.returncode == 0 and p.stdout.strip():
        common = Path(p.stdout.strip())
        if not common.is_absolute():
            common = (resolved / common).resolve()
        else:
            common = common.resolve()
        if _has_ai_app_marker(common):
            return True
    return False


def default_req_dir(cwd: Path) -> Path:
    if AI_APP_WORKBENCH_REQ_DIR.parent.is_dir() and _is_ai_app_repo(cwd):
        return AI_APP_WORKBENCH_REQ_DIR.resolve()
    return cwd.resolve() / "docs" / "req"


def _resolve_git_toplevel(cwd: Path) -> Path | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(cwd), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode == 0 and proc.stdout.strip():
        top = Path(proc.stdout.strip()).resolve()
        if top.is_dir():
            return top
    return None


def _validate_allowed_paths(raw: str) -> list[str]:
    text = (raw or "").strip()
    if not text.startswith("["):
        raise SystemExit("BLOCKED: invalid allowed_paths: must be a single-line JSON array of strings")
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"BLOCKED: invalid allowed_paths: malformed JSON ({exc.msg})")
    if not isinstance(parsed, list):
        raise SystemExit("BLOCKED: invalid allowed_paths: must be a JSON array")
    validated: list[str] = []
    for item in parsed:
        if not isinstance(item, str) or not item:
            raise SystemExit("BLOCKED: invalid allowed_paths: each entry must be a non-empty string")
        if item.startswith("/") or re.match(r"^[A-Za-z]:", item) or "\\" in item:
            raise SystemExit(f"BLOCKED: invalid allowed_paths: relative POSIX glob required, got {item!r}")
        trimmed = item[:-1] if item.endswith("/") else item
        if not trimmed:
            raise SystemExit(f"BLOCKED: invalid allowed_paths: invalid pattern {item!r}")
        for seg in trimmed.split("/"):
            if seg in ("", ".", ".."):
                raise SystemExit(f"BLOCKED: invalid allowed_paths: disallowed path segment in {item!r}")
            if "**" in seg and seg != "**":
                raise SystemExit(f"BLOCKED: invalid allowed_paths: '**' must be a whole path segment in {item!r}")
        validated.append(item)
    return validated


def _validate_verify_mode_and_pattern(verify_mode: str, pattern: str) -> tuple[str, str]:
    mode = (verify_mode or "").strip().lower()
    if mode not in VALID_VERIFY_MODES:
        raise SystemExit(f"BLOCKED: invalid verify_mode: {verify_mode!r} (expected auto, real, or unit)")
    pat = (pattern or "").strip()
    if pat:
        try:
            re.compile(pat)
        except re.error as exc:
            raise SystemExit(f"BLOCKED: invalid real_evidence_pattern regex: {exc}")
    return mode, pat


def _detect_real_chain_requirement(verify_mode: str, accept_text: str, user_constraints: str) -> bool:
    mode = (verify_mode or "").strip().lower()
    if mode == "real":
        return True
    if mode == "unit":
        return False

    def _split_clauses(text: str) -> list[str]:
        return [c.strip() for c in re.split(r"[\n;；。]+", text or "") if c.strip()]

    uc_clauses = _split_clauses(user_constraints)
    if any(REAL_CHAIN_DEMAND_RE.search(c) and not REAL_CHAIN_WAIVER_RE.search(c) for c in uc_clauses):
        return True
    if any(REAL_CHAIN_WAIVER_RE.search(c) for c in uc_clauses):
        return False
    for clause in _split_clauses(accept_text):
        if REAL_CHAIN_DEMAND_RE.search(clause) and not REAL_CHAIN_WAIVER_RE.search(clause):
            return True
    return False


def _scope_lock_sha256(paths: list[str]) -> str:
    canonical = json.dumps(paths, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _canonical_req_path(req_path: Path) -> Path:
    resolved = req_path.expanduser().resolve()
    if hasattr(fcntl, "F_GETPATH"):
        probe = resolved
        tail: list[str] = []
        while not probe.exists() and probe.parent != probe:
            tail.append(probe.name)
            probe = probe.parent
        if probe.exists():
            fd = -1
            try:
                fd = os.open(str(probe), os.O_RDONLY)
                buf = fcntl.fcntl(fd, fcntl.F_GETPATH, b"\0" * 1024)
                canon = Path(os.fsdecode(buf.split(b"\0", 1)[0]))
                for part in reversed(tail):
                    canon = canon / part
                return canon
            except OSError:
                pass
            finally:
                if fd >= 0:
                    try:
                        os.close(fd)
                    except OSError:
                        pass
    return resolved


def _scope_lock_path(req_path: Path) -> Path:
    key = hashlib.sha256(str(_canonical_req_path(req_path)).encode("utf-8")).hexdigest()[:24]
    return SCOPE_LOCKS_DIR / f"{key}.json"


def _load_scope_lock(req_path: Path) -> dict | None:
    lp = _scope_lock_path(req_path)
    if not lp.exists() and not lp.is_symlink():
        return None
    if not lp.is_file():
        raise SystemExit(f"BLOCKED: scope_allowlist_tampered: invalid scope lock entry at {lp}")
    try:
        obj = json.loads(lp.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"BLOCKED: scope_allowlist_tampered: corrupted scope lock at {lp} ({exc})")
    if not isinstance(obj, dict) or not isinstance(obj.get("locked_allowed_paths"), list):
        raise SystemExit(f"BLOCKED: scope_allowlist_tampered: malformed scope lock schema at {lp}")
    return obj


def _write_scope_lock(
    req_path: Path,
    paths: list[str],
    origin: str,
    history: list[dict] | None = None,
) -> tuple[Path, dict]:
    SCOPE_LOCKS_DIR.mkdir(parents=True, exist_ok=True)
    canon = _canonical_req_path(req_path)
    lp = _scope_lock_path(canon)
    payload = {
        "schema_version": 1,
        "req_path": str(canon),
        "locked_allowed_paths": list(paths),
        "locked_sha256": _scope_lock_sha256(paths),
        "origin": origin,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "update_history": list(history or []),
    }
    tmp = lp.with_name(f"{lp.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        tmp.chmod(0o600)
    except OSError:
        pass
    tmp.replace(lp)
    return lp, payload


def _update_req_frontmatter_key(path: Path, key: str, raw_val: str) -> None:
    txt = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    line_str = f"{key}: {raw_val}"
    if txt.startswith("---\n"):
        end = txt.find("\n---\n", 4)
        body_offset = 5
        if end == -1 and txt.endswith("\n---"):
            end = len(txt) - 4
            body_offset = 4
        if end != -1:
            fm = txt[4:end]
            pat = re.compile(rf"(?m)^{re.escape(key)}:[ \t]*.*$")
            if pat.search(fm):
                fm = pat.sub(lambda _m: line_str, fm, count=1)
            else:
                fm = fm.rstrip("\n") + "\n" + line_str
            path.write_text(f"---\n{fm}\n---\n{txt[end + body_offset:]}", encoding="utf-8")
            return
    path.write_text(f"---\n{line_str}\n---\n\n{txt}", encoding="utf-8")


def parse_req_markdown(path: Path) -> dict:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    meta = {"status": "ready", "verify_cmd": "", "req_id": path.stem, "verify_mode": "", "real_evidence_pattern": ""}
    allowed_paths_raw: str | None = None
    body = text
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        body_offset = 5
        if end == -1 and text.endswith("\n---"):
            end = len(text) - 4
            body_offset = 4
        if end != -1:
            fm = text[4:end]
            body = text[end + body_offset:]
            for line in fm.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    key = k.strip()
                    val = v.strip()
                    if key == "allowed_paths":
                        allowed_paths_raw = val
                        continue
                    if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
                        try:
                            val = json.loads(val)
                        except json.JSONDecodeError:
                            val = val[1:-1]
                    elif len(val) >= 2 and val[0] == "'" and val[-1] == "'":
                        val = val[1:-1].replace("''", "'")
                    meta[key] = val
    accept = ""
    m = re.search(r"^##\s*(?:验收标准|Acceptance Criteria)\s*$([\s\S]*?)(?=^##\s+|\Z)", body, re.M)
    if m:
        accept = m.group(1).strip()
    user_constraints = ""
    m_uc = re.search(r"^###\s*用户原话硬约束\s*$([\s\S]*?)(?=^#{2,3}\s+|\Z)", body, re.M)
    if m_uc:
        user_constraints = m_uc.group(1).strip()
    agent_assumptions = ""
    m_assump = re.search(r"^###\s*Agent\s*提炼默认假设\s*$([\s\S]*?)(?=^#{2,3}\s+|\Z)", body, re.M)
    if m_assump:
        agent_assumptions = m_assump.group(1).strip()
    return {
        "req_path": str(path.resolve()),
        "req_id": meta.get("req_id") or path.stem,
        "status": meta.get("status") or "ready",
        "verify_cmd": meta.get("verify_cmd") or "",
        "verify_mode": meta.get("verify_mode") or "",
        "real_evidence_pattern": meta.get("real_evidence_pattern") or "",
        "accept": accept or "以需求文档正文与验证命令退出码 0 为准",
        "user_constraints": user_constraints,
        "agent_assumptions": agent_assumptions,
        "allowed_paths_raw": allowed_paths_raw,
    }


def mark_req_passed(path: Path) -> None:
    if not path.is_file():
        return
    txt = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    if txt.startswith("---\n"):
        end = txt.find("\n---\n", 4)
        body_offset = 5
        if end == -1 and txt.endswith("\n---"):
            end = len(txt) - 4
            body_offset = 4
        if end != -1:
            fm = txt[4:end]
            if re.search(r"(?m)^status:\s*.*$", fm):
                fm = re.sub(r"(?m)^status:\s*.*$", "status: passed", fm)
            else:
                fm = fm.rstrip("\n") + "\nstatus: passed"
            path.write_text(f"---\n{fm}\n---\n{txt[end + body_offset:]}", encoding="utf-8")
            return
    path.write_text(f"---\nstatus: passed\n---\n\n{txt}", encoding="utf-8")


def load_index() -> dict:
    return json.loads(INDEX_FILE.read_text(encoding="utf-8")) if INDEX_FILE.is_file() else {}


def save_index(idx: dict) -> None:
    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = INDEX_FILE.with_name(f"{INDEX_FILE.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(idx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(INDEX_FILE)


def _update_index_entry(cwd_key: str, entry: dict) -> None:
    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(INDEX_FILE.parent / ".index.lock", "a+", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        idx = load_index()
        idx[cwd_key] = entry
        save_index(idx)


def cmd_init_req(args) -> int:
    cwd = Path(args.cwd).resolve()
    req_dir = Path(args.out_dir).resolve() if args.out_dir else default_req_dir(cwd)
    req_dir.mkdir(parents=True, exist_ok=True)
    slug = SAFE_SLUG.sub("-", args.slug.strip()).strip("-") or "task"
    date_prefix = time.strftime("%Y-%m-%d")
    req_id = slug if re.match(r"^\d{4}-\d{2}-\d{2}-", slug) else f"{date_prefix}-{slug}"
    req_path = req_dir / f"{req_id}.md"

    v_cmd = (args.cmd or "").strip()
    if not v_cmd:
        raise SystemExit("BLOCKED: --cmd verification command must not be empty")
    raw_allowed = list(getattr(args, "allowed_path", None) or [])
    validated_allowed = (
        _validate_allowed_paths(json.dumps(raw_allowed, ensure_ascii=False))
        if raw_allowed
        else []
    )
    verify_mode, real_pattern = _validate_verify_mode_and_pattern(
        getattr(args, "verify_mode", ""),
        getattr(args, "real_evidence_pattern", ""),
    )
    existing_lock = _load_scope_lock(req_path)
    if existing_lock and existing_lock.get("locked_allowed_paths"):
        locked_set = set(existing_lock["locked_allowed_paths"])
        if not validated_allowed or not set(validated_allowed).issubset(locked_set):
            raise SystemExit(
                "BLOCKED: scope_allowlist_tampered: cannot widen or clear locked allowed_paths via init-req; "
                "use `autoloop_ctl.py update-scope --req <path> --confirm-reason <reason>` after explicit user approval"
            )
    encoded_cmd = json.dumps(v_cmd, ensure_ascii=False)
    extra_fm = ""
    if validated_allowed:
        extra_fm += f"allowed_paths: {json.dumps(validated_allowed, ensure_ascii=False)}\n"
    if verify_mode:
        extra_fm += f"verify_mode: {verify_mode}\n"
    if real_pattern:
        extra_fm += f"real_evidence_pattern: {json.dumps(real_pattern, ensure_ascii=False)}\n"
    summary_body = args.summary.strip()
    user_constraints = (getattr(args, "user_constraints", "") or "").strip()
    assumptions = (getattr(args, "assumptions", "") or "").strip()
    if user_constraints or assumptions:
        summary_body = (
            f"{summary_body}\n\n"
            f"### 用户原话硬约束\n\n{user_constraints or '无'}\n\n"
            f"### Agent 提炼默认假设\n\n{assumptions or '无'}"
        )
    cmd_bullet = f"1. 命令验收：`{v_cmd}` 退出码为 `0`。\n"
    content = (
        f"---\nreq_id: {req_id}\nstatus: ready\nverify_cmd: {encoded_cmd}\n{extra_fm}---\n\n"
        f"# {args.title.strip()}\n\n"
        f"## 需求与边界\n\n{summary_body}\n\n"
        f"## 验收标准\n\n{cmd_bullet}{args.accept.strip()}\n"
    )
    req_path.write_text(content, encoding="utf-8")
    if validated_allowed:
        preserved_history = list(existing_lock.get("update_history") or []) if existing_lock else None
        _write_scope_lock(req_path, validated_allowed, origin="init-req", history=preserved_history)

    _update_index_entry(
        str(cwd),
        {"active_req_path": str(req_path.resolve()), "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")},
    )
    out = parse_req_markdown(req_path)
    out["created"] = True
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_update_scope(args) -> int:
    req_path = Path(args.req).expanduser().resolve()
    if not req_path.is_file():
        raise SystemExit(f"ERROR: requirement markdown file not found: {req_path}")
    reason = (args.confirm_reason or "").strip()
    if not reason:
        raise SystemExit("BLOCKED: update-scope requires non-empty --confirm-reason reflecting explicit user approval")
    raw_allowed = list(getattr(args, "allowed_path", None) or [])
    validated_allowed = (
        _validate_allowed_paths(json.dumps(raw_allowed, ensure_ascii=False))
        if raw_allowed
        else []
    )
    prev_lock = _load_scope_lock(req_path)
    prev_paths = list(prev_lock.get("locked_allowed_paths") or []) if prev_lock else []
    history = list(prev_lock.get("update_history") or []) if prev_lock else []
    history.append(
        {
            "previous": prev_paths,
            "next": validated_allowed,
            "reason": reason,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
    )
    _update_req_frontmatter_key(req_path, "allowed_paths", json.dumps(validated_allowed, ensure_ascii=False))
    lp, payload = _write_scope_lock(req_path, validated_allowed, origin="user-confirmed-update", history=history)
    print(
        json.dumps(
            {
                "updated": True,
                "req_path": str(req_path),
                "lock_path": str(lp),
                "allowed_paths": validated_allowed,
                "locked_sha256": payload["locked_sha256"],
                "reason": reason,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def _extract_openspec_verify_cmds(ch_dir: Path) -> list[str]:
    prop = ch_dir / "proposal.md"
    if prop.is_file():
        fm_cmd = (parse_req_markdown(prop).get("verify_cmd") or "").strip()
        if fm_cmd:
            return [fm_cmd]
    found: list[str] = []
    for doc_name in ("tasks.md", "design.md"):
        doc_path = ch_dir / doc_name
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
                if OPENSPEC_TEST_CMD_RE.match(seg) and seg not in found:
                    found.append(seg)
        if found:
            break
    return found


def _resolve_match_stale_days(override: float | None = None) -> float:
    if override is not None:
        return float(override)
    raw = (os.environ.get("AUTOLOOP_MATCH_STALE_DAYS") or "").strip()
    if not raw:
        return DEFAULT_MATCH_STALE_DAYS
    try:
        return float(raw)
    except ValueError:
        return DEFAULT_MATCH_STALE_DAYS


def _assess_req_staleness(
    req_path: Path,
    verify_cmd: str,
    *,
    stale_days: float,
    now_ts: float | None = None,
) -> tuple[list[str], float]:
    now = time.time() if now_ts is None else now_ts
    try:
        age_days = max(0.0, (now - req_path.stat().st_mtime) / 86400.0)
    except OSError:
        age_days = 0.0
    reasons: list[str] = []
    if stale_days > 0 and age_days > stale_days:
        reasons.append(f"expired_mtime:{age_days:.1f}d>{stale_days:g}d")
    seen_dirs: set[str] = set()
    for m in CD_ABS_PATH_RE.finditer(verify_cmd or ""):
        raw_dir = m.group(1) or m.group(2) or m.group(3) or ""
        if not raw_dir or raw_dir in seen_dirs:
            continue
        if any(ch in raw_dir for ch in ("$", "*", "?", "[", "{", "~")):
            continue
        seen_dirs.add(raw_dir)
        if not Path(raw_dir).is_dir():
            reasons.append(f"missing_verify_workdir:{raw_dir}")
    return reasons, round(age_days, 2)


def match_project_req(
    cwd: Path,
    *,
    stale_days: float | None = None,
    include_stale: bool = False,
) -> dict:
    cwd = cwd.resolve()
    eff_stale_days = _resolve_match_stale_days(stale_days)
    now_ts = time.time()
    skipped_stale: list[dict] = []
    seen_req_paths: set[str] = set()

    def _check_candidate(cand_path: Path, source: str) -> dict | None:
        resolved_str = str(cand_path.resolve())
        if resolved_str in seen_req_paths:
            return None
        seen_req_paths.add(resolved_str)
        parsed = parse_req_markdown(cand_path)
        if parsed["status"].strip().lower() in TERMINAL_REQ_STATUSES:
            return None
        if not include_stale:
            reasons, age_days = _assess_req_staleness(
                cand_path,
                str(parsed.get("verify_cmd") or ""),
                stale_days=eff_stale_days,
                now_ts=now_ts,
            )
            if reasons:
                skipped_stale.append(
                    {
                        "req_path": resolved_str,
                        "req_id": parsed.get("req_id", ""),
                        "source": source,
                        "age_days": age_days,
                        "reasons": reasons,
                    }
                )
                return None
        out = {"matched": True, "source": source, **parsed}
        if skipped_stale:
            out["skipped_stale"] = skipped_stale
        return out

    idx = load_index().get(str(cwd)) or {}
    pinned = idx.get("active_req_path")
    if pinned and Path(pinned).is_file():
        hit = _check_candidate(Path(pinned), "project_index")
        if hit is not None:
            return hit

    req_dir = default_req_dir(cwd)
    if req_dir.is_dir():
        candidates = sorted(req_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
        for cand in candidates:
            if cand.name.lower() in IGNORED_REQ_FILENAMES:
                continue
            hit = _check_candidate(cand, "docs_req_dir")
            if hit is not None:
                return hit

    changes_dir = cwd / "openspec" / "changes"
    if changes_dir.is_dir():
        active_dirs = sorted(
            [
                d for d in changes_dir.iterdir()
                if d.is_dir() and d.name != "archive" and SAFE_CHANGE_ID.match(d.name) and (d / "proposal.md").is_file()
            ],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for ch_dir in active_dirs:
            tasks_p = ch_dir / "tasks.md"
            if tasks_p.is_file() and "- [ ]" not in tasks_p.read_text(encoding="utf-8"):
                continue
            base_validate = f"openspec validate {ch_dir.name} --strict"
            extra_cmds = _extract_openspec_verify_cmds(ch_dir)
            result: dict = {
                "matched": True,
                "source": "openspec_change",
                "req_path": str((ch_dir / "proposal.md").resolve()),
                "req_id": ch_dir.name,
                "status": "ready",
                "verify_cmd": " && ".join([base_validate, *extra_cmds]) if extra_cmds else base_validate,
                "accept": f"满足 openspec/changes/{ch_dir.name}/ 下 proposal.md、design.md 与 tasks.md 的验收要求",
                "agent_assumptions": "",
                "allowed_paths_raw": None,
            }
            if extra_cmds:
                result["extracted_test_cmds"] = extra_cmds
            else:
                result["verify_argv"] = ["openspec", "validate", ch_dir.name, "--strict"]
            if skipped_stale:
                result["skipped_stale"] = skipped_stale
            return result

    fallback_out: dict = {
        "matched": False,
        "cwd": str(cwd),
        "expected_req_dir": str(req_dir),
        "fallback": "DISTILL_FROM_CURRENT_SESSION",
        "next_action": (
            "No pending docs/req/*.md or active OpenSpec change found. Distill the requirement & acceptance "
            "criteria from the current session conversation, persist via `autoloop_ctl.py init-req`, then run."
        ),
    }
    if skipped_stale:
        fallback_out["skipped_stale"] = skipped_stale
    return fallback_out


def worker_name() -> str:
    cfg_path = AL_HOME / "config.json"
    if cfg_path.is_file():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        w = cfg.get("worker")
        if isinstance(w, dict) and w.get("name"):
            return str(w["name"])
    return socket.gethostname().split(".")[0].lower() or "local-worker"


def ensure_installed() -> dict:
    for d in (BATCHES_DIR, LEDGER_DIR, EVIDENCE_DIR, BACKUPS_DIR):
        d.mkdir(parents=True, exist_ok=True)
    PLUG_DIR.mkdir(parents=True, exist_ok=True)

    changed = False
    agent_dst = PLUG_DIR / "agent.ts"
    if not agent_dst.is_file() or agent_dst.read_text(encoding="utf-8") != AGENT_TS_CODE:
        agent_dst.write_text(AGENT_TS_CODE, encoding="utf-8")
        changed = True

    runner_dst = PLUG_DIR / "gov_runner.py"
    if not runner_dst.is_file() or sha256_file(RUNNER_SRC) != sha256_file(runner_dst):
        shutil.copy2(RUNNER_SRC, runner_dst)
        runner_dst.chmod(0o755)
        changed = True

    pre_mr_dst = PLUG_DIR / "pre_mr_review.py"
    if PRE_MR_SRC.is_file() and (not pre_mr_dst.is_file() or sha256_file(PRE_MR_SRC) != sha256_file(pre_mr_dst)):
        shutil.copy2(PRE_MR_SRC, pre_mr_dst)
        pre_mr_dst.chmod(0o755)
        changed = True

    checker_dst = PLUG_DIR / "check_commit_text.py"
    if CHECKER_SRC.is_file() and (not checker_dst.is_file() or sha256_file(CHECKER_SRC) != sha256_file(checker_dst)):
        shutil.copy2(CHECKER_SRC, checker_dst)
        checker_dst.chmod(0o755)
        changed = True

    install_cfg = json.dumps(
        {
            "python": "/usr/bin/python3",
            "runner": str(runner_dst),
            "batches_dir": str(BATCHES_DIR),
        },
        ensure_ascii=False,
        indent=2,
    ) + "\n"
    install_file = PLUG_DIR / "install.json"
    if not install_file.is_file() or install_file.read_text(encoding="utf-8") != install_cfg:
        install_file.write_text(install_cfg, encoding="utf-8")
        changed = True

    rules = json.loads(RULES_FILE.read_text(encoding="utf-8"))
    desired_agent = {
        "name": "受控验收与独立审查AGY",
        "worker": worker_name(),
        "use": "govpi",
        "access": "read",
        "timeout": 60,
    }
    desired_rule = {
        "name": "受控日常验收闭环",
        "when": {"source": "local", "types": ["gov.verify.*"]},
        "to": "gov-pi",
        "cwd": str(STATE_ROOT),
        "prompt": "受控日常验收批次；gov_runner.py 严格按 context.json subject 对应的隔离批次合同执行。",
    }
    rules_changed = False
    if rules.get("agents", {}).get("gov-pi") != desired_agent:
        rules.setdefault("agents", {})["gov-pi"] = desired_agent
        rules_changed = True
    existing_idx = next((i for i, r in enumerate(rules.get("rules", [])) if r.get("to") == "gov-pi"), None)
    if existing_idx is None:
        rules.setdefault("rules", []).append(desired_rule)
        rules_changed = True
    elif rules["rules"][existing_idx] != desired_rule:
        rules["rules"][existing_idx] = desired_rule
        rules_changed = True

    if rules_changed:
        ts = time.strftime("%Y%m%d-%H%M%S")
        shutil.copy2(RULES_FILE, BACKUPS_DIR / f"rules.json.{ts}.bak")
        tmp = RULES_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(rules, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(RULES_FILE)

    restarted = False
    if changed:
        subprocess.run(["launchctl", "kickstart", "-k", LAUNCHD_LABEL], check=True, capture_output=True)
        time.sleep(2.5)
        restarted = True
    elif rules_changed:
        time.sleep(1.5)

    return {"plugin_updated": changed, "rules_updated": rules_changed, "service_restarted": restarted}


def read_run_state(run_id: str) -> tuple[str | None, str | None]:
    p = subprocess.run(AL_CMD + ["why", str(run_id), "--json"], capture_output=True, text=True, timeout=30)
    if p.returncode != 0:
        return None, None
    state, summary = None, None
    for event in json.loads(p.stdout or "[]"):
        for ch in event.get("changes", []):
            if ch.get("table") == "runs" and str(ch.get("key")) == str(run_id):
                row = ch.get("row") or {}
                state = row.get("state") or state
                if "summary" in row and row["summary"] is not None:
                    summary = row["summary"]
    return state, summary


def build_pi_cmd(model_spec: str) -> list[str]:
    provider, rest = model_spec.split("/", 1) if "/" in model_spec else ("antigravity", model_spec)
    if ":" in rest:
        model, thinking = rest.rsplit(":", 1)
    else:
        model = rest
        thinking = "low" if "flash" in model.lower() else "medium"
    cmd = [
        PI_BIN, "-p", "--mode", "json", "--thinking", thinking,
        "--no-mcp", "--no-extensions", "--no-skills", "--no-context-files", "--no-prompt-templates",
        "--tools", "read,grep,find,ls",
    ]
    if provider == "antigravity" and PI_ANTIGRAVITY_EXT.is_file():
        cmd += ["-e", str(PI_ANTIGRAVITY_EXT)]
    cmd += ["--provider", provider, "--model", model]
    return cmd


def build_agy_cmd(model_spec: str) -> list[str]:
    spec = (model_spec or "").strip() or "gemini-4-neon-high"
    _, rest = spec.split("/", 1) if "/" in spec else ("antigravity", spec)
    if ":" in rest:
        model, thinking = rest.rsplit(":", 1)
    else:
        model = rest
        low_m = model.lower()
        if low_m.endswith(("-low", "-medium", "-high", "-xhigh")) or "orchestrator" in low_m:
            thinking = ""
        else:
            thinking = "low" if "flash" in low_m else "medium"
    low_m = model.lower()
    if thinking in ("low", "medium", "high", "xhigh") and not low_m.endswith(f"-{thinking}") and "orchestrator" not in low_m:
        agy_model = f"{model}-{thinking}"
    else:
        agy_model = model
    return [
        str(AGY_REVIEW_BIN),
        "--model", agy_model,
        "--output-format", "stream-json",
        "--disable-slash-commands",
    ]


def collect_result(batch_id: str) -> dict:
    ledger_file = LEDGER_DIR / f"{batch_id}.json"
    if not ledger_file.is_file():
        return {"batch_id": batch_id, "verdict": "PENDING", "reason": "Waiting for worker to claim batch"}
    ledger = json.loads(ledger_file.read_text(encoding="utf-8"))
    launches = ledger.get("launches") or []
    if not launches:
        return {"batch_id": batch_id, "verdict": "PENDING", "reason": "No launches recorded yet"}
    run_id = str(launches[0]["run"])
    state, summary = read_run_state(run_id)
    ev = EVIDENCE_DIR / f"run-{run_id}"
    receipt_file = ev / "receipt.json"
    abort_file = ev / "report-abort.md"
    if state == "queued" and (ev / "attempt-1/cli.exit").is_file():
        subprocess.run(AL_CMD + ["stop", run_id], capture_output=True, text=True, timeout=15)
        return {"batch_id": batch_id, "run_id": run_id, "state": "cancelled", "verdict": "BLOCKED", "summary": summary}
    if state not in ("done", "cancelled", "nothing", "failed"):
        return {"batch_id": batch_id, "run_id": run_id, "state": state or "running", "verdict": "RUNNING"}
    if abort_file.is_file():
        return {
            "batch_id": batch_id,
            "run_id": run_id,
            "state": state,
            "verdict": "BLOCKED",
            "summary": summary,
            "abort_report_path": str(abort_file),
        }
    if receipt_file.is_file():
        rc = json.loads(receipt_file.read_text(encoding="utf-8"))
        return {
            "batch_id": batch_id,
            "run_id": run_id,
            "state": state,
            "verdict": rc.get("verdict", "FAIL"),
            "verify_exit_code": rc.get("verify_exit_code"),
            "cli_launched": rc.get("cli_launched", True),
            "failure_kind": rc.get("failure_kind"),
            "failure_signature": rc.get("failure_signature"),
            "veto_errors": rc.get("veto_errors") or [],
            "verify_error_excerpt": rc.get("verify_error_excerpt", ""),
            "risk_escalated_paths": rc.get("risk_escalated_paths") or [],
            "reviewer_readonly_verified": rc.get("reviewer_readonly_verified", True),
            "reviewer_session": rc.get("native_session"),
            "report_path": rc.get("report_path"),
            "report_sha256": rc.get("report_sha256"),
            "first_line": rc.get("first_line"),
        }
    return {"batch_id": batch_id, "run_id": run_id, "state": state, "verdict": "BLOCKED", "summary": summary}


def cmd_run(args) -> int:
    cwd = Path(args.cwd).resolve()
    if not cwd.is_dir():
        raise SystemExit(f"ERROR: --cwd directory not found: {cwd}")

    matched_source = "explicit_arg"
    if args.req:
        req_path = Path(args.req).expanduser()
        if not req_path.is_absolute():
            req_path = cwd / req_path
        req_path = req_path.resolve()
        if not req_path.is_file():
            raise SystemExit(f"ERROR: requirement markdown file not found: {req_path}")
        parsed = parse_req_markdown(req_path)
    else:
        matched = match_project_req(cwd)
        if not matched.get("matched"):
            print(json.dumps(matched, ensure_ascii=False, indent=2))
            return 2
        matched_source = matched["source"]
        req_path = Path(matched["req_path"]).resolve()
        parsed = matched

    allowed_paths: list[str] = []
    scope_lock_status = "unlocked"
    scope_lock_origin = ""
    scope_lock_sha256 = ""
    scope_lock_path = ""
    scope_update_note = ""
    if matched_source != "openspec_change":
        raw_ap = parsed.get("allowed_paths_raw")
        if raw_ap is not None:
            allowed_paths = _validate_allowed_paths(raw_ap)
        lock = _load_scope_lock(req_path)
        if lock is not None:
            locked_paths = list(lock.get("locked_allowed_paths") or [])
            hist = list(lock.get("update_history") or [])
            if locked_paths:
                locked_set = set(locked_paths)
                if not allowed_paths or not set(allowed_paths).issubset(locked_set):
                    raise SystemExit(
                        f"BLOCKED: scope_allowlist_tampered: current allowed_paths={allowed_paths!r} widens or removes "
                        f"locked allowlist {locked_paths!r}; obtain explicit user approval and run "
                        f"`autoloop_ctl.py update-scope --req {req_path} --confirm-reason <reason>`"
                    )
                scope_lock_path = str(_scope_lock_path(req_path).resolve())
                scope_lock_sha256 = str(lock.get("locked_sha256") or _scope_lock_sha256(locked_paths))
                scope_lock_origin = str(lock.get("origin") or "")
                scope_lock_status = "locked" if allowed_paths == locked_paths else "narrowed"
            elif allowed_paths:
                lp, new_lock = _write_scope_lock(req_path, allowed_paths, origin="first-run-tofu", history=hist)
                scope_lock_path = str(lp.resolve())
                scope_lock_sha256 = new_lock["locked_sha256"]
                scope_lock_origin = "first-run-tofu"
                scope_lock_status = "locked"
            else:
                scope_lock_path = str(_scope_lock_path(req_path).resolve())
                scope_lock_sha256 = str(lock.get("locked_sha256") or _scope_lock_sha256([]))
                scope_lock_origin = str(lock.get("origin") or "")
                scope_lock_status = "unlocked"

            notes: list[str] = []
            if hist or scope_lock_origin == "user-confirmed-update":
                scope_lock_status = "user_updated"
                for idx_h, entry_h in enumerate(hist, start=1):
                    notes.append(
                        f"- 白名单变更审计（user_updated #{idx_h}）：{entry_h.get('previous')} -> {entry_h.get('next')}，"
                        f"确认理由：{entry_h.get('reason')}\n"
                    )
                if not hist:
                    notes.append("- 白名单变更审计（user_updated）：已通过 `update-scope` 更新范围锁\n")
            if scope_lock_origin == "first-run-tofu":
                notes.append(
                    "- 范围锁来源（scope_lock_origin）：`first-run-tofu`（首次运行自动落锁，请核对当前 `allowed_paths` 与需求约束一致）\n"
                )
            scope_update_note = "".join(notes)
        elif allowed_paths:
            lp, new_lock = _write_scope_lock(req_path, allowed_paths, origin="first-run-tofu")
            scope_lock_path = str(lp.resolve())
            scope_lock_sha256 = new_lock["locked_sha256"]
            scope_lock_origin = "first-run-tofu"
            scope_lock_status = "locked"
            scope_update_note = (
                "- 范围锁来源（scope_lock_origin）：`first-run-tofu`（首次运行自动落锁，请核对当前 `allowed_paths` 与需求约束一致）\n"
            )

    verify_mode, real_evidence_pattern = _validate_verify_mode_and_pattern(
        parsed.get("verify_mode") or "",
        parsed.get("real_evidence_pattern") or "",
    )
    user_constraints = (parsed.get("user_constraints") or "").strip()
    agent_assumptions = (parsed.get("agent_assumptions") or "").strip()

    if args.cmd:
        verify_cmd: str | list[str] = args.cmd.strip()
    elif parsed.get("verify_argv"):
        verify_cmd = list(parsed["verify_argv"])
    else:
        verify_cmd = (parsed.get("verify_cmd") or "").strip()
    if not verify_cmd:
        raise SystemExit(f"BLOCKED: empty verify_cmd in {req_path} is forbidden; provide --cmd or set verify_cmd in frontmatter")
    accept_text = (args.accept if args.accept else parsed.get("accept", "")).strip() or "以需求文档内的验收标准与固定验证命令退出码 0 为准"
    require_real_chain = _detect_real_chain_requirement(verify_mode, accept_text, user_constraints)

    allowed_paths_exempt: list[str] = []
    git_top = _resolve_git_toplevel(cwd)
    if git_top is not None:
        try:
            allowed_paths_exempt = [req_path.relative_to(git_top).as_posix()]
        except ValueError:
            allowed_paths_exempt = []

    review_profile = (args.review_profile or "").strip()
    if not review_profile:
        review_profile = "pre-mr" if (args.commit_msg_file or "").strip() else "fast"
    models_cfg = load_models_config()
    model_spec = (args.model or "").strip()
    if not model_spec:
        model_spec = models_cfg["pre_mr"] if review_profile == "pre-mr" else models_cfg["fast"]
    pre_mr_mode = (getattr(args, "pre_mr_mode", "") or "auto").strip() if review_profile == "pre-mr" else ""
    pre_mr_roles = resolve_pre_mr_role_models(models_cfg, explicit_model=(args.model or "").strip())

    setup = ensure_installed()
    batch_id = f"al-{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"

    if review_profile == "pre-mr":
        prompt = (
            f"你是 MR 提交前独立只读审查员（role=independent-reviewer，profile=pre-mr，batch={batch_id}）。\n"
            "严禁尝试任何写操作；仅使用只读文件读取工具（read_file）检查以下材料：\n"
            f"1. 需求文档：`{req_path}`\n"
            f"2. 验收标准：{accept_text}\n"
            "3. 固定验证命令执行结果：`{RAW}/verify.exit`、`{RAW}/verify.stdout`、`{RAW}/verify.stderr`\n"
            "4. Git 基线与净变更证据：`{RAW}/git.meta.json`、`{RAW}/git.status.txt`、`{RAW}/git.changed_files.txt`、`{RAW}/git.branch_diff.patch`、`{RAW}/git.working_diff.patch`、`{RAW}/git.log.txt`（及若存在的 `{RAW}/commit_check.json`，项目根目录 `{CWD}`）\n"
            f"5. 条件猎杀清单：`{HUNT_REF}`\n\n"
            "判定规则：\n"
            "- 判定输出格式（机器解析硬约束，本回执豁免聊天首行模型声明）：第 1 行必须直接且仅输出 `AUTOLOOP_VERDICT: PASS` 或 `AUTOLOOP_VERDICT: FAIL`；第 2 行起输出 Findings First（无阻塞写 `0 阻塞发现`）、`hunt:` 适用性摘要及 3 行内验证摘要。\n"
            "- 若 `verify.exit` 非 `0`，或 `git.meta.json` 显示基线未解析/补丁截断/干净工作区无可见净变更，必须输出 `AUTOLOOP_VERDICT: FAIL`。\n"
            "- 严格按条件猎杀清单核查本次变更触及的路径；未触及的类别记录 `hunt: n/a`，严禁因“未加无依据防御代码”、命名/格式偏好或目标分支未触碰旧问题判 `FAIL`；对极低概率并发/极端假设 P2 且修补会引入冗余防御代码的，只列入风险留档清单、不阻断 `PASS`。\n"
            "- 需求文档中 `### Agent 提炼默认假设` 仅为执行端自填默认值，不是用户授权的需求；若某条假设与 `### 用户原话硬约束` 冲突，或代码按假设缩窄了用户硬约束，必须输出 `AUTOLOOP_VERDICT: FAIL` 并给出需求文档对应行。\n"
            "- 仅当验收标准明确要求真实数据源/端到端/真机链路，而 `verify.stdout`/`verify.stderr` 显示只执行了 Mock 或局部单测时，必须输出 `AUTOLOOP_VERDICT: FAIL` 并指出缺失链路；验收标准未要求时，在验证摘要追加一行 `验证未覆盖：<一句话>`，不得据此判 `FAIL`。\n"
            f"{scope_update_note}- 每个 `FAIL` 发现必须同时给出本次 Diff 内的准确 `path:line`，以及仓库内真实消费者或可达的重试/分页/崩溃重入/异常黑盒触发路径。"
        )
    else:
        prompt = (
            f"你是独立只读验收与代码审查员（role=independent-reviewer，profile=fast，batch={batch_id}）。\n"
            "严禁尝试任何写操作；仅使用只读文件读取工具（read_file）检查以下材料：\n"
            f"1. 需求文档：`{req_path}`\n"
            f"2. 验收标准：{accept_text}\n"
            "3. 固定验证命令执行结果：`{RAW}/verify.exit`、`{RAW}/verify.stdout`、`{RAW}/verify.stderr`\n"
            "4. 当前工作区与分支变更快照：`{RAW}/git.meta.json`、`{RAW}/git.status.txt`、`{RAW}/git.changed_files.txt`、`{RAW}/git.branch_diff.patch`、`{RAW}/git.working_diff.patch`、`{RAW}/git.log.txt`、`{RAW}/git.diff.patch`（项目根目录 `{CWD}`）\n\n"
            "判定规则：\n"
            "- 判定输出格式（机器解析硬约束，本回执豁免聊天首行模型声明）：第 1 行必须直接且仅输出 `AUTOLOOP_VERDICT: PASS` 或 `AUTOLOOP_VERDICT: FAIL`；第 2 行起输出 Findings First（无阻塞问题写 `0 阻塞发现`；有阻塞问题逐条给出准确 `path:line`、根因与边界内彻底修复建议）以及 3 行内验证摘要。\n"
            "- 若 `git.meta.json` 显示补丁截断（`truncated=true`），或工作区干净却基线未解析/无可见分支提交 Diff，不得输出 `PASS`。\n"
            "- 需求文档中 `### Agent 提炼默认假设` 仅为执行端自填默认值，不是用户授权的需求；若某条假设与 `### 用户原话硬约束` 冲突，或代码按假设缩窄了用户硬约束，必须输出 `AUTOLOOP_VERDICT: FAIL` 并给出需求文档对应行。\n"
            "- 仅当验收标准明确要求真实数据源/端到端/真机链路，而 `verify.stdout`/`verify.stderr` 显示只执行了 Mock 或局部单测时，必须输出 `AUTOLOOP_VERDICT: FAIL` 并指出缺失链路；验收标准未要求时，在验证摘要追加一行 `验证未覆盖：<一句话>`，不得据此判 `FAIL`。\n"
            f"{scope_update_note}- 仅当 `verify.exit` 为 `0`、需求与验收标准已满足、且代码无实质缺陷/无明显违背反膨胀四原则的阻塞问题时输出 `PASS`，否则输出 `FAIL`。"
        )

    commit_msg_resolved = str(Path(args.commit_msg_file).expanduser().resolve()) if (args.commit_msg_file or "").strip() else ""
    commit_policy_resolved = str(Path(args.commit_policy).expanduser().resolve()) if (args.commit_policy or "").strip() else ""
    extra_read_dirs = [str(req_path.parent.resolve())]
    if review_profile == "pre-mr" and HUNT_REF.parent.is_dir():
        hunt_dir = str(HUNT_REF.parent.resolve())
        if hunt_dir not in extra_read_dirs:
            extra_read_dirs.append(hunt_dir)

    batch_payload = {
        "batch_id": batch_id,
        "change_id": parsed.get("req_id", batch_id),
        "mode": "pi-accept",
        "reviewer_driver": "agy",
        "extra_read_dirs": extra_read_dirs,
        "review_profile": review_profile,
        "pre_mr_mode": pre_mr_mode,
        "pre_mr_engine": str(PLUG_DIR / "pre_mr_review.py") if (PLUG_DIR / "pre_mr_review.py").is_file() else str(PRE_MR_SRC),
        "req_path": str(req_path),
        "accept_text": accept_text,
        "user_constraints": user_constraints,
        "agent_assumptions": agent_assumptions,
        "scope_update_note": scope_update_note,
        "base_ref": (args.base_ref or "").strip(),
        "commit_msg_file": commit_msg_resolved,
        "commit_policy": commit_policy_resolved,
        "commit_profile": (args.commit_profile or "initial").strip() or "initial",
        "commit_checker": str(CHECKER_SRC),
        "allow_rerun": False,
        "expected_resume": None,
        "verify_cwd": str(cwd),
        "verify_command": verify_cmd,
        "verify_timeout": args.timeout,
        "verify_env_path": os.environ.get("PATH", ""),
        "model_explicit": bool((args.model or "").strip()),
        "allowed_paths": allowed_paths,
        "allowed_paths_exempt": allowed_paths_exempt,
        "scope_lock_path": scope_lock_path,
        "scope_lock_sha256": scope_lock_sha256,
        "scope_lock_status": scope_lock_status,
        "scope_lock_origin": scope_lock_origin,
        "require_real_chain": require_real_chain,
        "real_evidence_pattern": real_evidence_pattern,
        "hunt_ref": str(HUNT_REF.resolve()),
        "hunt_dir": str(HUNT_REF.parent.resolve()) if HUNT_REF.parent.is_dir() else "",
        "capture_git_diff": True,
        "canonical_sha256": sha256_file(req_path),
        "contract_revision": 1,
        "ledger_dir": str(LEDGER_DIR),
        "evidence_dir": str(EVIDENCE_DIR),
        "stop_cmd": AL_CMD + ["stop"],
        "pi_cmd": build_agy_cmd(model_spec),
        "escalated_pi_cmd": build_agy_cmd(models_cfg["fast_escalated"]),
        "pre_mr_reviewer_pi_cmd": build_agy_cmd(pre_mr_roles["reviewer_legacy"]),
        "pre_mr_reviewer_a_pi_cmd": build_agy_cmd(pre_mr_roles["reviewer_a"]),
        "pre_mr_reviewer_b_pi_cmd": build_agy_cmd(pre_mr_roles["reviewer_b"]),
        "pre_mr_arbiter_pi_cmd": build_agy_cmd(pre_mr_roles["arbiter"]),
        "fallback_pi_cmd": build_agy_cmd(models_cfg["fallback"]),
        "pi_prompt": prompt,
    }
    (BATCHES_DIR / f"{batch_id}.json").write_text(json.dumps(batch_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    emit = subprocess.run(
        AL_CMD + ["emit", "gov.verify.run", "--subject", batch_id, "--summary", f"{req_path.name}: {accept_text[:80]}"],
        capture_output=True, text=True, timeout=30,
    )
    if emit.returncode != 0:
        raise SystemExit(f"ERROR: agent-autoloop emit failed: {emit.stderr or emit.stdout}")

    if args.async_mode:
        print(json.dumps({"batch_id": batch_id, "matched_req": str(req_path), "matched_source": matched_source, "agent_assumptions": agent_assumptions, "mode": "async", "verdict": "DISPATCHED", "setup": setup}, ensure_ascii=False, indent=2))
        return 0

    review_wait_buffer = 2400 if (review_profile == "pre-mr" and pre_mr_mode != "single") else (960 if review_profile == "pre-mr" else 360)
    deadline = time.time() + args.timeout + review_wait_buffer
    last = {}
    while time.time() < deadline:
        last = collect_result(batch_id)
        if last.get("verdict") not in ("PENDING", "RUNNING"):
            break
        time.sleep(2.0)
    else:
        stopped_run_id = None
        if isinstance(last, dict) and last.get("run_id"):
            stopped_run_id = str(last["run_id"])
            try:
                subprocess.run(AL_CMD + ["stop", stopped_run_id], capture_output=True, text=True, timeout=15)
            except (OSError, subprocess.SubprocessError):
                pass
        last = {"batch_id": batch_id, "verdict": "TIMEOUT", "stopped_run_id": stopped_run_id, "detail": last}

    last["matched_req"] = str(req_path)
    last["matched_source"] = matched_source
    last["agent_assumptions"] = agent_assumptions
    if last.get("verdict") == "PASS" and matched_source != "openspec_change":
        mark_req_passed(req_path)
    print(json.dumps(last, ensure_ascii=False, indent=2))
    return 0 if last.get("verdict") == "PASS" else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Built-in governed /autoloop controller")
    sub = ap.add_subparsers(dest="sub", required=True)

    sub.add_parser("ensure", help="Idempotently install/update govpi plugin and rules.json entry")

    p_init = sub.add_parser("init-req", help="Create standardized docs/req/YYYY-MM-DD-<slug>.md with acceptance criteria")
    p_init.add_argument("--cwd", default=os.getcwd(), help="Target project directory")
    p_init.add_argument("--out-dir", default="", help="Optional override directory for req markdown")
    p_init.add_argument("--slug", required=True, help="Short slug for requirement filename")
    p_init.add_argument("--title", required=True, help="Requirement title")
    p_init.add_argument("--summary", required=True, help="Requirement scope & boundaries")
    p_init.add_argument("--cmd", required=True, help="Deterministic verification shell command (non-empty)")
    p_init.add_argument("--accept", required=True, help="Acceptance criteria items")
    p_init.add_argument("--user-constraints", default="", help="Optional literal user constraints separated from agent defaults")
    p_init.add_argument("--assumptions", default="", help="Optional agent-distilled default assumptions")
    p_init.add_argument("--allowed-path", action="append", default=[], help="Optional repeatable repository-relative path glob allowlist entry")
    p_init.add_argument("--verify-mode", choices=["", "auto", "real", "unit"], default="", help="Optional verification mode: auto (default), real, or unit (explicit opt-out)")
    p_init.add_argument("--real-evidence-pattern", default="", help="Optional regex required in verify output when real-chain verification is active")

    p_upd = sub.add_parser("update-scope", help="Explicitly update locked allowed_paths after user confirmation")
    p_upd.add_argument("--req", required=True, help="Requirement markdown path")
    p_upd.add_argument("--allowed-path", action="append", default=[], help="New repeatable allowlist glob (omit to clear after user confirmation)")
    p_upd.add_argument("--confirm-reason", required=True, help="Non-empty user-confirmed reason for scope update")

    p_match = sub.add_parser("match", help="Auto-match pending docs/req/*.md or active OpenSpec change for --cwd")
    p_match.add_argument("--cwd", default=os.getcwd(), help="Target project directory")
    p_match.add_argument(
        "--stale-days",
        type=float,
        default=None,
        help="Max age in days for non-terminal docs/req/*.md before auto-skipping (<=0 disables age filter)",
    )
    p_match.add_argument(
        "--include-stale",
        action="store_true",
        help="Include stale/missing-workdir requirements instead of auto-skipping them",
    )

    p_run = sub.add_parser("run", help="Run governed background verification + independent read-only review")
    p_run.add_argument("--cwd", default=os.getcwd(), help="Target project directory")
    p_run.add_argument("--req", default="", help="Optional requirement markdown path (auto-matched when omitted)")
    p_run.add_argument("--accept", default="", help="Optional acceptance override (read from matched req when omitted)")
    p_run.add_argument("--cmd", default="", help="Optional verification command override (read from matched req when omitted)")
    p_run.add_argument("--base-ref", default="", help="Local target base ref for three-dot net diff (required in pre-mr)")
    p_run.add_argument("--commit-msg-file", default="", help="Commit message file for deterministic check (auto-enables pre-mr)")
    p_run.add_argument("--commit-policy", default="", help="Optional external commit policy JSON path")
    p_run.add_argument("--commit-profile", default="initial", help="Commit policy profile name (default: initial)")
    p_run.add_argument("--review-profile", choices=["", "fast", "pre-mr"], default="", help="Review tier: fast (default) or pre-mr")
    p_run.add_argument("--pre-mr-mode", choices=["auto", "dual", "single"], default="auto", help="Pre-MR execution mode: auto (default: dual-blind+arbiter on business/multi-file diffs), dual, or single")
    p_run.add_argument("--model", default="", help="Reviewer provider/model[:thinking] (defaults to models.json / fast=gemini-4-neon:high, pre-mr=claude-opus-5-5:high)")
    p_run.add_argument("--timeout", type=int, default=600, help="Max verification timeout seconds")
    p_run.add_argument("--async", dest="async_mode", action="store_true", help="Dispatch and return batch_id immediately")

    p_st = sub.add_parser("status", help="Check status/result of a batch_id")
    p_st.add_argument("batch_id")

    p_stop = sub.add_parser("stop", help="Stop an in-flight agent-autoloop run_id")
    p_stop.add_argument("run_id")

    args = ap.parse_args()
    if args.sub == "ensure":
        print(json.dumps(ensure_installed(), ensure_ascii=False, indent=2))
        return 0
    if args.sub == "init-req":
        return cmd_init_req(args)
    if args.sub == "update-scope":
        return cmd_update_scope(args)
    if args.sub == "match":
        print(
            json.dumps(
                match_project_req(
                    Path(args.cwd),
                    stale_days=args.stale_days,
                    include_stale=bool(args.include_stale),
                ),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    if args.sub == "run":
        return cmd_run(args)
    if args.sub == "status":
        print(json.dumps(collect_result(args.batch_id), ensure_ascii=False, indent=2))
        return 0
    if args.sub == "stop":
        return subprocess.run(AL_CMD + ["stop", str(args.run_id)], text=True).returncode
    return 1


if __name__ == "__main__":
    sys.exit(main())
