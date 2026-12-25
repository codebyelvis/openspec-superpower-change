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
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

_RISK_CLASSIFIER_MOD: Any | None = None


def _load_risk_classifier():
    """Load sibling scripts/risk_classifier.py directly via Path(__file__) without external sys.path."""
    global _RISK_CLASSIFIER_MOD
    if _RISK_CLASSIFIER_MOD is not None:
        return _RISK_CLASSIFIER_MOD
    cand = Path(__file__).resolve().parent / "risk_classifier.py"
    if not cand.is_file():
        return None
    spec = importlib.util.spec_from_file_location("autoloop_risk_classifier", cand)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    _RISK_CLASSIFIER_MOD = mod
    return mod

NON_BUSINESS_SEGMENTS = frozenset({"docs", "doc"})
GOVERNANCE_BASENAMES = frozenset({"skill.md", "agents.md", "gemini.md", "claude.md"})
TRIVIAL_PROSE_BASENAMES = frozenset({"readme.md", "readme_cn.md", "changelog.md", "contributing.md", "license", "license.md"})
TRIVIAL_PROSE_DISALLOWED_TOKENS = ("spec", "contract", "invariant", "rule", "policy", "schema", "migration", "prompt", "permission", "security", "auth")
HIGH_RISK_PATH_SEGMENTS = frozenset({
    "openspec",
    "references",
    "templates",
    "prompts",
    "auth",
    "security",
    "permission",
    "permissions",
    "migration",
    "migrations",
    "mapper",
    "dao",
    "repository",
    "connector",
    "gateway",
    "executor",
    "guard",
    "snapshot",
    "deploy",
    "k8s",
})
HIGH_RISK_STEM_RE = re.compile(
    r"(?:mapper|dao|repository|connector|gateway|executor|guard|snapshot|schema|migration)(?:impl)?",
    re.IGNORECASE,
)
ASSERTION_WEAKENING_DIFF_RE = re.compile(
    r"(?m)^(?:-(?!--).*?(?:\b(?:self\.|Assertions\.)?assert(?:[A-Z_]\w*)?\b|\bverify\s*\(|\bexpect\s*\()|\+(?!\+\+).*?(?:@Disabled|@Ignore|@unittest\.skip|@pytest\.mark\.skip|\.skip\s*\())"
)
BARE_REJECTION_RE = re.compile(
    r"^(?:证据不足|无法确认|不能确认|暂无法确认|无法核实|暂时无法核实|未证实|无证据|缺乏证据|待核实|insufficient\s+evidence|unconfirmed|cannot\s+verify|not\s+proven|no\s+evidence|needs?\s+more\s+evidence|unclear)[。.!！\s]*$",
    re.IGNORECASE,
)
UNVERIFIED_DISCLAIMER_RE = re.compile(
    r"(?:证据不足|无法确认|不能确认|暂无法确认|无法核实|暂时无法核实|未证实|无证据|缺乏证据|待核实"
    r"|insufficient\s+evidence|unconfirmed|cannot\s+verify|not\s+proven|no\s+evidence|needs?\s+more\s+evidence)",
    re.IGNORECASE,
)
REFUTATION_FILE_LINE_RE = re.compile(r"([A-Za-z0-9_./-]+\.[A-Za-z][A-Za-z0-9]{0,7}):(\d+)")
REFUTATION_FILE_RE = re.compile(r"([A-Za-z0-9_./-]+\.[A-Za-z][A-Za-z0-9]{0,7})")
REFUTATION_SYMBOL_RE = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\s*\(")
NON_SYMBOL_LABELS = frozenset({"P0", "P1", "P2", "P3", "PASS", "FAIL", "TRUE", "FALSE", "NONE", "NULL"})
TEST_OR_FIXTURE_SEGMENTS = frozenset({"test", "tests", "__tests__", "fixture", "fixtures", "testdata", "mock", "mocks"})
TEST_FILE_NAME_RE = re.compile(
    r"^(?:test_.*|.*_test\.[A-Za-z0-9]+|.*(?:Tests?|Spec)\.(?:java|kt|ts|tsx|js|jsx|py|go|rs)|.*\.(?:test|spec)\.[A-Za-z0-9]+|conftest\.py)$",
    re.IGNORECASE,
)
VALID_DISPOSITIONS = frozenset({"incorporated", "rejected", "needs_verification"})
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
    rc_mod = _load_risk_classifier()
    if rc_mod is not None:
        return rc_mod.parse_changed_files(changed_txt)
    files: set[str] = set()
    for raw_line in changed_txt.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = raw_line.split("\t")
        if len(parts) >= 3 and parts[0].strip().startswith(("R", "C")):
            src = parts[1].strip().replace("\\", "/")
            dest = parts[2].strip().replace("\\", "/")
            if src:
                files.add(src)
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


def _is_trivial_prose_doc(rel_path: str) -> bool:
    """Strict positive allowlist for Tier 0 single-pass prose-only documentation files."""
    rc_mod = _load_risk_classifier()
    if rc_mod is not None:
        return bool(rel_path and rc_mod.classify_path(rel_path).category == "trivial_prose")
    norm = rel_path.replace("\\", "/").lstrip("./")
    if not norm:
        return False
    segs = [s.lower() for s in norm.split("/") if s]
    base = segs[-1]
    if base in GOVERNANCE_BASENAMES:
        return False
    if any(s in ("references", "templates", "openspec", "prompts", "specs", "fixtures", "test", "tests", "__tests__", "scripts", "src") for s in segs):
        return False
    if len(segs) >= 2 and segs[0] == "docs" and segs[1] == "req":
        return False
    if base in TRIVIAL_PROSE_BASENAMES:
        return True
    if segs[0] in ("docs", "doc") and base.endswith((".md", ".txt", ".rst")):
        if any(tok in norm.lower() for tok in TRIVIAL_PROSE_DISALLOWED_TOKENS):
            return False
        return True
    return False


def _is_test_or_fixture_path(norm: str) -> bool:
    segs = [s.lower() for s in norm.split("/") if s]
    base = segs[-1] if segs else ""
    if any(s in TEST_OR_FIXTURE_SEGMENTS for s in segs[:-1]):
        return True
    if base in TEST_OR_FIXTURE_SEGMENTS:
        return True
    return bool(TEST_FILE_NAME_RE.match(base))


def is_mandatory_high_risk_change(changed_files: list[str], diff_text: str = "") -> tuple[bool, list[str]]:
    """Return (is_high_risk, reasons) for files/diffs that MUST stay in dual-blind review."""
    rc_mod = _load_risk_classifier()
    if rc_mod is not None:
        return rc_mod.evaluate_pre_mr_high_risk(changed_files, diff_text=diff_text)
    reasons: list[str] = []
    seen: set[str] = set()
    for raw_path in changed_files:
        norm = raw_path.replace("\\", "/").lstrip("./")
        low = norm.lower()
        segs = [s.lower() for s in norm.split("/") if s]
        base = segs[-1] if segs else ""
        if base in GOVERNANCE_BASENAMES:
            key = f"governance:{norm}"
        elif low.endswith(".sql") or "schema" in base or "migration" in base:
            key = f"schema_or_sql:{norm}"
        elif _is_test_or_fixture_path(norm):
            key = f"test_or_fixture:{norm}"
        elif any(s in HIGH_RISK_PATH_SEGMENTS for s in segs) or HIGH_RISK_STEM_RE.search(base):
            key = f"high_risk_path:{norm}"
        elif len(segs) >= 2 and segs[0] == "docs" and segs[1] == "req":
            key = f"req_contract:{norm}"
        elif segs and segs[0] == "specs":
            key = f"spec_contract:{norm}"
        elif base.endswith((".yaml", ".yml", ".toml", ".ini", ".conf", ".json", ".properties", ".xml")) and any(
            k in low for k in ("deploy", "k8s", "helm", "ci", "workflow", "security", "auth", "perm", "policy", "rbac")
        ):
            key = f"config_security:{norm}"
        else:
            continue
        if key not in seen:
            seen.add(key)
            reasons.append(key)
    if diff_text and ASSERTION_WEAKENING_DIFF_RE.search(diff_text):
        reasons.append("diff_test_assertion_weakening")
    return bool(reasons), reasons


def _is_non_business_path(rel_path: str) -> bool:
    """Compatibility alias kept strictly as positive allowlist for trivial prose docs."""
    return _is_trivial_prose_doc(rel_path)


def should_use_dual_pre_mr(
    pre_mr_mode: str,
    changed_files: list[str],
    diff_text: str = "",
) -> tuple[bool, str]:
    mode = (pre_mr_mode or "").strip().lower()
    is_high_risk, risk_reasons = is_mandatory_high_risk_change(changed_files, diff_text=diff_text)
    if is_high_risk:
        return True, f"forced_dual_high_risk:{','.join(risk_reasons[:4])}"
    if mode == "dual":
        return True, "explicit_dual"
    if mode == "single":
        return False, "explicit_single_non_high_risk"
    if not mode:
        return False, "single_or_legacy"
    if mode == "auto":
        if not changed_files:
            return False, "auto_empty_manifest"
        if len(changed_files) <= 2 and all(_is_trivial_prose_doc(p) for p in changed_files):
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


def _path_locatable_in_context(
    rel_path: str,
    *,
    work_cwd: Path | None = None,
    changed_files: list[str] | None = None,
) -> bool:
    norm = _norm_path(rel_path)
    if not norm or ("." not in Path(norm).name and "/" not in norm):
        return False
    if work_cwd is None and changed_files is None:
        return True
    changed_set = {_norm_path(f) for f in (changed_files or []) if _norm_path(f)}
    if norm in changed_set:
        return True
    if work_cwd is not None:
        cand = Path(work_cwd) / norm
        if cand.is_file():
            return True
    return False


def _resolve_context_file(rel_path: str, work_cwd: Path | None) -> Path | None:
    if work_cwd is None:
        return None
    norm = _norm_path(rel_path)
    if not norm:
        return None
    root = Path(work_cwd).resolve()
    cand = (root / norm).resolve()
    if cand != root and root not in cand.parents:
        return None
    return cand if cand.is_file() else None


def _symbol_exists_in_text(sym: str, text: str) -> bool:
    sym_clean = str(sym or "").strip().strip("`")
    while sym_clean.endswith("()"):
        sym_clean = sym_clean[:-2]
    if not sym_clean:
        return False
    if re.search(rf"\b{re.escape(sym_clean)}\b", text):
        return True
    if "." in sym_clean:
        parts = [p for p in sym_clean.split(".") if p]
        if parts and all(re.search(rf"\b{re.escape(p)}\b", text) for p in parts):
            return True
    return False


def _substantive_prose_len(text: str) -> int:
    stripped = REFUTATION_FILE_LINE_RE.sub(" ", text)
    stripped = REFUTATION_FILE_RE.sub(" ", stripped)
    stripped = REFUTATION_SYMBOL_RE.sub(" ", stripped)
    return len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", stripped))


def _has_verifiable_refutation_evidence(
    reason: str,
    *,
    refutation: Any = None,
    work_cwd: Path | None = None,
    changed_files: list[str] | None = None,
) -> bool:
    """Verify a P0/P1 rejection/downgrade provides locatable code/fact evidence (never bare backtick tags, bare path:line, or fabricated lines/symbols)."""
    cleaned = " ".join(str(reason or "").split())
    if cleaned and (BARE_REJECTION_RE.match(cleaned) or UNVERIFIED_DISCLAIMER_RE.search(cleaned)):
        return False

    if isinstance(refutation, dict):
        ev_path = _norm_path(refutation.get("evidence_path"))
        ev_line = refutation.get("evidence_line")
        ev_sym = str(refutation.get("evidence_symbol") or "").strip().strip("`")
        counter_fact = " ".join(str(refutation.get("counter_fact") or "").split())
        why_invalid = " ".join(str(refutation.get("why_candidate_is_invalid") or "").split())
        if not ev_path or not _path_locatable_in_context(ev_path, work_cwd=work_cwd, changed_files=changed_files):
            return False
        ev_line_present = ev_line is not None and ev_line != ""
        ev_sym_present = bool(ev_sym)
        if not (ev_line_present or ev_sym_present):
            return False
        if ev_line_present and (not isinstance(ev_line, int) or isinstance(ev_line, bool) or ev_line <= 0):
            return False
        if ev_sym_present and (ev_sym.upper() in NON_SYMBOL_LABELS or not re.match(r"^[A-Za-z_][A-Za-z0-9_.()]{2,}$", ev_sym)):
            return False
        if len(counter_fact) < 12 or len(why_invalid) < 12:
            return False
        if UNVERIFIED_DISCLAIMER_RE.search(counter_fact) or UNVERIFIED_DISCLAIMER_RE.search(why_invalid):
            return False
        if work_cwd is not None:
            real_file = _resolve_context_file(ev_path, work_cwd)
            if real_file is None:
                return False
            file_text = real_file.read_text(encoding="utf-8", errors="replace")
            line_count = len(file_text.splitlines())
            if ev_line_present and not (1 <= ev_line <= line_count):
                return False
            if ev_sym_present and not _symbol_exists_in_text(ev_sym, file_text):
                return False
        return True

    if len(cleaned) < 16 or _substantive_prose_len(cleaned) < 10:
        return False
    # Plain reason fallback requires substantive explanation prose PLUS ALL cited anchors verified (no OR-masking)
    fl_matches = REFUTATION_FILE_LINE_RE.findall(cleaned)
    file_matches = REFUTATION_FILE_RE.findall(cleaned)
    sym_matches = [s for s in REFUTATION_SYMBOL_RE.findall(cleaned) if s.upper() not in NON_SYMBOL_LABELS]
    if not fl_matches and not (file_matches and sym_matches):
        return False

    for cited_path, cited_line in fl_matches:
        line_no = int(cited_line)
        if line_no <= 0 or not _path_locatable_in_context(cited_path, work_cwd=work_cwd, changed_files=changed_files):
            return False
        if work_cwd is not None:
            real_file = _resolve_context_file(cited_path, work_cwd)
            if real_file is None:
                return False
            line_count = len(real_file.read_text(encoding="utf-8", errors="replace").splitlines())
            if not (1 <= line_no <= line_count):
                return False

    if sym_matches:
        cited_files = [
            fp
            for fp in dict.fromkeys([p for p, _ in fl_matches] + list(file_matches))
            if _path_locatable_in_context(fp, work_cwd=work_cwd, changed_files=changed_files)
        ]
        if not cited_files:
            return False
        if work_cwd is not None:
            cited_texts: list[str] = []
            for fp in cited_files:
                real_file = _resolve_context_file(fp, work_cwd)
                if real_file is not None:
                    cited_texts.append(real_file.read_text(encoding="utf-8", errors="replace"))
            if not cited_texts:
                return False
            for sym in sym_matches:
                if not any(_symbol_exists_in_text(sym, txt) for txt in cited_texts):
                    return False

    return True


def _is_protected_confirm_product_candidate(raw_cand: Any) -> bool:
    """Single-source predicate for high/medium-likelihood P2 confirm_product candidates.

    Reuses `_normalize_triage_fields` so omitted optional `likelihood` conservatively defaults to `high`,
    while omitted `recommended_action` defaults to `fix_now` (never falsely triggering confirm_product).
    """
    if not isinstance(raw_cand, dict):
        return False
    if str(raw_cand.get("severity") or "").strip().upper() != "P2":
        return False
    triage = _normalize_triage_fields(raw_cand)
    return (
        triage["recommended_action"] == "confirm_product"
        and triage["likelihood"] in ("high", "medium")
    )


def _validate_dispositions(
    raw_disps: Any,
    expected_count: int,
    final_count: int,
    label: str,
    raw_candidates: list[dict[str, Any]] | None = None,
    findings: list[dict[str, Any]] | None = None,
    work_cwd: Path | None = None,
    changed_files: list[str] | None = None,
    confidence_threshold: int = DEFAULT_CONFIDENCE_THRESHOLD,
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
        reason = d.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            errs.append(f"{label}[{idx}].reason missing")
            reason_str = ""
        else:
            reason_str = reason.strip()

        raw_cand = (
            raw_candidates[ci]
            if isinstance(raw_candidates, list) and ci < len(raw_candidates) and isinstance(raw_candidates[ci], dict)
            else None
        )
        raw_sev = str((raw_cand or {}).get("severity") or "").strip().upper()
        is_protected_cp = _is_protected_confirm_product_candidate(raw_cand)

        if disp == "incorporated":
            if not isinstance(fi, int) or isinstance(fi, bool) or not (0 <= fi < final_count):
                errs.append(f"{label}[{idx}] incorporated final_index invalid: {fi!r}")
            elif isinstance(findings, list) and fi < len(findings) and isinstance(findings[fi], dict):
                if raw_sev in ALWAYS_BLOCKING_SEVERITIES:
                    final_sev = str(findings[fi].get("severity") or "").strip().upper()
                    if final_sev not in ALWAYS_BLOCKING_SEVERITIES and not _has_verifiable_refutation_evidence(
                        reason_str, refutation=d.get("refutation"), work_cwd=work_cwd, changed_files=changed_files
                    ):
                        errs.append(
                            f"unsubstantiated_high_severity_downgrade: {label}[{idx}] (candidate {ci}, {raw_sev} -> {final_sev or '?'}) "
                            "downgraded without verifiable source/fact refutation anchor"
                        )
                elif is_protected_cp:
                    p_blk, _, _ = partition_pre_mr_findings(
                        [findings[fi]], changed_files or [], confidence_threshold=confidence_threshold
                    )
                    if not p_blk and not _has_verifiable_refutation_evidence(
                        reason_str, refutation=d.get("refutation"), work_cwd=work_cwd, changed_files=changed_files
                    ):
                        errs.append(
                            f"unsubstantiated_confirm_product_downgrade: {label}[{idx}] (candidate {ci}, P2 confirm_product) "
                            "downgraded or dropped from blocking without verifiable repository spec/source refutation anchor"
                        )
        elif disp == "rejected":
            if fi != -1:
                errs.append(f"{label}[{idx}] rejected must set final_index=-1, got {fi!r}")
            if raw_sev in ALWAYS_BLOCKING_SEVERITIES and not _has_verifiable_refutation_evidence(
                reason_str, refutation=d.get("refutation"), work_cwd=work_cwd, changed_files=changed_files
            ):
                errs.append(
                    f"unsubstantiated_high_severity_rejection: {label}[{idx}] (candidate {ci}, {raw_sev}) "
                    "rejected without verifiable source/fact refutation anchor"
                )
            elif is_protected_cp and not _has_verifiable_refutation_evidence(
                reason_str, refutation=d.get("refutation"), work_cwd=work_cwd, changed_files=changed_files
            ):
                errs.append(
                    f"unsubstantiated_confirm_product_rejection: {label}[{idx}] (candidate {ci}, P2 confirm_product) "
                    "rejected without verifiable repository spec/source refutation anchor"
                )
        elif disp == "needs_verification":
            if fi != -1 and not (isinstance(fi, int) and not isinstance(fi, bool) and 0 <= fi < final_count):
                errs.append(f"{label}[{idx}] needs_verification final_index invalid: {fi!r}")
        else:
            errs.append(f"{label}[{idx}].disposition invalid: {disp!r}")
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
    a_candidates: list[dict[str, Any]] | None = None,
    b_candidates: list[dict[str, Any]] | None = None,
    work_cwd: Path | None = None,
    confidence_threshold: int = DEFAULT_CONFIDENCE_THRESHOLD,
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

    findings_list = findings if isinstance(findings, list) else None
    errors.extend(
        _validate_dispositions(
            payload.get("reviewer_a_dispositions"),
            a_count,
            final_count,
            "reviewer_a_dispositions",
            raw_candidates=a_candidates,
            findings=findings_list,
            work_cwd=work_cwd,
            changed_files=expected_files,
            confidence_threshold=confidence_threshold,
        )
    )
    errors.extend(
        _validate_dispositions(
            payload.get("reviewer_b_dispositions"),
            b_count,
            final_count,
            "reviewer_b_dispositions",
            raw_candidates=b_candidates,
            findings=findings_list,
            work_cwd=work_cwd,
            changed_files=expected_files,
            confidence_threshold=confidence_threshold,
        )
    )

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


def _safe_parse_confidence(val: Any) -> tuple[float, bool]:
    """Safely parse LLM confidence field into (value, is_valid) without raising on malformed values."""
    if val is None:
        return 0.0, True
    if isinstance(val, bool):
        return 0.0, False
    try:
        parsed = float(val)
    except (TypeError, ValueError, OverflowError):
        return 0.0, False
    if not math.isfinite(parsed) or not (0.0 <= parsed <= 100.0):
        return 0.0, False
    return parsed, True


def _safe_sort_line(val: Any) -> int:
    """Safely parse line number for deterministic sort order without raising on malformed values."""
    if isinstance(val, bool) or val is None:
        return 0
    try:
        return int(val)
    except (TypeError, ValueError, OverflowError):
        return 0


def partition_pre_mr_findings(
    findings: list[dict[str, Any]],
    expected_files: list[str],
    confidence_threshold: int = DEFAULT_CONFIDENCE_THRESHOLD,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Partition findings into (blocking, advisory, filtered_out).

    Policy:
      - P3 / out-of-scope path -> filtered_out
      - P0 / P1 (in-scope):
          * NEVER silently dropped into filtered_out due to confidence < threshold
          * confidence >= threshold (and not marked needs_verification) -> triage_bucket='blocking'
          * confidence < threshold or status='needs_verification' -> placed in blocking list
            with triage_bucket='needs_verification' (promoted to 'needs_human_verify' if unresolved
            after the bounded 1-turn targeted supplement)
      - P2 (confidence < threshold) -> filtered_out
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
        if not isinstance(item, dict):
            filtered_out.append({"severity": "?", "path": "?", "filter_reasons": ["malformed_finding_item"]})
            continue
        sev = str(item.get("severity") or "").strip().upper()
        path = _norm_path(item.get("path"))
        conf, conf_valid = _safe_parse_confidence(item.get("confidence"))
        triage = _normalize_triage_fields(item)
        in_scope = (not expected_set) or (path in expected_set)
        reasons: list[str] = []
        if sev not in BLOCKING_SEVERITIES:
            reasons.append(f"non_blocking_severity:{sev}")
        if not in_scope:
            reasons.append(f"out_of_scope_path:{path}")
        if sev in ALWAYS_BLOCKING_SEVERITIES and in_scope:
            enriched = {**item, **triage, "severity": sev, "path": path}
            status_raw = str(item.get("status") or "").strip().lower()
            if not conf_valid or conf < confidence_threshold or status_raw == "needs_verification":
                if not conf_valid:
                    nv_reason = f"malformed_confidence:{item.get('confidence')!r}"
                elif conf < confidence_threshold:
                    nv_reason = f"low_confidence_high_severity:{conf:.0f}<{confidence_threshold}"
                else:
                    nv_reason = "arbiter_needs_verification"
                blocking.append({
                    **enriched,
                    "triage_bucket": "needs_verification",
                    "needs_verification_reason": nv_reason,
                })
            else:
                blocking.append({**enriched, "triage_bucket": "blocking"})
            continue
        if not conf_valid:
            reasons.append(f"malformed_confidence:{item.get('confidence')!r}")
        elif conf < confidence_threshold:
            reasons.append(f"below_confidence_threshold:{conf:.0f}<{confidence_threshold}")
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
            -_safe_parse_confidence(x.get("confidence"))[0],
            x["path"],
            _safe_sort_line(x.get("line")),
        )
    )
    advisory.sort(
        key=lambda x: (
            lk_order.get(x.get("likelihood", "low"), 9),
            -_safe_parse_confidence(x.get("confidence"))[0],
            x["path"],
            _safe_sort_line(x.get("line")),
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
严禁尝试任何写操作；仅使用只读文件读取工具（`{{READ_TOOL}}`）。你正在与另一路独立盲审员完全隔离并行运行，不要假设或依赖另一路的结果。

## 固定审核基线与权威清单
- 项目根目录：`{work_cwd}`
- 目标基线：`{base_ref}`（`merge_base={merge_base}`，`HEAD={head_sha}`）
- 完整净变更补丁（必须审查全部净变更，禁止只看工作区最后一次局部修改；补丁优先读取与当前变更范围对应的文件，避免重复全文读取等价副本）：
  - `{raw}/git.meta.json`
  - `{raw}/git.branch_diff.patch`
  - `{raw}/git.working_diff.patch`
  - `{raw}/git.diff.patch`
  - `{raw}/git.changed_files.txt`
- 主机预计算的全仓改动符号调用方/引用索引（先读此文件定位调用方，严禁盲猜文件路径）：
  - `{raw}/pre-mr/consumer_refs_manifest.json`
- 固定验证执行结果：`{raw}/verify.exit`、`{raw}/verify.stdout`、`{raw}/verify.stderr`（验证日志优先分段核查退出码、结果汇总及失败上下文，证据不足时继续读取原文；不得凭摘要、局部片段或退出码单独判定 PASS，且不得削弱真实链路核验）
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
6. **只读效率与硬轮次预算（极其重要）**：当前仅开放 `{{READ_TOOL}}`（禁止尝试 shell/grep/mcp）。请先用单轮并行 `{{READ_TOOL}}` 读完补丁、`consumer_refs_manifest.json`、猎杀清单和直接相关的规范文档；**总 `{{READ_TOOL}}` 次数严格控制在 `<= 25` 次（`<= 4` 轮并行读取）**，绝不盲猜仓库内无关文件路径，读完关键证据后立即输出最终 JSON。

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
            f"\n7. **强制真实链路核验（require_real_chain=true）**：检查 `{raw}/verify.stdout`/`verify.stderr` 与测试 Diff，"
            '确认未用 Mock/Stub 替代被测核心链路，并在 JSON 顶层填写 `real_chain_evidence: {"status": "VERIFIED"|"MISSING", "summary": "..."}`。'
        )
        real_chain_json = ',\n  "real_chain_evidence": {"status": "VERIFIED", "summary": "具体实测命令/数据源/结果摘要"}'
    return f"""你是中立对抗裁决员（role=arbiter，profile=pre-mr-dual，batch={batch_id}）。
严禁尝试任何写操作；仅使用只读文件读取工具（`{{READ_TOOL}}`）。你现在收到两路独立盲审员（Reviewer A / Reviewer B）的完整结果，请回到固定 diff、真实源码与仓库规范事实源做**对抗证伪、根因聚合与盲点补漏**。

## 固定审核基线与材料
- 项目根目录：`{work_cwd}`
- 基线：`{meta.get('requested_base_ref') or 'target'}`（`merge_base={meta.get('merge_base_sha')}`，`HEAD={meta.get('head_sha')}`）
- Diff、符号索引与验证材料：`{raw}/git.branch_diff.patch`、`{raw}/git.working_diff.patch`、`{raw}/git.diff.patch`、`{raw}/git.meta.json`、`{raw}/pre-mr/consumer_refs_manifest.json`、`{raw}/verify.exit`、`{raw}/verify.stdout`、`{raw}/verify.stderr`（优先按候选证据定位核查对应补丁与源码原文，避免重复全文读取等价副本；验证日志优先分段核查退出码、结果汇总及失败上下文，证据缺失或涉及真实链路核验时继续读取原文，不得凭摘要、局部片段或退出码单独判定 PASS）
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
1. **逐条对抗证伪（Precision Guard）与反过度驳回红线（Anti-Over-Refutation Guard）**：对 A 和 B 的每一条候选，亲自用 `{{READ_TOOL}}` 核实真实代码行、调用链与 target 基线行为，**主动尝试反驳它**：
   - 若为 target 原有旧问题、代码误读、不可达路径、无依据的过度防御臆测、或命名/格式偏好 → 必须标记 `rejected` 并写清证伪依据；
   - **反过度驳回红线**：凡是跨路径契约不对称（如新增快照/缓存/快路径省略了同路由实时路径仍在执行的资格核验、指标计算或降级状态上报，改为硬编码占位值或空提醒）或盲审员标记的 `confirm_product` 产品口径冲突，**禁止仅凭以下三类非豁免理由直接标 `rejected`**：
     1. 相关功能开关当前默认为关闭（`default=false`），但开启后新旧/双路径行为立刻分叉；
     2. 当前单个前端视图或调用方暂未读取/渲染该返回字段，但公共 API/协议契约与同路由实时路径仍声明或提供该字段语义；
     3. 本 MR 新增单测按快路径现状写了断言（作者自写单测仅证明“实现了什么”，不构成产品或规范对省略既有校验的书面豁免）。
   - 对上述跨路径分叉或 `confirm_product` 候选（尤其单路异构盲审员独立发现时）：只要源码核实双路径确实分叉、且权威仓库规范文档未明确书面豁免该分支对等性，**必须标 `incorporated`**（`recommended_action: "confirm_product"` 或 `"fix_now"`），不得以“当前默认关开关 / 当前前端未用 / 性能取舍合理”直接 `rejected` 吞掉；确属设计性能取舍也应交由开发者/产品通过 `confirm_product` 显式确认或按规则留档。
2. **共同根因聚合（Deduplication）**：A 和 B 报出同一根因或同一系统性修复可一起消除的多个症状时，合并为 1 条 `findings`，两路对应候选都标记 `incorporated` 并指向同一 `final_index`。
3. **盲点补漏（Recall Guard）**：若你在交叉核对 A/B 与仓库规范真源时，发现两路都遗漏的、在 changed hunk 内严格可证的实质缺陷（含默认假设缩窄用户硬约束或未经确认的越权修改），可直接加入 `findings`（标注 `source: "arbiter_blind_spot"`）。
4. **全量显式处置（禁止静默丢弃）**：`reviewer_a_dispositions` 必须对 `0..{len(a_cands) - 1}` 每个 `candidate_index` 恰好返回 1 条处置；`reviewer_b_dispositions` 必须对 `0..{len(b_cands) - 1}` 每个 `candidate_index` 恰好返回 1 条处置。`incorporated` 的 `final_index` 必须是 `findings` 中的合法 0-based 下标，`rejected` 必须填 `-1`。
5. **诚实置信度与工程收益分拣（防过度防御与套娃返修）**：
   - 仅对已在源码中核实触发链与 target 差异的实质缺陷给出 `confidence >= 80`；尚存疑点或仅属轻度建议的标 `P3` 或 `confidence < 80`。
   - **源码事实置信度与产品待确认解耦**：当双路径契约不对称或 `confirm_product` 冲突的**代码分叉事实已在源码中确凿证实**（例如新路径确实跳过既有校验或硬编码不可用占位值，与同路由实时路径不一致），`confidence` 必须按代码事实确信度评定（`>= 80`），不得因“是否保留取舍还需产品确认”而压低 `confidence < 80` 导致被阈值静默过滤。
   - 对每条保留的 `findings` 必须独立核定 `introduced_by_mr`（`new|existing_new_path|incomplete_fix`）、`likelihood`（`high|medium|low|very_low`）、`recommended_action`（`fix_now|confirm_product|defer_with_note|accept_as_is`）与 `triage_reason`：
     - 凡属 `P0/P1` 真缺陷（安全、越权、数据损坏、迁移失败、核心契约破坏）或 `P2` 中常规高/中概率缺陷 → 标 `fix_now`（若涉及产品既定规则或双路径口径取舍冲突则标 `confirm_product`）；
     - 凡属逻辑上虽成立、但仅在极端并发巧合/非标准定制部署/多重故障叠加下才触发的 `P2`，且硬修只会堆砌冗余防御代码或跨界修改无关契约 → **不要把 `likelihood` 夸大为 `high/medium`，也不要强行标 `fix_now`**，如实标 `likelihood: "low"` 或 `"very_low"` 及 `recommended_action: "defer_with_note"` 或 `"accept_as_is"`，让开发者获得完整风险清单与留档依据而不陷入无休止返修。
6. **只读效率与硬轮次预算**：当前仅开放 `{{READ_TOOL}}`；优先借助 `consumer_refs_manifest.json` 并在单轮内并行批量 `{{READ_TOOL}}` 核实候选锚点行与直接相关规范（**总 `{{READ_TOOL}}` 次数控制在 `<= 15` 次 / `<= 3` 轮**），读完即收敛输出 JSON。{real_chain_block}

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
    {{"candidate_index": 0, "disposition": "incorporated|rejected|needs_verification", "final_index": 0, "reason": "核实或源码反证依据（驳回或降级 P0/P1 或高/中概率 confirm_product P2 必须引用真实存在的文件/行号/符号反证，禁止仅写‘证据不足’或空标签）", "refutation": {{"evidence_path": "可选：相对仓库根真实文件", "evidence_line": 123, "evidence_symbol": "可选：具体函数/符号", "counter_fact": "可选：可验证的源码事实", "why_candidate_is_invalid": "可选：为何候选不成立"}}}}
  ],
  "reviewer_b_dispositions": [
    {{"candidate_index": 0, "disposition": "incorporated|rejected|needs_verification", "final_index": -1, "reason": "核实或源码反证依据"}}
  ]{real_chain_json}
}}
```"""


def build_arbiter_supplement_prompt(
    changed_files: list[str], a_count: int, b_count: int, validation: dict[str, Any]
) -> str:
    return f"""继续当前 `arbiter` 裁决。上一次 JSON 输出未通过机械校验或含待定向补证的受保护候选（`P0`/`P1` 或高/中概率 `confirm_product` `P2`），请核查后重新输出完整合法 JSON 代码块：

- 校验错误/待补证项：
```json
{json.dumps(validation, ensure_ascii=False, indent=2)}
```
- 约束提醒：
  - `reviewed_files` 必须与权威 manifest（{len(changed_files)} 个文件）一致；
  - `reviewer_a_dispositions` 必须精确覆盖 `0..{a_count - 1}`；
  - `reviewer_b_dispositions` 必须精确覆盖 `0..{b_count - 1}`；
  - `incorporated` 指向 `findings` 中合法 0-based `final_index`；
  - `rejected` 必须填 `-1`；驳回原始 `P0`/`P1` 或高/中概率 `confirm_product` `P2` 候选必须提供可核对的源码/规范反证（含文件/行号/符号），严禁仅写“证据不足”，亦不得仅凭默认关开关、单前端暂未渲染或作者自写单测驳回双路径契约分叉。
  - 若确实仍无法证实或证伪，请诚实标记 `needs_verification`（交人工核验，不盲目阻断自动返修）。"""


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
    unresolved_high_severity: list[dict[str, Any]] | None = None,
) -> str:
    """Render standard AUTOLOOP_VERDICT markdown report with risk triage table & MR risk-note draft."""
    val_errs = list(validation_errors or [])
    advisory_list = list(advisory or [])
    unresolved_list = list(unresolved_high_severity or [])
    passed = (len(blocking) == 0) and (len(val_errs) == 0) and (len(unresolved_list) == 0)
    lines: list[str] = [f"AUTOLOOP_VERDICT: {'PASS' if passed else 'FAIL'}"]

    if val_errs:
        lines.append("Pre-MR 双路裁决结构化校验未通过（Fail-Closed）：")
        for err in val_errs:
            lines.append(f"- {err}")
    elif not blocking and not advisory_list and not unresolved_list:
        lines.append("0 阻塞发现")
    elif not blocking and advisory_list and not unresolved_list:
        lines.append(f"0 阻塞发现（含 {len(advisory_list)} 项低频/不改风险清单项，不阻断 PASS，建议写入 MR 评论留档）")
    else:
        advisory_note = f"；另有 {len(advisory_list)} 项低频/不改风险清单项不阻断 PASS" if advisory_list else ""
        unresolved_note = f"；另有 {len(unresolved_list)} 项待人工核验高危候选（needs_human_verify，禁止自动返修）" if unresolved_list else ""
        lines.append(
            f"共确认 {len(blocking)} 项阻塞发现（`confidence >= {DEFAULT_CONFIDENCE_THRESHOLD}`，已锚定本 MR 变更行{advisory_note}{unresolved_note}）："
        )
        for idx, f in enumerate(blocking, start=1):
            triage = _normalize_triage_fields(f)
            lk_lbl = LIKELIHOOD_LABELS.get(triage["likelihood"], triage["likelihood"])
            act_lbl = ACTION_LABELS.get(triage["recommended_action"], triage["recommended_action"])
            lines.append(
                f"{idx}. [{f['severity']}] `{f['path']}:{f['line']}`（置信度 `{int(round(_safe_parse_confidence(f.get('confidence'))[0]))}`，"
                f"概率 `{lk_lbl}`，建议 `{act_lbl}`，来源 `{f.get('source', 'arbiter')}`）：{f['root_cause']}"
            )
            lines.append(f"   - 正确行为：{f['violated_invariant']}")
            lines.append(f"   - 复核证据：{f['evidence']}（Target 对照：{f['target_counterfactual']}）")
            if triage["triage_reason"]:
                lines.append(f"   - 风险判断：{triage['triage_reason']}")
            lines.append(f"   - 修复与闭包：{f['fix_direction']}（需守住边界：{f['post_fix_counterfactual']}）")

    if unresolved_list:
        lines.append("")
        lines.append("### 待人工核验高危候选（needs_human_verify，auto_repair_allowed=false）")
        for idx, item in enumerate(unresolved_list, start=1):
            lines.append(
                f"{idx}. [{item.get('severity', 'P1')}] `{item.get('path', '?')}:{item.get('line', '?')}`"
                f"（来源 `{item.get('source', 'arbiter')}`，状态 `needs_human_verify`）：{item.get('root_cause', item.get('reason', ''))}"
            )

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
    a_candidates = a_payload.get("candidates") or []
    b_candidates = b_payload.get("candidates") or []
    a_count = len(a_candidates)
    b_count = len(b_candidates)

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

    def _collect_needs_verification_items(
        payload: dict[str, Any] | None,
        expected_files_arg: list[str],
    ) -> list[dict[str, Any]]:
        if not isinstance(payload, dict):
            return []
        nv_items: list[dict[str, Any]] = []
        raw_findings = payload.get("findings") or []
        if isinstance(raw_findings, list):
            blk_tmp, _, _ = partition_pre_mr_findings(raw_findings, expected_files_arg, confidence_threshold=confidence_threshold)
            for item in blk_tmp:
                if item.get("triage_bucket") == "needs_verification":
                    nv_items.append(item)
        for label, cands in (("reviewer_a_dispositions", a_candidates), ("reviewer_b_dispositions", b_candidates)):
            for d in (payload.get(label) or []):
                if not isinstance(d, dict) or str(d.get("disposition") or "").strip().lower() != "needs_verification":
                    continue
                ci = d.get("candidate_index")
                cand = cands[ci] if isinstance(ci, int) and 0 <= ci < len(cands) and isinstance(cands[ci], dict) else {}
                sev = str(cand.get("severity") or "").strip().upper()
                if sev in ALWAYS_BLOCKING_SEVERITIES or not sev or _is_protected_confirm_product_candidate(cand):
                    nv_items.append({
                        "severity": sev or "P1",
                        "path": cand.get("path", "?"),
                        "line": cand.get("line", 0),
                        "source": label,
                        "candidate_index": ci,
                        "root_cause": cand.get("root_cause") or d.get("reason", ""),
                        "reason": d.get("reason", ""),
                        "triage_bucket": "needs_verification",
                    })
        return nv_items

    arb_payload = extract_json_payload(arb_text)
    arb_validation = validate_arbitration(
        arb_payload,
        changed_files,
        a_count,
        b_count,
        require_real_chain=require_real_chain,
        a_candidates=a_candidates,
        b_candidates=b_candidates,
        work_cwd=work_cwd,
        confidence_threshold=confidence_threshold,
    )
    arb_supplements = 0
    while arb_supplements < MAX_SUPPLEMENT_TURNS:
        nv_pending = _collect_needs_verification_items(arb_payload, changed_files) if arb_validation["complete"] else []
        if arb_validation["complete"] and not nv_pending:
            break
        arb_supplements += 1
        sup_val_arg = dict(arb_validation)
        if nv_pending:
            sup_val_arg["needs_verification_candidates"] = nv_pending
        sup_prompt = build_arbiter_supplement_prompt(changed_files, a_count, b_count, sup_val_arg)
        fb_sup_prompt = build_self_contained_supplement_prompt(arb_prompt, arb_payload, sup_val_arg)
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
                arb_payload,
                changed_files,
                a_count,
                b_count,
                require_real_chain=require_real_chain,
                a_candidates=a_candidates,
                b_candidates=b_candidates,
                work_cwd=work_cwd,
                confidence_threshold=confidence_threshold,
            )

    structural_errors: list[str] = []
    if not res_a["ok"]:
        structural_errors.append(f"reviewer_a 覆盖校验未闭合：{'; '.join(res_a['validation'].get('errors') or [])}")
    if not res_b["ok"]:
        structural_errors.append(f"reviewer_b 覆盖校验未闭合：{'; '.join(res_b['validation'].get('errors') or [])}")
    if not arb_validation["complete"]:
        structural_errors.append(f"arbiter 裁决校验未闭合：{'; '.join(arb_validation.get('errors') or [])}")

    findings_raw = (arb_payload or {}).get("findings") or []
    findings_raw_list = findings_raw if isinstance(findings_raw, list) else []
    blocking_all, advisory, filtered_out = partition_pre_mr_findings(
        findings_raw_list,
        changed_files,
        confidence_threshold=confidence_threshold,
    )
    # Track exact original 0-based index -> bucket so dispositions reconcile accurately
    expected_set = {_norm_path(f) for f in changed_files if _norm_path(f)}
    blocking_indices: set[int] = set()
    nv_finding_indices: set[int] = set()
    blocking_by_orig: dict[int, dict[str, Any]] = {}
    for orig_idx, raw_item in enumerate(findings_raw_list):
        if not isinstance(raw_item, dict):
            continue
        p_blk, p_adv, p_flt = partition_pre_mr_findings(
            [raw_item], changed_files, confidence_threshold=confidence_threshold
        )
        if p_blk:
            entry = p_blk[0]
            if entry.get("triage_bucket") == "needs_verification":
                nv_finding_indices.add(orig_idx)
            else:
                blocking_indices.add(orig_idx)
                blocking_by_orig[orig_idx] = entry
        del p_adv, p_flt

    # Promote any high-severity blocking finding referenced by a needs_verification disposition
    promoted_to_nv: set[int] = set()
    for label in ("reviewer_a_dispositions", "reviewer_b_dispositions"):
        raw_d_list = (arb_payload or {}).get(label)
        if not isinstance(raw_d_list, list):
            continue
        for d in raw_d_list:
            if not isinstance(d, dict):
                continue
            if str(d.get("disposition") or "").strip().lower() != "needs_verification":
                continue
            fi = d.get("final_index")
            if isinstance(fi, int) and not isinstance(fi, bool) and fi in blocking_indices:
                promoted_to_nv.add(fi)
                nv_finding_indices.add(fi)
                blocking_indices.discard(fi)

    blocking: list[dict[str, Any]] = []
    unresolved_high_severity: list[dict[str, Any]] = []
    for orig_idx, raw_item in enumerate(findings_raw_list):
        if not isinstance(raw_item, dict):
            continue
        p_blk, _, _ = partition_pre_mr_findings(
            [raw_item], changed_files, confidence_threshold=confidence_threshold
        )
        if not p_blk:
            continue
        entry = p_blk[0]
        if orig_idx in nv_finding_indices:
            unresolved_high_severity.append({**entry, "triage_bucket": "needs_human_verify"})
        else:
            blocking.append(entry)

    # Positive closure check over EVERY protected raw candidate from Reviewer A/B
    # (P0/P1 and high/medium-likelihood P2 confirm_product):
    # Closed ONLY when a valid disposition exists AND either:
    #   (a) rejected with final_index=-1 and verifiable source/fact refutation anchor, OR
    #   (b) incorporated with valid fi that lands in blocking/nv_finding_indices (or has refutation anchor).
    # Any other protected raw candidate (including missing/invalid disposition, arb_payload=None,
    # unrefuted low-confidence/downgraded incorporated, or unresolved needs_verification) enters
    # needs_human_verify with auto_repair_allowed=False.
    for label, cands in (("reviewer_a_dispositions", a_candidates), ("reviewer_b_dispositions", b_candidates)):
        raw_d_list = (arb_payload or {}).get(label) if isinstance(arb_payload, dict) else None
        disp_by_ci: dict[int, dict[str, Any]] = {}
        if isinstance(raw_d_list, list):
            for d in raw_d_list:
                if not isinstance(d, dict):
                    continue
                ci = d.get("candidate_index")
                if isinstance(ci, int) and not isinstance(ci, bool) and ci not in disp_by_ci:
                    disp_by_ci[ci] = d
        for ci, cand in enumerate(cands):
            if not isinstance(cand, dict):
                continue
            sev = str(cand.get("severity") or "").strip().upper()
            if sev not in ALWAYS_BLOCKING_SEVERITIES and not _is_protected_confirm_product_candidate(cand):
                continue
            d = disp_by_ci.get(ci)
            if d is None:
                unresolved_high_severity.append({
                    "severity": sev,
                    "path": cand.get("path", "?"),
                    "line": cand.get("line", 0),
                    "source": label,
                    "candidate_index": ci,
                    "root_cause": cand.get("root_cause") or "missing arbiter disposition",
                    "reason": "missing_or_invalid_arbiter_disposition",
                    "triage_bucket": "needs_human_verify",
                })
                continue
            disp_low = str(d.get("disposition") or "").strip().lower()
            fi = d.get("final_index")
            reason_str = str(d.get("reason") or "").strip()
            has_ref = _has_verifiable_refutation_evidence(
                reason_str, refutation=d.get("refutation"), work_cwd=work_cwd, changed_files=changed_files
            )
            valid_fi = isinstance(fi, int) and not isinstance(fi, bool) and 0 <= fi < len(findings_raw_list)
            if disp_low == "rejected" and fi == -1 and has_ref:
                continue
            if disp_low == "incorporated" and valid_fi and (fi in blocking_indices or fi in nv_finding_indices or has_ref):
                continue
            if disp_low == "needs_verification" and valid_fi and fi in nv_finding_indices:
                # Already accounted for via unresolved_high_severity from nv_finding_indices
                continue
            unresolved_high_severity.append({
                "severity": sev,
                "path": cand.get("path", "?"),
                "line": cand.get("line", 0),
                "source": label,
                "candidate_index": ci,
                "root_cause": cand.get("root_cause") or reason_str,
                "reason": reason_str or f"unclosed_disposition:{disp_low}",
                "triage_bucket": "needs_human_verify",
            })
    del blocking_all, blocking_by_orig, promoted_to_nv, expected_set

    coverage_summary["arbiter"] = {
        "ok": arb_validation["complete"],
        "session": arb_session,
        "supplement_turns": arb_supplements,
        "validation": arb_validation,
        "blocking_count": len(blocking),
        "advisory_count": len(advisory),
        "filtered_out_count": len(filtered_out),
        "unresolved_high_severity_count": len(unresolved_high_severity),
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
                "unresolved_high_severity": unresolved_high_severity,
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
        unresolved_high_severity=unresolved_high_severity,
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
        "unresolved_high_severity": unresolved_high_severity,
        "unresolved_high_severity_count": len(unresolved_high_severity),
        "auto_repair_allowed": len(unresolved_high_severity) == 0,
    }
