#!/usr/bin/env python3
"""Shared stdlib-only semantic risk classifier, Git-safe changed-file parser, and diff scanner.

Author: elvis.
Single source of truth consumed by both `scripts/gov_runner.py` (`fast` escalation)
and `scripts/pre_mr_review.py` (`pre-mr` mandatory dual-blind) with stage-specific policies.
"""
from __future__ import annotations

import re
from pathlib import Path

GOVERNANCE_BASENAMES = frozenset({"skill.md", "agents.md", "gemini.md", "claude.md"})
GOVERNANCE_DIRS = frozenset({"openspec", "references", "templates", "specs"})

RUNTIME_PROMPT_DIRS = frozenset({"prompts"})
RUNTIME_SKILL_DIRS = frozenset({"skills"})
RUNTIME_CONTRACT_DIRS = frozenset({"contracts"})
RUNTIME_CONTRACT_EXTS = frozenset({".yaml", ".yml", ".json", ".sql", ".proto", ".graphql", ".md"})
RUNTIME_IDENTITY_STEM_RE = re.compile(r"^(?:identity|.*_identity|.*_prompt)$", re.IGNORECASE)
PLAIN_NOTE_NAME_RE = re.compile(r"(?:^|[-_.])(?:meeting|notes?|minutes)(?:[-_.]|$)", re.IGNORECASE)

TRIVIAL_PROSE_BASENAMES = frozenset(
    {"readme.md", "readme_cn.md", "changelog.md", "contributing.md", "license", "license.md"}
)
TRIVIAL_PROSE_DISALLOWED_TOKENS = (
    "spec",
    "contract",
    "invariant",
    "rule",
    "policy",
    "schema",
    "migration",
    "prompt",
    "permission",
    "security",
    "auth",
    "identity",
    "skill",
)
PROSE_EXTS = frozenset({".md", ".txt", ".rst"})

TEST_OR_FIXTURE_SEGMENTS = frozenset(
    {"test", "tests", "__tests__", "fixture", "fixtures", "testdata", "mock", "mocks"}
)
TEST_FILE_NAME_RE = re.compile(
    r"^(?:test_.*|.*_test\.[A-Za-z0-9]+|.*(?:Tests?|Spec)\.(?:java|kt|ts|tsx|js|jsx|py|go|rs)|.*\.(?:test|spec)\.[A-Za-z0-9]+|conftest\.py)$",
    re.IGNORECASE,
)

HIGH_RISK_BUSINESS_SEGMENTS = frozenset(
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
        "gateway",
        "executor",
        "guard",
        "transaction",
        "transactions",
        "snapshot",
        "snapshots",
        "idempotency",
        "context",
        "query",
        "deploy",
        "k8s",
    }
)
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
SECURITY_CONFIG_EXTS = frozenset({".yaml", ".yml", ".toml", ".ini", ".conf", ".json", ".properties", ".xml"})
SECURITY_CONFIG_TOKENS = ("deploy", "k8s", "helm", "ci", "workflow", "security", "auth", "perm", "policy", "rbac")

HIGH_RISK_DIFF_SIGNAL_RE = re.compile(
    r"(?:@Transactional\b|\bTransactionTemplate\b|\bREPEATABLE_READ\b|\bSERIALIZABLE\b"
    r"|\bFOR\s+UPDATE\b|\bidempotency\b|\bwatermark\b|\bsnapshot[_]?[Vv]ersion\b"
    r"|\bSELECT\b[^\n]{0,120}\bFROM\b)",
    re.IGNORECASE,
)
ASSERTION_WEAKENING_DIFF_RE = re.compile(
    r"(?m)^(?:-(?!--).*?(?:\b(?:self\.|Assertions\.)?assert(?:[A-Z_]\w*)?\b|\bverify\s*\(|\bexpect\s*\()|\+(?!\+\+).*?(?:@Disabled|@Ignore|@unittest\.skip|@pytest\.mark\.skip|\.skip\s*\())"
)

_C_SIMPLE_ESCAPES: dict[str, bytes] = {
    '"': b'"',
    "\\": b"\\",
    "a": b"\a",
    "b": b"\b",
    "f": b"\f",
    "n": b"\n",
    "r": b"\r",
    "t": b"\t",
    "v": b"\v",
}


class PathClassification:
    __slots__ = ("path", "category", "is_high_risk_business", "is_schema_or_sql", "is_security_config", "reasons")

    def __init__(
        self,
        path: str,
        category: str,
        is_high_risk_business: bool = False,
        is_schema_or_sql: bool = False,
        is_security_config: bool = False,
        reasons: tuple[str, ...] = (),
    ) -> None:
        self.path = path
        self.category = category
        self.is_high_risk_business = is_high_risk_business
        self.is_schema_or_sql = is_schema_or_sql
        self.is_security_config = is_security_config
        self.reasons = tuple(reasons)


class DiffSignalSummary:
    __slots__ = ("high_risk_signal_files", "assertion_weakening_files", "renamed_protected_files", "seen_files")

    def __init__(
        self,
        high_risk_signal_files: list[str] | None = None,
        assertion_weakening_files: list[str] | None = None,
        renamed_protected_files: list[str] | None = None,
        seen_files: list[str] | None = None,
    ) -> None:
        self.high_risk_signal_files = list(high_risk_signal_files or [])
        self.assertion_weakening_files = list(assertion_weakening_files or [])
        self.renamed_protected_files = list(renamed_protected_files or [])
        self.seen_files = list(seen_files or [])


def unquote_git_path(raw: str) -> str:
    """Decode Git C-quoted paths (including octal UTF-8 escapes) and normalize separators."""
    text = (raw or "").strip()
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        inner = text[1:-1]
        out = bytearray()
        i = 0
        n = len(inner)
        while i < n:
            ch = inner[i]
            if ch != "\\" or i + 1 >= n:
                out.extend(ch.encode("utf-8"))
                i += 1
                continue
            nxt = inner[i + 1]
            if nxt in _C_SIMPLE_ESCAPES:
                out.extend(_C_SIMPLE_ESCAPES[nxt])
                i += 2
                continue
            if nxt in "01234567":
                end = i + 2
                while end < n and end < i + 4 and inner[end] in "01234567":
                    end += 1
                oct_digits = inner[i + 1 : end]
                out.append(int(oct_digits, 8) & 0xFF)
                i = end
                continue
            out.extend(nxt.encode("utf-8"))
            i += 2
        text = out.decode("utf-8", errors="replace")
    norm = text.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    return norm


def parse_changed_files(changed_txt: Path) -> list[str]:
    """Parse git.changed_files.txt keeping BOTH old and new paths on R*/C* entries."""
    if not changed_txt.is_file():
        return []
    files: set[str] = set()
    for raw_line in changed_txt.read_text(encoding="utf-8", errors="replace").splitlines():
        if not raw_line.strip():
            continue
        parts = raw_line.split("\t")
        if len(parts) >= 3 and parts[0].strip().startswith(("R", "C")):
            old_p = unquote_git_path(parts[1])
            new_p = unquote_git_path(parts[2])
            if old_p:
                files.add(old_p)
            if new_p:
                files.add(new_p)
        elif len(parts) >= 2:
            rel = unquote_git_path(parts[1])
            if rel:
                files.add(rel)
        else:
            rel = unquote_git_path(parts[0])
            if rel:
                files.add(rel)
    return sorted(files)


def _is_test_or_fixture_segs(segs: list[str], base: str) -> bool:
    if any(s in TEST_OR_FIXTURE_SEGMENTS for s in segs[:-1]):
        return True
    if base in TEST_OR_FIXTURE_SEGMENTS:
        return True
    return bool(TEST_FILE_NAME_RE.match(base))


def classify_path(rel_path: str) -> PathClassification:
    """Classify a repo-relative path into 1 of 5 mutually exclusive semantic categories."""
    norm = unquote_git_path(rel_path)
    if not norm:
        return PathClassification(path="", category="trivial_prose")

    low = norm.lower()
    segs = [s.lower() for s in norm.split("/") if s]
    base = segs[-1] if segs else ""
    stem = Path(norm).stem.lower()
    suffix = Path(norm).suffix.lower()
    core_stem = stem[:-4] if stem.endswith("impl") else stem

    is_schema_or_sql = suffix == ".sql" or "schema" in base or "migration" in base
    is_security_config = suffix in SECURITY_CONFIG_EXTS and any(tok in low for tok in SECURITY_CONFIG_TOKENS)
    is_high_risk_business = (
        is_schema_or_sql
        or is_security_config
        or any(s in HIGH_RISK_BUSINESS_SEGMENTS for s in segs)
        or stem.startswith(HIGH_RISK_STEM_PREFIXES)
        or core_stem.endswith(HIGH_RISK_STEM_SUFFIXES)
    )

    # 1. Governance contracts (always highest precedence, including root SKILL.md / AGENTS.md / docs/req/**)
    if base in GOVERNANCE_BASENAMES:
        return PathClassification(
            path=norm,
            category="governance_contract",
            is_high_risk_business=is_high_risk_business,
            is_schema_or_sql=is_schema_or_sql,
            is_security_config=is_security_config,
            reasons=(f"governance:{norm}",),
        )
    if any(s in GOVERNANCE_DIRS for s in segs[:-1]) or (len(segs) >= 2 and segs[0] == "docs" and segs[1] == "req"):
        return PathClassification(
            path=norm,
            category="governance_contract",
            is_high_risk_business=is_high_risk_business,
            is_schema_or_sql=is_schema_or_sql,
            is_security_config=is_security_config,
            reasons=(f"governance_dir:{norm}",),
        )

    # 2. Test or fixture paths (checked before prompt/skill so tests/fixtures/agent/example.md stays test_or_fixture)
    if _is_test_or_fixture_segs(segs, base):
        reasons = [f"test_or_fixture:{norm}"]
        if is_schema_or_sql:
            reasons.append(f"schema_or_sql:{norm}")
        return PathClassification(
            path=norm,
            category="test_or_fixture",
            is_high_risk_business=is_high_risk_business,
            is_schema_or_sql=is_schema_or_sql,
            is_security_config=is_security_config,
            reasons=tuple(reasons),
        )

    # 3. Runtime prompts, skills, identity files, and executable contracts
    in_docs = segs[0] in ("docs", "doc")
    is_plain_note = bool(PLAIN_NOTE_NAME_RE.search(stem))

    if RUNTIME_IDENTITY_STEM_RE.match(stem) and suffix in PROSE_EXTS:
        return PathClassification(
            path=norm,
            category="runtime_prompt_skill",
            is_high_risk_business=is_high_risk_business,
            is_schema_or_sql=is_schema_or_sql,
            is_security_config=is_security_config,
            reasons=(f"runtime_identity:{norm}",),
        )
    if any(s in RUNTIME_PROMPT_DIRS for s in segs[:-1]):
        return PathClassification(
            path=norm,
            category="runtime_prompt_skill",
            is_high_risk_business=is_high_risk_business,
            is_schema_or_sql=is_schema_or_sql,
            is_security_config=is_security_config,
            reasons=(f"runtime_prompt:{norm}",),
        )
    if any(s in RUNTIME_SKILL_DIRS for s in segs[:-1]):
        if base not in ("readme.md", "readme_cn.md", "changelog.md", "license", "license.md"):
            return PathClassification(
                path=norm,
                category="runtime_prompt_skill",
                is_high_risk_business=is_high_risk_business,
                is_schema_or_sql=is_schema_or_sql,
                is_security_config=is_security_config,
                reasons=(f"runtime_skill:{norm}",),
            )
    if any(s in RUNTIME_CONTRACT_DIRS for s in segs[:-1]) and suffix in RUNTIME_CONTRACT_EXTS:
        if not (in_docs and suffix in PROSE_EXTS and is_plain_note):
            return PathClassification(
                path=norm,
                category="runtime_prompt_skill",
                is_high_risk_business=is_high_risk_business,
                is_schema_or_sql=is_schema_or_sql,
                is_security_config=is_security_config,
                reasons=(f"runtime_contract:{norm}",),
            )

    # 4. Strict positive allowlist for trivial prose documentation
    if base in TRIVIAL_PROSE_BASENAMES:
        # Root README/CHANGELOG or plain non-high-risk README is trivial prose;
        # e.g. src/auth/README.md has is_high_risk_business=True -> stays business_code.
        if not is_high_risk_business and not any(s in ("src", "scripts") for s in segs[:-1]):
            return PathClassification(path=norm, category="trivial_prose")

    if in_docs and suffix in PROSE_EXTS:
        if any(s in RUNTIME_CONTRACT_DIRS for s in segs[:-1]) and is_plain_note:
            return PathClassification(path=norm, category="trivial_prose")
        if not any(tok in low for tok in TRIVIAL_PROSE_DISALLOWED_TOKENS):
            return PathClassification(path=norm, category="trivial_prose")

    # 5. Business code (including high-risk directories like src/auth/README.md, SQL, configs, etc.)
    reasons_b: list[str] = []
    if is_schema_or_sql:
        reasons_b.append(f"schema_or_sql:{norm}")
    elif is_security_config:
        reasons_b.append(f"config_security:{norm}")
    elif is_high_risk_business:
        reasons_b.append(f"high_risk_path:{norm}")
    return PathClassification(
        path=norm,
        category="business_code",
        is_high_risk_business=is_high_risk_business,
        is_schema_or_sql=is_schema_or_sql,
        is_security_config=is_security_config,
        reasons=tuple(reasons_b),
    )


def _strip_diff_prefix(raw: str, prefix: str) -> str:
    cleaned = unquote_git_path(raw)
    if cleaned == "/dev/null":
        return ""
    if cleaned.startswith(prefix):
        return cleaned[len(prefix) :]
    return cleaned


def _parse_diff_git_header(line: str) -> tuple[str, str]:
    """Parse `diff --git <a_path> <b_path>` handling C-quoted and space-containing paths."""
    rest = line[len("diff --git ") :].strip()
    if not rest:
        return "", ""

    def _consume_token(text: str) -> tuple[str, str]:
        text = text.lstrip()
        if not text:
            return "", ""
        if text[0] == '"':
            i = 1
            n = len(text)
            while i < n:
                if text[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if text[i] == '"':
                    return text[: i + 1], text[i + 1 :].lstrip()
                i += 1
            return text, ""
        # Unquoted token: handled below for space-containing pairs
        idx = text.find(" ")
        if idx == -1:
            return text, ""
        return text[:idx], text[idx + 1 :].lstrip()

    if rest.startswith('"'):
        tok_a, rem = _consume_token(rest)
        tok_b, _ = _consume_token(rem)
        return _strip_diff_prefix(tok_a, "a/"), _strip_diff_prefix(tok_b, "b/")

    # Fast path: single space and no quotes
    if rest.count(" ") == 1 and '"' not in rest:
        tok_a, tok_b = rest.split(" ", 1)
        return _strip_diff_prefix(tok_a, "a/"), _strip_diff_prefix(tok_b, "b/")

    # Quoted second token: `a/foo bar "b/foo bar"`
    if ' "b/' in rest:
        idx = rest.index(' "b/')
        tok_a = rest[:idx]
        tok_b, _ = _consume_token(rest[idx + 1 :])
        return _strip_diff_prefix(tok_a, "a/"), _strip_diff_prefix(tok_b, "b/")

    # Unquoted paths with spaces: prefer identical old/new split `a/<p> b/<p>`
    marker = " b/"
    start = 0
    candidates: list[tuple[str, str]] = []
    while True:
        pos = rest.find(marker, start)
        if pos == -1:
            break
        left = _strip_diff_prefix(rest[:pos], "a/")
        right = _strip_diff_prefix(rest[pos + 1 :], "b/")
        if left == right and left:
            return left, right
        if left and right:
            candidates.append((left, right))
        start = pos + 1
    if candidates:
        return candidates[-1]
    return "", ""


def _parse_header_path_line(line: str, marker: str, diff_prefix: str) -> str:
    payload = line[len(marker) :]
    if "\t" in payload:
        payload = payload.split("\t", 1)[0]
    payload = payload.strip()
    if payload == "/dev/null":
        return ""
    return _strip_diff_prefix(payload, diff_prefix)


def parse_diff_signals(
    patch_paths: list[Path] | None = None,
    *,
    diff_text: str = "",
    fallback_files: list[str] | None = None,
) -> DiffSignalSummary:
    """Scan unified diffs per file for high-risk signals, assertion weakenings, and protected renames."""
    chunks: list[str] = []
    for pf in patch_paths or []:
        if pf.is_file():
            chunks.append(pf.read_text(encoding="utf-8", errors="replace"))
    if diff_text:
        chunks.append(diff_text)

    high_risk_hits: set[str] = set()
    weakening_hits: set[str] = set()
    renamed_protected: set[str] = set()
    seen_files: set[str] = set()

    has_any_diff_header = False

    def _flush_section(old_p: str, new_p: str, hunk_lines: list[str]) -> None:
        if not old_p and not new_p:
            return
        for p in (old_p, new_p):
            if p:
                seen_files.add(p)
                cls_p = classify_path(p)
                if cls_p.category in ("governance_contract", "runtime_prompt_skill"):
                    renamed_protected.add(p)
        target = new_p or old_p
        cls = classify_path(target)
        if cls.category == "trivial_prose":
            return
        for raw_ln in hunk_lines:
            body = raw_ln[1:]
            if cls.category in ("business_code", "runtime_prompt_skill") and HIGH_RISK_DIFF_SIGNAL_RE.search(body):
                high_risk_hits.add(target)
            if cls.category in ("test_or_fixture", "business_code") and ASSERTION_WEAKENING_DIFF_RE.search(raw_ln):
                weakening_hits.add(target)

    for text in chunks:
        old_path = ""
        new_path = ""
        hunk_lines: list[str] = []
        in_section = False
        in_hunk = False
        for line in text.splitlines():
            if line.startswith("diff --git "):
                if in_section:
                    _flush_section(old_path, new_path, hunk_lines)
                has_any_diff_header = True
                in_section = True
                in_hunk = False
                old_path, new_path = _parse_diff_git_header(line)
                hunk_lines = []
                continue
            if not in_section:
                continue
            if not in_hunk:
                if line.startswith("@@ "):
                    in_hunk = True
                    continue
                if line.startswith("rename from "):
                    old_path = unquote_git_path(line[len("rename from ") :])
                    continue
                if line.startswith("rename to "):
                    new_path = unquote_git_path(line[len("rename to ") :])
                    continue
                if line.startswith("--- "):
                    parsed_old = _parse_header_path_line(line, "--- ", "a/")
                    if parsed_old:
                        old_path = parsed_old
                    continue
                if line.startswith("+++ "):
                    parsed_new = _parse_header_path_line(line, "+++ ", "b/")
                    if parsed_new:
                        new_path = parsed_new
                    continue
                continue
            if line.startswith("@@ "):
                continue
            if line.startswith(("+", "-")):
                hunk_lines.append(line)
        if in_section:
            _flush_section(old_path, new_path, hunk_lines)

    # Backward-compatible handling for headerless synthetic diff snippets passed in unit tests
    if not has_any_diff_header and diff_text:
        non_prose_files = [
            f for f in (fallback_files or []) if classify_path(f).category != "trivial_prose"
        ]
        if not fallback_files or non_prose_files:
            target_label = non_prose_files[0] if non_prose_files else "<raw_diff>"
            if ASSERTION_WEAKENING_DIFF_RE.search(diff_text):
                weakening_hits.add(target_label)
            for raw_ln in diff_text.splitlines():
                if (raw_ln.startswith("+") and not raw_ln.startswith("+++")) or (
                    raw_ln.startswith("-") and not raw_ln.startswith("---")
                ):
                    if HIGH_RISK_DIFF_SIGNAL_RE.search(raw_ln[1:]):
                        high_risk_hits.add(target_label)

    return DiffSignalSummary(
        high_risk_signal_files=sorted(high_risk_hits),
        assertion_weakening_files=sorted(weakening_hits),
        renamed_protected_files=sorted(renamed_protected),
        seen_files=sorted(seen_files),
    )


def detect_fast_escalated_paths(
    changed_files: list[str],
    diff_signals: DiffSignalSummary | None = None,
) -> list[str]:
    """Compute files that trigger `fast` -> `fast_escalated` escalation."""
    matched: set[str] = set()
    for rel in changed_files:
        cls = classify_path(rel)
        if cls.category in ("governance_contract", "runtime_prompt_skill"):
            matched.add(cls.path)
        elif cls.category == "business_code" and (
            cls.is_high_risk_business or cls.is_schema_or_sql or cls.is_security_config
        ):
            matched.add(cls.path)
    if diff_signals is not None:
        matched.update(diff_signals.high_risk_signal_files)
        matched.update(diff_signals.assertion_weakening_files)
        matched.update(diff_signals.renamed_protected_files)
    return sorted(p for p in matched if p)


def evaluate_pre_mr_high_risk(
    changed_files: list[str],
    diff_text: str = "",
) -> tuple[bool, list[str]]:
    """Evaluate mandatory dual-blind Pre-MR escalation using shared classification."""
    reasons: list[str] = []
    seen: set[str] = set()

    def _add(key: str) -> None:
        if key not in seen:
            seen.add(key)
            reasons.append(key)

    for raw_path in changed_files:
        cls = classify_path(raw_path)
        if cls.category == "governance_contract":
            _add(cls.reasons[0] if cls.reasons else f"governance:{cls.path}")
        elif cls.category == "runtime_prompt_skill":
            _add(cls.reasons[0] if cls.reasons else f"runtime_prompt_skill:{cls.path}")
        elif cls.category == "test_or_fixture":
            _add(f"schema_or_sql:{cls.path}" if cls.is_schema_or_sql else f"test_or_fixture:{cls.path}")
        elif cls.category == "business_code":
            if cls.is_schema_or_sql:
                _add(f"schema_or_sql:{cls.path}")
            elif cls.is_security_config:
                _add(f"config_security:{cls.path}")
            elif cls.is_high_risk_business:
                _add(f"high_risk_path:{cls.path}")

    if diff_text:
        sig = parse_diff_signals(diff_text=diff_text, fallback_files=changed_files)
        for p in sig.renamed_protected_files:
            _add(f"diff_protected_path:{p}")
        if sig.assertion_weakening_files:
            _add("diff_test_assertion_weakening")

    return bool(reasons), reasons
