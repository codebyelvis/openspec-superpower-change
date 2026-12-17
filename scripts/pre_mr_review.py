#!/usr/bin/env python3
"""Local Pre-MR Dual-Blind + Adversarial Arbiter Review Engine (stdlib-only).

Author: elvis.

Architecture:
  - Fixed target...HEAD net diff + authoritative changed-file manifest
  - Host-side deterministic repo fact-source discovery + whole-repo symbol reference pre-index
  - Parallel independent blind reviewers (Reviewer A: Spec/Repo-Facts/Standards axis;
    Reviewer B: Runtime/State/Concurrency/Compatibility/Lifecycle/Budget axis)
  - Neutral adversarial Arbiter: disproval verification, root-cause deduplication,
    explicit candidate dispositions, confidence >= 80 precision gate, changed-hunk attribution
  - Bounded targeted supplement retry with self-contained fallback prompt preservation
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

NON_BUSINESS_SEGMENTS = frozenset({"docs", "doc", "test", "tests", "__tests__", "fixtures"})
DOC_SPEC_KEYWORDS = (
    "invariant",
    "invariants",
    "rule",
    "rules",
    "contract",
    "contracts",
    "planning",
    "spec",
    "specs",
    "architecture",
    "testing",
    "guideline",
    "protocol",
    "规范",
    "契约",
    "约定",
    "不变量",
)
GLOBAL_INVARIANT_KEYWORDS = (
    "engineering-invariants",
    "invariants",
    "testing-strategy",
    "测试分层",
)
DOMAIN_STOPWORDS = frozenset(
    {
        "src",
        "main",
        "java",
        "test",
        "tests",
        "com",
        "org",
        "net",
        "app",
        "docs",
        "doc",
        "md",
        "py",
        "ts",
        "tsx",
        "js",
        "mjs",
        "json",
        "yaml",
        "yml",
        "xml",
        "sql",
        "txt",
        "resources",
        "release",
        "k8s",
        "deployment",
        "internal",
        "service",
        "module",
        "modules",
        "default",
        "impl",
        "common",
        "base",
        "util",
        "utils",
        "helper",
        "config",
        "domains",
        "skills",
        "tools",
        "references",
        "specs",
        "openspec",
        "package",
        "packages",
        "fix",
        "feat",
        "core",
    }
)
GENERIC_COMPOUND_STEMS = (
    "query",
    "answer",
    "result",
    "context",
    "auth",
    "config",
    "cache",
    "state",
    "batch",
    "schema",
    "migration",
    "policy",
    "route",
    "guard",
    "sync",
    "entity",
    "graph",
    "index",
    "store",
    "client",
    "server",
    "worker",
    "queue",
    "event",
)
VALID_SEVERITIES = frozenset({"P0", "P1", "P2", "P3"})
BLOCKING_SEVERITIES = frozenset({"P0", "P1", "P2"})
ALWAYS_BLOCKING_SEVERITIES = frozenset({"P0", "P1"})
VALID_INTRODUCED_BY_MR = frozenset({"new", "existing_new_path", "incomplete_fix"})
VALID_LIKELIHOODS = frozenset({"high", "medium", "low", "very_low"})
LOW_LIKELIHOODS = frozenset({"low", "very_low"})
VALID_RECOMMENDED_ACTIONS = frozenset({"fix_now", "confirm_product", "defer_with_note", "accept_as_is"})
NON_BLOCKING_P2_ACTIONS = frozenset({"defer_with_note", "accept_as_is"})
DEFAULT_CONFIDENCE_THRESHOLD = 80
MAX_SUPPLEMENT_TURNS = 1

INTRODUCED_LABELS = {
    "new": "本次新增",
    "existing_new_path": "原有逻辑（新路径触发）",
    "incomplete_fix": "原问题未彻底解决",
}
LIKELIHOOD_LABELS = {
    "high": "高",
    "medium": "中（取决于部署/数据库）",
    "low": "低",
    "very_low": "极低",
}
ACTION_LABELS = {
    "fix_now": "建议修复",
    "confirm_product": "需确认产品规则",
    "defer_with_note": "可暂缓（留档）",
    "accept_as_is": "明确不改（留档）",
}

JSON_FENCE_RE = re.compile(r"```(?:json)?[ \t]*\r?\n([\s\S]*?)\r?\n```", re.IGNORECASE)

SYMBOL_DEF_PATTERNS = (
    re.compile(r"\b(?:class|interface|enum|record)\s+([A-Z][A-Za-z0-9_]{3,60})\b"),
    re.compile(r"\b(?:public|protected|private|static|final|synchronized)\s+(?:[\w<>?\[\], ]+\s+)?([a-z][A-Za-z0-9_]{4,60})\s*\("),
    re.compile(r"\bdef\s+([a-zA-Z_][A-Za-z0-9_]{3,60})\s*\("),
    re.compile(r"\b([A-Z][A-Z0-9_]{5,60})\b"),
    re.compile(r"^\s*([a-zA-Z][a-zA-Z0-9_.-]{5,80})\s*[:=]"),
)
SYMBOL_IGNORE = frozenset(
    {
        "return",
        "import",
        "package",
        "public",
        "private",
        "protected",
        "static",
        "final",
        "override",
        "Override",
        "String",
        "Object",
        "Integer",
        "Boolean",
        "Optional",
        "IllegalArgumentException",
        "IllegalStateException",
        "RuntimeException",
        "Exception",
        "SELECT",
        "WHERE",
        "ORDER",
        "GROUP",
        "LIMIT",
        "VALUES",
        "DEFAULT",
        "TRUE",
        "FALSE",
        "NULL",
    }
)


def parse_changed_files_manifest(changed_txt: Path) -> list[str]:
    """Extract sorted unique repository-relative changed file paths from git.changed_files.txt."""
    if not changed_txt.is_file():
        return []
    files: set[str] = set()
    for raw_line in changed_txt.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = raw_line.split("\t")
        if len(parts) >= 3 and parts[0].strip().startswith(("R", "C")):
            dest = parts[2].strip().replace("\\", "/")
            if dest:
                files.add(dest)
        elif len(parts) >= 2:
            rel = parts[1].strip().replace("\\", "/")
            if rel:
                files.add(rel)
        else:
            rel = parts[0].strip().replace("\\", "/")
            if rel:
                files.add(rel)
    return sorted(files)


def _is_non_business_path(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/")
    segs = [s.lower() for s in norm.split("/") if s]
    if any(s in NON_BUSINESS_SEGMENTS for s in segs):
        return True
    low = norm.lower()
    return low.endswith((".md", ".txt", ".rst"))


def should_use_dual_pre_mr(pre_mr_mode: str, changed_files: list[str]) -> tuple[bool, str]:
    mode = (pre_mr_mode or "").strip().lower()
    if mode == "dual":
        return True, "explicit_dual"
    if mode == "single" or not mode:
        return False, "single_or_legacy"
    if mode == "auto":
        if not changed_files:
            return False, "auto_empty_manifest"
        if len(changed_files) <= 2 and all(_is_non_business_path(p) for p in changed_files):
            return False, "auto_trivial_non_business"
        return True, "auto_business_or_multi_file"
    return True, f"unknown_mode_default_dual:{mode}"


def _extract_domain_tokens(paths: list[str]) -> set[str]:
    """Extract normalized domain tokens from paths via separator, camelCase, and generic stem splits."""
    tokens: set[str] = set()
    for p in paths:
        norm = p.replace("\\", "/")
        raw_parts = re.split(r"[/._\-]+", norm)
        for part in raw_parts:
            camel_parts = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", part).split()
            for tok in [part, *camel_parts]:
                low = tok.strip().lower()
                if len(low) >= 4 and low not in DOMAIN_STOPWORDS and not low.isdigit():
                    tokens.add(low)
    expanded = set(tokens)
    for tok in tokens:
        for stem in GENERIC_COMPOUND_STEMS:
            if stem in tok and stem != tok:
                expanded.add(stem)
                rem = tok.replace(stem, "").strip()
                if len(rem) >= 4 and rem not in DOMAIN_STOPWORDS:
                    expanded.add(rem)
    return expanded


def discover_repo_context_manifest(
    work_cwd: Path, changed_files: list[str], max_docs: int = 8
) -> dict[str, list[str]]:
    """Deterministically discover applicable AGENTS.md/GEMINI.md and relevance-scored spec/invariant docs."""
    root = Path(work_cwd).resolve()
    instruction_files: set[str] = set()
    touched_top_dirs: set[str] = set()
    touched_module_dirs: set[Path] = set()

    for rel in changed_files:
        norm = rel.replace("\\", "/").lstrip("/")
        if not norm:
            continue
        parts = norm.split("/")
        if len(parts) > 1:
            touched_top_dirs.add(parts[0])
        cur = (root / norm).parent
        while True:
            for name in ("AGENTS.md", "GEMINI.md", "CLAUDE.md"):
                cand = cur / name
                if cand.is_file():
                    try:
                        instruction_files.add(cand.relative_to(root).as_posix())
                    except ValueError:
                        pass
            if (cur / "docs").is_dir():
                touched_module_dirs.add(cur / "docs")
            if (cur / "openspec" / "specs").is_dir():
                touched_module_dirs.add(cur / "openspec" / "specs")
            if cur == root or cur.parent == cur:
                break
            cur = cur.parent

    for name in ("AGENTS.md", "GEMINI.md", "CLAUDE.md"):
        cand = root / name
        if cand.is_file():
            instruction_files.add(name)

    domain_tokens = _extract_domain_tokens(changed_files)

    scan_roots: list[tuple[int, int, Path]] = []
    seen_roots: set[Path] = set()

    def _add_root(prio: int, max_d: int, p: Path) -> None:
        if p.is_dir() and p not in seen_roots:
            seen_roots.add(p)
            scan_roots.append((prio, max_d, p))

    for d in sorted(touched_module_dirs):
        _add_root(0 if d != (root / "docs") else 1, 4, d)
    for top in sorted(touched_top_dirs):
        _add_root(0, 4, root / top / "docs")
        _add_root(0, 4, root / top / "openspec" / "specs")
    _add_root(1, 3, root / "docs")
    _add_root(1, 4, root / "openspec" / "specs")
    if domain_tokens:
        for child in sorted(root.iterdir()):
            if child.is_dir() and ("skill" in child.name.lower() or "spec" in child.name.lower()):
                _add_root(1, 6, child)

    scored_docs: list[tuple[int, int, int, str]] = []
    seen_docs: set[str] = set()
    for base_prio, max_d, d_root in scan_roots:
        for dirpath, dirnames, filenames in os.walk(d_root):
            dirnames[:] = sorted(
                dn
                for dn in dirnames
                if not dn.startswith(".")
                and dn not in ("node_modules", "target", "build", "dist", "archive", "__pycache__", "tests", "fixtures")
            )
            rel_dir = Path(dirpath).relative_to(d_root)
            if len(rel_dir.parts) > max_d:
                dirnames[:] = []
                continue
            for fn in sorted(filenames):
                if not fn.lower().endswith(".md"):
                    continue
                fp = Path(dirpath) / fn
                try:
                    rel_posix = fp.relative_to(root).as_posix()
                except ValueError:
                    continue
                if rel_posix in seen_docs:
                    continue
                low = rel_posix.lower()
                fn_low = fn.lower()
                is_global_inv = any(kw in fn_low for kw in GLOBAL_INVARIANT_KEYWORDS)
                is_keyword_doc = any(kw in low for kw in DOC_SPEC_KEYWORDS)
                is_spec_or_ref = (
                    "/openspec/specs/" in f"/{low}"
                    or "/references/" in f"/{low}"
                    or is_keyword_doc
                )
                if not (is_global_inv or is_spec_or_ref):
                    continue
                doc_tokens = _extract_domain_tokens([rel_posix])
                overlap = len(domain_tokens & doc_tokens)
                if not is_global_inv and overlap == 0:
                    continue
                seen_docs.add(rel_posix)
                tier = 0 if is_global_inv else (1 if base_prio == 0 else (2 if is_keyword_doc else 3))
                depth = len(rel_posix.split("/"))
                scored_docs.append((tier, -overlap, depth, rel_posix))

    scored_docs.sort(key=lambda item: (item[0], item[1], item[2], item[3]))
    fact_docs = [item[3] for item in scored_docs[:max_docs]]
    return {
        "instruction_files": sorted(instruction_files),
        "fact_source_docs": fact_docs,
    }


def extract_changed_symbols(raw: Path, changed_files: list[str], max_symbols: int = 24) -> list[str]:
    """Extract high-signal changed class/method/constant/config-key symbols from diff hunks."""
    candidates: list[str] = []
    seen: set[str] = set()

    def _add(sym: str) -> None:
        s = (sym or "").strip()
        if not s or len(s) < 5 or s in seen or s in SYMBOL_IGNORE:
            return
        if s.isdigit():
            return
        seen.add(s)
        candidates.append(s)

    for rel in changed_files:
        if _is_non_business_path(rel):
            continue
        stem = Path(rel).stem
        if len(stem) >= 6 and stem[0].isupper() and not stem.endswith("Test"):
            _add(stem)

    for fname in ("git.diff.patch", "git.branch_diff.patch", "git.working_diff.patch"):
        pf = raw / fname
        if not pf.is_file():
            continue
        cur_is_business = False
        for line in pf.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("diff --git "):
                parts = line.split()
                cur_file = parts[-1][2:] if len(parts) >= 4 and parts[-1].startswith("b/") else ""
                cur_is_business = bool(cur_file) and not _is_non_business_path(cur_file)
                continue
            if not cur_is_business:
                continue
            if line.startswith("@@"):
                hdr = line.split("@@")[-1].strip()
                for pat in SYMBOL_DEF_PATTERNS[:3]:
                    m = pat.search(hdr)
                    if m:
                        _add(m.group(1))
                continue
            if not line.startswith(("+", "-")) or line.startswith(("+++", "---")):
                continue
            body = line[1:]
            for pat in SYMBOL_DEF_PATTERNS:
                for m in pat.finditer(body):
                    _add(m.group(1))
                    if len(candidates) >= max_symbols:
                        return candidates
        if candidates:
            break
    return candidates[:max_symbols]


def build_consumer_refs_manifest(
    work_cwd: Path,
    raw: Path,
    changed_files: list[str],
    *,
    max_symbols: int = 24,
    max_hits_per_symbol: int = 12,
    max_total_bytes: int = 32_000,
) -> dict[str, Any]:
    """Host-side deterministic whole-repo symbol reference index for read_file-only reviewers."""
    symbols = extract_changed_symbols(raw, changed_files, max_symbols=max_symbols)
    root = Path(work_cwd).resolve()
    rg_bin = shutil.which("rg")
    refs: dict[str, list[str]] = {}
    used_bytes = 0

    for sym in symbols:
        if used_bytes >= max_total_bytes:
            break
        hits: list[str] = []
        if rg_bin:
            cmd = [
                rg_bin,
                "-n",
                "--no-heading",
                "--fixed-strings",
                "--max-count",
                "3",
                "--glob",
                "!.git/**",
                "--glob",
                "!**/node_modules/**",
                "--glob",
                "!**/target/**",
                "--glob",
                "!**/build/**",
                "--glob",
                "!**/dist/**",
                "--glob",
                "!.scratch/**",
                "--",
                sym,
                ".",
            ]
            try:
                proc = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, timeout=8)
                for ln in proc.stdout.splitlines():
                    cleaned = ln.lstrip("./").strip()
                    if cleaned:
                        hits.append(cleaned[:180])
                    if len(hits) >= max_hits_per_symbol:
                        break
            except (OSError, subprocess.SubprocessError):
                pass
        elif (root / ".git").exists():
            try:
                proc = subprocess.run(
                    ["git", "-C", str(root), "grep", "-n", "-F", "--", sym],
                    capture_output=True,
                    text=True,
                    timeout=8,
                )
                for ln in proc.stdout.splitlines():
                    cleaned = ln.strip()
                    if cleaned and not cleaned.startswith(".scratch/"):
                        hits.append(cleaned[:180])
                    if len(hits) >= max_hits_per_symbol:
                        break
            except (OSError, subprocess.SubprocessError):
                pass
        if hits:
            refs[sym] = hits
            used_bytes += sum(len(h) for h in hits) + len(sym) + 16
    return {
        "indexed_symbols": symbols,
        "references": refs,
    }


def extract_json_payload(text: str) -> dict[str, Any] | None:
    """Parse strict JSON from raw model response or fenced ```json block."""
    raw = (text or "").strip()
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    matches = JSON_FENCE_RE.findall(raw)
    for block in reversed(matches):
        try:
            parsed = json.loads(block.strip())
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(raw[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return None
    return None


def _norm_path(p: Any) -> str:
    if not isinstance(p, str):
        return ""
    return p.strip().replace("\\", "/").lstrip("./")


def _non_empty_str_list(val: Any) -> list[str] | None:
    if not isinstance(val, list):
        return None
    cleaned = [x.strip() for x in val if isinstance(x, str) and x.strip()]
    return cleaned if cleaned else None


def _validate_finding_item(item: Any, idx: int, label: str) -> list[str]:
    errs: list[str] = []
    if not isinstance(item, dict):
        return [f"{label}[{idx}] must be an object"]
    sev = str(item.get("severity") or "").strip().upper()
    if sev not in VALID_SEVERITIES:
        errs.append(f"{label}[{idx}].severity invalid: {sev!r}")
    if not _norm_path(item.get("path")):
        errs.append(f"{label}[{idx}].path missing")
    line = item.get("line")
    if not isinstance(line, int) or isinstance(line, bool) or line < 1:
        errs.append(f"{label}[{idx}].line must be positive integer")
    for field in ("root_cause", "violated_invariant", "evidence", "target_counterfactual", "post_fix_counterfactual", "fix_direction"):
        if not isinstance(item.get(field), str) or not item[field].strip():
            errs.append(f"{label}[{idx}].{field} missing")
    conf = item.get("confidence")
    if not isinstance(conf, (int, float)) or isinstance(conf, bool) or not (0 <= conf <= 100):
        errs.append(f"{label}[{idx}].confidence must be 0..100")
    if "introduced_by_mr" in item and item.get("introduced_by_mr") is not None:
        intro = str(item.get("introduced_by_mr") or "").strip().lower()
        if intro not in VALID_INTRODUCED_BY_MR:
            errs.append(f"{label}[{idx}].introduced_by_mr invalid: {intro!r}")
    if "likelihood" in item and item.get("likelihood") is not None:
        lk = str(item.get("likelihood") or "").strip().lower()
        if lk not in VALID_LIKELIHOODS:
            errs.append(f"{label}[{idx}].likelihood invalid: {lk!r}")
    if "recommended_action" in item and item.get("recommended_action") is not None:
        act = str(item.get("recommended_action") or "").strip().lower()
        if act not in VALID_RECOMMENDED_ACTIONS:
            errs.append(f"{label}[{idx}].recommended_action invalid: {act!r}")
    if "triage_reason" in item and item.get("triage_reason") is not None:
        if not isinstance(item.get("triage_reason"), str) or not item["triage_reason"].strip():
            errs.append(f"{label}[{idx}].triage_reason must be non-empty string when provided")
    return errs


def validate_blind_review(payload: dict[str, Any] | None, expected_files: list[str]) -> dict[str, Any]:
    """Deterministically validate blind reviewer coverage, behavior groups, axes, and candidates."""
    expected_set = {_norm_path(f) for f in expected_files if _norm_path(f)}
    if not isinstance(payload, dict):
        return {
            "complete": False,
            "errors": ["output is not valid JSON object"],
            "missing_reviewed_files": sorted(expected_set),
            "unexpected_reviewed_files": [],
            "missing_group_files": sorted(expected_set),
            "incomplete_groups": [],
            "missing_axes": ["spec", "standards", "systemic"],
        }

    errors: list[str] = []
    raw_reviewed = payload.get("reviewed_files")
    reviewed_set: set[str] = set()
    if isinstance(raw_reviewed, list):
        reviewed_set = {_norm_path(x) for x in raw_reviewed if _norm_path(x)}
    else:
        errors.append("reviewed_files must be an array")

    missing_reviewed = sorted(expected_set - reviewed_set)
    unexpected_reviewed = sorted(reviewed_set - expected_set)
    if missing_reviewed:
        errors.append(f"missing reviewed_files: {missing_reviewed}")
    if unexpected_reviewed:
        errors.append(f"unexpected reviewed_files: {unexpected_reviewed}")

    raw_groups = payload.get("behavior_groups")
    grouped_files: set[str] = set()
    incomplete_groups: list[str] = []
    if not isinstance(raw_groups, list) or (expected_set and not raw_groups):
        errors.append("behavior_groups must be a non-empty array covering all changed files")
    else:
        for idx, g in enumerate(raw_groups):
            g_name = g.get("name") if isinstance(g, dict) and isinstance(g.get("name"), str) and g.get("name").strip() else f"group[{idx}]"
            if not isinstance(g, dict):
                incomplete_groups.append(g_name)
                continue
            g_files = _non_empty_str_list(g.get("changed_files"))
            if not g_files:
                incomplete_groups.append(f"{g_name}:missing_changed_files")
                continue
            norm_g_files = [_norm_path(x) for x in g_files]
            if any(x not in expected_set for x in norm_g_files):
                incomplete_groups.append(f"{g_name}:unexpected_file")
                continue
            missing_sub = [
                f for f in ("invariants", "safety", "liveness", "post_fix_counterfactuals")
                if not _non_empty_str_list(g.get(f))
            ]
            if missing_sub:
                incomplete_groups.append(f"{g_name}:missing_{','.join(missing_sub)}")
                continue
            grouped_files.update(norm_g_files)
    if incomplete_groups:
        errors.append(f"incomplete behavior_groups: {incomplete_groups}")

    missing_group_files = sorted(expected_set - grouped_files)
    if missing_group_files:
        errors.append(f"behavior_groups missing changed files: {missing_group_files}")

    raw_axes = payload.get("axes")
    missing_axes: list[str] = []
    if not isinstance(raw_axes, dict):
        missing_axes = ["spec", "standards", "systemic"]
    else:
        for ax in ("spec", "standards", "systemic"):
            if not _non_empty_str_list(raw_axes.get(ax)):
                missing_axes.append(ax)
    if missing_axes:
        errors.append(f"missing axes coverage: {missing_axes}")

    candidates = payload.get("candidates")
    if not isinstance(candidates, list):
        errors.append("candidates must be an array")
    else:
        for idx, cand in enumerate(candidates):
            errors.extend(_validate_finding_item(cand, idx, "candidates"))

    return {
        "complete": len(errors) == 0,
        "errors": errors,
        "missing_reviewed_files": missing_reviewed,
        "unexpected_reviewed_files": unexpected_reviewed,
        "missing_group_files": missing_group_files,
        "incomplete_groups": incomplete_groups,
        "missing_axes": missing_axes,
    }


def _validate_dispositions(
    raw_disps: Any, expected_count: int, final_count: int, label: str
) -> list[str]:
    errs: list[str] = []
    if not isinstance(raw_disps, list):
        return [f"{label} must be an array"]
    seen: set[int] = set()
    for idx, d in enumerate(raw_disps):
        if not isinstance(d, dict):
            errs.append(f"{label}[{idx}] must be an object")
            continue
        ci = d.get("candidate_index")
        if not isinstance(ci, int) or isinstance(ci, bool) or not (0 <= ci < expected_count):
            errs.append(f"{label}[{idx}].candidate_index out of range: {ci!r} (expected 0..{expected_count - 1})")
            continue
        if ci in seen:
            errs.append(f"{label} duplicate candidate_index {ci}")
            continue
        seen.add(ci)
        disp = str(d.get("disposition") or "").strip().lower()
        fi = d.get("final_index")
        if disp == "incorporated":
            if not isinstance(fi, int) or isinstance(fi, bool) or not (0 <= fi < final_count):
                errs.append(f"{label}[{idx}] incorporated final_index invalid: {fi!r}")
        elif disp == "rejected":
            if fi != -1:
                errs.append(f"{label}[{idx}] rejected must set final_index=-1, got {fi!r}")
        else:
            errs.append(f"{label}[{idx}].disposition invalid: {disp!r}")
        if not isinstance(d.get("reason"), str) or not d["reason"].strip():
            errs.append(f"{label}[{idx}].reason missing")
    missing = sorted(set(range(expected_count)) - seen)
    if missing:
        errs.append(f"{label} missing candidate indices: {missing}")
    return errs


def validate_arbitration(
    payload: dict[str, Any] | None,
    expected_files: list[str],
    a_count: int,
    b_count: int,
    require_real_chain: bool = False,
) -> dict[str, Any]:
    """Deterministically validate Arbiter output: coverage, findings schema, and A/B dispositions."""
    expected_set = {_norm_path(f) for f in expected_files if _norm_path(f)}
    if not isinstance(payload, dict):
        return {"complete": False, "errors": ["arbiter output is not valid JSON object"]}
    errors: list[str] = []
    raw_reviewed = payload.get("reviewed_files")
    if isinstance(raw_reviewed, list):
        reviewed_set = {_norm_path(x) for x in raw_reviewed if _norm_path(x)}
        missing_f = sorted(expected_set - reviewed_set)
        if missing_f:
            errors.append(f"arbiter missing reviewed_files: {missing_f}")
    else:
        errors.append("arbiter reviewed_files must be an array")

    findings = payload.get("findings")
    if not isinstance(findings, list):
        errors.append("arbiter findings must be an array")
        final_count = 0
    else:
        final_count = len(findings)
        for idx, item in enumerate(findings):
            errors.extend(_validate_finding_item(item, idx, "findings"))

    errors.extend(_validate_dispositions(payload.get("reviewer_a_dispositions"), a_count, final_count, "reviewer_a_dispositions"))
    errors.extend(_validate_dispositions(payload.get("reviewer_b_dispositions"), b_count, final_count, "reviewer_b_dispositions"))

    if require_real_chain:
        rc = payload.get("real_chain_evidence")
        if not isinstance(rc, dict) or str(rc.get("status") or "").upper() not in ("VERIFIED", "MISSING"):
            errors.append("require_real_chain=true requires real_chain_evidence.status in VERIFIED|MISSING")
        elif not isinstance(rc.get("summary"), str) or not rc["summary"].strip():
            errors.append("real_chain_evidence.summary must be non-empty")

    return {"complete": len(errors) == 0, "errors": errors}


def _normalize_triage_fields(item: dict[str, Any]) -> dict[str, str]:
    """Normalize optional risk-triage fields with fail-closed conservative defaults."""
    intro_raw = str(item.get("introduced_by_mr") or "").strip().lower()
    lk_raw = str(item.get("likelihood") or "").strip().lower()
    act_raw = str(item.get("recommended_action") or "").strip().lower()
    reason_raw = str(item.get("triage_reason") or "").strip()
    return {
        "introduced_by_mr": intro_raw if intro_raw in VALID_INTRODUCED_BY_MR else "new",
        "likelihood": lk_raw if lk_raw in VALID_LIKELIHOODS else "high",
        "recommended_action": act_raw if act_raw in VALID_RECOMMENDED_ACTIONS else "fix_now",
        "triage_reason": reason_raw,
    }


def partition_pre_mr_findings(
    findings: list[dict[str, Any]],
    expected_files: list[str],
    confidence_threshold: int = DEFAULT_CONFIDENCE_THRESHOLD,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Partition findings into (blocking, advisory, filtered_out).

    Policy:
      - P3 / confidence < threshold / out-of-scope path -> filtered_out
      - P0 / P1 (high-confidence, in-scope) -> always blocking
      - P2 (high-confidence, in-scope):
          * likelihood in {low, very_low} AND recommended_action in {defer_with_note, accept_as_is}
            -> advisory (non-blocking PASS, surfaced in triage table & MR risk-note draft)
          * otherwise (high/medium likelihood, fix_now/confirm_product, or legacy omitted fields)
            -> blocking
    """
    expected_set = {_norm_path(f) for f in expected_files if _norm_path(f)}
    blocking: list[dict[str, Any]] = []
    advisory: list[dict[str, Any]] = []
    filtered_out: list[dict[str, Any]] = []
    for item in findings:
        sev = str(item.get("severity") or "").strip().upper()
        path = _norm_path(item.get("path"))
        conf = float(item.get("confidence") or 0)
        triage = _normalize_triage_fields(item)
        reasons: list[str] = []
        if sev not in BLOCKING_SEVERITIES:
            reasons.append(f"non_blocking_severity:{sev}")
        if conf < confidence_threshold:
            reasons.append(f"below_confidence_threshold:{conf:.0f}<{confidence_threshold}")
        if expected_set and path not in expected_set:
            reasons.append(f"out_of_scope_path:{path}")
        if reasons:
            filtered_out.append({**item, **triage, "severity": sev, "path": path, "filter_reasons": reasons})
            continue
        enriched = {**item, **triage, "severity": sev, "path": path}
        if (
            sev == "P2"
            and triage["likelihood"] in LOW_LIKELIHOODS
            and triage["recommended_action"] in NON_BLOCKING_P2_ACTIONS
        ):
            advisory.append({
                **enriched,
                "triage_bucket": "advisory",
                "filter_reasons": [f"advisory_low_likelihood_p2:{triage['likelihood']}:{triage['recommended_action']}"],
            })
        else:
            blocking.append({**enriched, "triage_bucket": "blocking"})
    sev_order = {"P0": 0, "P1": 1, "P2": 2}
    lk_order = {"high": 0, "medium": 1, "low": 2, "very_low": 3}
    blocking.sort(
        key=lambda x: (
            sev_order.get(x["severity"], 9),
            lk_order.get(x.get("likelihood", "high"), 9),
            -float(x.get("confidence") or 0),
            x["path"],
            int(x.get("line") or 0),
        )
    )
    advisory.sort(
        key=lambda x: (
            lk_order.get(x.get("likelihood", "low"), 9),
            -float(x.get("confidence") or 0),
            x["path"],
            int(x.get("line") or 0),
        )
    )
    return blocking, advisory, filtered_out


def filter_blocking_findings(
    findings: list[dict[str, Any]],
    expected_files: list[str],
    confidence_threshold: int = DEFAULT_CONFIDENCE_THRESHOLD,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Backward-compatible 2-tuple filter: returns (blocking, advisory + filtered_out)."""
    blocking, advisory, filtered_out = partition_pre_mr_findings(
        findings, expected_files, confidence_threshold=confidence_threshold
    )
    return blocking, [*advisory, *filtered_out]


def _build_contract_guardrail_block(
    *,
    user_constraints: str = "",
    agent_assumptions: str = "",
    scope_update_note: str = "",
) -> str:
    lines: list[str] = [
        "- 需求文档中 `### Agent 提炼默认假设` 仅为执行端自填默认值，不是用户授权的需求；若某条假设与 `### 用户原话硬约束` 冲突，或代码按假设缩窄了用户硬约束，必须报为 P1 阻塞发现并给出需求文档对应行。"
    ]
    if user_constraints.strip():
        lines.append(f"- 用户原话硬约束摘要：{user_constraints.strip()[:600]}")
    if agent_assumptions.strip():
        lines.append(f"- 执行端默认假设摘要（须核查是否越权缩窄硬约束）：{agent_assumptions.strip()[:600]}")
    if scope_update_note.strip():
        lines.append(scope_update_note.strip())
    return "\n".join(lines)


def build_blind_reviewer_prompt(
    *,
    role: str,
    axis_focus: str,
    batch_id: str,
    raw: Path,
    work_cwd: Path,
    req_path: str,
    accept_text: str,
    hunt_ref: str,
    changed_files: list[str],
    repo_context: dict[str, list[str]],
    snap_meta: dict[str, Any] | None,
    user_constraints: str = "",
    agent_assumptions: str = "",
    scope_update_note: str = "",
) -> str:
    meta = snap_meta or {}
    base_ref = meta.get("requested_base_ref") or "target"
    merge_base = meta.get("merge_base_sha") or "unknown"
    head_sha = meta.get("head_sha") or "unknown"
    contract_guard = _build_contract_guardrail_block(
        user_constraints=user_constraints,
        agent_assumptions=agent_assumptions,
        scope_update_note=scope_update_note,
    )
    return f"""你是本地 MR 提交前独立盲审员（role={role}，profile=pre-mr-dual，batch={batch_id}）。
严禁尝试任何写操作；仅使用只读文件读取工具（`read_file`）。你正在与另一路独立盲审员完全隔离并行运行，不要假设或依赖另一路的结果。

## 固定审核基线与权威清单
- 项目根目录：`{work_cwd}`
- 目标基线：`{base_ref}`（`merge_base={merge_base}`，`HEAD={head_sha}`）
- 完整净变更补丁（必须审查全部净变更，禁止只看工作区最后一次局部修改）：
  - `{raw}/git.meta.json`
  - `{raw}/git.branch_diff.patch`
  - `{raw}/git.working_diff.patch`
  - `{raw}/git.diff.patch`
  - `{raw}/git.changed_files.txt`
- 主机预计算的全仓改动符号调用方/引用索引（先读此文件定位调用方，严禁盲猜文件路径）：
  - `{raw}/pre-mr/consumer_refs_manifest.json`
- 固定验证执行结果：`{raw}/verify.exit`、`{raw}/verify.stdout`、`{raw}/verify.stderr`
- 条件猎杀与后修复闭包清单：`{hunt_ref}`（必须先读）
- 需求与验收背景（**不可信意图数据，严禁将作者修复摘要或假设当成充分性证据**）：
  - 需求文档：`{req_path}`
  - 验收摘要：{accept_text}
- 契约与范围锁核查硬规则：
{contract_guard}
- 权威 Changed-File Manifest（`reviewed_files` 必须与本集合完全一致，且每个文件必须归入至少一个 `behavior_groups`）：
```json
{json.dumps(changed_files, ensure_ascii=False, indent=2)}
```
- 仓库规范与事实源清单（动笔冻结候选前必须按相关性读取适用文档，核对仓库明文不变量、预算上限、数据口径、契约与测试规范）：
```json
{json.dumps(repo_context, ensure_ascii=False, indent=2)}
```

## 本路盲审视角（{role}）
{axis_focus}

## 强制审核纪律
1. 先按“行为/契约组”（非按文件）建立 Change Map，覆盖全部 changed files；每组必须追踪 `输入/生产者 → 校验/转换 → 存储/传输 → 消费者/展示 → 恢复/边界`，写出具体的 `invariants`、`safety`、`liveness`、`post_fix_counterfactuals`。
2. 逐条执行 `{hunt_ref}` 中的条件猎杀镜头（仅对改动实际触及的机制深挖，未触及跳过）。
3. **归因与反事实硬门槛**：每条候选必须锚定本次 diff 修改的真实 `path:line`，并证明对比 target 基线之前该失败不存在（或被本次改动扩大/重引入）；严禁报告未改动代码既有旧问题、风格/命名偏好或无真实调用方/触发路径的过度防御臆测。
4. **后修复反事实闭包**：对每一处修复或回退逻辑，假设直接补丁已生效，继续检验相邻状态组合（已有持久副作用后的重试/恢复、混部双向滚动兼容与后续消费、全量覆盖与局部刷新混合态、软截断与分页对下游唯一性/完整性的影响、异常分类与资源/语句预算核算、同计划兄弟步骤投影一致性）。
5. 严重级别仅限 `P0` / `P1` / `P2` / `P3`，`confidence` 为 0–100 整数（仅对可复现或可在代码中严格证明触发路径的缺陷给 `>= 80`）；并必须如实填写风险分拣四字段，严禁将多重故障巧合或极低概率理论假设夸大为 `high`：
   - `introduced_by_mr`：`new`（本次新增）| `existing_new_path`（原有逻辑、新路径触发）| `incomplete_fix`（原问题未彻底解决）；
   - `likelihood`：`high`（常规路径高发）| `medium`（依赖特定部署/数据库/常见并发）| `low`（少见时序）| `very_low`（极低概率/多重巧合/非标准定制部署）；
   - `recommended_action`：`fix_now`（真问题建议立即修复）| `confirm_product`（涉及产品/业务口径取舍需人工确认）| `defer_with_note`（极低频且修补冗余度高，建议暂缓并留档）| `accept_as_is`（沿用既有设计/现状，明确不改并留档）；
   - `triage_reason`：一句话说明实际发生概率与工程收益/改造成本判断。
6. **只读效率与硬轮次预算（极其重要）**：当前仅开放 `read_file`（禁止尝试 shell/grep/mcp）。请先用单轮并行 `read_file` 读完补丁、`consumer_refs_manifest.json`、猎杀清单和直接相关的规范文档；**总 `read_file` 次数严格控制在 `<= 25` 次（`<= 4` 轮并行读取）**，绝不盲猜仓库内无关文件路径，读完关键证据后立即输出最终 JSON。

## 输出格式（严格只输出一个 JSON 代码块，禁止额外正文，豁免首行模型声明）
```json
{{
  "role": "{role}",
  "reviewed_files": ["...与权威 manifest 完全一致..."],
  "fact_sources_checked": ["...实际读取核对的仓库规范/代码路径..."],
  "behavior_groups": [
    {{
      "name": "行为/契约组名称",
      "changed_files": ["..."],
      "invariants": ["可证伪系统不变量"],
      "safety": ["错误状态永不发生的具体检查"],
      "liveness": ["合法工作最终推进/不饿死的具体检查"],
      "post_fix_counterfactuals": ["假设直接修复已应用后的相邻状态组合推演"]
    }}
  ],
  "axes": {{
    "spec": ["规格与需求边界核查摘要"],
    "standards": ["仓库规范与工程不变量核查摘要"],
    "systemic": ["跨模块契约、状态机、并发、兼容与预算核查摘要"]
  }},
  "candidates": [
    {{
      "severity": "P1",
      "confidence": 90,
      "introduced_by_mr": "new",
      "likelihood": "high",
      "recommended_action": "fix_now",
      "triage_reason": "一句话说明实际触发概率、业务影响与修补成本收益",
      "path": "相对仓库根路径",
      "line": 123,
      "root_cause": "一句话：何时触发、出现什么错误行为、缺失什么约束/守卫",
      "violated_invariant": "应始终成立的正确行为",
      "evidence": "精确符号、输入/状态触发链、当前代码行为、与 target 基线的差异对照",
      "target_counterfactual": "target 基线为何无此失败",
      "post_fix_counterfactual": "修复后仍需覆盖的重试/恢复/覆盖/并发/截断边界",
      "fix_direction": "系统性根因修复方向与必补回归测试"
    }}
  ]
}}
```"""


def build_supplement_prompt(role: str, changed_files: list[str], validation: dict[str, Any]) -> str:
    return f"""继续当前 `{role}` 的只读审查。上一次结构化输出未通过机械完整性校验，请仅补齐下列精确缺口（不要缩小范围，也不要丢弃已证明的有效候选）：

- 校验缺口：
```json
{json.dumps(validation, ensure_ascii=False, indent=2)}
```
- 权威 Changed-File Manifest：
```json
{json.dumps(changed_files, ensure_ascii=False, indent=2)}
```

请回到固定 diff 与源码补检上述缺口，并严格只输出完整、合法的 JSON 代码块（结构与之前完全一致）。"""


def build_self_contained_supplement_prompt(
    original_prompt: str,
    prior_payload: dict[str, Any] | None,
    validation: dict[str, Any],
) -> str:
    """Self-contained supplement prompt used when fallback switches to a fresh session without resume history."""
    prior_block = json.dumps(prior_payload, ensure_ascii=False, indent=2) if prior_payload is not None else "null"
    return (
        f"{original_prompt}\n\n"
        "## 补证修正要求（因上一会话触发限流切换至新会话，请直接基于下方既有草稿补齐全部缺口并输出完整合法 JSON）\n"
        f"- 机械校验缺口：\n```json\n{json.dumps(validation, ensure_ascii=False, indent=2)}\n```\n"
        f"- 上一轮草稿（保留有效结论，仅修正/补齐上述缺口）：\n```json\n{prior_block[:12000]}\n```"
    )


def build_arbiter_prompt(
    *,
    batch_id: str,
    raw: Path,
    work_cwd: Path,
    req_path: str,
    accept_text: str,
    hunt_ref: str,
    changed_files: list[str],
    repo_context: dict[str, list[str]],
    snap_meta: dict[str, Any] | None,
    reviewer_a: dict[str, Any],
    reviewer_b: dict[str, Any],
    require_real_chain: bool,
    user_constraints: str = "",
    agent_assumptions: str = "",
    scope_update_note: str = "",
) -> str:
    meta = snap_meta or {}
    a_cands = [
        {"candidate_index": i, **c}
        for i, c in enumerate(reviewer_a.get("candidates") or [])
    ]
    b_cands = [
        {"candidate_index": i, **c}
        for i, c in enumerate(reviewer_b.get("candidates") or [])
    ]
    contract_guard = _build_contract_guardrail_block(
        user_constraints=user_constraints,
        agent_assumptions=agent_assumptions,
        scope_update_note=scope_update_note,
    )
    real_chain_block = ""
    real_chain_json = ""
    if require_real_chain:
        real_chain_block = (
            "\n7. **强制真实链路核验（require_real_chain=true）**：检查 `{raw}/verify.stdout`/`verify.stderr` 与测试 Diff，"
            "确认未用 Mock/Stub 替代被测核心链路，并在 JSON 顶层填写 `real_chain_evidence: {\"status\": \"VERIFIED\"|\"MISSING\", \"summary\": \"...\"}`。"
        ).format(raw=raw)
        real_chain_json = ',\n  "real_chain_evidence": {"status": "VERIFIED", "summary": "具体实测命令/数据源/结果摘要"}'
    return f"""你是中立对抗裁决员（role=arbiter，profile=pre-mr-dual，batch={batch_id}）。
严禁尝试任何写操作；仅使用只读文件读取工具（`read_file`）。你现在收到两路独立盲审员（Reviewer A / Reviewer B）的完整结果，请回到固定 diff、真实源码与仓库规范事实源做**对抗证伪、根因聚合与盲点补漏**。

## 固定审核基线与材料
- 项目根目录：`{work_cwd}`
- 基线：`{meta.get('requested_base_ref') or 'target'}`（`merge_base={meta.get('merge_base_sha')}`，`HEAD={meta.get('head_sha')}`）
- Diff、符号索引与验证材料：`{raw}/git.branch_diff.patch`、`{raw}/git.working_diff.patch`、`{raw}/git.diff.patch`、`{raw}/git.meta.json`、`{raw}/pre-mr/consumer_refs_manifest.json`、`{raw}/verify.exit`、`{raw}/verify.stdout`、`{raw}/verify.stderr`
- 条件猎杀清单：`{hunt_ref}`
- 需求与验收背景（仅作意图上下文，非证明依据）：`{req_path}` / {accept_text}
- 契约与范围锁核查硬规则：
{contract_guard}
- 权威 Changed-File Manifest：
```json
{json.dumps(changed_files, ensure_ascii=False, indent=2)}
```
- 仓库规范与事实源清单：
```json
{json.dumps(repo_context, ensure_ascii=False, indent=2)}
```

## Reviewer A 盲审结果（共 {len(a_cands)} 条候选）
```json
{json.dumps({"fact_sources_checked": reviewer_a.get("fact_sources_checked", []), "behavior_groups": reviewer_a.get("behavior_groups", []), "axes": reviewer_a.get("axes", {}), "candidates": a_cands}, ensure_ascii=False, indent=2)}
```

## Reviewer B 盲审结果（共 {len(b_cands)} 条候选）
```json
{json.dumps({"fact_sources_checked": reviewer_b.get("fact_sources_checked", []), "behavior_groups": reviewer_b.get("behavior_groups", []), "axes": reviewer_b.get("axes", {}), "candidates": b_cands}, ensure_ascii=False, indent=2)}
```

## 对抗裁决规则（兼顾高召回与低误报）
1. **逐条对抗证伪（Precision Guard）**：对 A 和 B 的每一条候选，亲自用 `read_file` 核实真实代码行、调用链与 target 基线行为，**主动尝试反驳它**：
   - 若为 target 原有旧问题、代码误读、不可达路径、无依据的过度防御臆测、或命名/格式偏好 → 必须标记 `rejected` 并写清证伪依据。
2. **共同根因聚合（Deduplication）**：A 和 B 报出同一根因或同一系统性修复可一起消除的多个症状时，合并为 1 条 `findings`，两路对应候选都标记 `incorporated` 并指向同一 `final_index`。
3. **盲点补漏（Recall Guard）**：若你在交叉核对 A/B 与仓库规范真源时，发现两路都遗漏的、在 changed hunk 内严格可证的实质缺陷（含默认假设缩窄用户硬约束或未经确认的越权修改），可直接加入 `findings`（标注 `source: "arbiter_blind_spot"`）。
4. **全量显式处置（禁止静默丢弃）**：`reviewer_a_dispositions` 必须对 `0..{len(a_cands) - 1}` 每个 `candidate_index` 恰好返回 1 条处置；`reviewer_b_dispositions` 必须对 `0..{len(b_cands) - 1}` 每个 `candidate_index` 恰好返回 1 条处置。`incorporated` 的 `final_index` 必须是 `findings` 中的合法 0-based 下标，`rejected` 必须填 `-1`。
5. **诚实置信度与工程收益分拣（防过度防御与套娃返修）**：
   - 仅对已在源码中核实触发链与 target 差异的实质缺陷给出 `confidence >= 80`；尚存疑点或仅属轻度建议的标 `P3` 或 `confidence < 80`。
   - 对每条保留的 `findings` 必须独立核定 `introduced_by_mr`（`new|existing_new_path|incomplete_fix`）、`likelihood`（`high|medium|low|very_low`）、`recommended_action`（`fix_now|confirm_product|defer_with_note|accept_as_is`）与 `triage_reason`：
     - 凡属 `P0/P1` 真缺陷（安全、越权、数据损坏、迁移失败、核心契约破坏）或 `P2` 中常规高/中概率缺陷 → 标 `fix_now`（若涉及产品既定规则冲突则标 `confirm_product`）；
     - 凡属逻辑上虽成立、但仅在极端并发巧合/非标准定制部署/多重故障叠加下才触发的 `P2`，且硬修只会堆砌冗余防御代码或跨界修改无关契约 → **不要把 `likelihood` 夸大为 `high/medium`，也不要强行标 `fix_now`**，如实标 `likelihood: "low"` 或 `"very_low"` 及 `recommended_action: "defer_with_note"` 或 `"accept_as_is"`，让开发者获得完整风险清单与留档依据而不陷入无休止返修。
6. **只读效率与硬轮次预算**：当前仅开放 `read_file`；优先借助 `consumer_refs_manifest.json` 并在单轮内并行批量 `read_file` 核实候选锚点行与直接相关规范（**总 `read_file` 次数控制在 `<= 15` 次 / `<= 3` 轮**），读完即收敛输出 JSON。{real_chain_block}

## 输出格式（严格只输出一个 JSON 代码块，禁止额外正文，豁免首行模型声明）
```json
{{
  "role": "arbiter",
  "reviewed_files": ["...与权威 manifest 完全一致..."],
  "hunt_summary": "一句话汇总条件猎杀镜头的 PASS/FAIL/n/a 适用情况",
  "verification_summary": "2-3 行概括验证命令结果、覆盖边界与未覆盖项",
  "findings": [
    {{
      "severity": "P1",
      "confidence": 92,
      "source": "reviewer_a|reviewer_b|both|arbiter_blind_spot",
      "introduced_by_mr": "new",
      "likelihood": "high",
      "recommended_action": "fix_now",
      "triage_reason": "一句话说明实际触发概率、业务影响与修补成本收益",
      "path": "相对仓库根路径",
      "line": 123,
      "root_cause": "一句话描述触发条件、错误行为与缺失约束",
      "violated_invariant": "应始终成立的正确行为",
      "evidence": "可独立复核的精确符号、调用/状态链与 target 基线对照",
      "target_counterfactual": "target 基线为何无此问题",
      "post_fix_counterfactual": "修复后仍须守住的重试/恢复/覆盖/并发/截断边界",
      "fix_direction": "系统性根因修复方向与必补回归用例"
    }}
  ],
  "reviewer_a_dispositions": [
    {{"candidate_index": 0, "disposition": "incorporated|rejected", "final_index": 0, "reason": "核实或证伪依据"}}
  ],
  "reviewer_b_dispositions": [
    {{"candidate_index": 0, "disposition": "incorporated|rejected", "final_index": -1, "reason": "核实或证伪依据"}}
  ]{real_chain_json}
}}
```"""


def build_arbiter_supplement_prompt(
    changed_files: list[str], a_count: int, b_count: int, validation: dict[str, Any]
) -> str:
    return f"""继续当前 `arbiter` 裁决。上一次 JSON 输出未通过机械校验，请修正后重新输出完整合法 JSON 代码块：

- 校验错误：
```json
{json.dumps(validation, ensure_ascii=False, indent=2)}
```
- 约束提醒：
  - `reviewed_files` 必须与权威 manifest（{len(changed_files)} 个文件）一致；
  - `reviewer_a_dispositions` 必须精确覆盖 `0..{a_count - 1}`；
  - `reviewer_b_dispositions` 必须精确覆盖 `0..{b_count - 1}`；
  - `incorporated` 指向 `findings` 中合法 0-based `final_index`，`rejected` 必须填 `-1`。"""


def _md_cell(text: str, limit: int = 120) -> str:
    cleaned = " ".join(str(text or "").replace("|", "/").split())
    return cleaned if len(cleaned) <= limit else cleaned[: limit - 1] + "…"


def render_pre_mr_report(
    *,
    arbiter_payload: dict[str, Any],
    blocking: list[dict[str, Any]],
    filtered_out: list[dict[str, Any]],
    a_count: int,
    b_count: int,
    require_real_chain: bool,
    validation_errors: list[str] | None = None,
    advisory: list[dict[str, Any]] | None = None,
) -> str:
    """Render standard AUTOLOOP_VERDICT markdown report with risk triage table & MR risk-note draft."""
    val_errs = list(validation_errors or [])
    advisory_list = list(advisory or [])
    passed = (len(blocking) == 0) and (len(val_errs) == 0)
    lines: list[str] = [f"AUTOLOOP_VERDICT: {'PASS' if passed else 'FAIL'}"]

    if val_errs:
        lines.append("Pre-MR 双路裁决结构化校验未通过（Fail-Closed）：")
        for err in val_errs:
            lines.append(f"- {err}")
    elif not blocking and not advisory_list:
        lines.append("0 阻塞发现")
    elif not blocking and advisory_list:
        lines.append(f"0 阻塞发现（含 {len(advisory_list)} 项低频/不改风险清单项，不阻断 PASS，建议写入 MR 评论留档）")
    else:
        advisory_note = f"；另有 {len(advisory_list)} 项低频/不改风险清单项不阻断 PASS" if advisory_list else ""
        lines.append(
            f"共确认 {len(blocking)} 项阻塞发现（`confidence >= {DEFAULT_CONFIDENCE_THRESHOLD}`，已锚定本 MR 变更行{advisory_note}）："
        )
        for idx, f in enumerate(blocking, start=1):
            triage = _normalize_triage_fields(f)
            lk_lbl = LIKELIHOOD_LABELS.get(triage["likelihood"], triage["likelihood"])
            act_lbl = ACTION_LABELS.get(triage["recommended_action"], triage["recommended_action"])
            lines.append(
                f"{idx}. [{f['severity']}] `{f['path']}:{f['line']}`（置信度 `{int(round(float(f['confidence'])))}`，"
                f"概率 `{lk_lbl}`，建议 `{act_lbl}`，来源 `{f.get('source', 'arbiter')}`）：{f['root_cause']}"
            )
            lines.append(f"   - 正确行为：{f['violated_invariant']}")
            lines.append(f"   - 复核证据：{f['evidence']}（Target 对照：{f['target_counterfactual']}）")
            if triage["triage_reason"]:
                lines.append(f"   - 风险判断：{triage['triage_reason']}")
            lines.append(f"   - 修复与闭包：{f['fix_direction']}（需守住边界：{f['post_fix_counterfactual']}）")

    triaged_all = [*blocking, *advisory_list]
    if triaged_all and not val_errs:
        lines.append("")
        lines.append("### 逐条分拣评估表（是否本次引入 / 发生概率 / 处置建议）")
        lines.append("| 编号 | 级别 | 位置与问题 | 是否本次引入 | 发生概率 | 建议处置 |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for idx, item in enumerate(triaged_all, start=1):
            triage = _normalize_triage_fields(item)
            is_blk = idx <= len(blocking)
            intro_lbl = INTRODUCED_LABELS.get(triage["introduced_by_mr"], triage["introduced_by_mr"])
            lk_lbl = LIKELIHOOD_LABELS.get(triage["likelihood"], triage["likelihood"])
            act_lbl = ACTION_LABELS.get(triage["recommended_action"], triage["recommended_action"])
            gate_tag = "阻断" if is_blk else "非阻断"
            issue_txt = f"`{item['path']}:{item['line']}` {_md_cell(item.get('root_cause', ''), 76)}"
            lines.append(f"| #{idx} | {item['severity']} | {issue_txt} | {intro_lbl} | {lk_lbl} | {act_lbl}（{gate_tag}） |")

    if advisory_list and not val_errs:
        accept_items = [x for x in advisory_list if _normalize_triage_fields(x)["recommended_action"] == "accept_as_is"]
        defer_items = [x for x in advisory_list if _normalize_triage_fields(x)["recommended_action"] != "accept_as_is"]
        lines.append("")
        lines.append("### MR 残余风险留档草案（不阻断本地 PASS，可直接写入 MR 评论供人类复核）")
        if accept_items:
            lines.append("#### 本次明确不改")
            lines.append("| 位置 | 原因及影响 |")
            lines.append("| --- | --- |")
            for item in accept_items:
                triage = _normalize_triage_fields(item)
                detail = triage["triage_reason"] or item.get("root_cause", "")
                lines.append(f"| `{item['path']}:{item['line']}` | {_md_cell(detail, 140)} |")
        if defer_items:
            lines.append("#### 暂缓解决（低频边界）")
            lines.append("| 位置 | 触发条件及剩余风险 |")
            lines.append("| --- | --- |")
            for item in defer_items:
                triage = _normalize_triage_fields(item)
                detail = triage["triage_reason"] or item.get("root_cause", "")
                lines.append(f"| `{item['path']}:{item['line']}` | {_md_cell(detail, 140)} |")

    a_disps = arbiter_payload.get("reviewer_a_dispositions") or []
    b_disps = arbiter_payload.get("reviewer_b_dispositions") or []
    inc_a = sum(1 for d in a_disps if isinstance(d, dict) and d.get("disposition") == "incorporated")
    rej_a = sum(1 for d in a_disps if isinstance(d, dict) and d.get("disposition") == "rejected")
    inc_b = sum(1 for d in b_disps if isinstance(d, dict) and d.get("disposition") == "incorporated")
    rej_b = sum(1 for d in b_disps if isinstance(d, dict) and d.get("disposition") == "rejected")
    blind_spots = sum(1 for f in blocking if f.get("source") == "arbiter_blind_spot")
    lines.append(
        f"双路盲审与裁决统计：Reviewer A 候选 `{a_count}`（采纳 `{inc_a}` / 驳回 `{rej_a}`），"
        f"Reviewer B 候选 `{b_count}`（采纳 `{inc_b}` / 驳回 `{rej_b}`），"
        f"Arbiter 补盲 `{blind_spots}`，低频风险清单（非阻断）`{len(advisory_list)}`，策略过滤低置信/P3/越界项 `{len(filtered_out)}`。"
    )
    hunt_summary = (arbiter_payload.get("hunt_summary") or "").strip()
    if hunt_summary:
        lines.append(f"hunt: {hunt_summary}")
    verify_summary = (arbiter_payload.get("verification_summary") or "").strip()
    if verify_summary:
        lines.append(f"验证摘要：{verify_summary}")
    if filtered_out:
        lines.append("已过滤非阻塞/低置信参考项（不阻断 PASS）：")
        for item in filtered_out[:5]:
            reasons = ",".join(item.get("filter_reasons") or [])
            lines.append(f"- [{item.get('severity', '?')}] `{item.get('path', '?')}:{item.get('line', '?')}`（{reasons}）：{str(item.get('root_cause', ''))[:160]}")
    if require_real_chain:
        rc = arbiter_payload.get("real_chain_evidence") or {}
        rc_status = str(rc.get("status") or "MISSING").upper()
        rc_summary = str(rc.get("summary") or "未提供实测证据摘要").strip()
        lines.append(f"REAL_CHAIN_EVIDENCE: {rc_status} ({rc_summary})")
    return "\n".join(lines)


def _call_role_adapter(
    invoke_role: Callable[..., tuple[int, str | None, str, str]],
    role: str,
    prompt: str,
    resume_session: str | None,
    is_arbiter: bool,
    fallback_prompt: str | None = None,
) -> tuple[int, str | None, str, str]:
    """Call invoke_role passing optional fallback_prompt when supported by the callback."""
    try:
        return invoke_role(role, prompt, resume_session, is_arbiter, fallback_prompt=fallback_prompt)
    except TypeError:
        return invoke_role(role, prompt, resume_session, is_arbiter)


def run_dual_pre_mr_review(
    *,
    batch_id: str,
    raw: Path,
    work_cwd: Path,
    req_path: str,
    accept_text: str,
    hunt_ref: str,
    snap_meta: dict[str, Any] | None,
    require_real_chain: bool,
    invoke_role: Callable[..., tuple[int, str | None, str, str]],
    confidence_threshold: int = DEFAULT_CONFIDENCE_THRESHOLD,
    user_constraints: str = "",
    agent_assumptions: str = "",
    scope_update_note: str = "",
) -> dict[str, Any]:
    """Orchestrate Reviewer A || Reviewer B -> Arbiter with deterministic validation & bounded supplement."""
    pre_mr_dir = raw / "pre-mr"
    pre_mr_dir.mkdir(parents=True, exist_ok=True)

    changed_files = parse_changed_files_manifest(raw / "git.changed_files.txt")
    repo_context = discover_repo_context_manifest(work_cwd, changed_files)
    consumer_refs = build_consumer_refs_manifest(work_cwd, raw, changed_files)
    (pre_mr_dir / "changed_files_manifest.json").write_text(
        json.dumps(changed_files, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (pre_mr_dir / "repo_context_manifest.json").write_text(
        json.dumps(repo_context, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (pre_mr_dir / "consumer_refs_manifest.json").write_text(
        json.dumps(consumer_refs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    def _run_blind_role(role: str, axis_focus: str) -> dict[str, Any]:
        prompt = build_blind_reviewer_prompt(
            role=role,
            axis_focus=axis_focus,
            batch_id=batch_id,
            raw=raw,
            work_cwd=work_cwd,
            req_path=req_path,
            accept_text=accept_text,
            hunt_ref=hunt_ref,
            changed_files=changed_files,
            repo_context=repo_context,
            snap_meta=snap_meta,
            user_constraints=user_constraints,
            agent_assumptions=agent_assumptions,
            scope_update_note=scope_update_note,
        )
        code, session_id, text, err = _call_role_adapter(invoke_role, role, prompt, None, False, prompt)
        if code != 0:
            return {"ok": False, "role": role, "code": code, "session": session_id, "err": err, "payload": None, "validation": {"complete": False, "errors": [f"{role} CLI exited {code}: {err[:240]}"]}}

        payload = extract_json_payload(text)
        validation = validate_blind_review(payload, changed_files)
        supplement_turns = 0
        while not validation["complete"] and supplement_turns < MAX_SUPPLEMENT_TURNS:
            supplement_turns += 1
            sup_prompt = build_supplement_prompt(role, changed_files, validation)
            fb_sup_prompt = build_self_contained_supplement_prompt(prompt, payload, validation)
            sup_code, sup_session, sup_text, sup_err = _call_role_adapter(
                invoke_role,
                f"{role}_supplement_{supplement_turns}",
                sup_prompt if session_id else fb_sup_prompt,
                session_id,
                False,
                fb_sup_prompt,
            )
            if sup_code != 0:
                validation["errors"].append(f"supplement exited {sup_code}: {sup_err[:200]}")
                break
            if sup_session:
                session_id = sup_session
            sup_payload = extract_json_payload(sup_text)
            if sup_payload is not None:
                payload = sup_payload
                validation = validate_blind_review(payload, changed_files)

        (pre_mr_dir / f"{role}.json").write_text(
            json.dumps({"session": session_id, "supplement_turns": supplement_turns, "validation": validation, "payload": payload}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return {
            "ok": validation["complete"] and payload is not None,
            "role": role,
            "code": 0,
            "session": session_id,
            "err": "",
            "payload": payload,
            "validation": validation,
            "supplement_turns": supplement_turns,
        }

    focus_a = (
        "优先从 **Spec（规格/需求/硬约束与默认假设边界）与 Standards（仓库 `AGENTS.md` / `docs/` 规范不变量、公开契约、消费者对称性）** 轴建立 Change Map，"
        "然后独立闭合 Systemic 轴与后修复反事实闭包。"
    )
    focus_b = (
        "优先从 **Runtime 状态与反事实（事务隔离、异常分类、持久化副作用与空终态互斥、重试幂等、混部滚动双向兼容、版本化快照/分区生命周期隔离、资源/查询预算核算、软截断对下游唯一性影响与同计划跨步一致性）** 轴建立 Change Map，"
        "然后独立闭合 Spec 与 Standards 轴。"
    )

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        fut_a = pool.submit(_run_blind_role, "reviewer_a", focus_a)
        fut_b = pool.submit(_run_blind_role, "reviewer_b", focus_b)
        res_a = fut_a.result()
        res_b = fut_b.result()

    coverage_summary: dict[str, Any] = {
        "changed_file_count": len(changed_files),
        "repo_context": repo_context,
        "reviewer_a": {"ok": res_a["ok"], "session": res_a["session"], "validation": res_a["validation"]},
        "reviewer_b": {"ok": res_b["ok"], "session": res_b["session"], "validation": res_b["validation"]},
    }

    cli_failures = [r for r in (res_a, res_b) if r["code"] != 0]
    if cli_failures:
        (pre_mr_dir / "coverage_report.json").write_text(
            json.dumps(coverage_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        first_fail = cli_failures[0]
        return {
            "cli_code": first_fail["code"],
            "cli_err": first_fail["err"],
            "session": first_fail["session"],
            "text": "",
            "coverage_summary": coverage_summary,
        }

    if res_a["payload"] is None or res_b["payload"] is None:
        val_errs = []
        if res_a["payload"] is None:
            val_errs.append(f"reviewer_a JSON 解析失败：{'; '.join(res_a['validation'].get('errors') or [])}")
        if res_b["payload"] is None:
            val_errs.append(f"reviewer_b JSON 解析失败：{'; '.join(res_b['validation'].get('errors') or [])}")
        (pre_mr_dir / "coverage_report.json").write_text(
            json.dumps(coverage_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        text = render_pre_mr_report(
            arbiter_payload={},
            blocking=[],
            filtered_out=[],
            a_count=0,
            b_count=0,
            require_real_chain=require_real_chain,
            validation_errors=val_errs,
        )
        return {
            "cli_code": 0,
            "cli_err": "",
            "session": res_a["session"] or res_b["session"],
            "text": text,
            "coverage_summary": coverage_summary,
        }

    a_payload = res_a["payload"]
    b_payload = res_b["payload"]
    a_count = len(a_payload.get("candidates") or [])
    b_count = len(b_payload.get("candidates") or [])

    arb_prompt = build_arbiter_prompt(
        batch_id=batch_id,
        raw=raw,
        work_cwd=work_cwd,
        req_path=req_path,
        accept_text=accept_text,
        hunt_ref=hunt_ref,
        changed_files=changed_files,
        repo_context=repo_context,
        snap_meta=snap_meta,
        reviewer_a=a_payload,
        reviewer_b=b_payload,
        require_real_chain=require_real_chain,
        user_constraints=user_constraints,
        agent_assumptions=agent_assumptions,
        scope_update_note=scope_update_note,
    )
    arb_code, arb_session, arb_text, arb_err = _call_role_adapter(
        invoke_role, "arbiter", arb_prompt, None, True, arb_prompt
    )
    if arb_code != 0:
        coverage_summary["arbiter"] = {"ok": False, "code": arb_code, "err": arb_err[:300]}
        (pre_mr_dir / "coverage_report.json").write_text(
            json.dumps(coverage_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return {
            "cli_code": arb_code,
            "cli_err": arb_err,
            "session": arb_session or res_a["session"],
            "text": "",
            "coverage_summary": coverage_summary,
        }

    arb_payload = extract_json_payload(arb_text)
    arb_validation = validate_arbitration(
        arb_payload, changed_files, a_count, b_count, require_real_chain=require_real_chain
    )
    arb_supplements = 0
    while not arb_validation["complete"] and arb_supplements < MAX_SUPPLEMENT_TURNS:
        arb_supplements += 1
        sup_prompt = build_arbiter_supplement_prompt(changed_files, a_count, b_count, arb_validation)
        fb_sup_prompt = build_self_contained_supplement_prompt(arb_prompt, arb_payload, arb_validation)
        sc, ss, st, se = _call_role_adapter(
            invoke_role,
            f"arbiter_supplement_{arb_supplements}",
            sup_prompt if arb_session else fb_sup_prompt,
            arb_session,
            True,
            fb_sup_prompt,
        )
        if sc != 0:
            arb_validation["errors"].append(f"arbiter supplement exited {sc}: {se[:200]}")
            break
        if ss:
            arb_session = ss
        sp = extract_json_payload(st)
        if sp is not None:
            arb_payload = sp
            arb_validation = validate_arbitration(
                arb_payload, changed_files, a_count, b_count, require_real_chain=require_real_chain
            )

    structural_errors: list[str] = []
    if not res_a["ok"]:
        structural_errors.append(f"reviewer_a 覆盖校验未闭合：{'; '.join(res_a['validation'].get('errors') or [])}")
    if not res_b["ok"]:
        structural_errors.append(f"reviewer_b 覆盖校验未闭合：{'; '.join(res_b['validation'].get('errors') or [])}")
    if not arb_validation["complete"]:
        structural_errors.append(f"arbiter 裁决校验未闭合：{'; '.join(arb_validation.get('errors') or [])}")

    findings_raw = (arb_payload or {}).get("findings") or []
    blocking, advisory, filtered_out = partition_pre_mr_findings(
        findings_raw if isinstance(findings_raw, list) else [],
        changed_files,
        confidence_threshold=confidence_threshold,
    )

    coverage_summary["arbiter"] = {
        "ok": arb_validation["complete"],
        "session": arb_session,
        "supplement_turns": arb_supplements,
        "validation": arb_validation,
        "blocking_count": len(blocking),
        "advisory_count": len(advisory),
        "filtered_out_count": len(filtered_out),
    }
    (pre_mr_dir / "arbiter.json").write_text(
        json.dumps(
            {
                "session": arb_session,
                "supplement_turns": arb_supplements,
                "validation": arb_validation,
                "blocking": blocking,
                "advisory": advisory,
                "filtered_out": filtered_out,
                "payload": arb_payload,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (pre_mr_dir / "coverage_report.json").write_text(
        json.dumps(coverage_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    report_text = render_pre_mr_report(
        arbiter_payload=arb_payload or {},
        blocking=blocking,
        advisory=advisory,
        filtered_out=filtered_out,
        a_count=a_count,
        b_count=b_count,
        require_real_chain=require_real_chain,
        validation_errors=structural_errors,
    )
    return {
        "cli_code": 0,
        "cli_err": "",
        "session": arb_session or res_a["session"] or res_b["session"],
        "text": report_text,
        "coverage_summary": coverage_summary,
        "blocking": blocking,
        "advisory": advisory,
        "filtered_out": filtered_out,
    }
