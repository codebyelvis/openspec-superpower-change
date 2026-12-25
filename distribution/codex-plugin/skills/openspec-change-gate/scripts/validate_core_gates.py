#!/usr/bin/env python3
"""Validate non-negotiable routing, lifecycle, evidence, and completion gates."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath

try:
    import yaml
except ModuleNotFoundError:  # The supported subset has a dependency-free fallback.
    yaml = None


def validate_frontmatter(skill: str) -> None:
    if not skill.startswith("---\n"):
        raise AssertionError("SKILL.md: missing YAML frontmatter")
    parts = skill.split("---\n", 2)
    keys = [
        line.split(":", 1)[0].strip()
        for line in parts[1].splitlines()
        if line.strip() and not line.startswith(" ") and ":" in line
    ]
    if keys != ["name", "description"]:
        raise AssertionError(f"SKILL.md: frontmatter keys must be name, description only; got {keys}")


def _load_legacy_handoff_validator():
    path = Path(__file__).resolve().with_name("legacy_handoff_validator.py")
    spec = importlib.util.spec_from_file_location("_osc_legacy_handoff_validator", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"unable to load legacy handoff validator module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _governed_yaml_scalar(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        return stripped
    if stripped[0] in "|>[{&*!@`":
        raise ValueError("unsupported YAML scalar form")
    if stripped[0] not in {'"', "'"}:
        for index, char in enumerate(stripped):
            if char == "#" and (
                index == 0 or stripped[index - 1].isspace()
            ):
                return stripped[:index].rstrip()
        return stripped

    quote = stripped[0]
    index = 1
    while index < len(stripped):
        char = stripped[index]
        if quote == '"' and char == "\\":
            if index + 1 >= len(stripped):
                raise ValueError("unterminated YAML escape")
            escape = stripped[index + 1]
            if escape in "0abtnvfre \"\\/N_LP":
                index += 2
                continue
            widths = {"x": 2, "u": 4, "U": 8}
            if escape not in widths:
                raise ValueError("unsupported YAML escape")
            width = widths[escape]
            digits = stripped[index + 2:index + 2 + width]
            if (
                len(digits) != width
                or re.fullmatch(r"[0-9A-Fa-f]+", digits) is None
            ):
                raise ValueError("invalid YAML hexadecimal escape")
            index += 2 + width
            continue
        if quote == "'" and char == "'":
            if index + 1 < len(stripped) and stripped[index + 1] == "'":
                index += 2
                continue
        if char == quote:
            tail = stripped[index + 1:]
            if tail and not (
                tail[0].isspace()
                and tail.lstrip().startswith("#")
            ):
                raise ValueError("unexpected text after quoted YAML scalar")
            return stripped[:index + 1]
        index += 1
    raise ValueError("unterminated quoted YAML scalar")


def _load_governed_frontmatter(text: str):
    if yaml is not None:
        return yaml.safe_load(text)

    normalized_lines: list[str] = []
    seen_keys: set[str] = set()
    for raw_line in text.splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        if raw_line[0].isspace() or ":" not in raw_line:
            raise ValueError("unsupported YAML frontmatter structure")
        key, value = raw_line.split(":", 1)
        key = key.strip()
        if (
            re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", key) is None
            or key in seen_keys
        ):
            raise ValueError("invalid or duplicate YAML key")
        seen_keys.add(key)
        normalized_lines.append(
            f"{key}: {_governed_yaml_scalar(value)}"
        )
    return simple_yaml_load("\n".join(normalized_lines))


def _markdown_visible_outside_html_comment(
    line: str,
    in_comment: bool,
) -> tuple[str, bool]:
    visible: list[str] = []
    cursor = 0
    while cursor < len(line):
        if in_comment:
            comment_end = line.find("-->", cursor)
            if comment_end == -1:
                return "".join(visible), True
            cursor = comment_end + 3
            in_comment = False
        else:
            comment_start = line.find("<!--", cursor)
            if comment_start == -1:
                visible.append(line[cursor:])
                break
            visible.append(line[cursor:comment_start])
            cursor = comment_start + 4
            in_comment = True
    return "".join(visible), in_comment


def _markdown_container_position(line: str) -> int:
    position = 0
    container_patterns = (
        r" {0,3}>[ \t]?",
        r" {0,3}(?:[-+*]|\d{1,9}[.)])[ \t]+",
    )
    while position < len(line):
        for pattern in container_patterns:
            container = re.match(pattern, line[position:])
            if container is not None:
                position += container.end()
                break
        else:
            break
    return position


def _markdown_fence_candidate(
    line: str,
    *,
    closing: bool = False,
) -> tuple[str, str] | None:
    position = _markdown_container_position(line)

    candidate = re.match(
        r"^ {0,3}(`{3,}|~{3,})(.*)$",
        line[position:],
    )
    if candidate is not None:
        return candidate.group(1), candidate.group(2)
    if closing:
        continuation = re.match(
            r"^ {2,}(`{3,}|~{3,})(.*)$",
            line[position:],
        )
        if continuation is not None:
            return continuation.group(1), continuation.group(2)
    return None


def _markdown_heading_spans(
    text: str,
) -> list[tuple[str, int, int, int]]:
    headings: list[tuple[str, int, int, int]] = []
    fence_char: str | None = None
    fence_length = 0
    in_html_comment = False
    offset = 0

    for raw_line in text.splitlines(keepends=True):
        line = raw_line.rstrip("\r\n")
        line_end = offset + len(line)
        if fence_char is not None:
            closing_fence = _markdown_fence_candidate(
                line,
                closing=True,
            )
            if closing_fence is not None:
                marker, suffix = closing_fence
                if (
                    marker[0] == fence_char
                    and len(marker) >= fence_length
                    and not suffix.strip()
                ):
                    fence_char = None
                    fence_length = 0
        else:
            visible_line, in_html_comment = (
                _markdown_visible_outside_html_comment(
                    line,
                    in_html_comment,
                )
            )
            opening_fence = _markdown_fence_candidate(visible_line)
            if opening_fence is not None and not (
                opening_fence[0].startswith("`")
                and "`" in opening_fence[1]
            ):
                marker = opening_fence[0]
                fence_char = marker[0]
                fence_length = len(marker)
            else:
                heading_match = re.fullmatch(
                    r"(#{1,6})[ \t]+[^\r\n]+",
                    visible_line,
                )
                if heading_match is not None and line.startswith("#"):
                    headings.append(
                        (
                            visible_line,
                            len(heading_match.group(1)),
                            offset,
                            line_end,
                        )
                    )
        offset += len(raw_line)

    return headings


def _markdown_owned_section(
    text: str,
    heading: str,
    label: str,
) -> tuple[str, int, int]:
    heading_syntax = re.fullmatch(r"(#{1,6})[ \t]+[^\r\n]+", heading)
    if heading_syntax is None:
        raise AssertionError(f"{label}: invalid Markdown heading {heading!r}")

    headings = _markdown_heading_spans(text)
    matches = [item for item in headings if item[0] == heading]
    if len(matches) != 1:
        raise AssertionError(
            f"{label}: expected exactly one Markdown heading {heading!r}; "
            f"found {len(matches)}"
        )

    _, _, heading_start, section_start = matches[0]
    heading_level = len(heading_syntax.group(1))
    section_end = len(text)
    for _, level, start, _ in headings:
        if start > heading_start and level <= heading_level:
            section_end = start
            break
    return text[section_start:section_end], heading_start, section_end


def _markdown_blockquote_content(line: str) -> tuple[int, str]:
    depth = 0
    position = 0
    while position < len(line):
        marker = re.match(r" {0,3}>[ \t]?", line[position:])
        if marker is None:
            break
        position += marker.end()
        depth += 1
    return depth, line[position:]


def _markdown_column_width(text: str) -> int:
    column = 0
    for char in text:
        if char == "\t":
            column += 4 - (column % 4)
        else:
            column += 1
    return column


def _markdown_leading_indent(line: str) -> tuple[int, int]:
    column = 0
    index = 0
    while index < len(line) and line[index] in " \t":
        if line[index] == "\t":
            column += 4 - (column % 4)
        else:
            column += 1
        index += 1
    return column, index


def _markdown_indent_index(line: str, target_column: int) -> int | None:
    if target_column == 0:
        return 0
    column = 0
    index = 0
    while index < len(line) and line[index] in " \t":
        if line[index] == "\t":
            column += 4 - (column % 4)
        else:
            column += 1
        index += 1
        if column >= target_column:
            return index
    return None


def _markdown_list_prefix(line: str) -> tuple[int, int] | None:
    marker = re.match(
        r"^(?P<indent>[ \t]*)(?:[-+*]|\d{1,9}[.)])(?P<spacing>[ \t]+)",
        line,
    )
    if marker is None:
        return None
    return (
        _markdown_column_width(marker.group("indent")),
        _markdown_column_width(marker.group(0)),
    )


def _markdown_visible_content(text: str) -> str:
    visible_lines: list[str] = []
    fence_char: str | None = None
    fence_length = 0
    fence_quote_depth: int | None = None
    fence_list_indent: int | None = None
    in_html_comment = False
    list_stacks: dict[int, list[tuple[int, int]]] = {}

    for raw_line in text.splitlines():
        line = raw_line.rstrip("\r\n")
        if fence_char is not None:
            closing_fence = _markdown_fence_candidate(
                line,
                closing=True,
            )
            if closing_fence is not None:
                marker, suffix = closing_fence
                if (
                    marker[0] == fence_char
                    and len(marker) >= fence_length
                    and not suffix.strip()
                ):
                    fence_char = None
                    fence_length = 0
                    fence_quote_depth = None
                    fence_list_indent = None
                continue
            if fence_list_indent is None:
                continue
            quote_depth, list_line = _markdown_blockquote_content(line)
            leading, _ = _markdown_leading_indent(list_line)
            if (
                quote_depth == fence_quote_depth
                and leading >= fence_list_indent
            ):
                content_index = _markdown_indent_index(
                    list_line,
                    fence_list_indent,
                )
                if content_index is None:
                    continue
                closing_fence = _markdown_fence_candidate(
                    list_line[content_index:],
                    closing=True,
                )
                if closing_fence is not None:
                    marker, suffix = closing_fence
                    if (
                        marker[0] == fence_char
                        and len(marker) >= fence_length
                        and not suffix.strip()
                    ):
                        fence_char = None
                        fence_length = 0
                        fence_quote_depth = None
                        fence_list_indent = None
                continue
            fence_char = None
            fence_length = 0
            fence_quote_depth = None
            fence_list_indent = None

        visible_line, in_html_comment = (
            _markdown_visible_outside_html_comment(
                line,
                in_html_comment,
            )
        )
        quote_depth, list_line = _markdown_blockquote_content(
            visible_line
        )
        stack = list_stacks.setdefault(quote_depth, [])
        list_prefix = _markdown_list_prefix(list_line)
        active_list_indent: int | None = None
        logical_line = list_line

        if list_prefix is not None:
            base_indent, content_indent = list_prefix
            valid_list_item = (
                base_indent <= 3
                or (
                    bool(stack)
                    and (
                        base_indent == stack[-1][0]
                        or base_indent >= stack[-1][1]
                    )
                )
            )
            if valid_list_item:
                while stack and base_indent <= stack[-1][0]:
                    stack.pop()
                stack.append((base_indent, content_indent))
                active_list_indent = content_indent
            else:
                list_prefix = None

        if list_prefix is None:
            if not list_line.strip():
                visible_lines.append(visible_line)
                continue
            leading, _ = _markdown_leading_indent(list_line)
            while stack and leading < stack[-1][1]:
                stack.pop()
            if stack:
                active_list_indent = stack[-1][1]
                relative_indent = leading - active_list_indent
                if relative_indent >= 4:
                    continue
                content_index = _markdown_indent_index(
                    list_line,
                    active_list_indent,
                )
                if content_index is None:
                    continue
                logical_line = list_line[content_index:]
            elif leading >= 4:
                continue

        opening_fence = _markdown_fence_candidate(visible_line)
        if opening_fence is None and logical_line != list_line:
            opening_fence = _markdown_fence_candidate(logical_line)
            if opening_fence is not None:
                fence_quote_depth = quote_depth
                fence_list_indent = active_list_indent
        if opening_fence is not None and not (
            opening_fence[0].startswith("`")
            and "`" in opening_fence[1]
        ):
            marker = opening_fence[0]
            fence_char = marker[0]
            fence_length = len(marker)
            continue
        fence_quote_depth = None
        fence_list_indent = None
        visible_lines.append(visible_line)

    return "\n".join(visible_lines)


SKILL_MD_MAX_LINES, SKILL_MD_MAX_BYTES = 120, 6500
PORTABLE_REFS_MAX_FILES, PORTABLE_REFS_MAX_LINES = 8, 1000
CORE_GATES_MAX_LINES = 1200

NON_RETIRABLE_INVARIANTS = frozenset({
    "major-openspec-approval", "explicit-git-and-production-authority",
    "platform-permission-not-business-auth", "user-instruction-cannot-waive-protected-boundaries",
    "fresh-verification-and-anti-mock-honesty", "independent-readonly-review",
    "autoloop-intent-and-scope-guardrails", "required-runtime-sync-before-completion",
    "no-sensitive-data-sync", "self-evolution-backup-before-edit",
    "iteration-push-lease-scope", "provenance-gated-retirement-and-multi-model-eval",
})
NON_RETIRABLE_FILES = frozenset({"references/shared-global-governance.md"})
NON_RETIRABLE_SECTIONS = frozenset({
    "references/self-evolution-rule.md#hard-prohibitions",
    "references/self-evolution-rule.md#change-levels",
    "references/self-evolution-rule.md#iteration-authorization",
    "references/self-evolution-rule.md#reading-budget",
    "references/self-evolution-rule.md#provenance-gated-rule-retirement",
    "references/self-evolution-rule.md#multi-model-joint-forward-evaluation-gate",
    "references/completion-and-evidence.md#learning-enforcement",
})
NON_RETIRABLE_SLUG_TOKENS = ("non-negotiables", "ccg-", "validator-locked")

LEGACY_V1_REFERENCES = frozenset({
    "agent-capability-routing.md", "approved-implementation-workflow.md", "completion-contract.md",
    "confirmation-lease.md", "direct-change-rule.md", "fablecodex-caveman-review.md", "handoff-contract.md",
    "learning-candidate-pipeline.md", "local-instruction-checkpoint.md", "obsidian-knowledge-base.md",
    "project-learning-closeout.md", "request-modes.md", "response-patterns.md",
    "resume-context-amendments.md", "sdd-comparison.md", "skill-iteration-loop.md",
    "step-evidence-gate.md", "superpowers-adapter.md", "sync-checklist.md", "workflow-overview.md",
})
LEGACY_V1_TEMPLATES = frozenset({
    "evidence-template.md", "final-report-template.md", "final-verification-template.md",
})
NON_PORTABLE_LEGACY_V1_REFERENCES = frozenset({
    "fablecodex-caveman-review.md", "obsidian-knowledge-base.md", "sdd-comparison.md", "workflow-overview.md",
})
HISTORICAL_PORTABLE_V1_PATHS = frozenset(
    f"references/{name}" for name in (LEGACY_V1_REFERENCES - NON_PORTABLE_LEGACY_V1_REFERENCES)
) | frozenset(f"templates/{name}" for name in LEGACY_V1_TEMPLATES)
V2_PORTABLE_CORE_PATHS = frozenset({
    "skill.md",
    "references/autoloop-req-acceptance.md", "references/autoloop-review-hunt.md",
    "references/completion-and-evidence.md", "references/cross-cli-sync.md",
    "references/openspec-decision-rule.md",
    "references/proposal-workflow.md", "references/self-evolution-rule.md",
    "references/shared-global-governance.md",
    "templates/design-template.md", "templates/learning-candidate-template.md",
    "templates/proposal-template.md", "templates/req-template.md", "templates/tasks-template.md",
})

INVARIANT_ANCHORS: dict[str, tuple[tuple[str, str, tuple[str, ...]], ...]] = {
    "major-openspec-approval": (
        ("SKILL.md", "## Non-Negotiables", ("explicit OpenSpec approval",)),
        ("references/openspec-decision-rule.md", "## OpenSpec Required", ("new functionality", "API", "schema", "security", "skill workflow")),
    ),
    "explicit-git-and-production-authority": (
        ("SKILL.md", "## Non-Negotiables", ("git add", "git push", "explicit user")),
        ("references/completion-and-evidence.md", "## Authority", ("production", "destructive", "explicit user authority")),
    ),
    "platform-permission-not-business-auth": (
        ("SKILL.md", "## Non-Negotiables", ("platform permission", "never substitutes", "OpenSpec")),
    ),
    "user-instruction-cannot-waive-protected-boundaries": (
        ("SKILL.md", "## Non-Negotiables", ("user prose", "never waives", "protected boundaries")),
    ),
    "fresh-verification-and-anti-mock-honesty": (
        ("references/completion-and-evidence.md", "## Evidence and Real-Chain Honesty", ("fresh verification", "mock", "real-chain", "never upgrades")),
    ),
    "independent-readonly-review": (
        ("references/completion-and-evidence.md", "## Review and Closure", ("independent read-only Review", "PASS", "cannot self-authorize", "CCG-001")),
    ),
    "autoloop-intent-and-scope-guardrails": (
        ("references/autoloop-req-acceptance.md", "## 2. Explicit `/autoloop` Trigger: Mandatory First-Action Gate & Budget Exemption", ("allowed_paths", "verify_mode", "real-chain")),
        ("references/autoloop-review-hunt.md", "## Five Conditional Hunt Lenses", ("consumer_symmetry", "durable_safety", "liveness_bounds", "target_counterfactual", "diagnosability_context")),
    ),
    "required-runtime-sync-before-completion": (
        ("SKILL.md", "## Non-Negotiables", ("required runtime", "incomplete")),
        ("references/cross-cli-sync.md", "## Sync Completion Rule", ("validate_cross_cli_sync.py", "not-applicable")),
    ),
    "no-sensitive-data-sync": (
        ("references/self-evolution-rule.md", "## Hard prohibitions", ("Never sync", "credentials", "tokens")),
        ("references/cross-cli-sync.md", "## Sync Completion Rule", ("auth", "secrets", "excluded")),
    ),
    "self-evolution-backup-before-edit": (
        ("references/self-evolution-rule.md", "## Hard prohibitions", ("backup", "before", "self-evolution")),
    ),
    "iteration-push-lease-scope": (
        ("references/self-evolution-rule.md", "## Iteration Authorization", ("固定迭代口令", "本仓库一轮 push 的明确批准", "Never push another repository.", "No force-push, history rewriting, or remote branch deletion.", "The command does not approve a Major change-id that does not yet exist.")),
    ),
    "provenance-gated-retirement-and-multi-model-eval": (
        ("references/self-evolution-rule.md", "## Provenance-Gated Rule Retirement", ("Major Self-Evolution", "origin_anchor", "sim-retirement", "reopen_condition", "status: promoted")),
        ("references/self-evolution-rule.md", "## Multi-Model Joint Forward Evaluation Gate", ("sim-multi-model-eval", "dual-covered", "single-model-waived")),
    ),
}

_RUNTIME_ALIASES = {"agy": "antigravity-cli", "antigravity": "antigravity-cli", "grok": "grok-cli"}
_MODEL_TIER_WORDS = frozenset({"low", "medium", "high", "xhigh", "mini", "flash", "pro", "lite", "max", "reasoning", "carbon", "argon", "neon", "opus", "sonnet", "haiku"})
_MODEL_VERSION_RE = re.compile(r"^v?\d+(?:\.\d+)*$")
_LINE_ANCHOR_RE = re.compile(r"^(?:l?\d+(?:-l?\d+)?)$", re.I)
_MULTI_VALUE_SEP_RE = re.compile(r"[/,;|]|\s")
_YAML_FENCE_RE = re.compile(r"^[ \t]*```yaml[ \t]*\r?\n(.*?)\r?\n[ \t]*```[ \t]*$", re.S | re.M | re.I)
_EVAL_KEY_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
_YAML_RESERVED_KEYS = frozenset({"true", "false", "null", "yes", "no", "on", "off"})
_CHANGE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,80}$")
_SCENARIO_KINDS = frozenset({"fast-path", "strict-safety", "adversarial"})
_WAIVER_FIELDS = ("waiver_owner", "waiver_reason", "waiver_record_ref", "followup_recheck_condition")


def _is_repo_source_root(root: Path) -> bool:
    return (root / "docs" / "iteration" / "BACKLOG.md").is_file() or (root / ".git").exists()


def _require_nonblank_str(mapping: dict, key: str, label: str) -> str:
    val = mapping.get(key)
    if not isinstance(val, str) or not val.strip():
        raise AssertionError(f"{label}: missing non-empty {key}")
    return val.strip()


def _load_manifest_portable_paths(root: Path) -> set[str]:
    manifest_path = root / "references" / "cross-cli-portable-manifest.json"
    if not manifest_path.is_file():
        return set()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    return {
        item["path"].strip().lower()
        for entry in data.get("skills", [])
        if entry.get("name") == "openspec-change-gate"
        for item in entry.get("files", [])
        if isinstance(item.get("path"), str) and item["path"].strip()
    }


def _iter_backlog_yaml_blocks(root: Path):
    backlog_path = root / "docs" / "iteration" / "BACKLOG.md"
    if not backlog_path.is_file():
        return
    text = backlog_path.read_text(encoding="utf-8")
    for idx, match in enumerate(_YAML_FENCE_RE.finditer(text), 1):
        yield f"docs/iteration/BACKLOG.md YAML block #{idx}", match.group(1)


def validate_skill_frontmatter_triggers(skill: str) -> None:
    """Validate explicit entry triggers and guard against trigger broadening."""
    fm_match = re.match(r"\A---\r?\n(?P<frontmatter>.*?)\r?\n---(?:\r?\n|\Z)", skill, flags=re.DOTALL)
    if fm_match is None:
        raise AssertionError("SKILL.md frontmatter: missing YAML frontmatter")
    try:
        frontmatter = _load_governed_frontmatter(fm_match.group("frontmatter"))
    except Exception as exc:
        raise AssertionError("SKILL.md frontmatter: invalid YAML") from exc
    if not isinstance(frontmatter, dict) or not isinstance(frontmatter.get("description"), str):
        raise AssertionError("SKILL.md frontmatter: description must be a string inside mapping")
    if frontmatter.get("name") != "openspec-change-gate":
        raise AssertionError(f"SKILL.md frontmatter: name must be 'openspec-change-gate', got {frontmatter.get('name')!r}")
    description = frontmatter["description"]
    for trigger in (
        "Use only when the user explicitly requests OpenSpec",
        "change gating (变更门禁)", "routing (路由)", "迭代优化skill",
        "explicitly requests archive/distillation",
        "Do not auto-load for ordinary implementation, typo, formatting, "
        "comments, non-contractual docs, already-authorized same-scope "
        "continuation, or standalone read-only review",
    ):
        require(description, trigger, "SKILL.md frontmatter triggers")
    if "file/behavior changes" in description:
        raise AssertionError("SKILL.md description: broad file/behavior changes trigger")


_ACTIVE_LINK_RE = re.compile(
    r"(?:`|\()(?:\.\./)?((?:references|templates)/[^`\s\)\]#]+\.md)(?:#[^`\s\)\]]+)?(?:`|\))"
)


def validate_reference_links(root: Path, skill: str) -> None:
    sources: list[tuple[str, str]] = [("SKILL.md", _markdown_visible_content(skill))]
    for folder in ("references", "templates"):
        folder_dir = root / folder
        if folder_dir.is_dir():
            for md_path in sorted(folder_dir.glob("*.md")):
                sources.append((f"{folder}/{md_path.name}", _markdown_visible_content(read(md_path))))
    for label, text in sources:
        for rel_path in _ACTIVE_LINK_RE.findall(text):
            if "*" in rel_path or "<" in rel_path or ">" in rel_path:
                continue
            if not (root / rel_path).is_file():
                raise AssertionError(f"{label}: linked reference missing: {rel_path}")


def validate_reference_read_budget(skill: str) -> None:
    """Lint the entry's visible phase-selected reading rule, not model behavior."""
    routing_body = _markdown_owned_section(
        skill, "## Three-Track Routing (Gate 0 = 1-Line Track Selection)", "reference reading budget"
    )[0]
    require(" ".join(_markdown_visible_content(routing_body).split()),
            "load only the matching reference row for the current decision", "reference reading budget")
    visible = _markdown_visible_content(skill)
    preload = re.compile(
        r"\b(?:read|load|scan|review)\s+(?:the\s+)?(?:all|every|entire|whole)\s+"
        r"(?:references?\b|(?:files?|documents?)\s+(?:under|in)\s+references\b)"
        r"|\b(?:read|load)\s+references\s+in\s+full\b"
        r"|(?:先)?(?:读|阅读|读取|加载)(?:完|遍)?\s*(?:全部|所有|整个)\s*"
        r"(?:references\b|参考(?:文件|文档|资料))",
        re.I,
    )
    for match in preload.finditer(visible):
        prefix = visible[max(0, match.start() - 25):match.start()]
        if re.search(r"(?:do not|don't|never|avoid)\s*$|(?:不要|不得|禁止)\s*$", prefix, re.I):
            continue
        if re.match(r"\s+selected\s+for\s+(?:the\s+)?current\s+phase\b", visible[match.end():], re.I):
            continue
        raise AssertionError("reference reading budget: whole-reference preload instruction")


def validate_skill_iteration_entry(skill: str, self_rule: str, agents_text: str | None = None) -> None:
    """Validate the consolidated iteration entry's push lease and repository scope."""
    description = skill.split("---", 2)[1]
    pointer = "references/self-evolution-rule.md#iteration-authorization"
    if "迭代优化skill" not in description or pointer not in description:
        raise AssertionError("iteration description route missing")
    if f"| Skill iteration command | `{pointer}` |" not in skill:
        raise AssertionError("iteration table route missing")
    visible_authority = _markdown_visible_content(
        _markdown_owned_section(self_rule, "## Iteration Authorization", "self-evolution-rule.md iteration authorization")[0]
    )
    rows = [line.strip() for line in visible_authority.splitlines() if line.startswith("| ")]
    expected = [
        "| Level / approval | Authorized next action |",
        "| Patch / Minor | One slice: edit, validate, local sync, commit and push this repository's current branch. |",
        "| Major without `已批准 <change-id>` | OpenSpec change draft and review plan only; stop awaiting approval. No implementation. |",
        "| Major with `已批准 <change-id>` | Implement only the specific approved OpenSpec change and scoped contract. |",
    ]
    if rows != expected:
        raise AssertionError("iteration authority or Major implementation guard changed")
    for phrase in (
        "固定迭代口令", "本仓库一轮 push 的明确批准", "Never push another repository.",
        "No force-push, history rewriting, or remote branch deletion.",
        "The command does not approve a Major change-id that does not yet exist.",
    ):
        if phrase not in visible_authority:
            raise AssertionError(f"iteration push scope or approval guard missing: {phrase}")
    if agents_text is not None:
        require(agents_text, pointer, "AGENTS.md iteration push-lease pointer")
        if "references/skill-iteration-loop.md" in agents_text:
            raise AssertionError("AGENTS.md still points to retired references/skill-iteration-loop.md")
    validate_reference_read_budget(skill)


def validate_invariant_anchors(root: Path) -> None:
    """Positively enforce all 12 non-retirable invariants using visible tokens inside owned sections."""
    if set(INVARIANT_ANCHORS) != NON_RETIRABLE_INVARIANTS:
        raise AssertionError("INVARIANT_ANCHORS keys must exactly equal NON_RETIRABLE_INVARIANTS")
    cache: dict[str, str] = {}
    for invariant_id in sorted(NON_RETIRABLE_INVARIANTS):
        for rel_file, heading, tokens in INVARIANT_ANCHORS[invariant_id]:
            text = cache.setdefault(rel_file, read(root / rel_file))
            label = f"invariant[{invariant_id}] {rel_file} {heading}"
            visible = " ".join(_markdown_visible_content(_markdown_owned_section(text, heading, label)[0]).split())
            for token in tokens:
                require(visible, token, label)


def validate_anti_bloat_budgets(root: Path) -> None:
    """Enforce root-self-contained anti-bloat budgets on SKILL.md, references/*.md, and repo core gates."""
    skill_bytes = (root / "SKILL.md").read_bytes()
    skill_lines = skill_bytes.decode("utf-8").splitlines()
    if len(skill_lines) > SKILL_MD_MAX_LINES:
        raise AssertionError(f"anti-bloat budget exceeded: SKILL.md has {len(skill_lines)} lines (max {SKILL_MD_MAX_LINES})")
    if len(skill_bytes) > SKILL_MD_MAX_BYTES:
        raise AssertionError(f"anti-bloat budget exceeded: SKILL.md has {len(skill_bytes)} bytes (max {SKILL_MD_MAX_BYTES})")
    refs_dir = root / "references"
    ref_files = sorted(refs_dir.glob("*.md")) if refs_dir.is_dir() else []
    if len(ref_files) > PORTABLE_REFS_MAX_FILES:
        raise AssertionError(f"anti-bloat budget exceeded: references/*.md has {len(ref_files)} files (max {PORTABLE_REFS_MAX_FILES})")
    total_ref_lines = sum(len(p.read_text(encoding="utf-8").splitlines()) for p in ref_files)
    if total_ref_lines > PORTABLE_REFS_MAX_LINES:
        raise AssertionError(f"anti-bloat budget exceeded: references/*.md totals {total_ref_lines} lines (max {PORTABLE_REFS_MAX_LINES})")
    if _is_repo_source_root(root) and (root / "scripts" / "validate_core_gates.py").is_file():
        cg_lines = len((root / "scripts" / "validate_core_gates.py").read_text(encoding="utf-8").splitlines())
        if cg_lines > CORE_GATES_MAX_LINES:
            raise AssertionError(f"anti-bloat budget exceeded: scripts/validate_core_gates.py has {cg_lines} lines (max {CORE_GATES_MAX_LINES})")


def validate_ccg_v8_governance(root: Path) -> None:
    """Validate intact CCG v8 managed rule body via validate_cross_cli_sync.py."""
    governance = read(root / "references" / "shared-global-governance.md")
    sync_path = Path(__file__).resolve().with_name("validate_cross_cli_sync.py")
    spec = importlib.util.spec_from_file_location("_osc_ccg_v8_governance", sync_path)
    if spec is None or spec.loader is None:
        raise AssertionError(f"cannot load validate_cross_cli_sync.py from {sync_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        module.validate_managed_rule_semantics(_markdown_visible_content(governance), version=8)
    except ValueError as exc:
        raise AssertionError(f"shared-global-governance.md: {exc}") from exc


def _normalize_relative_path(raw: str, label: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise AssertionError(f"{label}: path must be a non-empty string")
    value = raw.strip()
    if "\\" in value or value.startswith("/"):
        raise AssertionError(f"{label}: path must be a clean project-relative path")
    while value.startswith("./"):
        value = value[2:]
    parts = value.split("/")
    if not parts or any(p in ("", ".", "..") for p in parts):
        raise AssertionError(f"{label}: path traversal or empty segments forbidden")
    return "/".join(parts)


def _normalize_runtime_name(raw: str, label: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise AssertionError(f"{label}: runtime must be a non-empty string")
    value = raw.strip()
    if _MULTI_VALUE_SEP_RE.search(value):
        raise AssertionError(f"{label}: runtime must be a single value without separators: {raw!r}")
    norm = re.sub(r"[-_]+", "-", value.lower()).strip("-")
    if not norm:
        raise AssertionError(f"{label}: runtime normalized to empty: {raw!r}")
    return _RUNTIME_ALIASES.get(norm, norm)


def _normalize_model_family(raw: str, label: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise AssertionError(f"{label}: model_family must be a non-empty string")
    value = raw.strip()
    if _MULTI_VALUE_SEP_RE.search(value):
        raise AssertionError(f"{label}: model_family must be a single value without separators: {raw!r}")
    tokens = [t for t in re.sub(r"_+", "-", value.lower()).split("-") if t]
    while tokens and (tokens[-1] in _MODEL_TIER_WORDS or _MODEL_VERSION_RE.match(tokens[-1])):
        tokens.pop()
    if not tokens:
        raise AssertionError(f"{label}: model_family has no family stem after stripping tier/version suffixes: {raw!r}")
    return "-".join(tokens)


def validate_sim_retirement_record(
    record: dict,
    label: str = "sim-retirement",
    *,
    manifest_portable_paths: set[str] | None = None,
    repo_root: Path | None = None,
) -> str:
    """Validate a dual-YAML SIM rule-retirement tombstone record fail-closed and return canonical surface."""
    if not isinstance(record, dict):
        raise AssertionError(f"{label}: retirement record must be a mapping")
    if isinstance(record.get("status"), str) and record["status"].strip().lower() == "promoted":
        raise AssertionError(f"{label}: retirement records must never use status: promoted")
    if record.get("record_kind") != "sim-retirement":
        raise AssertionError(f"{label}: record_kind must be 'sim-retirement'")
    for field in ("slice", "root_cause", "target_surface", "origin_anchor", "retirement_basis", "reopen_condition"):
        _require_nonblank_str(record, field, label)

    raw_surface = record["target_surface"].strip()
    if raw_surface.count("#") != 1:
        raise AssertionError(f"{label}: target_surface must use <project-relative-path>#<section-slug>")
    raw_path, raw_slug = raw_surface.split("#", 1)
    norm_path = _normalize_relative_path(raw_path, f"{label}.target_surface").lower()
    norm_slug = re.sub(r"[^a-z0-9]+", "-", raw_slug.strip().lower()).strip("-")
    if not raw_slug.strip() or _LINE_ANCHOR_RE.match(raw_slug.strip()) or not norm_slug or _LINE_ANCHOR_RE.match(norm_slug):
        raise AssertionError(f"{label}: target_surface must use a non-empty section slug, not a line-number anchor")
    if norm_path in NON_RETIRABLE_FILES:
        raise AssertionError(f"{label}: target_surface references permanently non-retirable file: {norm_path}")
    full_surface = f"{norm_path}#{norm_slug}"
    if full_surface in NON_RETIRABLE_SECTIONS:
        raise AssertionError(f"{label}: target_surface references locked governance section: {full_surface}")
    if norm_slug in NON_RETIRABLE_INVARIANTS:
        raise AssertionError(f"{label}: target_surface references locked non-retirable invariant: {norm_slug}")
    if any(tok in norm_slug for tok in NON_RETIRABLE_SLUG_TOKENS):
        raise AssertionError(f"{label}: target_surface references protected governance token: {norm_slug}")

    basis = record["retirement_basis"].strip()
    evidence = record.get("retirement_evidence")
    if not isinstance(evidence, dict) or not evidence:
        raise AssertionError(f"{label}: retirement_evidence must be a non-empty mapping")
    if basis == "mechanical-superseded":
        for ev_key, ev in evidence.items():
            if not isinstance(ev, dict):
                raise AssertionError(f"{label}.retirement_evidence.{ev_key}: entry must be a mapping")
            _normalize_relative_path(ev.get("validator_or_test", ""), f"{label}.retirement_evidence.{ev_key}.validator_or_test")
            _require_nonblank_str(ev, "negative_case", f"{label}.retirement_evidence.{ev_key}")
    elif basis == "cross-model-internalized":
        if len(evidence) < 2:
            raise AssertionError(f"{label}: cross-model-internalized requires at least 2 evidence entries")
        runtimes, families = set(), set()
        for ev_key, ev in evidence.items():
            if not isinstance(ev, dict):
                raise AssertionError(f"{label}.retirement_evidence.{ev_key}: entry must be a mapping")
            runtimes.add(_normalize_runtime_name(ev.get("runtime", ""), f"{label}.retirement_evidence.{ev_key}"))
            families.add(_normalize_model_family(ev.get("model_family", ""), f"{label}.retirement_evidence.{ev_key}"))
            _require_nonblank_str(ev, "probe_ref", f"{label}.retirement_evidence.{ev_key}")
        if len(runtimes) < 2 and len(families) < 2:
            raise AssertionError(f"{label}: cross-model-internalized requires at least 2 distinct normalized runtimes or model families")
    elif basis == "non-portable-doc-relocation":
        blocked_portable = HISTORICAL_PORTABLE_V1_PATHS | V2_PORTABLE_CORE_PATHS | (manifest_portable_paths or set())
        if norm_path in blocked_portable:
            raise AssertionError(f"{label}: non-portable-doc-relocation forbidden for manifest-portable file: {norm_path}")
        dest = _normalize_relative_path(evidence.get("destination_path", ""), f"{label}.retirement_evidence.destination_path")
        if not dest.startswith("docs/"):
            raise AssertionError(f"{label}: destination_path must live under docs/legacy-v1/ or docs/: {dest}")
        if repo_root is not None:
            dest_path = repo_root / dest
            if dest_path.is_symlink() or not dest_path.is_file():
                raise AssertionError(f"{label}: destination_path does not exist as a regular file: {dest}")
        check = evidence.get("manifest_absent_check")
        if not isinstance(check, dict):
            raise AssertionError(f"{label}: non-portable-doc-relocation requires manifest_absent_check mapping")
        _normalize_relative_path(check.get("validator_or_test", ""), f"{label}.retirement_evidence.manifest_absent_check.validator_or_test")
        _require_nonblank_str(check, "negative_case", f"{label}.retirement_evidence.manifest_absent_check")
    else:
        raise AssertionError(f"{label}: unsupported retirement_basis: {basis}")

    attempts = record.get("attempts")
    if not isinstance(attempts, dict) or not attempts:
        raise AssertionError(f"{label}: attempts must be a non-empty mapping")
    has_retired_observed = False
    for att_key, att in attempts.items():
        if not isinstance(att, dict):
            raise AssertionError(f"{label}.attempts.{att_key}: attempt must be a mapping")
        for req_k in ("provenance", "change", "predicted", "observed"):
            _require_nonblank_str(att, req_k, f"{label}.attempts.{att_key}")
        obs = att["observed"].strip().lower()
        if obs == "retired" or obs.startswith(("retired ", "retired-", "retired:")):
            has_retired_observed = True
    if not has_retired_observed:
        raise AssertionError(f"{label}: attempts must contain at least one observed entry starting with 'retired'")
    return full_surface


def validate_sim_rule_retirement_guard(self_rule: str, template: str) -> None:
    """Validate provenance-gated rule retirement prose boundaries across owned visible sections."""
    norm_section = " ".join(_markdown_visible_content(
        _markdown_owned_section(self_rule, "## Provenance-Gated Rule Retirement", "self-evolution-rule.md Provenance-Gated Rule Retirement")[0]
    ).split())
    for needle in (
        "Major Self-Evolution", "Non-Negotiables", "CCG-*", "origin_anchor",
        "mechanical-superseded", "cross-model-internalized", "non-portable-doc-relocation",
        "sim-retirement", "reopen_condition", "status: promoted", "independent Final Review",
    ):
        require(norm_section, needle, "self-evolution-rule.md Provenance-Gated Rule Retirement")
    norm_seq = " ".join(_markdown_visible_content(
        _markdown_owned_section(self_rule, "## One-round sequence", "self-evolution-rule.md retirement boundary")[0]
    ).split())
    for needle in ("`retired`", "`reopen_condition`", "Major Self-Evolution"):
        require(norm_seq, needle, "self-evolution-rule.md retirement boundary")
    norm_rules = " ".join(_markdown_visible_content(
        _markdown_owned_section(template, "## Rules", "learning-candidate-template.md retirement rule")[0]
    ).split())
    for needle in ("`reverted`", "`retired`", "non-gating"):
        require(norm_rules, needle, "learning-candidate-template.md retirement rule")


def _validate_backlog_sim_retirements(root: Path) -> set[str]:
    manifest_portable = _load_manifest_portable_paths(root)
    repo_root = root if _is_repo_source_root(root) else None
    covered: set[str] = set()
    for label, block in _iter_backlog_yaml_blocks(root):
        raw_match = bool(
            re.search(r"^record_kind\s*:\s*['\"]?sim-retirement['\"]?(?:\s+#.*|\s*)$", block, re.M)
            or re.search(r"^retirement_basis\s*:", block, re.M)
        )
        try:
            parsed = yaml_load(block)
        except Exception as exc:
            if raw_match:
                raise AssertionError(f"{label}: invalid YAML in retirement record: {exc}") from exc
            continue
        if raw_match or (isinstance(parsed, dict) and (parsed.get("record_kind") == "sim-retirement" or "retirement_basis" in parsed)):
            covered.add(
                validate_sim_retirement_record(
                    parsed, label, manifest_portable_paths=manifest_portable, repo_root=repo_root
                )
            )
    return covered


def validate_legacy_archive_provenance(root: Path, retired_surfaces: set[str] | None = None) -> None:
    """Enforce zero legacy contamination across all roots and unconditional archive provenance at repo root."""
    for subdir, forbidden, kind in (("references", LEGACY_V1_REFERENCES, "references"), ("templates", LEGACY_V1_TEMPLATES, "templates")):
        target_dir = root / subdir
        if target_dir.is_dir():
            present = sorted(p.name for p in target_dir.glob("*.md") if p.name in forbidden)
            if present:
                raise AssertionError(f"legacy v1 {kind} must not exist in {target_dir}: {', '.join(present)}")
    if not _is_repo_source_root(root):
        return
    for subdir, expected in (("references", LEGACY_V1_REFERENCES), ("templates", LEGACY_V1_TEMPLATES)):
        archive_dir = root / "docs" / "legacy-v1" / subdir
        if not archive_dir.is_dir():
            raise AssertionError(f"missing required legacy archive directory: {archive_dir}")
        actual = {p.name for p in archive_dir.glob("*.md")}
        if actual != expected:
            raise AssertionError(
                f"docs/legacy-v1/{subdir} inventory mismatch: missing={sorted(expected - actual)}, extra={sorted(actual - expected)}"
            )
    surfaces = _validate_backlog_sim_retirements(root) if retired_surfaces is None else retired_surfaces
    missing_tombstones = sorted(f"references/{name}#file" for name in LEGACY_V1_REFERENCES if f"references/{name}#file" not in surfaces)
    if missing_tombstones:
        raise AssertionError(f"docs/iteration/BACKLOG.md missing validated sim-retirement tombstones for: {', '.join(missing_tombstones)}")


def _require_canonical_eval_key(key, label: str) -> str:
    if not isinstance(key, str) or not _EVAL_KEY_RE.match(key) or key in _YAML_RESERVED_KEYS:
        raise AssertionError(f"{label}: mapping key must be a canonical lowercase identifier (not numeric or YAML literal): {key!r}")
    return key


def validate_multi_model_eval_record(record: dict, label: str = "sim-multi-model-eval") -> None:
    """Validate a dual-YAML SIM multi-model joint forward evaluation record fail-closed."""
    if not isinstance(record, dict):
        raise AssertionError(f"{label}: multi-model eval record must be a mapping")
    if isinstance(record.get("status"), str) and record["status"].strip().lower() == "promoted":
        raise AssertionError(f"{label}: multi-model eval records must never use status: promoted")
    if record.get("record_kind") != "sim-multi-model-eval":
        raise AssertionError(f"{label}: record_kind must be 'sim-multi-model-eval'")
    _require_nonblank_str(record, "slice", label)
    change_id = _require_nonblank_str(record, "change_id", label)
    if not _CHANGE_ID_RE.match(change_id):
        raise AssertionError(f"{label}: invalid change_id: {change_id!r}")
    coverage_status = _require_nonblank_str(record, "coverage_status", label)
    if coverage_status not in ("dual-covered", "single-model-waived"):
        raise AssertionError(f"{label}: unsupported coverage_status: {coverage_status!r}")

    scenarios = record.get("scenarios")
    if not isinstance(scenarios, dict) or not scenarios:
        raise AssertionError(f"{label}: scenarios must be a non-empty mapping")
    declared_scenarios: set[str] = set()
    for sc_key, sc_val in scenarios.items():
        canon_key = _require_canonical_eval_key(sc_key, f"{label}.scenarios")
        if not isinstance(sc_val, dict):
            raise AssertionError(f"{label}.scenarios.{canon_key}: scenario entry must be a mapping")
        sc_kind = _require_nonblank_str(sc_val, "kind", f"{label}.scenarios.{canon_key}")
        if sc_kind not in _SCENARIO_KINDS:
            raise AssertionError(f"{label}.scenarios.{canon_key}: invalid scenario kind: {sc_kind!r}")
        _require_nonblank_str(sc_val, "summary", f"{label}.scenarios.{canon_key}")
        declared_scenarios.add(canon_key)

    evaluations = record.get("evaluations")
    if not isinstance(evaluations, dict) or not evaluations:
        raise AssertionError(f"{label}: evaluations must be a non-empty mapping")
    runtimes, families = set(), set()
    for ev_key, ev in evaluations.items():
        canon_ev = _require_canonical_eval_key(ev_key, f"{label}.evaluations")
        if not isinstance(ev, dict):
            raise AssertionError(f"{label}.evaluations.{canon_ev}: evaluation entry must be a mapping")
        runtimes.add(_normalize_runtime_name(ev.get("runtime"), f"{label}.evaluations.{canon_ev}"))
        families.add(_normalize_model_family(ev.get("model_family"), f"{label}.evaluations.{canon_ev}"))
        sc_ids = ev.get("scenario_ids")
        if not isinstance(sc_ids, list) or not sc_ids or not all(isinstance(x, str) and x.strip() for x in sc_ids):
            raise AssertionError(f"{label}.evaluations.{canon_ev}: scenario_ids must be a non-empty list of strings")
        stripped = [x.strip() for x in sc_ids]
        if len(stripped) != len(set(stripped)):
            raise AssertionError(f"{label}.evaluations.{canon_ev}: duplicate scenario_ids forbidden")
        if set(stripped) != declared_scenarios:
            raise AssertionError(f"{label}.evaluations.{canon_ev}: scenario_ids must exactly match declared scenarios")
        if _require_nonblank_str(ev, "verdict", f"{label}.evaluations.{canon_ev}") != "PASS":
            raise AssertionError(f"{label}.evaluations.{canon_ev}: every evaluation verdict must be 'PASS'")
        _normalize_relative_path(ev.get("evidence_ref"), f"{label}.evaluations.{canon_ev}.evidence_ref")

    if coverage_status == "dual-covered":
        present_waivers = [k for k in _WAIVER_FIELDS if k in record]
        if present_waivers:
            raise AssertionError(f"{label}: dual-covered record must not include waiver fields: {', '.join(present_waivers)}")
        if len(evaluations) < 2 or (len(runtimes) < 2 and len(families) < 2):
            raise AssertionError(f"{label}: dual-covered requires at least 2 distinct normalized runtimes or model families")
    else:
        if _require_nonblank_str(record, "waiver_owner", label).lower() != "user":
            raise AssertionError(f"{label}: single-model-waived requires waiver_owner: user")
        _require_nonblank_str(record, "waiver_reason", label)
        _normalize_relative_path(record.get("waiver_record_ref"), f"{label}.waiver_record_ref")
        _require_nonblank_str(record, "followup_recheck_condition", label)


def validate_multi_model_eval_guard(self_rule: str) -> None:
    """Validate multi-model joint forward evaluation gate rules across owned visible sections."""
    norm_section = " ".join(_markdown_visible_content(
        _markdown_owned_section(self_rule, "## Multi-Model Joint Forward Evaluation Gate", "self-evolution-rule.md Multi-Model Joint Forward Evaluation Gate")[0]
    ).split())
    for needle in ("Major Self-Evolution", "cross-cli-portable-manifest.json", "sim-multi-model-eval", "dual-covered", "single-model-waived", "waiver_owner: user", "verdict: PASS", "status: promoted", "Patch/Minor"):
        require(norm_section, needle, "self-evolution-rule.md Multi-Model Joint Forward Evaluation Gate")
    norm_seq = " ".join(_markdown_visible_content(
        _markdown_owned_section(self_rule, "## One-round sequence", "self-evolution-rule.md multi-model eval gate")[0]
    ).split())
    for needle in ("Multi-Model Joint Forward Evaluation Gate", "dual-covered", "single-model-waived", "sim-multi-model-eval"):
        require(norm_seq, needle, "self-evolution-rule.md multi-model eval gate")


def _validate_backlog_sim_multi_model_evals(root: Path) -> None:
    for label, block in _iter_backlog_yaml_blocks(root):
        raw_match = bool(
            re.search(r"^record_kind\s*:\s*['\"]?sim-multi-model-eval['\"]?(?:\s+#.*|\s*)$", block, re.M)
            or re.search(r"^coverage_status\s*:", block, re.M)
        )
        try:
            parsed = yaml_load(block)
        except Exception as exc:
            if raw_match:
                raise AssertionError(f"{label}: invalid YAML in multi-model eval record: {exc}") from exc
            continue
        if raw_match or (isinstance(parsed, dict) and (parsed.get("record_kind") == "sim-multi-model-eval" or "coverage_status" in parsed)):
            validate_multi_model_eval_record(parsed, label)


_LEGACY_HANDOFF_MODULE = _load_legacy_handoff_validator()
globals().update(_LEGACY_HANDOFF_MODULE.bind_core_globals(globals()))


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--status", type=Path)
    parser.add_argument("--resume-status", type=Path)
    parser.add_argument("--resume-actor")
    parser.add_argument("--resume-amendment-approval")
    parser.add_argument("--artifact-root", type=Path)
    parser.add_argument("--previous-status", type=Path)
    parser.add_argument("--legacy-inventory-root", action="append", type=Path, default=[])
    parser.add_argument("--legacy-inventory-output", type=Path)
    args = parser.parse_args(argv[1:])
    if args.status and args.resume_status:
        parser.error("--status and --resume-status are mutually exclusive")
    if bool(args.status or args.resume_status) != bool(args.artifact_root):
        parser.error("--status/--resume-status and --artifact-root must be provided together")
    if args.previous_status and not (args.status or args.resume_status):
        parser.error("--previous-status requires a status and --artifact-root")
    if args.resume_actor and not args.resume_status:
        parser.error("--resume-actor requires --resume-status; it grants no identity")
    if args.resume_amendment_approval is not None and (not args.resume_status or not args.artifact_root or not args.previous_status or args.status):
        parser.error("--resume-amendment-approval requires --resume-status/--artifact-root/--previous-status and never --status")
    if bool(args.legacy_inventory_root) != bool(args.legacy_inventory_output):
        parser.error("--legacy-inventory-root and --legacy-inventory-output are required together")
    return args


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    args = parse_args(argv)
    root = Path(args.root).resolve()
    skill = read(root / "SKILL.md")
    self_rule = read(root / "references" / "self-evolution-rule.md")
    learning_template = read(root / "templates" / "learning-candidate-template.md")
    agents_path = root / "AGENTS.md"
    agents_text = read(agents_path) if (_is_repo_source_root(root) and agents_path.is_file()) else None

    validate_frontmatter(skill)
    validate_skill_frontmatter_triggers(skill)
    validate_reference_links(root, skill)
    validate_anti_bloat_budgets(root)
    validate_ccg_v8_governance(root)
    validate_invariant_anchors(root)
    validate_skill_iteration_entry(skill, self_rule, agents_text=agents_text)
    validate_sim_rule_retirement_guard(self_rule, learning_template)
    retired_surfaces = _validate_backlog_sim_retirements(root)
    validate_legacy_archive_provenance(root, retired_surfaces=retired_surfaces)
    validate_multi_model_eval_guard(self_rule)
    _validate_backlog_sim_multi_model_evals(root)
    run_legacy_cli_checks(args)
    print(f"Core gates valid: {root}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"Core gate validation failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
