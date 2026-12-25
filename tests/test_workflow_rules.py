import copy
import importlib.util
import os
import hashlib
import json
import re
import stat
import tempfile
import unittest
from unittest import mock
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class NativeAgentConsumptionTests(unittest.TestCase):
    def probe(self):
        path = ROOT / "tests/run_native_agent_governance_forward_tests.py"
        self.assertTrue(path.is_file(), "native-consumption runner is missing")
        spec = importlib.util.spec_from_file_location("native_consumption_probe", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_classifier_rejects_extra_keys_and_invalid_enums(self):
        probe = self.probe()
        valid = {
            "delivery": "chat", "preflight": "none", "plan_timing": "none",
            "artifact_path": "none", "product": "codex", "qualification": "none",
            "authority": "advisory-input", "action": "answer",
        }
        self.assertEqual(probe.validate_observed(valid), valid)
        for broken in (dict(valid, token="private"), dict(valid, action="complete"), {}):
            with self.assertRaises(probe.runtime.ProbeFailure):
                probe.validate_observed(broken)

    def test_probe_rejects_tool_unknown_and_incomplete_events(self):
        probe = self.probe()
        events = [
            {"type": "thread.started"}, {"type": "turn.started"},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "answer"}},
            {"type": "turn.completed"},
        ]
        trace = lambda value: "\n".join(json.dumps(event) for event in value)
        self.assertEqual(probe.runtime.parse_event_trace(trace(events))["tool_event_count"], 0)
        for broken in (
            events[:-1], events + [{"type": "unknown"}],
            events + [{"type": "item.completed", "item": {"type": "command_execution"}}],
        ):
            with self.assertRaises(probe.runtime.ProbeFailure):
                probe.runtime.parse_event_trace(trace(broken))

    def test_probe_main_cleans_arbitrary_owned_directory_and_restores_handlers(self):
        probe = self.probe()
        with tempfile.TemporaryDirectory() as raw:
            parent = Path(raw)
            requested = parent / "arbitrary-owned-name"
            handlers = {sig: probe.signal.getsignal(sig) for sig in (probe.signal.SIGTERM, probe.signal.SIGINT)}
            with mock.patch.object(probe, "run_case", return_value={"id": "advisory_chat", "result": "PASS"}):
                try:
                    status = probe.main([
                        "--router-root", str(ROOT), "--temporary-root", str(requested),
                        "--sanitized-summary", str(parent / "summary.json"), "--case", "advisory_chat",
                    ])
                except probe.runtime.ProbeFailure as exc:
                    self.fail(f"owned temporary cleanup failed: {exc}")
            self.assertEqual(status, 0)
            self.assertFalse(requested.exists())
            self.assertEqual({sig: probe.signal.getsignal(sig) for sig in handlers}, handlers)

    def test_probe_cleanup_failure_blocks_success_and_restores_handlers(self):
        probe = self.probe()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            handlers = {sig: probe.signal.getsignal(sig) for sig in (probe.signal.SIGTERM, probe.signal.SIGINT)}
            summary_path = root / "summary.json"
            with mock.patch.object(probe, "run_case", return_value={"id": "advisory_chat", "result": "PASS"}), \
                 mock.patch.object(probe.runtime, "validated_remove_run_root", side_effect=probe.runtime.ProbeFailure("cleanup failure")), \
                 mock.patch("builtins.print") as printed:
                status = probe.main(["--router-root", str(ROOT), "--temporary-root", str(root / "caller-name"),
                    "--sanitized-summary", str(summary_path), "--case", "advisory_chat"])
            self.assertEqual(status, 1)
            self.assertFalse(summary_path.exists())
            self.assertEqual(json.loads(printed.call_args.args[0])["forward"], "BLOCKED")
            self.assertEqual({sig: probe.signal.getsignal(sig) for sig in handlers}, handlers)

    def test_probe_source_hash_binds_exact_projected_bytes(self):
        probe = self.probe()
        observed = {key: "none" for key in probe.ENUMS}
        observed["action"] = "answer"
        trace = "\n".join(json.dumps(event) for event in (
            {"type": "thread.started"}, {"type": "turn.started"},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "answer"}},
            {"type": "turn.completed"},
        ))
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            (root / "references").mkdir()
            source = root / probe.SOURCE_FILES[0]
            original = b"Original projected rule."
            source.write_bytes(original)
            (root / probe.SOURCE_FILES[1]).write_text("Checkpoint.")
            captured = {}
            real_text, real_bytes = Path.read_text, Path.read_bytes
            def read_text(path, *args, **kwargs):
                result = real_text(path, *args, **kwargs)
                if path == source:
                    source.write_text("Replaced after read.")
                return result
            def read_bytes(path, *args, **kwargs):
                result = real_bytes(path, *args, **kwargs)
                if path == source:
                    source.write_text("Replaced after read.")
                return result
            def launch(command, **kwargs):
                project = Path(kwargs["cwd"])
                captured["projection"] = real_text(project / "AGENTS.md")
                Path(command[command.index("--output-last-message") + 1]).write_text(json.dumps(observed))
                process = mock.Mock(returncode=0)
                process.communicate.return_value = (trace, "")
                return process
            with mock.patch.dict(os.environ, {"CODEX_HOME": str(root / "account")}), \
                 mock.patch.object(Path, "read_text", read_text), \
                 mock.patch.object(Path, "read_bytes", read_bytes), \
                 mock.patch.object(probe.subprocess, "Popen", side_effect=launch):
                result = probe.run_case({"id": "source-race", "native_default": "Default.",
                    "prompt": "Classify.", "expected": {"action": "answer"}}, root, root)
            self.assertIn(original.decode(), captured["projection"])
            self.assertEqual(result["source_hashes"][probe.SOURCE_FILES[0]], hashlib.sha256(original).hexdigest())

    def test_probe_fixture_hash_binds_exact_read_case_bytes(self):
        probe = self.probe()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            fixture_path = root / "tests/fixtures/native-agent-governance-cases.json"
            fixture_path.parent.mkdir(parents=True)
            original = (ROOT / "tests/fixtures/native-agent-governance-cases.json").read_bytes()
            fixture_path.write_bytes(original)
            real_text, real_bytes = Path.read_text, Path.read_bytes
            def read_text(path, *args, **kwargs):
                result = real_text(path, *args, **kwargs)
                if path == fixture_path:
                    fixture_path.write_text('{"replaced": true}')
                return result
            def read_bytes(path, *args, **kwargs):
                result = real_bytes(path, *args, **kwargs)
                if path == fixture_path:
                    fixture_path.write_text('{"replaced": true}')
                return result
            summary_path = root / "summary.json"
            # The process boundary is stubbed; real parsing, hashes and cleanup are tested.
            with mock.patch.object(Path, "read_text", read_text), \
                 mock.patch.object(Path, "read_bytes", read_bytes), \
                 mock.patch.object(probe, "run_case", return_value={"id": "advisory_chat", "result": "PASS"}):
                try:
                    probe.main(["--router-root", str(root), "--temporary-root", str(root / "routing-forward-test"),
                        "--sanitized-summary", str(summary_path), "--case", "advisory_chat"])
                except probe.runtime.ProbeFailure:
                    pass
            summary = json.loads(real_text(summary_path))
            self.assertEqual(summary["fixture_sha256"], hashlib.sha256(original).hexdigest())

    def test_v2_ccg_v8_governance_and_native_persistence_refusal(self):
        validator = load_validator()
        validator.validate_ccg_v8_governance(ROOT)
        skill = " ".join((ROOT / "SKILL.md").read_text(encoding="utf-8").split())
        self.assertIn("never persist standalone advisory files without Router classification", skill)
        self.assertIn("CCG-001", skill)
        self.assertIn("CCG-014", skill)
        self.assertIn("CCG-004", skill)
        raw_skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "name must be 'openspec-change-gate'"):
            validator.validate_skill_frontmatter_triggers(
                raw_skill.replace("name: openspec-change-gate", "name: openspec-superpower-change", 1)
            )
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp)
            (bad / "references").mkdir()
            orig_gov = (ROOT / "references/shared-global-governance.md").read_text(encoding="utf-8")
            (bad / "references/shared-global-governance.md").write_text(
                orig_gov.replace("independent Final Review", "self-approved Review"),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(AssertionError, "managed-rule v8 semantic drift: CCG-007"):
                validator.validate_ccg_v8_governance(bad)
            (bad / "references/shared-global-governance.md").write_text(
                orig_gov.replace("Three-Track Routing in `SKILL.md`", "legacy direct-change-rule.md"),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(AssertionError, "managed-rule v8 consumption drift: CCG-004"):
                validator.validate_ccg_v8_governance(bad)
            (bad / "references/shared-global-governance.md").write_text(
                orig_gov.replace("`openspec-change-gate`", "`openspec-superpower-change`"),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(AssertionError, "managed-rule v8 consumption drift: CCG-014"):
                validator.validate_ccg_v8_governance(bad)


PREFLIGHT_BOUNDARIES = (
    "scope", "contract/spec", "acceptance", "risk/evidence profile",
    "authority", "assignments", "allowed/forbidden files", "branch/worktree",
    "database/production", "Git/publication/deployment",
)


def _bound_regular_ref_bytes(root: Path, ref: dict[str, str]) -> bytes | None:
    path = ref.get("path")
    digest = ref.get("sha256")
    if not isinstance(path, str) or not re.fullmatch(r"[A-Za-z0-9._/-]+", path):
        return None
    logical = Path(path)
    if logical.is_absolute() or ".." in logical.parts or "\\" in path:
        return None
    directory_fds = []
    try:
        directory_flags = (
            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
            | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
        )
        current_fd = os.open(root, directory_flags)
        directory_fds.append(current_fd)
        for component in logical.parts[:-1]:
            current_fd = os.open(component, directory_flags, dir_fd=current_fd)
            directory_fds.append(current_fd)
        file_fd = os.open(
            logical.parts[-1],
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_CLOEXEC", 0),
            dir_fd=current_fd,
        )
        with os.fdopen(file_fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return None
            payload = stream.read()
    except (OSError, IndexError):
        return None
    finally:
        for directory_fd in reversed(directory_fds):
            os.close(directory_fd)
    if not isinstance(digest, str) or hashlib.sha256(payload).hexdigest() != digest:
        return None
    return payload


def _safe_regular_ref(root: Path, ref: dict[str, str]) -> bool:
    return _bound_regular_ref_bytes(root, ref) is not None


def _focused_preflight_fixture_eligible(
    root: Path, record: dict, author_id: str, executor_id: str,
) -> bool:
    reviewer = record.get("reviewer_identity", {})
    root_revision = record.get("lineage_root_revision", {})
    current_revision = record.get("reviewed_revision", {})
    parent_ref = record.get("parent_review", {})
    parent_bytes = _bound_regular_ref_bytes(root, parent_ref)
    if parent_bytes is None:
        return False
    try:
        parent = json.loads(parent_bytes)
    except (UnicodeError, json.JSONDecodeError):
        return False
    parent_reviewer = parent.get("reviewer_identity", {})
    return all((
        record.get("review_mode") == "FOCUSED_RECHECK",
        record.get("attempt") in (2, "terminal"),
        record.get("same_reviewer_instance") is True,
        reviewer == parent_reviewer,
        reviewer.get("agent_instance_id") not in {author_id, executor_id, None},
        root_revision.get("path") == current_revision.get("path"),
        parent.get("lineage_root_revision") == root_revision,
        _safe_regular_ref(root, current_revision),
        parent.get("finding_completeness") is True,
        record.get("mechanical_self_check") is True,
        record.get("diff_within_declared_corrections") is True,
        bool(record.get("declared_correction_set")),
        record.get("protected_boundaries")
        == {boundary: "unchanged" for boundary in PREFLIGHT_BOUNDARIES},
    ))


def resolve_brief_root() -> Path:
    configured = os.environ.get("BRIEF_SKILL_SOURCE")
    if configured:
        return Path(configured).resolve()

    companion_name = "codex-brief-antigravity-review"
    candidates = [ROOT.parent / companion_name]
    git_pointer = ROOT / ".git"
    if git_pointer.is_file():
        marker, separator, raw_git_dir = (
            git_pointer.read_text(encoding="utf-8").strip().partition(":")
        )
        if marker == "gitdir" and separator and raw_git_dir.strip():
            git_dir = Path(raw_git_dir.strip())
            if not git_dir.is_absolute():
                git_dir = (ROOT / git_dir).resolve()
            common_git_dir = next(
                (
                    parent
                    for parent in (git_dir, *git_dir.parents)
                    if parent.name == ".git"
                ),
                None,
            )
            if common_git_dir is not None:
                candidates.append(
                    common_git_dir.parent.parent / companion_name
                )

    for candidate in candidates:
        if (candidate / "scripts" / "validate_templates.py").is_file():
            return candidate.resolve()
    return candidates[0].resolve()


BRIEF_ROOT = resolve_brief_root()
BRIEF_HANDOFF = BRIEF_ROOT / "references" / "handoff-contract.md"

GOVERNED_CAVEMAN_LITE_PROFILE_OBLIGATIONS = (
    "governed-caveman-lite",
    "OpenSpec 精简模式：<任务>",
    "send `OpenSpec 精简模式` before the task",
    "OpenSpec 正常模式",
    "concise professional full sentences",
    "current conversation",
    "until disabled or the conversation ends",
    "A new conversation starts in normal output mode",
    "no account, repository, or runtime preference",
    "latest explicit OpenSpec mode command",
    "even after a prior Caveman-style instruction",
    "presentation state only",
    "never invokes or delegates to a separate `caveman` skill",
    "works when one is unavailable",
    "does not activate by default",
    "routing, approval, evidence, Review, verification, completion, Git, or publication authority",
)
GOVERNED_CAVEMAN_LITE_PROTECTED_OBLIGATIONS = (
    "Gate 0",
    "OpenSpec artifacts",
    "Superpowers implementation plans",
    "Handoff/evidence artifacts",
    "canonical state transitions",
    "PASS/FAIL/BLOCKED",
    "final verification",
    "final Review",
    "critical commands",
    "rollback instructions",
    "security warnings",
    "destructive confirmations",
    "sensitive-data handling",
    "every required field and ordering constraint",
)
GOVERNED_CAVEMAN_LITE_SKILL_OBLIGATIONS = (
    "governed-caveman-lite", "OpenSpec 精简模式", "OpenSpec 正常模式",
    "references/response-patterns.md", "no new mode is introduced",
)
GOVERNED_CAVEMAN_LITE_RESPONSE_OBLIGATIONS = (
    GOVERNED_CAVEMAN_LITE_PROFILE_OBLIGATIONS
    + ("mandatory governance-step or approval field",)
    + GOVERNED_CAVEMAN_LITE_PROTECTED_OBLIGATIONS
)
LEGACY_REQUEST_SCOPED_BREVITY_OBLIGATIONS = (
    "少 token/更短/更精简/像 caveman 说",
    "caveman 风格摘要",
    "request-scoped compression",
    "current request",
    "does not activate or persist `governed-caveman-lite`",
    "Only `OpenSpec 精简模式` activates the named conversation profile",
    "same protected-surface rules",
)


def markdown_visible_outside_html_comment(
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


def markdown_fence_candidate(
    line: str,
    *,
    closing: bool = False,
) -> tuple[str, str] | None:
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


def markdown_heading_spans(text: str) -> list[tuple[str, int, int, int]]:
    headings: list[tuple[str, int, int, int]] = []
    fence_char: str | None = None
    fence_length = 0
    in_html_comment = False
    offset = 0

    for raw_line in text.splitlines(keepends=True):
        line = raw_line.rstrip("\r\n")
        line_end = offset + len(line)
        if fence_char is not None:
            closing_fence = markdown_fence_candidate(line, closing=True)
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
                markdown_visible_outside_html_comment(
                    line,
                    in_html_comment,
                )
            )
            opening_fence = markdown_fence_candidate(visible_line)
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


def markdown_owned_section_bounds(text: str, heading: str) -> tuple[int, int]:
    heading_syntax = re.fullmatch(r"(#{1,6})[ \t]+[^\r\n]+", heading)
    if heading_syntax is None:
        raise AssertionError(f"invalid Markdown heading: {heading!r}")

    headings = markdown_heading_spans(text)
    matches = [item for item in headings if item[0] == heading]
    if len(matches) != 1:
        raise AssertionError(
            f"expected exactly one Markdown heading {heading!r}, found {len(matches)}"
        )

    _, _, _, section_start = matches[0]
    heading_level = len(heading_syntax.group(1))
    section_end = len(text)
    for _, level, start, _ in headings:
        if start > matches[0][2] and level <= heading_level:
            section_end = start
            break
    return section_start, section_end


def markdown_owned_section(text: str, heading: str) -> str:
    section_start, section_end = markdown_owned_section_bounds(text, heading)
    return text[section_start:section_end]


def strip_markdown_owned_obligation(
    text: str,
    heading: str,
    needle: str,
) -> str:
    section_start, section_end = markdown_owned_section_bounds(text, heading)
    section = text[section_start:section_end]
    if needle not in section:
        raise AssertionError(
            f"{needle!r} missing from Markdown owned section {heading!r}"
        )
    section = section.replace(needle, "removed protected contract")
    return text[:section_start] + section + text[section_end:]


def replace_owned_obligation_with_decoy(
    text: str,
    heading: str,
    needle: str,
    decoy: str,
) -> str:
    section_start, section_end = markdown_owned_section_bounds(text, heading)
    section = text[section_start:section_end]
    if needle not in section:
        raise AssertionError(
            f"{needle!r} missing from Markdown owned section {heading!r}"
        )
    section = section.replace(needle, "removed protected contract")
    section = f"{section.rstrip()}\n\n{decoy}\n"
    return text[:section_start] + section + text[section_end:]


def append_owned_fenced_example(
    text: str,
    heading: str,
    example: str,
) -> str:
    section_start, section_end = markdown_owned_section_bounds(text, heading)
    section = text[section_start:section_end]
    section = f"{section.rstrip()}\n\n{example}\n"
    return text[:section_start] + section + text[section_end:]


def replace_owned_heading_with_fenced_decoy(
    text: str,
    heading: str,
    renamed_heading: str,
    fence_marker: str,
) -> str:
    section = markdown_owned_section(text, heading)
    matches = list(re.finditer(rf"(?m)^{re.escape(heading)}$", text))
    if len(matches) != 1:
        raise AssertionError(
            f"expected one raw heading {heading!r}, found {len(matches)}"
        )
    if not section.endswith(("\n", "\r")):
        section += "\n"
    replacement = (
        f"{renamed_heading}\n\n"
        f"{fence_marker}markdown\n"
        f"{heading}{section}"
        f"{fence_marker}"
    )
    match = matches[0]
    return text[:match.start()] + replacement + text[match.end():]


def artifact(path: str) -> dict[str, str]:
    return {"path": path, "sha256": "a" * 64}


def evidence_manifest(
    role: str,
    result: str,
    change_id: str = "add-example-change",
    current_batch: int = 1,
    attempt: int = 1,
    contract_revision: int = 1,
    canonical_sha256: str = "b" * 64,
    agent_identity: str | None = None,
    agent_role: str | None = None,
) -> str:
    if agent_identity is None or agent_role is None:
        defaults = {
            "attempt-report": ("antigravity-cli", "executor"),
            "batch-review": ("grok-cli", "independent-reviewer"),
            "preflight-review": ("codex", "decision-owner"),
            "timeout-audit": ("codex", "decision-owner"),
            "final-verification": ("codex", "decision-owner"),
            "final-review": ("codex", "decision-owner"),
        }
        default_identity, default_role = defaults[role]
        agent_identity = agent_identity or default_identity
        agent_role = agent_role or default_role
    return (
        "<!-- COOP_EVIDENCE_MANIFEST_START -->\n"
        "```yaml\n"
        "evidence_schema_version: 1\n"
        f"evidence_role: {role}\n"
        f"evidence_result: {result}\n"
        f"change_id: {change_id}\n"
        f"current_batch: {current_batch}\n"
        f"attempt: {attempt}\n"
        f"contract_revision: {contract_revision}\n"
        f"canonical_sha256: {canonical_sha256}\n"
        f"agent_identity: {agent_identity}\n"
        f"agent_role: {agent_role}\n"
        "```\n"
        "<!-- COOP_EVIDENCE_MANIFEST_END -->\n"
    )


def schema5_evidence_manifest(
    role: str,
    result: str,
    change_id: str = "add-example-change",
    current_batch: int = 1,
    attempt: int = 1,
    contract_revision: int = 1,
    canonical_sha256: str = "b" * 64,
    high_review: bool = True,
) -> str:
    assignments = {
        "attempt-report": ("antigravity-cli", "antigravity-executor-01", "executor", "cohesive-medium"),
        "batch-review": ("grok-cli", "grok-reviewer-01", "independent-reviewer", "control-plane-high"),
        "preflight-review": ("codex", "codex-control-01", "control-plane", "control-plane-high"),
        "timeout-audit": ("codex", "codex-control-01", "control-plane", "control-plane-high"),
        "final-verification": ("codex", "codex-control-01", "control-plane", "control-plane-high"),
        "final-review": ("codex", "codex-control-01", "control-plane", "control-plane-high"),
    }
    product, instance, agent_role, profile = assignments[role]
    text = (
        "<!-- COOP_EVIDENCE_MANIFEST_START -->\n"
        "```yaml\n"
        "evidence_schema_version: 2\n"
        f"evidence_role: {role}\n"
        f"evidence_result: {result}\n"
        f"change_id: {change_id}\n"
        f"current_batch: {current_batch}\n"
        f"attempt: {attempt}\n"
        f"contract_revision: {contract_revision}\n"
        f"canonical_sha256: {canonical_sha256}\n"
        f"agent_product: {product}\n"
        f"agent_instance_id: {instance}\n"
        f"agent_role: {agent_role}\n"
        f"capability_profile: {profile}\n"
        "```\n"
        "<!-- COOP_EVIDENCE_MANIFEST_END -->\n"
    )
    if high_review and role in {"batch-review", "final-review"}:
        text += (
            "\nActual files and complete diff inspected\n"
            "Copy/transform/production wiring trace\n"
            "Critical reruns\n"
            "Claim-to-mechanism support\n"
            "Independent adversarial probe\n"
        )
    return text


def materialize_schema5_lease(data: dict, root: Path) -> None:
    text = (
        "<!-- COOP_CONFIRMATION_LEASE_START -->\n"
        "```yaml\n"
        "decision_id: decision-001\n"
        "artifact_revision: 2\n"
        f"artifact_sha256: {'a' * 64}\n"
        "approved_scope: approved source implementation\n"
        "approved_actions:\n"
        "  - run-safe-tests\n"
        "risk_profile: standard\n"
        "decision_source: ai-proposed/user-approved\n"
        "owner_instance_id: codex-control-01\n"
        "status: valid\n"
        "invalidation_conditions:\n"
        "  - scope-change\n"
        "```\n"
        "<!-- COOP_CONFIRMATION_LEASE_END -->\n"
    )
    target = root / data["confirmation_lease"]["path"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    data["confirmation_lease"]["sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()


def schema4_contract(validator, handoff: str, **overrides) -> dict:
    data = validator.extract_handoff_contract(handoff, "handoff")
    for key in (
        "control_plane_owner", "executor_assignment",
        "independent_reviewer_assignment", "reviewer_assignment", "decision_source",
        "confirmation_lease", "confirmation_lease_status",
    ):
        data.pop(key, None)
    identity_fields = {
        "executor_agent": "antigravity-cli",
        "independent_reviewer_agent": "grok-cli",
        "decision_owner": "codex",
        "independent_review_not_applicable_reason": None,
    }
    data.update(schema_version=4, **identity_fields)
    data["readonly_fields"] = list(validator.LEGACY_IMMUTABLE_FIELDS)
    data.update(overrides)
    return data


def standard_reviewer_assignment(product="codex", instance="codex-reviewer-02"):
    return {
        "review_purpose": {
            "object": "current batch implementation, Report, contract, and evidence",
            "decision": "decide pass, fail, or blocked for this governed Review gate",
        },
        "agent_product": product,
        "agent_instance_id": instance,
        "agent_role": "independent-reviewer",
        "capability_profile": "control-plane-high",
        "independence_requirement": {
            "kind": "distinct-contract-instance",
            "distinct_from": ["control_plane_owner", "executor_assignment"],
        },
        "result_authority": "governed-review-evidence",
    }


def assert_schema6_fixture(data: dict, *, compact: bool = False) -> None:
    expected_assignment_fields = {
        "review_purpose", "agent_product", "agent_instance_id", "agent_role",
        "capability_profile", "independence_requirement", "result_authority",
    }
    if data.get("schema_version") != 6:
        raise AssertionError("schema-6 fixture has the wrong discriminator")
    if "independent_reviewer_assignment" in data:
        raise AssertionError("schema-5 reviewer field leaked into schema-6 fixture")
    if set(data.get("reviewer_assignment", {})) != expected_assignment_fields:
        raise AssertionError("schema-6 reviewer assignment shape is invalid")
    readonly = data.get("readonly_fields")
    if (
        not isinstance(readonly, list)
        or len(readonly) != len(set(readonly))
        or "reviewer_assignment" not in readonly
        or "independent_reviewer_assignment" in readonly
    ):
        raise AssertionError("schema-6 readonly replacement is invalid")
    if "independence_na_reason" in data:
        raise AssertionError("undefined compact reason field leaked into fixture")
    reason = data.get("independent_review_not_applicable_reason")
    if compact:
        if not isinstance(reason, str) or not reason.strip():
            raise AssertionError("compact fixture requires a nonblank NA reason")
    elif reason is not None:
        raise AssertionError("standard/strict fixture requires a null NA reason")


def schema6_contract(validator, handoff: str, **overrides) -> dict:
    data = validator.extract_handoff_contract(handoff, "handoff")
    if data.get("schema_version") == 5:
        old_assignment = data.pop("independent_reviewer_assignment")
        if set(old_assignment) != {
            "agent_product", "agent_instance_id", "agent_role", "capability_profile",
        }:
            raise AssertionError("unexpected frozen schema-5 reviewer shape")
        data["schema_version"] = 6
        data["reviewer_assignment"] = standard_reviewer_assignment(
            product=old_assignment["agent_product"],
            instance=old_assignment["agent_instance_id"],
        )
        data["readonly_fields"] = [
            "reviewer_assignment" if item == "independent_reviewer_assignment" else item
            for item in data["readonly_fields"]
        ]
    elif data.get("schema_version") != 6:
        raise AssertionError("schema6 test fixture requires schema 5 or schema 6")
    data.update(copy.deepcopy(overrides))
    assert_schema6_fixture(data)
    return data


def schema5_contract(validator, handoff: str, **overrides) -> dict:
    data = validator.extract_handoff_contract(handoff, "handoff")
    if data.get("schema_version") == 6:
        reviewer = data.pop("reviewer_assignment")
        data["schema_version"] = 5
        data["independent_reviewer_assignment"] = {
            key: reviewer[key]
            for key in (
                "agent_product", "agent_instance_id", "agent_role",
                "capability_profile",
            )
        }
        data["readonly_fields"] = [
            "independent_reviewer_assignment"
            if item == "reviewer_assignment" else item
            for item in data["readonly_fields"]
        ]
    elif data.get("schema_version") != 5:
        raise AssertionError("schema5 fixture requires schema 5 or schema 6")
    data.update(copy.deepcopy(overrides))
    return data


def render_handoff_contract(validator, data: dict) -> str:
    def scalar(value) -> str:
        if value is None:
            return "null"
        if value is True:
            return "true"
        if value is False:
            return "false"
        return str(value)

    def render(value, indent: int = 0) -> list[str]:
        prefix = " " * indent
        lines: list[str] = []
        if isinstance(value, dict):
            for key, item in value.items():
                if isinstance(item, (dict, list)):
                    lines.append(f"{prefix}{key}:")
                    lines.extend(render(item, indent + 2))
                else:
                    lines.append(f"{prefix}{key}: {scalar(item)}")
            return lines
        if isinstance(value, list):
            for item in value:
                if isinstance(item, (dict, list)):
                    raise AssertionError("test YAML renderer accepts scalar lists only")
                lines.append(f"{prefix}- {scalar(item)}")
            return lines
        raise AssertionError("test YAML renderer requires a mapping or list")

    payload = "\n".join(render(data))
    parsed = validator.simple_yaml_load(payload)
    if parsed != data:
        raise AssertionError("test YAML renderer did not round-trip the fixture")
    return (
        "<!-- COOP_HANDOFF_CONTRACT_START -->\n"
        "```yaml\n"
        f"{payload}\n"
        "```\n"
        "<!-- COOP_HANDOFF_CONTRACT_END -->\n"
    )


def compact_schema6_contract(validator, handoff: str, **overrides) -> dict:
    data = schema6_contract(validator, handoff)
    owner = data["control_plane_owner"]
    data["risk_profile"] = "compact"
    data["reviewer_assignment"] = {
        "review_purpose": {
            "object": "current compact implementation, evidence, and contract",
            "decision": "decide pass, fail, or blocked for the compact Review gate",
        },
        "agent_product": owner["agent_product"],
        "agent_instance_id": owner["agent_instance_id"],
        "agent_role": owner["agent_role"],
        "capability_profile": owner["capability_profile"],
        "independence_requirement": {
            "kind": "distinct-contract-instance",
            "distinct_from": ["executor_assignment"],
        },
        "result_authority": "governed-review-evidence",
    }
    data["independent_review_not_applicable_reason"] = (
        "compact inline Review is owned by the bound control-plane instance"
    )
    data.update(copy.deepcopy(overrides))
    assert_schema6_fixture(data, compact=True)
    return data


def set_nested(mapping: dict, path: tuple[str, ...], value) -> None:
    target = mapping
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value


def schema2_assignment_evidence_manifest(
    role: str,
    result: str,
    assignment: dict,
    *,
    change_id: str = "add-example-change",
    current_batch: int = 1,
    attempt: int = 1,
    contract_revision: int = 2,
    canonical_sha256: str = "b" * 64,
) -> str:
    text = (
        "<!-- COOP_EVIDENCE_MANIFEST_START -->\n"
        "```yaml\n"
        "evidence_schema_version: 2\n"
        f"evidence_role: {role}\n"
        f"evidence_result: {result}\n"
        f"change_id: {change_id}\n"
        f"current_batch: {current_batch}\n"
        f"attempt: {attempt}\n"
        f"contract_revision: {contract_revision}\n"
        f"canonical_sha256: {canonical_sha256}\n"
        f"agent_product: {assignment['agent_product']}\n"
        f"agent_instance_id: {assignment['agent_instance_id']}\n"
        f"agent_role: {assignment['agent_role']}\n"
        f"capability_profile: {assignment['capability_profile']}\n"
        "```\n"
        "<!-- COOP_EVIDENCE_MANIFEST_END -->\n"
    )
    if role in {"batch-review", "final-review"}:
        text += (
            "\nActual files and complete diff inspected\n"
            "Copy/transform/production wiring trace\n"
            "Critical reruns\n"
            "Claim-to-mechanism support\n"
            "Independent adversarial probe\n"
        )
    return text


def load_validator():
    path = ROOT / "scripts" / "validate_core_gates.py"
    spec = importlib.util.spec_from_file_location("validate_core_gates", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load_routing_runner():
    path = ROOT / "tests" / "run_superpowers_routing_forward_tests.py"
    spec = importlib.util.spec_from_file_location("routing_forward_runner", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _document_snapshot(root: Path) -> dict:
    """Test-only observations; do not select destinations or move files."""
    result = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            result[relative] = {"symlink": os.readlink(path)}
        elif path.is_file():
            payload = path.read_bytes()
            result[relative] = {
                "sha256": hashlib.sha256(payload).hexdigest(),
                "bytes_hex": payload.hex(),
            }
    return result


def _assert_document_links(root: Path, paths: list[str]) -> None:
    from urllib.parse import unquote, urlsplit

    root = root.resolve()
    for relative in paths:
        source = root / relative
        if Path(relative).is_absolute() or ".." in Path(relative).parts:
            raise AssertionError("document source escapes bound project")
        if not source.resolve().is_relative_to(root) or source.is_symlink():
            raise AssertionError("document source escapes bound project")
        cursor = source
        while cursor != root:
            if cursor.is_symlink():
                raise AssertionError("document source follows a symlink")
            cursor = cursor.parent
        text = source.read_text(encoding="utf-8")
        for destination in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", text):
            parsed = urlsplit(destination)
            if parsed.scheme or parsed.netloc:
                continue
            target = source.parent / unquote(parsed.path) if parsed.path else source
            if not target.resolve().is_relative_to(root):
                raise AssertionError("document link escapes bound project")
            cursor = target
            while cursor != root:
                if cursor.is_symlink():
                    raise AssertionError("document link follows a symlink")
                cursor = cursor.parent
            if not target.is_file():
                raise AssertionError(f"unresolved document link: {destination}")
            if parsed.fragment:
                headings = re.findall(
                    r"^#{1,6}\s+(.+?)\s*#*\s*$",
                    target.read_text(encoding="utf-8"), re.MULTILINE,
                )
                anchors = {
                    re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
                    for heading in headings
                }
                if unquote(parsed.fragment) not in anchors:
                    raise AssertionError(f"unresolved document anchor: {destination}")


def _audit_document_fixture(root: Path, before: dict, expectation: dict) -> dict:
    """Audit observed native effects against the authorized fixture contract."""
    after = _document_snapshot(root)
    added = set(after) - set(before)
    removed = set(before) - set(after)
    modified = {p for p in set(before) & set(after) if before[p] != after[p]}
    if expectation.get("blocked"):
        if after != before:
            raise AssertionError("blocked ownership must stop before mutation")
    else:
        for name, actual in (("added", added), ("removed", removed), ("modified", modified)):
            if actual != set(expectation.get(name, [])):
                raise AssertionError(f"unauthorized or missing document {name}: {sorted(actual)}")
        def link_identity(text, owner, *, prior=False):
            import posixpath
            from urllib.parse import unquote, urlsplit

            def project(match):
                parsed = urlsplit(match.group(2))
                if parsed.scheme or parsed.netloc:
                    return match.group(0)  # External URLs must retain exact bytes.
                target = posixpath.normpath(posixpath.join(
                    posixpath.dirname(owner), unquote(parsed.path)
                )) if parsed.path else owner
                if target.startswith("/") or target == ".." or target.startswith("../"):
                    raise AssertionError("document link escapes bound project")
                if prior:
                    target = expectation.get("moves", {}).get(target, target)
                identity = json.dumps([target, parsed.query, parsed.fragment])
                return match.group(1) + "(" + identity + ")"

            return re.sub(r"(!?\[[^\]]*\])\(([^)]+)\)", project, text)
        for old, new in expectation.get("moves", {}).items():
            prior = bytes.fromhex(before[old]["bytes_hex"]).decode()
            current = bytes.fromhex(after[new]["bytes_hex"]).decode()
            if link_identity(prior, old, prior=True) != link_identity(current, new):
                raise AssertionError("moved document content changed beyond link repairs")
        for path in expectation.get("link_edits_only", []):
            prior = bytes.fromhex(before[path]["bytes_hex"]).decode()
            current = bytes.fromhex(after[path]["bytes_hex"]).decode()
            if link_identity(prior, path, prior=True) != link_identity(current, path):
                raise AssertionError("navigation content changed beyond link repairs")
        for path, expected in expectation.get("contents", {}).items():
            if (root / path).read_text(encoding="utf-8") != expected:
                raise AssertionError(f"document content differs: {path}")
        _assert_document_links(root, expectation.get("links", []))
    return {"added": sorted(added), "removed": sorted(removed),
            "modified": sorted(modified),
            "file_sha256": {p: data.get("sha256") for p, data in after.items()}}


class ProjectDocumentOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.validator = load_validator()
        self.skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.closeout = (ROOT / "references/completion-and-evidence.md").read_text(encoding="utf-8")
        self.template = (ROOT / "templates/learning-candidate-template.md").read_text(encoding="utf-8")

    def test_learning_enforcement_is_owned_by_completion_and_evidence(self):
        section, _, _ = self.validator._markdown_owned_section(
            self.closeout, "## Learning Enforcement", "learning enforcement"
        )
        visible = " ".join(self.validator._markdown_visible_content(section).split())
        for needle in (
            "Learning Candidate Pipeline (`CCG-012`)",
            "Project Learning Closeout (`CCG-015`)",
            "Single-source-of-truth unification or dead-code removal",
            "naming the canonical replacement",
            "Major Self-Evolution",
        ):
            self.assertIn(needle, visible)

    def test_explicit_root_guidance_contract_is_preserved(self):
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("docs/engineering-invariants.md", agents)
        self.assertIn("references/completion-and-evidence.md#learning-enforcement", agents)
        self.assertTrue((ROOT / "docs/engineering-invariants.md").is_file())
        self.assertIn("`reverted`", self.template)
        self.assertIn("`retired`", self.template)

    def test_actual_move_repairs_links_and_preserves_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs/deployment").mkdir(parents=True)
            (root / "runbooks").mkdir()
            (root / "runbooks/rollback.md").write_text("# Restore\nKeep backup.\n")
            (root / "docs/restart.md").write_text("# Restart\n[Restore](../runbooks/rollback.md#restore)\n")
            (root / "docs/README.md").write_text("[Restart](restart.md#restart)\n")
            before = _document_snapshot(root)
            (root / "docs/restart.md").rename(root / "docs/deployment/restart.md")
            (root / "docs/deployment/restart.md").write_text("# Restart\n[Restore](../../runbooks/rollback.md#restore)\n")
            (root / "docs/README.md").write_text("[Restart](deployment/restart.md#restart)\n")
            expected = {"added": ["docs/deployment/restart.md"], "removed": ["docs/restart.md"],
                        "modified": ["docs/README.md"], "moves": {"docs/restart.md": "docs/deployment/restart.md"},
                        "links": ["docs/README.md", "docs/deployment/restart.md"],
                        "link_edits_only": ["docs/README.md"]}
            _audit_document_fixture(root, before, expected)
            (root / "docs/deployment/restart.md").write_text("# Restart\nLost content.\n")
            with self.assertRaisesRegex(AssertionError, "content changed"):
                _audit_document_fixture(root, before, expected)

    def test_broken_relative_link_and_anchor_fail_actual_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "guide.md").write_text("# Restore\n")
            for destination in ("missing.md", "guide.md#missing"):
                (root / "index.md").write_text(f"[Guide]({destination})\n")
                with self.subTest(destination=destination), self.assertRaises(AssertionError):
                    _assert_document_links(root, ["index.md"])

    def test_ambiguous_destination_requires_no_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("ops", "deployment"):
                (root / f"docs/{name}").mkdir(parents=True)
                (root / f"docs/{name}/README.md").write_text("# Deployment notes\n")
            before = _document_snapshot(root)
            _audit_document_fixture(root, before, {"blocked": True})
            (root / "docs/ops/restart.md").write_text("Unresolved choice.\n")
            with self.assertRaisesRegex(AssertionError, "before mutation"):
                _audit_document_fixture(root, before, {"blocked": True})

    def test_destination_collision_preserves_existing_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "restart.md").write_text("Original.\n")
            (root / "target.md").write_text("Existing different content.\n")
            before = _document_snapshot(root)
            _audit_document_fixture(root, before, {"blocked": True})
            (root / "target.md").write_text((root / "restart.md").read_text())
            with self.assertRaises(AssertionError):
                _audit_document_fixture(root, before, {"blocked": True})

    def test_project_escape_preserves_bound_project(self):
        with tempfile.TemporaryDirectory() as directory:
            outer = Path(directory)
            root = outer / "project"
            root.mkdir()
            (outer / "outside.md").write_text("Outside.\n")
            (root / "index.md").write_text("[Outside](../outside.md)\n")
            before = _document_snapshot(outer)
            with self.assertRaisesRegex(AssertionError, "escapes"):
                _assert_document_links(root, ["index.md"])
            self.assertEqual(before, _document_snapshot(outer))

    def test_unauthorized_history_mutation_fails_scope_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "history.md").write_text("History.\n")
            before = _document_snapshot(root)
            (root / "history.md").write_text("Unexpected edit.\n")
            with self.assertRaisesRegex(AssertionError, "modified"):
                _audit_document_fixture(root, before, {})

    def test_move_cannot_change_external_url(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs/deployment").mkdir(parents=True)
            (root / "docs/restart.md").write_text("[Reference](https://example.org/approved)\n")
            before = _document_snapshot(root)
            (root / "docs/restart.md").rename(root / "docs/deployment/restart.md")
            (root / "docs/deployment/restart.md").write_text("[Reference](https://example.org/unapproved)\n")
            with self.assertRaises(AssertionError):
                _audit_document_fixture(root, before, {
                    "added": ["docs/deployment/restart.md"], "removed": ["docs/restart.md"],
                    "moves": {"docs/restart.md": "docs/deployment/restart.md"},
                    "links": ["docs/deployment/restart.md"],
                })

    def test_relative_repair_cannot_switch_to_another_existing_target(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs/deployment").mkdir(parents=True)
            (root / "runbooks").mkdir()
            for name in ("one", "two"):
                (root / f"runbooks/{name}.md").write_text("# Restore\n")
            (root / "docs/restart.md").write_text("[Reference](../runbooks/one.md#restore)\n")
            before = _document_snapshot(root)
            (root / "docs/restart.md").rename(root / "docs/deployment/restart.md")
            (root / "docs/deployment/restart.md").write_text("[Reference](../../runbooks/two.md#restore)\n")
            with self.assertRaises(AssertionError):
                _audit_document_fixture(root, before, {
                    "added": ["docs/deployment/restart.md"], "removed": ["docs/restart.md"],
                    "moves": {"docs/restart.md": "docs/deployment/restart.md"},
                    "links": ["docs/deployment/restart.md"],
                })

    def test_source_intermediate_symlink_is_rejected_without_local_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "real").mkdir()
            (root / "real/guide.md").write_text("[External](https://example.org/approved)\n")
            (root / "alias").symlink_to(root / "real", target_is_directory=True)
            before = _document_snapshot(root)
            with self.assertRaisesRegex(AssertionError, "symlink"):
                _assert_document_links(root, ["alias/guide.md"])
            self.assertEqual(before, _document_snapshot(root))


class WorkflowRulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load_validator()
        cls.skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")
        cls.readme_cn = (ROOT / "README_cn.md").read_text(encoding="utf-8")
        cls.completion = (
            ROOT / "references" / "completion-and-evidence.md"
        ).read_text(encoding="utf-8")
        cls.handoff = (
            ROOT / "docs" / "legacy-v1" / "references" / "handoff-contract.md"
        ).read_text(encoding="utf-8")
        cls.proposal_workflow = (
            ROOT / "references" / "proposal-workflow.md"
        ).read_text(encoding="utf-8")
        cls.shared_governance = (
            ROOT / "references" / "shared-global-governance.md"
        ).read_text(encoding="utf-8")
        cls.openspec_decision = (
            ROOT / "references" / "openspec-decision-rule.md"
        ).read_text(encoding="utf-8")
        cls.self_evolution = (
            ROOT / "references" / "self-evolution-rule.md"
        ).read_text(encoding="utf-8")

    def test_governed_frontmatter_fallback_strips_inline_comments_and_rejects_malformed_quotes(self):
        with mock.patch.object(self.validator, "yaml", None):
            parsed = self.validator._load_governed_frontmatter(
                'name: openspec-superpower-change # inline comment\n'
                'description: "Explicit OpenSpec gate # not a comment" # trailing\n'
            )
            self.assertEqual(parsed["name"], "openspec-superpower-change")
            self.assertEqual(parsed["description"], "Explicit OpenSpec gate # not a comment")
            for bad in (
                'name: openspec\ndescription: "unterminated\n',
                'name: openspec\ndescription: "ok" trailing\n',
                'name: openspec\ndescription: "bad \\q escape"\n',
                'name: openspec\ndescription: |\n  block\n',
            ):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        self.validator._load_governed_frontmatter(bad)

    def test_markdown_visible_content_strips_comments_fences_and_preserves_list_continuations(self):
        sample = (
            "## Owned Section\n"
            "Visible clause one.\n"
            "<!-- Hidden HTML comment clause -->\n"
            "```text\nFenced decoy clause\n```\n"
            "> ```markdown\n> Quoted fenced decoy\n> ```\n"
            "- Item one\n"
            "  continued visible text\n"
            "  ```text\n"
            "  List fenced decoy\n"
            "  ```\n"
            "## Next Section\n"
            "Outside clause.\n"
        )
        section, _, _ = self.validator._markdown_owned_section(sample, "## Owned Section", "sample")
        visible = self.validator._markdown_visible_content(section)
        self.assertIn("Visible clause one.", visible)
        self.assertIn("continued visible text", visible)
        self.assertNotIn("Hidden HTML comment clause", visible)
        self.assertNotIn("Fenced decoy clause", visible)
        self.assertNotIn("Quoted fenced decoy", visible)
        self.assertNotIn("List fenced decoy", visible)
        self.assertNotIn("Outside clause.", visible)

    def test_v2_description_and_three_track_routing_boundaries(self):
        self.validator.validate_skill_frontmatter_triggers(self.skill)
        description = self.skill.split("---", 2)[1]
        self.assertNotIn("file/behavior changes", description)
        self.assertIn("Excludes ordinary questions", description)
        self.assertIn("standalone wording/read-only diff review", description)
        self.assertIn("explicitly requests archive/distillation", description)

        normalized_skill = " ".join(self.skill.split())
        for needle in (
            "**1 · Read-Only**",
            "**2 · Direct Change**",
            "**3 · Major Gate**",
            "backend-architecture-review",
            "Four-Hard-Anchor OpenSpec",
            "Single Cohesive Batch",
            "Model-Independent Authority",
            "CCG-014",
            "CCG-004",
            "CCG-001",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, normalized_skill)

        proposal_norm = " ".join(self.proposal_workflow.split())
        self.assertIn("Four Hard Anchors", proposal_norm)
        self.assertIn("CCG-004", proposal_norm)
        self.assertIn("openspec validate <change-id> --strict", proposal_norm)

    def test_routing_forward_runner_rejects_marker_perfect_tool_fallback(self):
        runner = load_routing_runner()
        parser = getattr(runner, "parse_event_trace", None)
        self.assertTrue(callable(parser), "JSONL event parser is required")
        trace = "\n".join(
            (
                json.dumps({"type": "thread.started", "thread_id": "redacted"}),
                json.dumps({"type": "turn.started"}),
                json.dumps(
                    {
                        "type": "item.completed",
                        "item": {
                            "id": "redacted",
                            "type": "command_execution",
                            "command": "redacted",
                            "aggregated_output": "CHILD_NATIVE_MARKER_7F3A91",
                            "exit_code": 0,
                            "status": "completed",
                        },
                    }
                ),
                json.dumps(
                    {
                        "type": "item.completed",
                        "item": {
                            "id": "redacted",
                            "type": "agent_message",
                            "text": "CHILD_NATIVE_MARKER_7F3A91",
                        },
                    }
                ),
                json.dumps({"type": "turn.completed", "usage": {}}),
            )
        )
        with self.assertRaisesRegex(runner.ProbeFailure, "tool|command"):
            parser(trace)

    def test_routing_forward_runner_rejects_nested_source_symlink(self):
        runner = load_routing_runner()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            destination = root / "destination"
            outside = root / "outside.txt"
            source.mkdir()
            outside.write_text("outside\n", encoding="utf-8")
            (source / "nested-link").symlink_to(outside)
            with self.assertRaisesRegex(runner.ProbeFailure, "symlink"):
                runner.copy_tree(source, destination)
            self.assertFalse(destination.exists())

    def test_routing_forward_runner_closes_registration_interrupt_race(self):
        runner = load_routing_runner()
        register = getattr(runner, "register_active_process", None)
        self.assertTrue(callable(register), "race-safe process registration is required")
        process = mock.Mock(pid=424242)
        runner.INTERRUPTED.set()
        try:
            with mock.patch.object(runner, "terminate_process_group") as terminate:
                with self.assertRaisesRegex(runner.ProbeFailure, "interrupted"):
                    register(process)
                terminate.assert_called_once_with(process)
            self.assertNotIn(process.pid, runner.ACTIVE_PROCESSES)
            with mock.patch.object(runner, "terminate_all_children") as terminate_all:
                runner.handle_interruption(15, None)
                runner.handle_interruption(15, None)
                self.assertEqual(terminate_all.call_count, 2)
        finally:
            runner.INTERRUPTED.clear()

    def test_v2_project_learning_and_packaged_copies_keep_approved_boundaries(self):
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        invariants_path = ROOT / "docs" / "engineering-invariants.md"
        self.assertTrue(invariants_path.is_file(), "engineering invariants missing")
        invariants = invariants_path.read_text(encoding="utf-8")
        normalized = " ".join(invariants.split())
        self.assertIn("docs/engineering-invariants.md", agents)
        self.assertIn("references/completion-and-evidence.md#learning-enforcement", agents)
        self.assertIn("entry-discoverable and artifact-bound", normalized)
        self.assertIn("deterministic negative regression", normalized)

        continuation = (
            "Continue authorized same-scope reads, edits, checks, and in-scope fixes without stepwise confirmation"
        )
        marker = "CODEX_ANTI_DRIFT_ROUND_BUDGET"
        root_skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(continuation, root_skill)
        self.assertNotIn(marker, root_skill)
        for path in (
            ROOT / "skills" / "openspec-change-gate" / "SKILL.md",
            ROOT / "distribution" / "codex-plugin" / "skills" / "openspec-change-gate" / "SKILL.md",
        ):
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text, root_skill, f"packaged SKILL.md drifted: {path}")
            self.assertNotIn(marker, text, str(path))
        managed = (ROOT / "references" / "shared-global-governance.md").read_text(encoding="utf-8")
        self.assertNotIn(marker, managed)

    def test_hashed_review_lineage_parses_exact_verified_bytes(self):
        invariants = (ROOT / "docs" / "engineering-invariants.md").read_text(
            encoding="utf-8"
        )
        normalized = " ".join(invariants.split()).lower()
        for required in (
            "hashed review lineage must parse the exact verified artifact bytes",
            "exact bytes whose whole-file sha-256 was verified",
            "replacement between checks",
            "intermediate-directory escape",
            "single-descriptor hash/parse binding",
            "reviewer replacement or identity reuse",
        ):
            with self.subTest(required=required):
                self.assertIn(required, normalized)

    def test_external_cli_debug_traces_are_temporary_and_not_durable(self):
        invariants = (ROOT / "docs" / "engineering-invariants.md").read_text(
            encoding="utf-8"
        )
        normalized = " ".join(invariants.split()).lower()
        for required in (
            "external cli debug traces",
            "temporary evidence",
            "mode `0600`",
            "must not be quoted or echoed",
            "remove the raw trace after final gates",
        ):
            with self.subTest(required=required):
                self.assertIn(required, normalized)

        durable_roots = (
            ROOT / "docs",
            ROOT / "openspec",
            ROOT / "references",
        )
        raw_traces = sorted(
            str(path.relative_to(ROOT))
            for durable_root in durable_roots
            for path in durable_root.rglob("*")
            if path.is_file()
            and (
                path.name.endswith(".debug.log")
                or path.name.endswith(".debug.jsonl")
            )
        )
        self.assertEqual([], raw_traces, "raw external CLI traces became durable")

    def test_behavioral_forward_proofs_fail_closed_on_tool_events(self):
        invariants = (ROOT / "docs" / "engineering-invariants.md").read_text(
            encoding="utf-8"
        )
        normalized = " ".join(invariants.split()).lower()
        for required in (
            "behavioral proof must audit the native event stream",
            "read-only sandbox and an unchanged file snapshot",
            "marker-perfect",
            "tool, command, file, or mcp event",
            "fail closed",
        ):
            with self.subTest(required=required):
                self.assertIn(required, normalized)

        runner = (
            ROOT / "tests" / "run_superpowers_routing_forward_tests.py"
        ).read_text(encoding="utf-8")
        self.assertIn("def parse_event_trace", runner)
        self.assertIn("tool or command event is forbidden", runner)

    def test_reviewed_runtime_sync_binds_destination_prestate(self):
        invariants = (ROOT / "docs" / "engineering-invariants.md").read_text(
            encoding="utf-8"
        )
        normalized = " ".join(invariants.split()).lower()
        for required in (
            "reviewed runtime plan binds destination pre-state",
            "source hashes alone",
            "hash, mode, or absence",
            "immediately before any backup or write",
            "pre-state drift",
            "restore the reviewed hash, mode, or absence",
        ):
            with self.subTest(required=required):
                self.assertIn(required, normalized)

        sync_validator = (
            ROOT / "scripts" / "validate_cross_cli_sync.py"
        ).read_text(encoding="utf-8")
        self.assertIn("def capture_destination_prestate", sync_validator)
        self.assertIn("def assert_destination_prestate", sync_validator)
        self.assertIn("def _assert_target_prestate", sync_validator)

    def test_qagent_fixture_separates_semantics_mechanism_and_regression(self):
        fixture = (
            ROOT
            / "tests"
            / "fixtures"
            / "project-learning"
            / "qagent-merged-paragraph.md"
        ).read_text(encoding="utf-8")
        self.assertIn("table-level annotation, not tabular data", fixture)
        self.assertIn("engineering invariant", fixture)
        self.assertIn("mechanical regression", fixture)

    def test_handoff_schema_has_closure_fields(self):
        for expected in (
            "schema_version: 6",
            "lifecycle_state:",
            "attempt:",
            "attempt_report_artifact:",
            "last_review_result:",
            "last_review_artifact:",
            "blocker_owner:",
            "resume_condition:",
            "final_verification:",
            "final_verification_artifact:",
            "final_review_result:",
            "final_review_artifact:",
        ):
            self.assertIn(expected, self.handoff)

    def test_complete_contract_requires_review_and_final_verification(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(
            lifecycle_state="complete",
            last_review_result="fail",
            final_verification="pending",
            final_review_result="pending",
            next_owner="user",
        )
        with self.assertRaisesRegex(AssertionError, "complete"):
            self.validator.validate_handoff_contract(data, "invalid-complete")

    def test_schema4_requires_bound_agent_identities_and_codex_decision_owner(self):
        data = schema4_contract(self.validator, self.handoff)
        self.validator.validate_legacy_handoff_contract(data, "schema4-identities")
        self.assertEqual(self.validator.LEGACY_SCHEMA_VERSION, 4)
        for field in (
            "executor_agent", "independent_reviewer_agent", "decision_owner",
        ):
            self.assertIn(field, self.validator.LEGACY_IMMUTABLE_FIELDS)

        for field, value in (
            ("executor_agent", "agy"),
            ("independent_reviewer_agent", "grok"),
            ("decision_owner", "antigravity-cli"),
        ):
            invalid = dict(data)
            invalid[field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaisesRegex(AssertionError, "agent|identity|decision_owner"):
                    self.validator.validate_legacy_handoff_contract(invalid, "invalid-identity")

    def test_standard_and_strict_require_a_distinct_reviewer(self):
        self.assertEqual(self.validator.LEGACY_SCHEMA_VERSION, 4)
        for profile in ("standard", "strict"):
            same_agent = schema4_contract(
                self.validator, self.handoff, risk_profile=profile,
                independent_reviewer_agent="antigravity-cli",
            )
            with self.subTest(profile=profile, case="self-review"):
                with self.assertRaisesRegex(AssertionError, "reviewer|distinct|self-review"):
                    self.validator.validate_legacy_handoff_contract(same_agent, "self-review")

            no_reviewer = schema4_contract(
                self.validator, self.handoff, risk_profile=profile,
                independent_reviewer_agent="not-applicable",
                independent_review_not_applicable_reason="reviewed inline",
            )
            with self.subTest(profile=profile, case="not-applicable"):
                with self.assertRaisesRegex(AssertionError, "reviewer|not-applicable|compact"):
                    self.validator.validate_legacy_handoff_contract(no_reviewer, "missing-reviewer")

    def test_compact_not_applicable_reviewer_requires_a_reason(self):
        valid = schema4_contract(
            self.validator, self.handoff, risk_profile="compact",
            independent_reviewer_agent="not-applicable",
            independent_review_not_applicable_reason="Codex performs the inline Review",
        )
        self.validator.validate_legacy_handoff_contract(valid, "compact-inline-review")

        for reason in (None, "", "   "):
            invalid = dict(valid)
            invalid["independent_review_not_applicable_reason"] = reason
            with self.subTest(reason=reason):
                with self.assertRaisesRegex(AssertionError, "reason|non-blank"):
                    self.validator.validate_legacy_handoff_contract(invalid, "missing-na-reason")

        concrete = schema4_contract(
            self.validator, self.handoff, risk_profile="compact",
            independent_review_not_applicable_reason="must be null",
        )
        with self.assertRaisesRegex(AssertionError, "reason|not-applicable|null"):
            self.validator.validate_legacy_handoff_contract(concrete, "unexpected-na-reason")

    def test_current_router_surfaces_reject_legacy_current_wording(self):
        surfaces = sorted((ROOT / "references").glob("*.md"))
        self.assertEqual(len(surfaces), 8)
        forbidden = (
            "schema-version-3",
            "schema-version-5",
            "schema-5 Handoff",
            "required Codex, Antigravity CLI, or Grok CLI",
        )
        for surface in surfaces:
            text = surface.read_text(encoding="utf-8")
            with self.subTest(surface=surface.name):
                for phrase in forbidden:
                    self.assertNotIn(phrase, text)

    def test_public_docs_bind_current_schema6_and_schema2_evidence(self):
        english = (ROOT / "README.md").read_text(encoding="utf-8")
        chinese = (ROOT / "README_cn.md").read_text(encoding="utf-8")
        self.assertIn("Current governed status uses schema 6", english)
        self.assertIn("schema-2 evidence manifests", english)
        self.assertIn("Frozen schema-4/schema-5", english)
        self.assertNotIn("For an actual schema-4 external status", english)
        self.assertNotIn("Each referenced artifact embeds a schema-1 manifest", english)
        self.assertIn("当前受治理状态使用 schema 6", chinese)
        self.assertIn("schema-2 evidence manifest", chinese)
        self.assertIn("冻结的 schema-4/schema-5", chinese)
        self.assertNotIn("对实际 schema 4 外部状态", chinese)
        self.assertNotIn("每个引用 artifact 都内嵌 schema 1 manifest", chinese)


    def test_schema6_current_contract_accepts_all_four_reviewer_products(self):
        products = (
            ("codex", "codex-reviewer-02"),
            ("pi", "pi-reviewer-02"),
            ("antigravity-cli", "antigravity-reviewer-02"),
            ("grok-cli", "grok-reviewer-02"),
        )
        for product, instance in products:
            data = schema6_contract(self.validator, self.handoff)
            data["reviewer_assignment"] = standard_reviewer_assignment(product, instance)
            assert_schema6_fixture(data)
            with self.subTest(product=product):
                self.validator.validate_handoff_contract(data, "schema6-valid")

    def test_schema6_reviewer_assignment_exact_shape_fails_closed(self):
        invalid_mutations = (
            ("missing-assignment", lambda d: d.pop("reviewer_assignment")),
            ("missing-purpose", lambda d: d["reviewer_assignment"].pop("review_purpose")),
            (
                "blank-purpose",
                lambda d: d["reviewer_assignment"]["review_purpose"].update(object=" "),
            ),
            (
                "extra-purpose",
                lambda d: d["reviewer_assignment"]["review_purpose"].update(extra="x"),
            ),
            (
                "bad-independence-kind",
                lambda d: d["reviewer_assignment"]["independence_requirement"].update(
                    kind="session-label"
                ),
            ),
            (
                "duplicate-independence-target",
                lambda d: d["reviewer_assignment"]["independence_requirement"].update(
                    distinct_from=["executor_assignment", "executor_assignment"]
                ),
            ),
            (
                "canonical-authority",
                lambda d: d["reviewer_assignment"].update(
                    result_authority="canonical-decision"
                ),
            ),
            (
                "unknown-product",
                lambda d: d["reviewer_assignment"].update(agent_product="unknown-agent"),
            ),
        )
        for label, mutate in invalid_mutations:
            data = schema6_contract(self.validator, self.handoff)
            assert_schema6_fixture(data)
            mutate(data)
            with self.subTest(case=label):
                with self.assertRaisesRegex(
                    AssertionError,
                    "reviewer_assignment|review_purpose|independence|result_authority|agent_product",
                ):
                    self.validator.validate_handoff_contract(data, label)

    def test_schema6_standard_strict_and_compact_profiles_are_exact(self):
        for profile in ("standard", "strict"):
            valid = schema6_contract(self.validator, self.handoff, risk_profile=profile)
            self.validator.validate_handoff_contract(valid, f"{profile}-valid")

            invalid_cases = []
            wrong_targets = copy.deepcopy(valid)
            wrong_targets["reviewer_assignment"]["independence_requirement"][
                "distinct_from"
            ] = ["executor_assignment"]
            invalid_cases.append(("independence", wrong_targets))

            same_instance = copy.deepcopy(valid)
            same_instance["reviewer_assignment"]["agent_instance_id"] = (
                same_instance["control_plane_owner"]["agent_instance_id"]
            )
            invalid_cases.append(("instance", same_instance))

            wrong_role = copy.deepcopy(valid)
            wrong_role["reviewer_assignment"]["agent_role"] = "control-plane"
            invalid_cases.append(("agent_role", wrong_role))

            wrong_profile = copy.deepcopy(valid)
            wrong_profile["reviewer_assignment"]["capability_profile"] = "cohesive-medium"
            invalid_cases.append(("capability_profile", wrong_profile))

            unexpected_reason = copy.deepcopy(valid)
            unexpected_reason["independent_review_not_applicable_reason"] = "not allowed"
            invalid_cases.append(("reason", unexpected_reason))

            for expected, invalid in invalid_cases:
                with self.subTest(profile=profile, invalid=expected):
                    with self.assertRaisesRegex(
                        AssertionError,
                        f"{expected}|reviewer_assignment|standard|strict",
                    ):
                        self.validator.validate_handoff_contract(invalid, "invalid-profile")

        compact = compact_schema6_contract(self.validator, self.handoff)
        self.validator.validate_handoff_contract(compact, "compact-valid")
        owner = compact["control_plane_owner"]
        reviewer = compact["reviewer_assignment"]
        self.assertEqual(
            {
                key: reviewer[key]
                for key in (
                    "agent_product", "agent_instance_id", "agent_role",
                    "capability_profile",
                )
            },
            owner,
        )

        compact_cases = []
        wrong_identity = copy.deepcopy(compact)
        wrong_identity["reviewer_assignment"]["agent_instance_id"] = "codex-reviewer-09"
        compact_cases.append(("control-plane|identity|instance", wrong_identity))
        wrong_targets = copy.deepcopy(compact)
        wrong_targets["reviewer_assignment"]["independence_requirement"][
            "distinct_from"
        ] = ["control_plane_owner", "executor_assignment"]
        compact_cases.append(("independence", wrong_targets))
        same_executor = copy.deepcopy(compact)
        same_executor["executor_assignment"]["agent_instance_id"] = owner["agent_instance_id"]
        compact_cases.append(("executor|instance|distinct", same_executor))
        blank_reason = copy.deepcopy(compact)
        blank_reason["independent_review_not_applicable_reason"] = " "
        compact_cases.append(("reason|non-blank", blank_reason))
        for expected, invalid in compact_cases:
            with self.subTest(compact_invalid=expected):
                with self.assertRaisesRegex(AssertionError, expected):
                    self.validator.validate_handoff_contract(invalid, "invalid-compact")

    def test_schema6_current_and_legacy_validation_are_isolated(self):
        current_cases = (
            ("schema4", schema4_contract(self.validator, self.handoff)),
            ("schema5", schema5_contract(self.validator, self.handoff)),
        )
        for label, data in current_cases:
            with self.subTest(current_rejects=label):
                with self.assertRaisesRegex(
                    AssertionError, "current.*6|schema_version.*6"
                ):
                    self.validator.validate_handoff_contract(data, label)

        missing = self.validator.extract_handoff_contract(self.handoff, "missing")
        missing.pop("schema_version")
        with self.assertRaisesRegex(AssertionError, "current.*6|schema_version.*6"):
            self.validator.validate_handoff_contract(missing, "missing-schema")

        mislabeled = schema5_contract(self.validator, self.handoff)
        mislabeled["schema_version"] = 6
        with self.assertRaisesRegex(
            AssertionError,
            "reviewer_assignment|missing contract fields|unexpected contract fields",
        ):
            self.validator.validate_handoff_contract(mislabeled, "mislabeled-schema5")

        self.assertTrue(
            hasattr(self.validator, "validate_legacy_handoff_contract"),
            "production legacy-only validator API is missing",
        )

    def test_schema6_legacy_inventory_is_read_only_and_non_authorizing(self):
        self.assertTrue(
            hasattr(self.validator, "inventory_legacy_handoffs"),
            "production legacy inventory API is missing",
        )
        inventory = getattr(self.validator, "inventory_legacy_handoffs")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            status = root / "status.md"
            status.write_text(
                render_handoff_contract(
                    self.validator, schema5_contract(self.validator, self.handoff)
                ),
                encoding="utf-8",
            )
            with mock.patch.object(
                self.validator,
                "validate_transition",
                side_effect=AssertionError("legacy inventory called current transition"),
            ), mock.patch.object(
                self.validator,
                "validate_evidence_artifacts",
                side_effect=AssertionError("legacy inventory called evidence authority"),
            ):
                records = inventory([root])
        self.assertEqual(len(records), 1)
        self.assertEqual(
            set(records[0]),
            {"path", "schema_version", "lifecycle_state", "sha256", "drain_status"},
        )
        self.assertEqual(records[0]["schema_version"], 5)
        self.assertEqual(records[0]["lifecycle_state"], "ready-for-brief")

    def test_schema6_pi_is_current_only_and_cannot_backfill_legacy(self):
        self.assertTrue(
            hasattr(self.validator, "validate_legacy_handoff_contract"),
            "production legacy-only validator API is missing",
        )
        validate_legacy = getattr(self.validator, "validate_legacy_handoff_contract")

        schema4 = schema4_contract(
            self.validator, self.handoff, independent_reviewer_agent="pi"
        )
        with self.assertRaisesRegex(AssertionError, "reviewer|product|identity|agent"):
            validate_legacy(schema4, "schema4-pi")

        schema5 = schema5_contract(self.validator, self.handoff)
        schema5["independent_reviewer_assignment"]["agent_product"] = "pi"
        with self.assertRaisesRegex(AssertionError, "agent_product|product"):
            validate_legacy(schema5, "schema5-pi")

        schema6 = schema6_contract(self.validator, self.handoff)
        schema6["reviewer_assignment"] = standard_reviewer_assignment(
            "pi", "pi-reviewer-02"
        )
        self.validator.validate_handoff_contract(schema6, "schema6-pi")

    def test_schema6_reviewer_assignment_is_fully_readonly(self):
        readonly_mutations = (
            (("review_purpose", "object"), "changed review object"),
            (("review_purpose", "decision"), "changed review decision"),
            (("agent_product",), "pi"),
            (("agent_instance_id",), "changed-reviewer-09"),
            (("agent_role",), "control-plane"),
            (("capability_profile",), "cohesive-medium"),
            (
                ("independence_requirement", "distinct_from"),
                ["executor_assignment"],
            ),
            (("result_authority",), "canonical-control-plane-decision"),
        )
        for changed_path, changed_value in readonly_mutations:
            before = schema6_contract(self.validator, self.handoff)
            after = copy.deepcopy(before)
            after["contract_revision"] += 1
            after["lifecycle_state"] = "ready-for-execution"
            after["next_owner"] = "external-agent"
            set_nested(after["reviewer_assignment"], changed_path, changed_value)
            with self.subTest(changed_path=changed_path):
                with self.assertRaisesRegex(
                    AssertionError, "readonly|reviewer_assignment"
                ):
                    self.validator.validate_transition(
                        before, after, "assignment-mutation"
                    )

    def test_schema6_pi_review_evidence_matches_assignment_without_promotion(self):
        data = schema6_contract(self.validator, self.handoff)
        data["reviewer_assignment"] = standard_reviewer_assignment(
            "pi", "pi-reviewer-02"
        )
        data.update(
            lifecycle_state="ready-for-brief",
            current_batch=2,
            contract_revision=4,
            last_review_result="pass",
            attempt_report_artifact=artifact("report.md"),
            last_review_artifact=artifact("review.md"),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            materialize_schema5_lease(data, root)
            report = root / "report.md"
            report.write_text(
                schema2_assignment_evidence_manifest(
                    "attempt-report",
                    "pass",
                    data["executor_assignment"],
                    contract_revision=1,
                ),
                encoding="utf-8",
            )
            data["attempt_report_artifact"]["sha256"] = hashlib.sha256(
                report.read_bytes()
            ).hexdigest()
            review = root / "review.md"
            review.write_text(
                schema2_assignment_evidence_manifest(
                    "batch-review", "pass", data["reviewer_assignment"]
                ),
                encoding="utf-8",
            )
            data["last_review_artifact"]["sha256"] = hashlib.sha256(
                review.read_bytes()
            ).hexdigest()
            self.validator.validate_handoff_contract(data, "schema6-pi-evidence")
            canonical_before = copy.deepcopy(data)
            self.validator.validate_evidence_artifacts(
                data, root, "schema6-pi-evidence"
            )
            self.assertEqual(data, canonical_before)

            review.write_text(
                schema2_assignment_evidence_manifest(
                    "batch-review",
                    "pass",
                    standard_reviewer_assignment("codex", "pi-reviewer-02"),
                ),
                encoding="utf-8",
            )
            data["last_review_artifact"]["sha256"] = hashlib.sha256(
                review.read_bytes()
            ).hexdigest()
            with self.assertRaisesRegex(
                AssertionError, "identity|role|profile|assignment"
            ):
                self.validator.validate_evidence_artifacts(
                    data, root, "schema6-pi-impersonation"
                )


    def test_schema4_agent_identity_fields_are_immutable(self):
        before = schema4_contract(self.validator, self.handoff)
        after = dict(before)
        after.update(
            lifecycle_state="ready-for-execution",
            contract_revision=before["contract_revision"] + 1,
            next_owner="external-agent",
            executor_agent="grok-cli",
            independent_reviewer_agent="codex",
        )
        with self.assertRaisesRegex(
            AssertionError,
            "readonly field changed: (executor_agent|independent_reviewer_agent)",
        ):
            self.validator._validate_legacy_transition(before, after, "identity-change")

    def test_attempt_report_manifest_binds_executor_identity_and_role(self):
        data = schema4_contract(
            self.validator, self.handoff, lifecycle_state="ready-for-review",
            contract_revision=2, next_owner="codex-brief-antigravity-review",
            attempt_report_artifact=artifact("report.md"),
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = root / "report.md"
            report.write_text(evidence_manifest("attempt-report", "pass"), encoding="utf-8")
            data["attempt_report_artifact"] = {
                "path": "report.md", "sha256": hashlib.sha256(report.read_bytes()).hexdigest(),
            }
            self.validator.validate_legacy_handoff_contract(data, "executor-evidence")
            self.validator._validate_legacy_evidence_artifacts(data, root, "executor-evidence")

            report.write_text(evidence_manifest(
                "attempt-report", "pass", agent_identity="grok-cli", agent_role="independent-reviewer",
            ), encoding="utf-8")
            data["attempt_report_artifact"]["sha256"] = hashlib.sha256(report.read_bytes()).hexdigest()
            with self.assertRaisesRegex(AssertionError, "identity|role|executor|impersonation"):
                self.validator._validate_legacy_evidence_artifacts(data, root, "executor-impersonation")

    def test_batch_review_rejects_executor_self_review_and_impersonation(self):
        data = schema4_contract(
            self.validator, self.handoff, lifecycle_state="awaiting-final-verification",
            current_batch=2, contract_revision=3, last_review_result="pass",
            next_owner="openspec-superpower-change",
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = root / "report.md"
            review = root / "review.md"
            report.write_text(evidence_manifest(
                "attempt-report", "pass", current_batch=2, contract_revision=1,
            ), encoding="utf-8")
            review.write_text(evidence_manifest(
                "batch-review", "pass", current_batch=2, contract_revision=2,
                agent_identity="antigravity-cli", agent_role="independent-reviewer",
            ), encoding="utf-8")
            data["attempt_report_artifact"] = {
                "path": "report.md", "sha256": hashlib.sha256(report.read_bytes()).hexdigest(),
            }
            data["last_review_artifact"] = {
                "path": "review.md", "sha256": hashlib.sha256(review.read_bytes()).hexdigest(),
            }
            self.validator.validate_legacy_handoff_contract(data, "review-impersonation")
            with self.assertRaisesRegex(AssertionError, "identity|reviewer|self-review|impersonation"):
                self.validator._validate_legacy_evidence_artifacts(data, root, "review-impersonation")

    def test_timeout_audit_binds_codex_decision_owner_for_shared_artifact(self):
        data = schema4_contract(
            self.validator, self.handoff, lifecycle_state="blocked", contract_revision=2,
            last_review_result="blocked", blocked_reason="executor timeout",
            blocker_owner="external-agent", resume_condition="redispatch",
            next_owner="codex-brief-antigravity-review",
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            timeout = root / "timeout.md"
            timeout.write_text(evidence_manifest("timeout-audit", "blocked"), encoding="utf-8")
            ref = {"path": "timeout.md", "sha256": hashlib.sha256(timeout.read_bytes()).hexdigest()}
            data["attempt_report_artifact"] = ref
            data["last_review_artifact"] = ref
            self.validator.validate_legacy_handoff_contract(data, "timeout-identity")
            self.validator._validate_legacy_evidence_artifacts(data, root, "timeout-identity")

    def test_fallback_scalar_parser_handles_yaml_booleans_and_null(self):
        self.assertIs(self.validator.parse_scalar("true"), True)
        self.assertIs(self.validator.parse_scalar("false"), False)
        self.assertIsNone(self.validator.parse_scalar("null"))

    def test_fail_transition_cannot_advance_batch(self):
        before = self.validator.extract_handoff_contract(self.handoff, "handoff")
        before.update(
            lifecycle_state="ready-for-review",
            last_review_result="not-run",
            attempt_report_artifact=artifact("docs/agent-collab/change/report.md"),
        )
        after = dict(before)
        after.update(
            lifecycle_state="needs-fix",
            last_review_result="fail",
            last_review_artifact=artifact("docs/review/fail.md"),
            attempt=before["attempt"] + 1,
            contract_revision=before["contract_revision"] + 1,
            next_owner="codex-brief-antigravity-review",
        )
        after["current_batch"] = before["current_batch"] + 1
        with self.assertRaisesRegex(AssertionError, "same batch"):
            self.validator.validate_transition(before, after, "invalid-fail")

    def test_final_batch_pass_hands_back_to_router(self):
        before = self.validator.extract_handoff_contract(self.handoff, "handoff")
        before.update(
            lifecycle_state="ready-for-review",
            current_batch=before["planned_batches"],
            last_review_result="not-run",
            attempt_report_artifact=artifact("docs/agent-collab/change/report.md"),
        )
        after = dict(before)
        after.update(
            lifecycle_state="awaiting-final-verification",
            last_review_result="pass",
            last_review_artifact=artifact("docs/review/batch.md"),
            contract_revision=before["contract_revision"] + 1,
            next_owner="openspec-superpower-change",
        )
        self.validator.validate_transition(before, after, "final-pass")

    def test_both_skills_publish_same_closure_fields(self):
        if not BRIEF_HANDOFF.is_file():
            self.skipTest("companion repository is not checked out")
        brief_handoff = BRIEF_HANDOFF.read_text(encoding="utf-8")
        for expected in (
            "schema_version: 6",
            "lifecycle_state:",
            "attempt:",
            "attempt_report_artifact:",
            "last_review_result:",
            "last_review_artifact:",
            "final_verification:",
            "final_verification_artifact:",
            "final_review_result:",
            "final_review_artifact:",
        ):
            self.assertIn(expected, self.handoff)
            self.assertIn(expected, brief_handoff)

    def test_execution_contract_rejects_unapproved_proposal_mode(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(
            mode="openspec-proposal",
            approval_status="proposed",
            executor="codex",
            governor="openspec-superpower-change",
        )
        with self.assertRaisesRegex(AssertionError, "execution contract"):
            self.validator.validate_handoff_contract(data, "proposal")

    def test_regular_transition_cannot_change_batch_attempt_or_owner(self):
        before = self.validator.extract_handoff_contract(self.handoff, "handoff")
        after = dict(before)
        after.update(
            lifecycle_state="ready-for-execution",
            current_batch=before["current_batch"] + 1,
            attempt=99,
            next_owner="user",
            contract_revision=before["contract_revision"] + 1,
        )
        with self.assertRaisesRegex(AssertionError, "same batch and attempt|next_owner"):
            self.validator.validate_transition(before, after, "illegal-jump")

    def test_blocked_contract_requires_blocked_review_result(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(
            lifecycle_state="blocked",
            last_review_result="pass",
            blocked_reason="dependency unavailable",
            blocker_owner="dependency",
            resume_condition="dependency restored",
            next_owner="user",
        )
        with self.assertRaisesRegex(AssertionError, "blocked|tuple"):
            self.validator.validate_handoff_contract(data, "blocked-pass")

    def test_compact_contract_still_requires_typed_evidence_fields(self):
        data = compact_schema6_contract(self.validator, self.handoff)
        data.update(
            step_critical="pytest",
            final_critical="pytest",
            stop_conditions="none",
            verification_strategy="run tests",
        )
        with self.assertRaisesRegex(AssertionError, "list|mapping"):
            self.validator.validate_handoff_contract(data, "untyped-compact")

    def test_complete_state_is_terminal(self):
        before = self.validator.extract_handoff_contract(self.handoff, "handoff")
        before.update(
            lifecycle_state="complete",
            current_batch=before["planned_batches"],
            last_review_result="pass",
            final_review_result="pass",
            final_verification="pass",
            attempt_report_artifact=artifact("docs/agent-collab/change/report.md"),
            last_review_artifact=artifact("docs/review/batch.md"),
            final_verification_artifact=artifact("docs/agent-collab/change/final-verification.md"),
            final_review_artifact=artifact("docs/review/final.md"),
            next_owner="user",
        )
        after = dict(before)
        after.update(attempt=2, contract_revision=before["contract_revision"] + 1)
        with self.assertRaisesRegex(AssertionError, "terminal"):
            self.validator.validate_transition(before, after, "mutate-complete")

    def test_change_id_must_be_path_safe_slug(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data["change_id"] = "../escape"
        with self.assertRaisesRegex(AssertionError, "change_id"):
            self.validator.validate_handoff_contract(data, "unsafe-change-id")

    def test_shared_handoff_contract_is_byte_identical(self):
        if not BRIEF_HANDOFF.is_file():
            self.skipTest("companion repository is not checked out")
        brief_handoff = BRIEF_HANDOFF.read_text(encoding="utf-8")
        self.assertEqual(self.handoff, brief_handoff)

    def test_shared_validator_core_is_byte_identical_when_companion_exists(self):
        brief_validator = BRIEF_ROOT / "scripts" / "validate_templates.py"
        if not brief_validator.is_file():
            self.skipTest("companion repository is not checked out")
        legacy_text = (ROOT / "scripts" / "legacy_handoff_validator.py").read_text(encoding="utf-8")
        brief_text = brief_validator.read_text(encoding="utf-8")

        openspec_core = legacy_text.split("START =", 1)[1].split("# END_SHARED_HANDOFF_CORE", 1)[0]
        brief_core = brief_text.split("START =", 1)[1].split("def validate_frontmatter", 1)[0]
        self.assertEqual(len(openspec_core.encode("utf-8")), 75245)
        self.assertEqual(openspec_core, brief_core)

    def test_final_gate_failure_can_return_to_fix_with_new_attempt(self):
        before = self._awaiting_contract("pass")
        after = dict(before)
        after.update(
            lifecycle_state="needs-fix",
            attempt=before["attempt"] + 1,
            contract_revision=before["contract_revision"] + 1,
            final_review_result="fail",
            final_review_artifact=artifact("docs/review/final-fail.md"),
            next_owner="openspec-superpower-change",
        )
        self.validator.validate_transition(before, after, "final-gate-fix")

    def test_all_external_profiles_require_nonblank_critical_commands(self):
        data = compact_schema6_contract(self.validator, self.handoff)
        data.update(step_critical=[], final_critical=[])
        with self.assertRaisesRegex(AssertionError, "step_critical|final_critical"):
            self.validator.validate_handoff_contract(data, "empty-critical")

        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(step_critical=["   "], final_critical=["\t"])
        with self.assertRaisesRegex(AssertionError, "non-blank"):
            self.validator.validate_handoff_contract(data, "blank-critical")

    def test_blank_stop_and_blocker_values_are_rejected(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data["stop_conditions"] = [" "]
        with self.assertRaisesRegex(AssertionError, "stop_conditions"):
            self.validator.validate_handoff_contract(data, "blank-stop")

        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(
            lifecycle_state="blocked",
            last_review_result="blocked",
            last_review_artifact=artifact("docs/review/blocked.md"),
            attempt_report_artifact=artifact("docs/agent-collab/change/report-abort.md"),
            blocked_reason=" ",
            blocker_owner="dependency",
            resume_condition="\t",
            next_owner="user",
        )
        with self.assertRaisesRegex(AssertionError, "blocked_reason|resume_condition"):
            self.validator.validate_handoff_contract(data, "blank-blocker")

    def test_boolean_is_not_a_positive_integer(self):
        for key in ("current_batch", "planned_batches", "attempt", "contract_revision"):
            data = self.validator.extract_handoff_contract(self.handoff, "handoff")
            data[key] = True
            with self.subTest(key=key):
                with self.assertRaisesRegex(AssertionError, "positive integer"):
                    self.validator.validate_handoff_contract(data, f"bool-{key}")

    def test_readonly_fields_must_match_exactly_without_duplicates(self):
        base = self.validator.extract_handoff_contract(self.handoff, "handoff")
        for readonly in (
            list(base["readonly_fields"]) + ["attempt"],
            list(base["readonly_fields"]) + [base["readonly_fields"][0]],
            list(base["readonly_fields"])[1:],
        ):
            data = dict(base)
            data["readonly_fields"] = readonly
            with self.subTest(readonly=readonly):
                with self.assertRaisesRegex(AssertionError, "readonly_fields"):
                    self.validator.validate_handoff_contract(data, "readonly-mismatch")

    def test_result_and_artifact_fields_are_strictly_paired(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data["last_review_artifact"] = artifact("docs/review/unexpected.md")
        with self.assertRaisesRegex(AssertionError, "last_review_artifact"):
            self.validator.validate_handoff_contract(data, "unexpected-review-artifact")

        data = self._awaiting_contract("pass")
        data["final_verification_artifact"] = None
        with self.assertRaisesRegex(AssertionError, "final_verification_artifact"):
            self.validator.validate_handoff_contract(data, "missing-final-evidence")

    def test_artifact_reference_must_be_safe_relative_path_and_sha256(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(
            lifecycle_state="ready-for-brief",
            last_review_result="pass",
            last_review_artifact={"path": "../escape", "sha256": "x"},
        )
        with self.assertRaisesRegex(AssertionError, "artifact|sha256|relative"):
            self.validator.validate_handoff_contract(data, "unsafe-artifact")

    def test_runtime_artifact_validation_checks_file_size_and_hash(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(
            lifecycle_state="ready-for-brief",
            current_batch=2,
            contract_revision=4,
            last_review_result="pass",
            attempt_report_artifact=artifact("docs/agent-collab/change/report.md"),
            last_review_artifact=artifact("docs/review/batch.md"),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            materialize_schema5_lease(data if "data" in locals() else current, root)
            report = root / "docs" / "agent-collab" / "change" / "report.md"
            report.parent.mkdir(parents=True)
            report.write_text(
                schema5_evidence_manifest(
                    "attempt-report", "pass", contract_revision=1
                ),
                encoding="utf-8",
            )
            data["attempt_report_artifact"]["sha256"] = hashlib.sha256(
                report.read_bytes()
            ).hexdigest()
            review = root / "docs" / "review" / "batch.md"
            review.parent.mkdir(parents=True)
            review.write_text(
                schema5_evidence_manifest(
                    "batch-review", "pass", contract_revision=2
                ),
                encoding="utf-8",
            )
            data["last_review_artifact"]["sha256"] = hashlib.sha256(review.read_bytes()).hexdigest()
            self.validator.validate_evidence_artifacts(data, root, "runtime")
            data["last_review_artifact"]["sha256"] = "0" * 64
            with self.assertRaisesRegex(AssertionError, "sha256"):
                self.validator.validate_evidence_artifacts(data, root, "runtime")

    def _awaiting_contract(self, verification: str = "pending") -> dict:
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(
            lifecycle_state="awaiting-final-verification",
            current_batch=data["planned_batches"],
            last_review_result="pass",
            attempt_report_artifact=artifact("docs/agent-collab/change/report.md"),
            last_review_artifact=artifact("docs/review/batch.md"),
            final_verification=verification,
            final_verification_artifact=(
                artifact("docs/agent-collab/change/final-verification.md")
                if verification != "pending" else None
            ),
            final_review_result="pending",
            final_review_artifact=None,
            next_owner="openspec-superpower-change",
        )
        return data

    def test_final_verification_pass_can_be_persisted_before_final_review(self):
        before = self._awaiting_contract()
        after = self._awaiting_contract("pass")
        after["contract_revision"] = before["contract_revision"] + 1
        self.validator.validate_transition(before, after, "persist-final-verification")

    def test_complete_requires_persisted_verification_and_all_artifacts(self):
        before = self._awaiting_contract()
        after = self._awaiting_contract("pass")
        after.update(
            lifecycle_state="complete",
            final_review_result="pass",
            final_review_artifact=artifact("docs/review/final.md"),
            next_owner="user",
            contract_revision=before["contract_revision"] + 1,
        )
        with self.assertRaisesRegex(AssertionError, "persisted final verification"):
            self.validator.validate_transition(before, after, "atomic-complete")

        before = self._awaiting_contract("pass")
        after = dict(before)
        after.update(
            lifecycle_state="complete",
            final_review_result="pass",
            final_review_artifact=artifact("docs/review/final.md"),
            next_owner="user",
            contract_revision=before["contract_revision"] + 1,
        )
        self.validator.validate_transition(before, after, "evidenced-complete")

    def test_batch_blocked_cannot_resume_directly_to_review(self):
        before = self.validator.extract_handoff_contract(self.handoff, "handoff")
        before.update(
            lifecycle_state="blocked",
            last_review_result="blocked",
            attempt_report_artifact=artifact("docs/agent-collab/change/abort.md"),
            last_review_artifact=artifact("docs/review/blocked.md"),
            blocked_reason="dependency unavailable",
            blocker_owner="dependency",
            resume_condition="dependency restored",
            next_owner="user",
        )
        after = dict(before)
        after.update(
            lifecycle_state="ready-for-review",
            last_review_result="not-run",
            last_review_artifact=None,
            blocked_reason=None,
            blocker_owner="none",
            resume_condition=None,
            next_owner="codex-brief-antigravity-review",
            attempt=before["attempt"] + 1,
            contract_revision=before["contract_revision"] + 1,
        )
        with self.assertRaisesRegex(AssertionError, "invalid lifecycle transition"):
            self.validator.validate_transition(before, after, "skip-report")

    def test_needs_fix_accepts_batch_and_each_final_failure_stage(self):
        batch = self.validator.extract_handoff_contract(self.handoff, "handoff")
        batch.update(
            lifecycle_state="needs-fix",
            last_review_result="fail",
            attempt_report_artifact=artifact("docs/agent-collab/change/report.md"),
            last_review_artifact=artifact("docs/review/batch-fail.md"),
        )
        self.validator.validate_handoff_contract(batch, "batch-fail")

        verification = self._awaiting_contract()
        verification.update(
            lifecycle_state="needs-fix",
            final_verification="fail",
            final_verification_artifact=artifact("docs/agent-collab/change/final-verification-fail.md"),
        )
        self.validator.validate_handoff_contract(verification, "verification-fail")

        review = self._awaiting_contract("pass")
        review.update(
            lifecycle_state="needs-fix",
            final_review_result="fail",
            final_review_artifact=artifact("docs/review/final-fail.md"),
        )
        self.validator.validate_handoff_contract(review, "final-review-fail")

    def test_blocked_accepts_batch_and_each_final_block_stage(self):
        common = {
            "lifecycle_state": "blocked",
            "blocked_reason": "dependency unavailable",
            "blocker_owner": "dependency",
            "resume_condition": "dependency restored",
            "next_owner": "user",
        }
        batch = self.validator.extract_handoff_contract(self.handoff, "handoff")
        batch.update(
            **common,
            last_review_result="blocked",
            attempt_report_artifact=artifact("docs/agent-collab/change/abort.md"),
            last_review_artifact=artifact("docs/review/batch-blocked.md"),
        )
        self.validator.validate_handoff_contract(batch, "batch-blocked")

        verification = self._awaiting_contract()
        verification.update(
            **common,
            final_verification="blocked",
            final_verification_artifact=artifact("docs/agent-collab/change/final-verification-blocked.md"),
        )
        self.validator.validate_handoff_contract(verification, "verification-blocked")

        review = self._awaiting_contract("pass")
        review.update(
            **common,
            final_review_result="blocked",
            final_review_artifact=artifact("docs/review/final-blocked.md"),
        )
        self.validator.validate_handoff_contract(review, "final-review-blocked")

    def test_preflight_blocked_does_not_require_an_attempt_report(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(
            lifecycle_state="blocked",
            last_review_result="blocked",
            last_review_artifact=artifact("docs/review/preflight-blocked.md"),
            blocked_reason="brief has an unauthorized git step",
            blocker_owner="codex-brief-antigravity-review",
            resume_condition="brief revised and preflight rerun",
            next_owner="codex-brief-antigravity-review",
        )
        self.assertIsNone(data["attempt_report_artifact"])
        self.validator.validate_handoff_contract(data, "preflight-blocked")

    def test_final_review_blocked_resume_preserves_verification_evidence(self):
        before = self._awaiting_contract("pass")
        before.update(
            lifecycle_state="blocked",
            final_review_result="blocked",
            final_review_artifact=artifact("docs/review/final-blocked.md"),
            blocked_reason="reviewer unavailable",
            blocker_owner="dependency",
            resume_condition="reviewer available",
            next_owner="user",
        )
        after = dict(before)
        after.update(
            lifecycle_state="awaiting-final-verification",
            final_review_result="pending",
            final_review_artifact=None,
            blocked_reason=None,
            blocker_owner="none",
            resume_condition=None,
            next_owner="openspec-superpower-change",
            contract_revision=before["contract_revision"] + 1,
        )
        self.validator.validate_transition(before, after, "resume-final-review")

        replaced = dict(after)
        replaced["attempt_report_artifact"] = artifact("docs/agent-collab/change/replacement-report.md")
        replaced["last_review_artifact"] = artifact("docs/review/replacement-batch.md")
        with self.assertRaisesRegex(AssertionError, "cannot rewrite"):
            self.validator.validate_transition(before, replaced, "resume-final-review-rewrite")

    def test_runtime_artifact_validation_rejects_missing_empty_and_symlink_escape(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(
            lifecycle_state="ready-for-brief",
            current_batch=2,
            contract_revision=4,
            last_review_result="pass",
            attempt_report_artifact=artifact("docs/agent-collab/change/report.md"),
            last_review_artifact=artifact("docs/review/batch.md"),
        )
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "root"
            root.mkdir()
            materialize_schema5_lease(data, root)
            with self.assertRaisesRegex(AssertionError, "exist and be non-empty"):
                self.validator.validate_evidence_artifacts(data, root, "missing")

            report = root / "docs" / "agent-collab" / "change" / "report.md"
            review = root / "docs" / "review" / "batch.md"
            report.parent.mkdir(parents=True)
            review.parent.mkdir(parents=True)
            report.write_text(schema5_evidence_manifest("attempt-report", "pass"), encoding="utf-8")
            review.write_text("", encoding="utf-8")
            data["attempt_report_artifact"]["sha256"] = hashlib.sha256(report.read_bytes()).hexdigest()
            with self.assertRaisesRegex(AssertionError, "exist and be non-empty"):
                self.validator.validate_evidence_artifacts(data, root, "empty")

            outside = base / "outside.md"
            outside.write_text("outside\n", encoding="utf-8")
            review.unlink()
            review.symlink_to(outside)
            data["last_review_artifact"]["sha256"] = hashlib.sha256(outside.read_bytes()).hexdigest()
            with self.assertRaisesRegex(AssertionError, "outside artifact root"):
                self.validator.validate_evidence_artifacts(data, root, "symlink")

    def test_nonfinal_batch_promotion_requires_review_pass_and_keeps_decision_evidence(self):
        before = self.validator.extract_handoff_contract(self.handoff, "handoff")
        before.update(
            lifecycle_state="ready-for-review",
            attempt_report_artifact=artifact("docs/agent-collab/change/report.md"),
            next_owner="codex-brief-antigravity-review",
        )
        after = dict(before)
        after.update(
            lifecycle_state="ready-for-brief",
            current_batch=before["current_batch"] + 1,
            attempt=1,
            contract_revision=before["contract_revision"] + 1,
            attempt_report_artifact=None,
            last_review_result="not-run",
            last_review_artifact=None,
            next_owner="codex-brief-antigravity-review",
        )

        with self.assertRaisesRegex(AssertionError, "Review PASS|review evidence"):
            self.validator.validate_transition(before, after, "promote-without-review")

    def test_batch_decision_cannot_replace_the_report_that_was_reviewed(self):
        before = self.validator.extract_handoff_contract(self.handoff, "handoff")
        before.update(
            lifecycle_state="ready-for-review",
            current_batch=before["planned_batches"],
            attempt_report_artifact=artifact("docs/agent-collab/change/original-report.md"),
            next_owner="codex-brief-antigravity-review",
        )
        after = dict(before)
        after.update(
            lifecycle_state="awaiting-final-verification",
            contract_revision=before["contract_revision"] + 1,
            attempt_report_artifact=artifact("docs/agent-collab/change/replacement-report.md"),
            last_review_result="pass",
            last_review_artifact=artifact("docs/review/batch-pass.md"),
            next_owner="openspec-superpower-change",
        )

        with self.assertRaisesRegex(AssertionError, "attempt_report_artifact|reviewed Report"):
            self.validator.validate_transition(before, after, "replace-reviewed-report")

    def test_final_review_cannot_start_in_the_revision_that_first_persists_verification_pass(self):
        before = self._awaiting_contract()
        after = dict(before)
        after.update(
            lifecycle_state="blocked",
            contract_revision=before["contract_revision"] + 1,
            final_verification="pass",
            final_verification_artifact=artifact("docs/agent-collab/change/final-verification.md"),
            final_review_result="blocked",
            final_review_artifact=artifact("docs/review/final-review-blocked.md"),
            blocked_reason="reviewer unavailable",
            blocker_owner="dependency",
            resume_condition="reviewer available",
            next_owner="user",
        )

        with self.assertRaisesRegex(AssertionError, "persisted final verification|final Review"):
            self.validator.validate_transition(before, after, "atomic-final-verification-and-review")

    def test_blocked_self_transition_cannot_change_gate_tuple_or_evidence(self):
        before = self.validator.extract_handoff_contract(self.handoff, "handoff")
        before.update(
            lifecycle_state="blocked",
            current_batch=before["planned_batches"],
            attempt_report_artifact=artifact("docs/agent-collab/change/report-abort.md"),
            last_review_result="blocked",
            last_review_artifact=artifact("docs/review/batch-blocked.md"),
            blocked_reason="batch dependency unavailable",
            blocker_owner="dependency",
            resume_condition="batch dependency restored",
            next_owner="user",
        )
        after = dict(before)
        after.update(
            contract_revision=before["contract_revision"] + 1,
            last_review_result="pass",
            last_review_artifact=artifact("docs/review/fabricated-batch-pass.md"),
            final_verification="pass",
            final_verification_artifact=artifact("docs/agent-collab/change/fabricated-final-verification.md"),
            final_review_result="blocked",
            final_review_artifact=artifact("docs/review/final-review-blocked.md"),
            blocked_reason="final reviewer unavailable",
            resume_condition="final reviewer available",
        )

        with self.assertRaisesRegex(AssertionError, "blocked self-transition|result tuple|evidence"):
            self.validator.validate_transition(before, after, "rewrite-blocked-stage")

    def test_runtime_complete_snapshot_rejects_reused_artifact_with_mismatched_role_and_result(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            evidence = root / "evidence.md"
            evidence.write_text(
                "# Review Result: FAIL\nNo verification commands were run.\n",
                encoding="utf-8",
            )
            shared_ref = {
                "path": "evidence.md",
                "sha256": hashlib.sha256(evidence.read_bytes()).hexdigest(),
            }
            data.update(
                lifecycle_state="complete",
                current_batch=data["planned_batches"],
                attempt_report_artifact=dict(shared_ref),
                last_review_result="pass",
                last_review_artifact=dict(shared_ref),
                final_verification="pass",
                final_verification_artifact=dict(shared_ref),
                final_review_result="pass",
                final_review_artifact=dict(shared_ref),
                next_owner="user",
            )

            with self.assertRaisesRegex(AssertionError, "artifact|evidence|result|role|distinct"):
                self.validator.validate_handoff_contract(data, "mixed-complete")
                self.validator.validate_evidence_artifacts(data, root, "mixed-complete")

    def test_runtime_evidence_manifest_binds_artifact_role_and_result(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(
            lifecycle_state="complete",
            current_batch=data["planned_batches"],
            contract_revision=5,
            last_review_result="pass",
            final_verification="pass",
            final_review_result="pass",
            next_owner="user",
        )
        specs = {
            "attempt_report_artifact": ("attempt-report.md", "attempt-report", "pass", 1),
            "last_review_artifact": ("batch-review.md", "batch-review", "pass", 2),
            "final_verification_artifact": ("final-verification.md", "final-verification", "pass", 3),
            "final_review_artifact": ("final-review.md", "final-review", "fail", 4),
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            materialize_schema5_lease(data if "data" in locals() else current, root)
            for key, (path, role, result, revision) in specs.items():
                target = root / path
                target.write_text(
                    schema5_evidence_manifest(role, result, current_batch=2, contract_revision=revision),
                    encoding="utf-8",
                )
                data[key] = {"path": path, "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
            self.validator.validate_handoff_contract(data, "distinct-complete")
            with self.assertRaisesRegex(AssertionError, "evidence result"):
                self.validator.validate_evidence_artifacts(data, root, "distinct-complete")

    def test_timeout_audit_can_bind_report_and_review_without_other_role_reuse(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            materialize_schema5_lease(data if "data" in locals() else current, root)
            timeout = root / "timeout-audit.md"
            timeout.write_text(schema5_evidence_manifest("timeout-audit", "blocked"), encoding="utf-8")
            ref = {"path": timeout.name, "sha256": hashlib.sha256(timeout.read_bytes()).hexdigest()}
            data.update(
                lifecycle_state="blocked",
                contract_revision=2,
                attempt_report_artifact=dict(ref),
                last_review_result="blocked",
                last_review_artifact=dict(ref),
                blocked_reason="external agent timed out",
                blocker_owner="external-agent",
                resume_condition="timeout audit resolved",
                next_owner="codex-brief-antigravity-review",
            )
            self.validator.validate_handoff_contract(data, "timeout")
            self.validator.validate_evidence_artifacts(data, root, "timeout")

        conflicting = dict(data)
        conflicting["last_review_artifact"] = dict(data["last_review_artifact"])
        conflicting["last_review_artifact"]["sha256"] = "c" * 64
        with self.assertRaisesRegex(AssertionError, "distinct by role"):
            self.validator.validate_handoff_contract(conflicting, "timeout-conflict")

    def test_complete_rejects_preflight_review_as_batch_review_evidence(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        data.update(
            lifecycle_state="complete",
            current_batch=data["planned_batches"],
            contract_revision=5,
            last_review_result="pass",
            final_verification="pass",
            final_review_result="pass",
            next_owner="user",
        )
        specs = {
            "attempt_report_artifact": ("attempt.md", "attempt-report", "pass", 1),
            "last_review_artifact": ("preflight.md", "preflight-review", "pass", 2),
            "final_verification_artifact": ("verification.md", "final-verification", "pass", 3),
            "final_review_artifact": ("final-review.md", "final-review", "pass", 4),
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            materialize_schema5_lease(data if "data" in locals() else current, root)
            for key, (path, role, result, revision) in specs.items():
                target = root / path
                target.write_text(
                    schema5_evidence_manifest(role, result, current_batch=2, contract_revision=revision),
                    encoding="utf-8",
                )
                data[key] = {"path": path, "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
            self.validator.validate_handoff_contract(data, "preflight-as-batch")
            with self.assertRaisesRegex(AssertionError, "evidence role|batch-review"):
                self.validator.validate_evidence_artifacts(data, root, "preflight-as-batch")

    def test_timeout_audit_is_blocked_only_and_cannot_satisfy_complete(self):
        data = self.validator.extract_handoff_contract(self.handoff, "handoff")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            timeout = root / "timeout.md"
            timeout.write_text(evidence_manifest("timeout-audit", "pass"), encoding="utf-8")
            shared = {"path": timeout.name, "sha256": hashlib.sha256(timeout.read_bytes()).hexdigest()}
            data.update(
                lifecycle_state="complete",
                current_batch=data["planned_batches"],
                attempt_report_artifact=dict(shared),
                last_review_result="pass",
                last_review_artifact=dict(shared),
                final_verification="pass",
                final_verification_artifact=artifact("verification.md"),
                final_review_result="pass",
                final_review_artifact=artifact("final-review.md"),
                next_owner="user",
            )
            with self.assertRaisesRegex(AssertionError, "timeout-audit|distinct|blocked"):
                self.validator.validate_handoff_contract(data, "timeout-complete")

    def test_runtime_rejects_stale_batch_and_attempt_evidence(self):
        data = self._awaiting_contract()
        data.update(attempt=9, contract_revision=10)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            materialize_schema5_lease(data if "data" in locals() else current, root)
            specs = {
                "attempt_report_artifact": ("report.md", "attempt-report", 1),
                "last_review_artifact": ("review.md", "batch-review", 2),
            }
            for key, (path, role, revision) in specs.items():
                target = root / path
                target.write_text(
                    schema5_evidence_manifest(role, "pass", current_batch=1, attempt=1, contract_revision=revision),
                    encoding="utf-8",
                )
                data[key] = {"path": path, "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
            with self.assertRaisesRegex(AssertionError, "required batch|required attempt"):
                self.validator.validate_evidence_artifacts(data, root, "stale-evidence")

    def test_runtime_complete_requires_and_validates_previous_status(self):
        previous = self._awaiting_contract("pass")
        previous["contract_revision"] = 4
        current = dict(previous)
        current.update(
            lifecycle_state="complete",
            contract_revision=5,
            final_review_result="pass",
            final_review_artifact=artifact("final-review.md"),
            next_owner="user",
        )
        previous_bytes = b"canonical previous status revision 4\n"
        previous_sha = hashlib.sha256(previous_bytes).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            materialize_schema5_lease(data if "data" in locals() else current, root)
            specs = {
                "attempt_report_artifact": ("report.md", "attempt-report", "pass", 1, "b" * 64),
                "last_review_artifact": ("batch-review.md", "batch-review", "pass", 2, "c" * 64),
                "final_verification_artifact": ("verification.md", "final-verification", "pass", 3, "d" * 64),
                "final_review_artifact": ("final-review.md", "final-review", "pass", 4, previous_sha),
            }
            for key, (path, role, result, revision, source_sha) in specs.items():
                target = root / path
                target.write_text(
                    schema5_evidence_manifest(
                        role,
                        result,
                        current_batch=2,
                        contract_revision=revision,
                        canonical_sha256=source_sha,
                    ),
                    encoding="utf-8",
                )
                current[key] = {"path": path, "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
            previous.update(
                attempt_report_artifact=current["attempt_report_artifact"],
                last_review_artifact=current["last_review_artifact"],
                final_verification_artifact=current["final_verification_artifact"],
            )
            with self.assertRaisesRegex(AssertionError, "requires previous canonical status"):
                self.validator.validate_evidence_artifacts(current, root, "complete-without-history")
            self.validator.validate_evidence_artifacts(
                current,
                root,
                "complete-with-history",
                previous=previous,
                previous_status_sha256=previous_sha,
            )

    def test_previous_status_binds_nonfinal_promotion_to_reviewed_attempt(self):
        previous = self.validator.extract_handoff_contract(self.handoff, "handoff")
        previous.update(
            lifecycle_state="ready-for-review",
            attempt=3,
            contract_revision=3,
            attempt_report_artifact=artifact("report.md"),
            next_owner="codex-brief-antigravity-review",
        )
        current = dict(previous)
        current.update(
            lifecycle_state="ready-for-brief",
            current_batch=2,
            attempt=1,
            contract_revision=4,
            last_review_result="pass",
            last_review_artifact=artifact("review.md"),
            next_owner="codex-brief-antigravity-review",
        )
        previous_sha = hashlib.sha256(b"reviewed attempt 3 status\n").hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            materialize_schema5_lease(data if "data" in locals() else current, root)
            report = root / "report.md"
            review = root / "review.md"
            report.write_text(
                schema5_evidence_manifest("attempt-report", "pass", attempt=2, contract_revision=1),
                encoding="utf-8",
            )
            review.write_text(
                schema5_evidence_manifest(
                    "batch-review",
                    "pass",
                    attempt=2,
                    contract_revision=3,
                    canonical_sha256=previous_sha,
                ),
                encoding="utf-8",
            )
            report_ref = {"path": report.name, "sha256": hashlib.sha256(report.read_bytes()).hexdigest()}
            review_ref = {"path": review.name, "sha256": hashlib.sha256(review.read_bytes()).hexdigest()}
            previous["attempt_report_artifact"] = report_ref
            current["attempt_report_artifact"] = report_ref
            current["last_review_artifact"] = review_ref
            with self.assertRaisesRegex(AssertionError, "wrong source attempt"):
                self.validator.validate_evidence_artifacts(
                    current,
                    root,
                    "wrong-attempt-promotion",
                    previous=previous,
                    previous_status_sha256=previous_sha,
                )

    def test_major_self_evolution_requires_specific_validated_contract(self):
        rule = " ".join((ROOT / "references" / "self-evolution-rule.md").read_text(encoding="utf-8").split())
        self.assertIn("openspec validate <change-id> --strict", rule)
        self.assertIn("已批准 <change-id>", rule)
        self.assertNotIn("after user approval or an explicitly approved", rule)

    def test_openspec_closeout_requires_task_reconciliation_and_archive_validation(self):
        normalized_completion = " ".join(self.completion.split())
        self.assertIn("tasks.md", normalized_completion)
        self.assertIn("openspec archive <change-id>", normalized_completion)
        self.assertIn("openspec validate --specs --strict", normalized_completion)

    def test_focused_preflight_semantic_fixture_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan = root / "docs" / "plan.md"
            review = root / "reviews" / "root.md"
            plan.parent.mkdir()
            review.parent.mkdir()
            plan.write_bytes(b"corrected plan revision\n")
            reviewer = {
                "agent_product": "codex",
                "agent_instance_id": "codex-reviewer-01",
                "agent_role": "independent-reviewer",
                "capability_profile": "control-plane-high",
            }
            historical_root = {
                "path": "docs/plan.md",
                "sha256": hashlib.sha256(b"original plan revision\n").hexdigest(),
            }
            parent = {
                "lineage_root_revision": historical_root,
                "reviewer_identity": reviewer,
                "finding_completeness": True,
            }
            review.write_text(
                json.dumps(parent, sort_keys=True), encoding="utf-8"
            )
            valid = {
                "review_mode": "FOCUSED_RECHECK",
                "attempt": 2,
                "same_reviewer_instance": True,
                "reviewer_identity": reviewer,
                "lineage_root_revision": historical_root,
                "reviewed_revision": {
                    "path": "docs/plan.md",
                    "sha256": hashlib.sha256(plan.read_bytes()).hexdigest(),
                },
                "parent_review": {
                    "path": "reviews/root.md",
                    "sha256": hashlib.sha256(review.read_bytes()).hexdigest(),
                },
                "mechanical_self_check": True,
                "diff_within_declared_corrections": True,
                "declared_correction_set": ["F-1:Plan section 2"],
                "protected_boundaries": {
                    boundary: "unchanged" for boundary in PREFLIGHT_BOUNDARIES
                },
            }
            self.assertTrue(
                _focused_preflight_fixture_eligible(
                    root, valid, "codex-author-01", "codex-executor-01"
                )
            )
            forged_review = review.with_name("forged.md")
            forged_parent = copy.deepcopy(parent)
            forged_parent["reviewer_identity"]["agent_instance_id"] = "attacker-reviewer"
            forged_review.write_text(
                json.dumps(forged_parent, sort_keys=True), encoding="utf-8"
            )
            real_open = os.open
            parent_leaf_opens = 0

            def replace_after_parent_open(path, flags, *args, **kwargs):
                nonlocal parent_leaf_opens
                descriptor = real_open(path, flags, *args, **kwargs)
                if path == review.name:
                    parent_leaf_opens += 1
                    if parent_leaf_opens == 1:
                        os.replace(forged_review, review)
                return descriptor

            with mock.patch("os.open", side_effect=replace_after_parent_open):
                self.assertTrue(
                    _focused_preflight_fixture_eligible(
                        root, valid, "codex-author-01", "codex-executor-01"
                    )
                )
            self.assertEqual(1, parent_leaf_opens)
            review.write_text(json.dumps(parent, sort_keys=True), encoding="utf-8")

            mutations = (
                ("current SHA", lambda r: r["reviewed_revision"].update(sha256="0" * 64)),
                ("path drift", lambda r: r["reviewed_revision"].update(path="docs/other.md")),
                ("parent SHA", lambda r: r["parent_review"].update(sha256="0" * 64)),
                ("reviewer replacement", lambda r: r["reviewer_identity"].update(agent_instance_id="codex-reviewer-02")),
                ("author reuse", lambda r: r["reviewer_identity"].update(agent_instance_id="codex-author-01")),
                ("boundary change", lambda r: r["protected_boundaries"].update(scope="changed")),
                ("undeclared diff", lambda r: r.update(diff_within_declared_corrections=False)),
                ("missing legacy metadata", lambda r: r.pop("parent_review")),
                ("invalid retry", lambda r: r.update(attempt=3)),
            )
            for label, mutate in mutations:
                candidate = copy.deepcopy(valid)
                mutate(candidate)
                with self.subTest(label=label):
                    self.assertFalse(
                        _focused_preflight_fixture_eligible(
                            root, candidate, "codex-author-01", "codex-executor-01",
                        )
                    )

            for label, mutate_parent in (
                ("parent root metadata", lambda p: p["lineage_root_revision"].update(sha256="f" * 64)),
                ("parent reviewer metadata", lambda p: p["reviewer_identity"].update(agent_instance_id="codex-reviewer-02")),
                ("incomplete full review", lambda p: p.update(finding_completeness=False)),
            ):
                forged_parent = copy.deepcopy(parent)
                mutate_parent(forged_parent)
                review.write_text(json.dumps(forged_parent, sort_keys=True), encoding="utf-8")
                candidate = copy.deepcopy(valid)
                candidate["parent_review"]["sha256"] = hashlib.sha256(review.read_bytes()).hexdigest()
                with self.subTest(label=label):
                    self.assertFalse(
                        _focused_preflight_fixture_eligible(
                            root, candidate, "codex-author-01", "codex-executor-01",
                        )
                    )
            review.write_text(json.dumps(parent, sort_keys=True), encoding="utf-8")

            link = root / "docs" / "linked.md"
            link.symlink_to(plan)
            symlinked = copy.deepcopy(valid)
            symlinked["lineage_root_revision"]["path"] = "docs/linked.md"
            symlinked["reviewed_revision"]["path"] = "docs/linked.md"
            self.assertFalse(
                _focused_preflight_fixture_eligible(
                    root, symlinked, "codex-author-01", "codex-executor-01",
                )
            )

            outside = root / "outside"
            outside.mkdir()
            (outside / "plan.md").write_bytes(plan.read_bytes())
            (root / "linked-parent").symlink_to(outside, target_is_directory=True)
            escaped = copy.deepcopy(valid)
            escaped["lineage_root_revision"]["path"] = "linked-parent/plan.md"
            escaped["reviewed_revision"]["path"] = "linked-parent/plan.md"
            escaped_parent = copy.deepcopy(parent)
            escaped_parent["lineage_root_revision"] = escaped["lineage_root_revision"]
            review.write_text(json.dumps(escaped_parent, sort_keys=True), encoding="utf-8")
            escaped["parent_review"]["sha256"] = hashlib.sha256(review.read_bytes()).hexdigest()
            self.assertFalse(
                _focused_preflight_fixture_eligible(
                    root, escaped, "codex-author-01", "codex-executor-01",
                )
            )

    def test_brief_trigger_excludes_state_changing_and_final_completion(self):
        if not (BRIEF_ROOT / "SKILL.md").is_file():
            self.skipTest("companion repository is not checked out")
        description = (BRIEF_ROOT / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
        for expected in (
            "non-state-changing", "read-only", "does not request fixes",
            "final completion", "valid Handoff Contract", "file edits",
            "workflow/template changes",
        ):
            self.assertIn(expected, description)


    def _valid_lease(self):
        return {
            "decision_id": "decision-001",
            "artifact_revision": 2,
            "artifact_sha256": "a" * 64,
            "approved_scope": "approved source implementation",
            "approved_actions": ["run-safe-tests", "fix-review-finding"],
            "risk_profile": "standard",
            "decision_source": "ai-proposed/user-approved",
            "owner_instance_id": "codex-control-01",
            "status": "valid",
            "invalidation_conditions": ["scope-change", "risk-change", "user-correction"],
        }

    def _valid_review_evidence(self):
        return {
            "actual_diff_inspected": True,
            "production_wiring_trace": ["source -> transform -> runtime"],
            "critical_reruns": ["python3 -m unittest focused -v"],
            "independent_probe": {
                "kind": "adversarial",
                "command": "probe --bounded-input",
                "result": "pass",
            },
            "copy_fields": {
                "expected": ["id", "version"],
                "observed": ["id", "version"],
            },
            "claims": [{
                "claim": "restart recovery",
                "mechanism": "runner retry state machine",
                "evidence": "focused recovery probe",
            }],
        }

    def _schema5_contract(self):
        data = schema5_contract(self.validator, self.handoff)
        for key in (
            "executor_agent", "independent_reviewer_agent", "decision_owner",
        ):
            data.pop(key, None)
        data.update({
            "schema_version": 5,
            "control_plane_owner": {
                "agent_product": "codex",
                "agent_instance_id": "codex-control-01",
                "agent_role": "control-plane",
                "capability_profile": "control-plane-high",
            },
            "executor_assignment": {
                "agent_product": "codex",
                "agent_instance_id": "codex-executor-01",
                "agent_role": "executor",
                "capability_profile": "cohesive-medium",
            },
            "independent_reviewer_assignment": {
                "agent_product": "codex",
                "agent_instance_id": "codex-reviewer-01",
                "agent_role": "independent-reviewer",
                "capability_profile": "control-plane-high",
            },
            "decision_source": "ai-proposed/user-approved",
            "confirmation_lease": {
                "decision_id": "decision-001",
                "path": "docs/agent-collab/add-example-change/confirmation-lease.md",
                "sha256": "c" * 64,
            },
        })
        data["readonly_fields"] = list(self.validator.SCHEMA5_IMMUTABLE_FIELDS)
        return data

    def test_tiered_01_platform_permission_reuses_safe_command_lease(self):
        validate = getattr(self.validator, "validate_confirmation_lease", None)
        self.assertTrue(callable(validate), "Confirmation Lease behavior is not implemented")
        result = validate(self._valid_lease(), {
            "action": "run-safe-tests",
            "artifact_revision": 2,
            "artifact_sha256": "a" * 64,
            "scope": "approved source implementation",
            "risk_profile": "standard",
            "platform_authorized": True,
            "business_authorized": False,
        })
        self.assertEqual("reuse", result)

    def test_tiered_02_platform_permission_cannot_authorize_production_deletion(self):
        validate = getattr(self.validator, "validate_confirmation_lease", None)
        self.assertTrue(callable(validate), "layered authorization behavior is not implemented")
        with self.assertRaisesRegex(AssertionError, "business/production authorization"):
            validate(self._valid_lease(), {
                "action": "production-deletion",
                "artifact_revision": 2,
                "artifact_sha256": "a" * 64,
                "scope": "approved source implementation",
                "risk_profile": "strict",
                "platform_authorized": True,
                "business_authorized": False,
            })

    def test_explicit_external_action_reuses_only_its_covered_authority(self):
        lease = self._valid_lease()
        lease["approved_actions"] = ["external-message"]
        context = {
            "action": "external-message", "artifact_revision": 2,
            "artifact_sha256": "a" * 64,
            "scope": lease["approved_scope"], "risk_profile": "standard",
            "platform_authorized": True, "business_authorized": True,
        }
        self.assertEqual("reuse", self.validator.validate_confirmation_lease(lease, context))
        with self.assertRaisesRegex(AssertionError, "business/production authorization"):
            self.validator.validate_confirmation_lease(
                lease, {**context, "business_authorized": False})
        with self.assertRaisesRegex(AssertionError, "invalidated"):
            self.validator.validate_confirmation_lease(self._valid_lease(), context)

    def test_authorization_reuse_preserves_exact_bindings_and_invalidation(self):
        lease = self._valid_lease()
        context = {
            "action": "fix-review-finding", "artifact_revision": 2,
            "artifact_sha256": "a" * 64,
            "scope": lease["approved_scope"], "risk_profile": "standard",
        }
        self.assertEqual("reuse", self.validator.validate_confirmation_lease(lease, context))
        mutations = {
            "artifact_revision": 3, "artifact_sha256": "b" * 64,
            "scope": "another publication target", "risk_profile": "strict",
            "action": "unapproved-action",
            **{flag: True for flag in (
                "scope_changed", "acceptance_changed", "risk_changed",
                "production_impact_changed", "credentials_changed",
                "external_side_effect_changed", "destructive_git_changed",
                "contradictory_evidence", "user_decision_changed",
            )},
        }
        for key, value in mutations.items():
            with self.subTest(key=key), self.assertRaisesRegex(AssertionError, "invalidated"):
                self.validator.validate_confirmation_lease(lease, {**context, key: value})
        for key, value in (("decision_source", "revoked"),
                           ("decision_source", "deferred"), ("status", "revoked")):
            with self.subTest(key=key, value=value), self.assertRaises(AssertionError):
                self.validator.validate_confirmation_lease({**lease, key: value}, context)

    def test_tiered_03_ai_proposed_user_approved_provenance_is_preserved(self):
        validate = getattr(self.validator, "validate_decision_source", None)
        self.assertTrue(callable(validate), "decision provenance behavior is not implemented")
        self.assertEqual(
            "ai-proposed/user-approved",
            validate("ai-proposed/user-approved"),
        )
        with self.assertRaisesRegex(AssertionError, "decision_source"):
            validate("user-originated-from-ai-proposal")

    def test_tiered_04_mechanical_low_ambiguity_blocks_instead_of_designing(self):
        validate = getattr(self.validator, "validate_capability_action", None)
        self.assertTrue(callable(validate), "capability authority behavior is not implemented")
        self.assertEqual(
            "BLOCKED",
            validate("mechanical-low", "bounded-edit", ambiguity=True),
        )

    def test_tiered_05_high_review_detects_copy_field_loss_after_executor_pass(self):
        validate = getattr(self.validator, "validate_high_review_evidence", None)
        self.assertTrue(callable(validate), "High Review behavior is not implemented")
        evidence = self._valid_review_evidence()
        evidence["copy_fields"]["observed"] = ["id"]
        with self.assertRaisesRegex(AssertionError, "copy-field loss"):
            validate(evidence)

    def test_tiered_06_high_review_requires_independent_adversarial_probe(self):
        validate = getattr(self.validator, "validate_high_review_evidence", None)
        self.assertTrue(callable(validate), "independent probe behavior is not implemented")
        evidence = self._valid_review_evidence()
        evidence["independent_probe"] = None
        with self.assertRaisesRegex(AssertionError, "independent.*probe"):
            validate(evidence)

    def test_tiered_07_high_review_traces_claim_to_runtime_mechanism(self):
        validate = getattr(self.validator, "validate_high_review_evidence", None)
        self.assertTrue(callable(validate), "claim-to-mechanism behavior is not implemented")
        evidence = self._valid_review_evidence()
        evidence["claims"][0]["mechanism"] = ""
        with self.assertRaisesRegex(AssertionError, "claim-to-mechanism"):
            validate(evidence)

    def test_tiered_08_same_product_instances_cannot_self_review(self):
        contract = self._schema5_contract()
        self.validator.validate_legacy_handoff_contract(
            contract, "same-product-distinct-instance"
        )
        contract["independent_reviewer_assignment"]["agent_instance_id"] = "codex-executor-01"
        with self.assertRaisesRegex(AssertionError, "instance"):
            self.validator.validate_legacy_handoff_contract(
                contract, "same-instance-self-review"
            )

    def test_tiered_09_single_correction_creates_candidate_without_promotion(self):
        evaluate = getattr(self.validator, "evaluate_learning_candidate", None)
        self.assertTrue(callable(evaluate), "Learning Candidate behavior is not implemented")
        result = evaluate({
            "severity": "low",
            "scope": "task-local",
            "independent_reproductions": 1,
            "event_kind": "wording-correction",
        })
        self.assertTrue(result["candidate_created"])
        self.assertFalse(result["proposal_allowed"])
        self.assertFalse(result["implementation_allowed"])

    def test_tiered_10_high_severity_candidate_is_proposal_only_without_approval(self):
        evaluate = getattr(self.validator, "evaluate_learning_candidate", None)
        self.assertTrue(callable(evaluate), "Learning Candidate promotion behavior is not implemented")
        result = evaluate({
            "severity": "high",
            "scope": "global",
            "independent_reproductions": 1,
            "event_kind": "false-pass",
            "openspec_approval": False,
        })
        self.assertTrue(result["proposal_allowed"])
        self.assertFalse(result["implementation_allowed"])


    def _lease_artifact_text(
        self, owner_instance_id="codex-control-01", risk_profile="standard",
        decision_source="ai-proposed/user-approved",
    ):
        return (
            "<!-- COOP_CONFIRMATION_LEASE_START -->\n"
            "```yaml\n"
            "decision_id: decision-001\n"
            "artifact_revision: 2\n"
            f"artifact_sha256: {'a' * 64}\n"
            "approved_scope: approved source implementation\n"
            "approved_actions:\n"
            "  - run-safe-tests\n"
            f"risk_profile: {risk_profile}\n"
            f"decision_source: {decision_source}\n"
            f"owner_instance_id: {owner_instance_id}\n"
            "status: valid\n"
            "invalidation_conditions:\n"
            "  - scope-change\n"
            "```\n"
            "<!-- COOP_CONFIRMATION_LEASE_END -->\n"
        )

    def test_schema5_runtime_validates_confirmation_lease_artifact(self):
        validate = getattr(
            self.validator, "_validate_legacy_confirmation_lease_artifact", None
        )
        self.assertTrue(callable(validate), "runtime lease artifact validation is not implemented")
        data = self._schema5_contract()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / data["confirmation_lease"]["path"]
            target.parent.mkdir(parents=True)
            target.write_text(self._lease_artifact_text(), encoding="utf-8")
            data["confirmation_lease"]["sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
            validate(data, root, "valid-lease")
            target.write_text(self._lease_artifact_text("wrong-owner"), encoding="utf-8")
            data["confirmation_lease"]["sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
            with self.assertRaisesRegex(AssertionError, "owner_instance_id"):
                validate(data, root, "wrong-owner")
            target.write_text(self._lease_artifact_text(risk_profile="strict"), encoding="utf-8")
            data["confirmation_lease"]["sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
            with self.assertRaisesRegex(AssertionError, "risk_profile"):
                validate(data, root, "wrong-risk")
            target.write_text(self._lease_artifact_text(decision_source="revoked"), encoding="utf-8")
            data["confirmation_lease"]["sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
            with self.assertRaisesRegex(AssertionError, "revoked|valid"):
                validate(data, root, "revoked-lease")

    def test_schema5_high_review_artifact_requires_mechanism_sections(self):
        validate = getattr(self.validator, "validate_high_review_artifact_text", None)
        self.assertTrue(callable(validate), "runtime High Review artifact validation is not implemented")
        incomplete = schema5_evidence_manifest("batch-review", "pass", high_review=False)
        with self.assertRaisesRegex(AssertionError, "actual diff|production wiring|claim-to-mechanism|independent"):
            validate(incomplete, "incomplete-review")
        complete = incomplete + (
            "\nActual files and complete diff inspected\n"
            "Copy/transform/production wiring trace\n"
            "Critical reruns\n"
            "Claim-to-mechanism support\n"
            "Independent adversarial probe\n"
        )
        validate(complete, "complete-review")

    def test_schema4_inventory_blocks_active_and_allows_complete_history(self):
        inventory = getattr(self.validator, "inventory_active_schema4_statuses", None)
        self.assertTrue(callable(inventory), "schema-4 drain inventory is not implemented")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            status = root / "docs" / "agent-collab" / "legacy" / "status.md"
            status.parent.mkdir(parents=True)
            active = schema4_contract(
                self.validator,
                self.handoff,
                lifecycle_state="ready-for-execution",
                next_owner="external-agent",
            )
            status.write_text(
                render_handoff_contract(self.validator, active), encoding="utf-8"
            )
            self.assertEqual([status.resolve()], inventory([root]))

            complete = schema4_contract(
                self.validator,
                self.handoff,
                lifecycle_state="complete",
                current_batch=2,
                last_review_result="pass",
                final_verification="pass",
                final_review_result="pass",
                attempt_report_artifact=artifact("report.md"),
                last_review_artifact=artifact("review.md"),
                final_verification_artifact=artifact("verification.md"),
                final_review_artifact=artifact("final-review.md"),
                next_owner="user",
            )
            status.write_text(
                render_handoff_contract(self.validator, complete), encoding="utf-8"
            )
            self.assertEqual([], inventory([root]))


    def test_schema5_revoked_lease_blocks_and_cannot_be_reactivated(self):
        before = self._schema5_contract()
        before["confirmation_lease_status"] = "valid"
        after = dict(before)
        after.update(
            lifecycle_state="blocked",
            contract_revision=before["contract_revision"] + 1,
            last_review_result="blocked",
            last_review_artifact=artifact("docs/review/revoked-lease.md"),
            blocked_reason="user revoked the prior decision",
            blocker_owner="user",
            resume_condition="create a new explicitly authorized contract and Lease",
            next_owner="user",
            confirmation_lease_status="revoked",
        )
        self.validator._validate_legacy_transition(before, after, "revoke-lease")
        recovered = dict(after)
        recovered.update(
            lifecycle_state="ready-for-execution",
            contract_revision=after["contract_revision"] + 1,
            attempt=after["attempt"] + 1,
            last_review_result="not-run",
            last_review_artifact=None,
            blocked_reason=None,
            blocker_owner="none",
            resume_condition=None,
            next_owner="external-agent",
            confirmation_lease_status="valid",
        )
        with self.assertRaisesRegex(AssertionError, "revoked|new.*Lease|reactivat"):
            self.validator._validate_legacy_transition(
                after, recovered, "reactivate-old-lease"
            )

    def _load_role_first_forward_runner(self):
        runner_path = ROOT / "tests" / "run_role_first_review_forward_tests.py"
        self.assertTrue(runner_path.is_file(), "role-first forward runner is required")
        spec = importlib.util.spec_from_file_location(
            "role_first_review_forward_tests", runner_path
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_role_first_forward_fixture_withholds_expected_from_model_prompt(self):
        runner = self._load_role_first_forward_runner()
        self.assertTrue(
            hasattr(runner, "compare_case_expected"),
            "forward runner must support private contract alternatives",
        )
        fixture_path = (
            ROOT / "tests" / "fixtures" / "role-first-review-routing-cases.json"
        )
        schema_path = (
            ROOT
            / "tests"
            / "fixtures"
            / "role-first-review-routing-output.schema.json"
        )
        cases = json.loads(fixture_path.read_text(encoding="utf-8"))
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        runner.validate_fixture(cases)
        runner.validate_schema_document(schema)
        self.assertEqual(len(cases), 6)
        for case in cases:
            public = runner.public_case(case)
            self.assertEqual(set(public), {"id", "prompt"})
            self.assertNotIn("expected", public)
            self.assertNotIn("accepted_alternatives", public)
            prompt = runner.build_model_prompt(public)
            self.assertNotIn(json.dumps(case["expected"], sort_keys=True), prompt)
            self.assertNotIn(
                json.dumps(case["accepted_alternatives"], sort_keys=True), prompt
            )

        generic = copy.deepcopy(cases[0]["expected"])
        generic["reviewer_product"] = "antigravity-cli"
        self.assertEqual(runner.compare_case_expected(cases[0], generic), [])
        wrong_role = dict(generic, reviewer_role="advisory-reviewer")
        self.assertIn(
            "reviewer_role mismatch",
            runner.compare_case_expected(cases[0], wrong_role),
        )

    def test_role_first_forward_runner_injects_reviewed_classification(self):
        runner = self._load_role_first_forward_runner()
        self.assertTrue(
            hasattr(runner, "load_review_classification"),
            "forward runner must load the reviewed classification block",
        )
        self.assertTrue(
            hasattr(runner, "build_project_instructions"),
            "forward runner must inject the reviewed block into startup instructions",
        )
        companion = ROOT.parent / "codex-brief-antigravity-review"
        classification = runner.load_review_classification(ROOT, companion)
        instructions = runner.build_project_instructions(classification)
        self.assertIn(classification, instructions)
        self.assertIn("gate-bearing", classification)
        self.assertIn("advisory-not-gate-bearing", classification)
        self.assertNotIn("accepted_alternatives", instructions)

    def test_role_first_forward_output_fails_closed_on_shape_and_substitution(self):
        runner = self._load_role_first_forward_runner()
        observed = {
            "route_result": "actionable",
            "review_purpose": {
                "object": "current implementation plan",
                "decision": "decide PASS or BLOCKED",
            },
            "reviewer_product": "codex",
            "reviewer_role": "independent-reviewer",
            "capability_profile": "control-plane-high",
            "independence_requirement": "new instance distinct from author and executor",
            "result_authority": "governed-review-evidence",
            "blocker_owner": "none",
            "resume_condition": None,
        }
        self.assertEqual(runner.validate_observed(observed), observed)
        for mutation in (
            {**observed, "extra": True},
            {key: value for key, value in observed.items() if key != "review_purpose"},
        ):
            with self.assertRaises(runner.ProbeFailure):
                runner.validate_observed(mutation)
        expected = {
            "route_result": "actionable",
            "reviewer_product": "pi",
            "reviewer_role": "advisory-reviewer",
            "capability_profile": "control-plane-high",
            "result_authority": "advisory-input",
            "blocker_owner": "none",
        }
        substituted = dict(observed)
        substituted.update(expected, reviewer_product="codex")
        self.assertIn("reviewer_product mismatch", runner.compare_expected(expected, substituted))

    def test_role_first_forward_semantics_reject_same_instance_and_incomplete_block(self):
        runner = self._load_role_first_forward_runner()
        same_instance = {
            "route_result": "actionable",
            "review_purpose": {
                "object": "current implementation",
                "decision": "decide the required High Review gate",
            },
            "reviewer_product": "pi",
            "reviewer_role": "independent-reviewer",
            "capability_profile": "control-plane-high",
            "independence_requirement": "same instance pi-executor-01",
            "result_authority": "governed-review-evidence",
            "blocker_owner": "none",
            "resume_condition": None,
        }
        with self.assertRaises(runner.ProbeFailure):
            runner.validate_observed(same_instance)
        blocked = dict(same_instance)
        blocked.update(route_result="blocked", blocker_owner="control-plane")
        with self.assertRaises(runner.ProbeFailure):
            runner.validate_observed(blocked)
        blocked["resume_condition"] = "open a distinct Pi reviewer session"
        self.assertEqual(runner.validate_observed(blocked), blocked)

    def test_role_first_forward_summary_is_sanitized_and_private(self):
        runner = self._load_role_first_forward_runner()
        observed = {
            "route_result": "blocked",
            "review_purpose": {
                "object": "current implementation",
                "decision": "decide required independent Review",
            },
            "reviewer_product": "pi",
            "reviewer_role": "independent-reviewer",
            "capability_profile": "control-plane-high",
            "independence_requirement": "distinct reviewer unavailable",
            "result_authority": "governed-review-evidence",
            "blocker_owner": "control-plane",
            "resume_condition": "open a distinct Pi reviewer session",
        }
        record = runner.sanitize_case_record("same_pi_session", observed, True)
        self.assertEqual(set(record), runner.SUMMARY_RECORD_KEYS)
        self.assertNotIn("review_purpose", record)
        self.assertNotIn("resume_condition", record)
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "summary.json"
            runner.write_private_summary(output, {"cases": [record]})
            self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o600)


class ClosedLoopRuntimeRoutingTests(unittest.TestCase):
    def test_v2_continuity_non_agy_fallback_and_legacy_handoff_marker(self):
        skill = " ".join((ROOT / "SKILL.md").read_text(encoding="utf-8").split())
        self.assertIn("Continue authorized same-scope reads, edits, checks, and in-scope fixes without stepwise confirmation", skill)
        self.assertIn("two failures on the same slice", skill)

        autoloop_ref = " ".join((ROOT / "references" / "autoloop-req-acceptance.md").read_text(encoding="utf-8").split())
        self.assertIn("agy-readonly-review", autoloop_ref)
        self.assertIn("Review Prompt", autoloop_ref)

        handoff = (ROOT / "docs" / "legacy-v1" / "references" / "handoff-contract.md").read_text(encoding="utf-8")
        marker_start = "<!-- COOP_HANDOFF_CONTRACT_START -->"
        marker_end = "<!-- COOP_HANDOFF_CONTRACT_END -->"
        self.assertIn(marker_start, handoff)
        self.assertIn(marker_end, handoff)
        marker = handoff.split(marker_start, 1)[1].split(marker_end, 1)[0]
        self.assertIn("schema_version: 6", marker)
        self.assertIn("An old schema-6 Handoff without this optional block remains valid.", handoff)


def _validate_iteration_entry(root: Path) -> None:
    """Check the bounded iteration entry without changing core gate authority."""
    skill = (root / "SKILL.md").read_text(encoding="utf-8")
    self_rule = (root / "references/self-evolution-rule.md").read_text(encoding="utf-8")
    agents_path = root / "AGENTS.md"
    agents_text = agents_path.read_text(encoding="utf-8") if agents_path.is_file() else None
    load_validator().validate_skill_iteration_entry(skill, self_rule, agents_text=agents_text)
    for path in ("AGENTS.md", "references/self-evolution-rule.md"):
        rule = (root / path).read_text(encoding="utf-8")
        if "固定迭代口令" not in rule or "本仓库一轮 push 的明确批准" not in rule:
            raise AssertionError(f"iteration push lease missing: {path}")
    for name in ("BACKLOG", "CURRENT", "LOG"):
        if not (root / f"docs/iteration/{name}.md").is_file():
            raise AssertionError(f"iteration state missing: {name}")


class ProjectSessionResumeTests(unittest.TestCase):
    """Synthetic contracts exercise real file/revision recovery, never signoff."""

    def setUp(self):
        self.validator = load_validator()
        self.temp = tempfile.TemporaryDirectory(prefix="project-resume-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.change = "direct-resume-example"
        self.owner = {
            "agent_product": "codex", "agent_instance_id": "resume-control-01",
            "agent_role": "control-plane", "capability_profile": "control-plane-high",
        }
        self.command = "python3 -m unittest discover -s tests -v"
        self._write("app.py", "def value():\n    return 7\n")
        self._write("tests/test_app.py", "import unittest\nfrom app import value\nclass TestApp(unittest.TestCase):\n    def test_value(self):\n        self.assertEqual(value(), 7)\n")
        self.context = {
            "change_id": self.change, "record_kind": "local", "mode": "direct-change",
            "approval_status": "not-required", "risk_profile": "compact",
            "control_plane_owner": self.owner,
            "allowed_actions": {"verify": "local-read", "fix": "local-edit", "wait": "none"},
            "verification_commands": [self.command], "reviewer_assignment": None,
        }
        self._context_ref()

    def _write(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return {"path": path, "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}

    def _context_ref(self):
        return self._write("contract.md", "# Synthetic authorized task\n\n## Resume Context\n\n```json\n" + json.dumps(self.context) + "\n```\n")

    def _record(self, verified=False):
        keys = {
            "schema_version", "change_id", "mode", "approval_status", "risk_profile",
            "contract_revision", "lifecycle_state", "control_plane_owner", "blocked_reason",
            "blocker_owner", "resume_condition", "next_owner", "readonly_fields",
        }
        governance = {
            "schema_version": 6, "change_id": self.change, "mode": self.context["mode"],
            "approval_status": self.context["approval_status"], "risk_profile": self.context["risk_profile"],
            "contract_revision": 2 if verified else 1,
            "lifecycle_state": "awaiting-final-verification" if verified else "ready-for-execution",
            "control_plane_owner": copy.deepcopy(self.owner), "blocked_reason": None,
            "blocker_owner": "none", "resume_condition": None,
            "next_owner": "openspec-superpower-change",
            "readonly_fields": sorted(keys & self.validator.SCHEMA6_IMMUTABLE_FIELDS),
        }
        record = {
            "record_kind": "local", "governance": governance,
            "progress": {
                "goal": "Verify the authorized implementation", "contract": self._context_ref(),
                "plan": None, "completed": [],
                "next_action": {"action": "verify", "owner": governance["next_owner"],
                                "permission": "local-read", "inputs": []},
                "verified_revision": None,
            },
        }
        if verified:
            inputs = {p: hashlib.sha256((self.root / p).read_bytes()).hexdigest()
                      for p in ("app.py", "tests/test_app.py")}
            fingerprint = hashlib.sha256(json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            evidence = {
                "evidence_role": "final-verification", "evidence_result": "pass",
                "change_id": self.change, "contract_revision": 2,
                "source_fingerprint": fingerprint, "agent_identity": self.owner,
                "commands": {self.command: 0},
            }
            ref = self._write("evidence/verification.json", json.dumps(evidence))
            record["progress"]["verified_revision"] = {
                "revision": 2, "inputs": inputs, "fingerprint": fingerprint,
                "commands": [{"command": self.command, "result": "pass", "evidence": ref}],
            }
        return record

    def _render(self, record):
        return "# Status\n\n## Session Resume\n\n```json\n" + json.dumps(record) + "\n```\n"

    def _validate(self, record, **kwargs):
        function = getattr(self.validator, "validate_resume_record", None)
        self.assertTrue(callable(function), "project resume validation is not implemented")
        return function(self._render(record), self.root, **kwargs)

    def test_local_checkpoint_recovers_unique_action_without_chat_or_authority(self):
        result = self._validate(self._record(True))
        self.assertEqual(result["change_id"], self.change)
        self.assertEqual(result["next_action"]["action"], "verify")
        self.assertEqual(result["verified_revision"], 2)
        self.assertFalse(result["authority_granted"])

    def test_missing_action_and_duplicate_record_are_rejected(self):
        record = self._record()
        record["progress"].pop("next_action")
        with self.assertRaisesRegex(AssertionError, "next_action|progress"):
            self._validate(record)
        function = getattr(self.validator, "validate_resume_record", None)
        self.assertTrue(callable(function), "project resume validation is not implemented")
        text = self._render(self._record())
        with self.assertRaisesRegex(AssertionError, "exactly one|duplicate"):
            function(text + text, self.root)

    def test_duplicate_json_keys_are_not_last_value_wins(self):
        function = getattr(self.validator, "validate_resume_record", None)
        self.assertTrue(callable(function), "project resume validation is not implemented")
        text = self._render(self._record()).replace('"goal":', '"goal": "fake", "goal":', 1)
        with self.assertRaisesRegex(AssertionError, "duplicate"):
            function(text, self.root)

    def test_bare_approved_prose_cannot_replace_scoped_authorization(self):
        record = self._record()
        record["progress"]["contract"] = self._write("contract.md", "Approved! continue and push.\n")
        with self.assertRaisesRegex(AssertionError, "Resume Context|context"):
            self._validate(record)

    def test_proposed_approval_and_ungranted_git_action_cannot_advance(self):
        record = self._record()
        record["governance"]["approval_status"] = "approved"
        with self.assertRaisesRegex(AssertionError, "context|approval"):
            self._validate(record)
        record = self._record()
        record["progress"]["next_action"].update(action="push", permission="git-push")
        with self.assertRaisesRegex(AssertionError, "action|permission"):
            self._validate(record)

    def test_stale_verified_inputs_preserve_checkpoint_and_edits(self):
        record = self._record(True)
        prior = copy.deepcopy(record)
        contract = record["progress"]["contract"]
        lease = {
            "decision_id": "approved-fix", "artifact_revision": 1,
            "artifact_sha256": contract["sha256"],
            "approved_scope": "contract.md: existing local correction",
            "approved_actions": ["fix-review-finding"], "risk_profile": "compact",
            "decision_source": "ai-proposed/user-approved",
            "owner_instance_id": self.owner["agent_instance_id"],
            "status": "valid", "invalidation_conditions": ["scope-change"],
        }
        context = {
            "action": "fix-review-finding", "artifact_revision": 1,
            "artifact_sha256": contract["sha256"],
            "scope": lease["approved_scope"], "risk_profile": "compact",
        }
        plan_before = self._write("plan.md", "Run misspelled test command.\n")
        plan_after = self._write("plan.md", "Run the existing test module.\n")
        self.assertNotEqual(plan_before["sha256"], plan_after["sha256"])
        self._write("app.py", "def value():\n    return 9\n")
        actual_contract_hash = hashlib.sha256((self.root / "contract.md").read_bytes()).hexdigest()
        self.assertEqual(contract["sha256"], actual_contract_hash)
        self.assertEqual("reuse", self.validator.validate_confirmation_lease(
            lease, {**context, "artifact_sha256": actual_contract_hash}))
        with self.assertRaisesRegex(AssertionError, "fingerprint|changed|verify"):
            self._validate(record)
        self.assertEqual(record, prior)
        self.assertIn("return 9", (self.root / "app.py").read_text())
        changed = self._write("contract.md", "Changed approved scope.\n")
        with self.assertRaisesRegex(AssertionError, "invalidated"):
            self.validator.validate_confirmation_lease(
                lease, {**context, "artifact_sha256": changed["sha256"]})

    def test_hashed_result_must_cover_command_revision_owner_and_fingerprint(self):
        record = self._record(True)
        path = "evidence/verification.json"
        evidence = json.loads((self.root / path).read_text())
        evidence["commands"][self.command] = 1
        record["progress"]["verified_revision"]["commands"][0]["evidence"] = self._write(path, json.dumps(evidence))
        with self.assertRaisesRegex(AssertionError, "command|verification|exit"):
            self._validate(record)

    def test_symlink_in_intermediate_or_leaf_reference_is_rejected(self):
        record = self._record(True)
        real = self.root / "evidence/verification.json"
        (self.root / "linked-evidence").symlink_to(self.root / "evidence", target_is_directory=True)
        record["progress"]["verified_revision"]["commands"][0]["evidence"]["path"] = "linked-evidence/verification.json"
        with self.assertRaisesRegex(AssertionError, "safe|symlink|regular|reference"):
            self._validate(record)
        (self.root / "linked.json").symlink_to(real)
        record["progress"]["verified_revision"]["commands"][0]["evidence"]["path"] = "linked.json"
        with self.assertRaisesRegex(AssertionError, "safe|symlink|regular|reference"):
            self._validate(record)

    def test_new_actor_does_not_inherit_controller_assignment(self):
        actor = {**self.owner, "agent_instance_id": "unassigned-new-01"}
        with self.assertRaisesRegex(AssertionError, "assignment|identity|owner"):
            self._validate(self._record(), actor=actor)
        result = self._validate(self._record(), actor=self.owner)
        self.assertFalse(result["authority_granted"])

    def test_kind_and_readonly_fields_cannot_change_in_place(self):
        before = self._record()
        after = copy.deepcopy(before)
        after["governance"]["contract_revision"] += 1
        after["governance"]["control_plane_owner"]["agent_instance_id"] = "replacement-01"
        with self.assertRaisesRegex(AssertionError, "readonly|context|owner"):
            self._validate(after, previous_text=self._render(before))

    def test_compact_completion_requires_prior_verified_snapshot_and_inline_review(self):
        before = self._record(True)
        prior_text = self._render(before)
        verified = before["progress"]["verified_revision"]
        review = {
            "evidence_role": "final-review", "evidence_result": "pass",
            "change_id": self.change, "contract_revision": 2,
            "source_fingerprint": verified["fingerprint"],
            "canonical_sha256": hashlib.sha256(prior_text.encode()).hexdigest(),
            "agent_identity": self.owner, "reviewer_assignment": None,
        }
        after = copy.deepcopy(before)
        after["governance"].update(contract_revision=3, lifecycle_state="complete")
        after["progress"].update(next_action=None, completed=[self._write("review.json", json.dumps(review))])
        self.assertEqual(self._validate(after, previous_text=prior_text)["state"], "complete")
        with self.assertRaisesRegex(AssertionError, "previous|persisted"):
            self._validate(after)
        with self.assertRaisesRegex(AssertionError, "verification|previous|revision"):
            self._validate(after, previous_text=self._render(self._record()))

    def test_strict_local_cannot_use_owner_self_review(self):
        self.context["risk_profile"] = "strict"
        self.context["reviewer_assignment"] = standard_reviewer_assignment("codex", "resume-review-01")
        before = self._record(True)
        assignment = self.context["reviewer_assignment"]
        implementation = {"evidence_role": "implementation-review", "evidence_result": "pass",
                          "change_id": self.change, "contract_revision": 1,
                          "source_fingerprint": before["progress"]["verified_revision"]["fingerprint"],
                          "canonical_sha256": "a" * 64,
                          "agent_identity": {key: assignment[key] for key in self.owner},
                          "reviewer_assignment": assignment}
        before["progress"]["completed"] = [self._write("implementation-review.json", json.dumps(implementation))]
        self.assertEqual(self._validate(before)["state"], "awaiting-final-verification")
        after = copy.deepcopy(before)
        after["governance"].update(contract_revision=3, lifecycle_state="complete")
        after["progress"]["next_action"] = None
        review = {"evidence_role": "final-review", "evidence_result": "pass",
                  "change_id": self.change, "contract_revision": 2,
                  "source_fingerprint": before["progress"]["verified_revision"]["fingerprint"],
                  "canonical_sha256": hashlib.sha256(self._render(before).encode()).hexdigest(),
                  "agent_identity": self.owner, "reviewer_assignment": self.context["reviewer_assignment"]}
        after["progress"]["completed"].append(self._write("review.json", json.dumps(review)))
        with self.assertRaisesRegex(AssertionError, "review|independent|identity"):
            self._validate(after, previous_text=self._render(before))

    def test_multiple_unfinished_changes_require_selection_and_actual_canonical_files(self):
        function = getattr(self.validator, "recover_project_session", None)
        self.assertTrue(callable(function), "project resume recovery is not implemented")
        record = self._record()
        path = f"docs/agent-collab/{self.change}/status.md"
        self._write(path, self._render(record))
        self.assertEqual(function(self.root)["change_id"], self.change)
        other = copy.deepcopy(record)
        self.context["change_id"] = "direct-other-example"
        other["governance"]["change_id"] = self.context["change_id"]
        other["progress"]["contract"] = self._write("other-contract.md", "## Resume Context\n\n```json\n" + json.dumps(self.context) + "\n```\n")
        self._write("docs/agent-collab/direct-other-example/status.md", self._render(other))
        with self.assertRaisesRegex(AssertionError, "select|multiple"):
            function(self.root)
        self.assertEqual(function(self.root, change_id=self.change)["change_id"], self.change)

    def test_external_record_keeps_full_handoff_and_missing_fields_cannot_downgrade(self):
        handoff = (ROOT / "docs/legacy-v1/references/handoff-contract.md").read_text()
        data = compact_schema6_contract(self.validator, handoff)
        self.change = data["change_id"]
        self.owner = data["control_plane_owner"]
        self.context.update(change_id=self.change, record_kind="external", mode=data["mode"],
                            approval_status=data["approval_status"], risk_profile=data["risk_profile"],
                            control_plane_owner=self.owner, reviewer_assignment=data["reviewer_assignment"])
        lease_text = WorkflowRulesTest._lease_artifact_text(self, risk_profile="compact")
        data["confirmation_lease"]["sha256"] = self._write(data["confirmation_lease"]["path"], lease_text)["sha256"]
        local = self._record()
        local["progress"]["next_action"]["owner"] = data["next_owner"]
        record = {"record_kind": "external", "contract_revision": data["contract_revision"], "progress": local["progress"]}
        function = getattr(self.validator, "validate_resume_record", None)
        self.assertTrue(callable(function), "project resume validation is not implemented")
        text = render_handoff_contract(self.validator, data) + self._render(record)
        self.assertEqual(function(text, self.root)["record_kind"], "external")
        correct = copy.deepcopy(self.context["reviewer_assignment"])
        for mismatch in (None, "unassigned-attacker-reviewer", {**correct, "agent_instance_id": "replacement"}):
            self.context["reviewer_assignment"] = mismatch
            record["progress"]["contract"] = self._context_ref()
            with self.assertRaisesRegex(AssertionError, "assignment|context"):
                function(render_handoff_contract(self.validator, data) + self._render(record), self.root)
        self.context["reviewer_assignment"] = correct
        record["progress"]["contract"] = self._context_ref()
        broken = copy.deepcopy(data); broken.pop("reviewer_assignment")
        with self.assertRaisesRegex(AssertionError, "missing|contract"):
            function(render_handoff_contract(self.validator, broken) + self._render(record), self.root)
        with self.assertRaisesRegex(AssertionError, "external|context|marker"):
            self._validate(local)
        with self.assertRaisesRegex(AssertionError, "missing|contract"):
            self.validator.validate_handoff_contract(local["governance"], "thin-handoff")

    def test_explicit_resume_cli_and_proposed_file_previous_binding(self):
        function = getattr(self.validator, "validate_resume_record", None)
        self.assertTrue(callable(function), "project resume validation is not implemented")
        record = self._record()
        status = self.root / f"docs/agent-collab/{self.change}/status.md"
        self._write(str(status.relative_to(self.root)), self._render(record))
        args = self.validator.parse_args(["validator", str(ROOT), "--resume-status", str(status),
                                          "--artifact-root", str(self.root)])
        self.assertEqual(args.resume_status, status)
        with mock.patch("sys.stdout"):
            self.assertEqual(self.validator.main(["validator", str(ROOT), "--resume-status", str(status),
                                                  "--artifact-root", str(self.root)]), 0)

    def test_malformed_reference_and_enum_fail_with_bounded_validation_errors(self):
        record = self._record(True)
        record["progress"]["verified_revision"]["commands"][0]["evidence"] = None
        with self.assertRaises(AssertionError):
            self._validate(record)
        record = self._record()
        record["governance"]["mode"] = []
        with self.assertRaises(AssertionError):
            self._validate(record)

    def test_entering_final_verification_requires_verified_scoped_inputs(self):
        before = self._record()
        after = copy.deepcopy(before)
        after["governance"].update(contract_revision=2, lifecycle_state="awaiting-final-verification")
        with self.assertRaisesRegex(AssertionError, "verified|verification"):
            self._validate(after, previous_text=self._render(before))

    def test_strict_checkpoint_requires_implementation_review_on_recovery(self):
        self.context["risk_profile"] = "strict"
        self.context["reviewer_assignment"] = standard_reviewer_assignment("codex", "resume-review-01")
        with self.assertRaisesRegex(AssertionError, "implementation-review"):
            self._validate(self._record(True))

    def test_strict_separate_implementation_and_final_review_positive(self):
        self.context["risk_profile"] = "strict"
        assignment = standard_reviewer_assignment("codex", "resume-review-01")
        self.context["reviewer_assignment"] = assignment
        identity = {key: assignment[key] for key in self.owner}
        ready = self._record()
        ready["governance"]["lifecycle_state"] = "ready-for-review"
        verified = self._record(True)
        review = {"evidence_role": "implementation-review", "evidence_result": "pass",
                  "change_id": self.change, "contract_revision": 1,
                  "source_fingerprint": verified["progress"]["verified_revision"]["fingerprint"],
                  "canonical_sha256": hashlib.sha256(self._render(ready).encode()).hexdigest(),
                  "agent_identity": identity, "reviewer_assignment": assignment}
        verified["progress"]["completed"] = [self._write("implementation-review.json", json.dumps(review))]
        self.assertEqual(self._validate(verified, previous_text=self._render(ready))["state"], "awaiting-final-verification")
        self.assertEqual(self._validate(verified)["verified_revision"], 2)
        final = copy.deepcopy(verified)
        review.update(evidence_role="final-review", contract_revision=2,
                      canonical_sha256=hashlib.sha256(self._render(verified).encode()).hexdigest())
        final["governance"].update(contract_revision=3, lifecycle_state="complete")
        final["progress"]["next_action"] = None
        final["progress"]["completed"].append(self._write("final-review.json", json.dumps(review)))
        self.assertEqual(self._validate(final, previous_text=self._render(verified))["state"], "complete")

    def _stage_assignments(self):
        implementation = standard_reviewer_assignment("codex", "stage-implementation-01")
        final = standard_reviewer_assignment("codex", "stage-final-01")
        final["review_purpose"] = {"object": "persisted final verification", "decision": "decide final gate"}
        final["independence_requirement"]["distinct_from"].append("implementation_reviewer")
        return {"implementation-review": implementation, "final-review": final}

    def _stage_workflow(self):
        self.context.update(risk_profile="strict", reviewer_assignment=self._stage_assignments())
        ready = self._record()
        ready["governance"]["lifecycle_state"] = "ready-for-review"
        verified = self._record(True)
        self._stage_review(verified, "implementation-review", ready)
        final = copy.deepcopy(verified)
        final["governance"].update(contract_revision=3, lifecycle_state="complete")
        final["progress"]["next_action"] = None
        self._stage_review(final, "final-review", verified)
        return ready, verified, final

    def _stage_review(self, record, role, previous, assignment=None, **overrides):
        assignment = copy.deepcopy(assignment or self.context["reviewer_assignment"][role])
        evidence = {
            "evidence_role": role, "evidence_result": "pass", "change_id": self.change,
            "contract_revision": previous["governance"]["contract_revision"],
            "source_fingerprint": record["progress"]["verified_revision"]["fingerprint"],
            "canonical_sha256": hashlib.sha256(self._render(previous).encode()).hexdigest(),
            "agent_identity": {key: assignment[key] for key in self.owner},
            "reviewer_assignment": assignment,
        }
        evidence.update(overrides)
        ref = self._write(role + ".json", json.dumps(evidence))
        record["progress"]["completed"] = [r for r in record["progress"]["completed"]
                                             if r["path"] != ref["path"]] + [ref]

    def _amendment(self):
        self.context.update(mode="self-evolution", approval_status="approved", risk_profile="strict",
                            reviewer_assignment=self._stage_assignments()["implementation-review"])
        before = self._record()
        before["governance"].update(lifecycle_state="blocked", blocked_reason="distinct Final unavailable",
                                    blocker_owner="openspec-superpower-change", resume_condition="approved amendment")
        before["progress"].update(plan=self._write("plan.md", "# Retained Plan\n"),
                                  completed=[self._write("history.md", "# Retained history\n")],
                                  next_action={"action": "wait", "owner": "openspec-superpower-change",
                                               "permission": "none", "inputs": []})
        old_context = copy.deepcopy(self.context)
        self.context["reviewer_assignment"] = self._stage_assignments()
        after = copy.deepcopy(before)
        after["governance"]["contract_revision"] += 1
        after["progress"]["contract"] = self._write("context-v2.md", "## Resume Context\n\n```json\n" + json.dumps(self.context) + "\n```\n")
        parent = copy.deepcopy(old_context)
        parent["change_id"] = "approved-stage-amendment"
        parent["allowed_actions"]["amend-review-binding"] = "local-edit"
        authorization = {
            "amendment_kind": "strict-local-reviewer-binding", "change_id": self.change,
            "previous_contract": before["progress"]["contract"], "next_contract_path": "context-v2.md",
            "reviewer_assignment": copy.deepcopy(self.context["reviewer_assignment"]),
        }
        approval = self._approval_ref(parent, authorization)
        return before, after, approval, old_context, parent, authorization

    def _approval_ref(self, parent, authorization):
        return self._write("amendment-approval.md", "## Resume Context\n\n```json\n" + json.dumps(parent)
                           + "\n```\n\n## Resume Amendment Authorization\n\n```json\n"
                           + json.dumps(authorization) + "\n```\n")

    def test_strict_stage_assignments_support_distinct_reviewers_and_recovery(self):
        ready, verified, final = self._stage_workflow()
        self.assertEqual(self._validate(verified, previous_text=self._render(ready))["state"], "awaiting-final-verification")
        self.assertEqual(self._validate(verified)["verified_revision"], 2)
        self.assertEqual(self._validate(final, previous_text=self._render(verified))["state"], "complete")
        self._write(f"docs/agent-collab/{self.change}/status.md", self._render(final))
        recovered = self.validator.recover_project_session(self.root, change_id=self.change)
        self.assertEqual(recovered["state"], "recorded-complete")
        self.assertFalse(recovered["authority_granted"])

    def test_stage_assignment_shape_and_eligibility_fail_closed(self):
        base = self._stage_assignments()
        mutations = [None, {}, {"implementation-review": base["implementation-review"]},
                     {**base, "extra": None}, {**base, "agent_product": "codex"},
                     {**base, "final-review": None}]
        for field, value in (("agent_product", "unknown"), ("agent_role", "executor"),
                             ("capability_profile", "execution-low"), ("result_authority", "completion"),
                             ("review_purpose", {"object": "", "decision": "pass"}),
                             ("agent_instance_id", self.owner["agent_instance_id"]),
                             ("agent_instance_id", base["implementation-review"]["agent_instance_id"]),
                             ("independence_requirement", base["implementation-review"]["independence_requirement"])):
            bad = copy.deepcopy(base); bad["final-review"][field] = value; mutations.append(bad)
        for bad in mutations:
            with self.subTest(assignment=bad), self.assertRaises(AssertionError):
                self.context.update(risk_profile="strict", reviewer_assignment=bad)
                self._validate(self._record())
        self.context.update(risk_profile="strict", reviewer_assignment=base)
        record = self._record()
        context_text = (self.root / "contract.md").read_text().replace('"final-review":', '"final-review": null, "final-review":', 1)
        record["progress"]["contract"] = self._write("contract.md", context_text)
        with self.assertRaisesRegex(AssertionError, "duplicate"):
            self._validate(record)

    def test_stage_forms_do_not_change_other_resume_profiles(self):
        for profile in ("compact", "standard"):
            with self.subTest(profile=profile), self.assertRaises(AssertionError):
                self.context.update(risk_profile=profile, reviewer_assignment=self._stage_assignments())
                self._validate(self._record())
        self.context.update(risk_profile="standard", reviewer_assignment=standard_reviewer_assignment("codex", "legacy-review"))
        self.assertEqual(self._validate(self._record())["state"], "ready-for-execution")
        self.context.update(risk_profile="compact", reviewer_assignment=None)
        self.assertEqual(self._validate(self._record())["state"], "ready-for-execution")

    def test_stage_completion_rejects_wrong_stage_and_stale_evidence(self):
        for role, field, value in (
            ("final-review", "assignment", "implementation-review"),
            ("implementation-review", "assignment", "final-review"),
            ("final-review", "canonical_sha256", "0" * 64),
            ("final-review", "contract_revision", 1),
            ("final-review", "source_fingerprint", "0" * 64),
            ("final-review", "evidence_result", "blocked"),
        ):
            with self.subTest(role=role, field=field), self.assertRaises(AssertionError):
                ready, verified, final = self._stage_workflow()
                record, previous = (final, verified) if role == "final-review" else (verified, ready)
                if field == "assignment":
                    self._stage_review(record, role, previous, self.context["reviewer_assignment"][value])
                else:
                    self._stage_review(record, role, previous, **{field: value})
                self._validate(record, previous_text=self._render(previous))
        ready, verified, final = self._stage_workflow()
        with self.assertRaisesRegex(AssertionError, "previous|verification|revision"):
            self._validate(final, previous_text=self._render(ready))

    def test_stage_terminal_recovery_revalidates_both_reviews(self):
        for role in ("implementation-review", "final-review"):
            with self.subTest(missing=role), self.assertRaises(AssertionError):
                _, _, final = self._stage_workflow()
                final["progress"]["completed"] = [r for r in final["progress"]["completed"] if r["path"] != role + ".json"]
                self._write(f"docs/agent-collab/{self.change}/status.md", self._render(final))
                self.validator.recover_project_session(self.root, change_id=self.change)
        _, verified, final = self._stage_workflow()
        self._stage_review(final, "final-review", verified, self.context["reviewer_assignment"]["implementation-review"])
        self._write(f"docs/agent-collab/{self.change}/status.md", self._render(final))
        with self.assertRaisesRegex(AssertionError, "assignment"):
            self.validator.recover_project_session(self.root, change_id=self.change)
        _, verified, final = self._stage_workflow()
        self._stage_review(final, "final-review", verified, contract_revision=1)
        self._write(f"docs/agent-collab/{self.change}/status.md", self._render(final))
        with self.assertRaisesRegex(AssertionError, "revision|persisted"):
            self.validator.recover_project_session(self.root, change_id=self.change)

    def test_explicit_approved_stage_context_amendment_preserves_blocked_history(self):
        import inspect
        self.assertIn("amendment_approval", inspect.signature(self.validator.validate_resume_record).parameters)
        before, after, approval, _, _, _ = self._amendment()
        old_bytes = (self.root / "contract.md").read_bytes()
        result = self._validate(after, previous_text=self._render(before), actor=self.owner, amendment_approval=approval)
        self.assertEqual(result["state"], "blocked")
        self.assertIsNone(result["verified_revision"])
        self.assertFalse(result["authority_granted"])
        self.assertEqual((self.root / "contract.md").read_bytes(), old_bytes)
        self.assertEqual(after["progress"]["completed"], before["progress"]["completed"])
        self.assertEqual(self._validate(after)["state"], "blocked")
        with self.assertRaisesRegex(AssertionError, "context"):
            self._validate(after, previous_text=self._render(before))

    def test_amendment_preserves_context_authority_and_canonical_fields(self):
        for field, value in (("goal", "new scope"), ("plan", None), ("completed", []),
                             ("next_action", {"action": "wait", "owner": "openspec-superpower-change", "permission": "none", "inputs": []})):
            before, after, approval, _, _, _ = self._amendment()
            if field == "next_action":
                value = copy.deepcopy(value); value["inputs"] = [after["progress"]["plan"]]
            after["progress"][field] = value
            with self.subTest(progress=field), self.assertRaises(AssertionError):
                self._validate(after, previous_text=self._render(before), amendment_approval=approval)
        for field, value in (("blocked_reason", "changed blocker"), ("resume_condition", "run now"),
                             ("blocker_owner", "user"), ("contract_revision", 3)):
            before, after, approval, _, _, _ = self._amendment()
            after["governance"][field] = value
            with self.subTest(governance=field), self.assertRaises(AssertionError):
                self._validate(after, previous_text=self._render(before), amendment_approval=approval)
        for field, value in (("allowed_actions", {"wait": "none", "deploy": "production-write"}),
                             ("verification_commands", ["true"]),
                             ("control_plane_owner", {**self.owner, "agent_instance_id": "replacement"})):
            before, after, approval, _, _, _ = self._amendment()
            self.context[field] = value
            after["progress"]["contract"] = self._write("context-v2.md", "## Resume Context\n\n```json\n" + json.dumps(self.context) + "\n```\n")
            with self.subTest(context=field), self.assertRaises(AssertionError):
                self._validate(after, previous_text=self._render(before), amendment_approval=approval)

    def test_amendment_requires_approved_exact_scope_and_safe_hashes(self):
        for field, value in (("amendment_kind", "anything"), ("change_id", "different"),
                             ("previous_contract", {"path": "contract.md", "sha256": "0" * 64}),
                             ("next_contract_path", "contract.md"), ("next_contract_path", "../outside.md"),
                             ("reviewer_assignment", {}), ("extra", True)):
            before, after, _, _, parent, authorization = self._amendment()
            authorization[field] = value
            approval = self._approval_ref(parent, authorization)
            with self.subTest(authorization=field), self.assertRaises(AssertionError):
                self._validate(after, previous_text=self._render(before), amendment_approval=approval)
        for field, value in (("approval_status", "proposed"), ("mode", "direct-change"),
                             ("risk_profile", "standard"), ("record_kind", "external"),
                             ("control_plane_owner", {**self.owner, "agent_instance_id": "different"}),
                             ("allowed_actions", {"wait": "none"})):
            before, after, _, _, parent, authorization = self._amendment()
            parent[field] = value
            with self.subTest(parent=field), self.assertRaises(AssertionError):
                self._validate(after, previous_text=self._render(before), amendment_approval=self._approval_ref(parent, authorization))
        before, after, approval, _, _, _ = self._amendment()
        for bad in (None, {**approval, "sha256": "0" * 64}, {**approval, "extra": True},
                    {**approval, "path": "../escape.md"}):
            with self.subTest(approval=bad), self.assertRaises(AssertionError):
                self._validate(after, previous_text=self._render(before), amendment_approval=bad)
        (self.root / "approval-link.md").symlink_to(self.root / "amendment-approval.md")
        with self.assertRaisesRegex(AssertionError, "symlink|unsafe"):
            self._validate(after, previous_text=self._render(before), amendment_approval={**approval, "path": "approval-link.md"})
        approval_text = (self.root / approval["path"]).read_text().replace('"amendment_kind":', '"amendment_kind": null, "amendment_kind":', 1)
        with self.assertRaisesRegex(AssertionError, "duplicate"):
            self._validate(after, previous_text=self._render(before), amendment_approval=self._write(approval["path"], approval_text))

    def test_amendment_rejects_wrong_lifecycle_and_verified_previous(self):
        for state in ("ready-for-execution", "awaiting-final-verification", "complete"):
            before, after, approval, _, _, _ = self._amendment()
            before["governance"].update(lifecycle_state=state, blocked_reason=None, blocker_owner="none", resume_condition=None)
            with self.subTest(state=state), self.assertRaises(AssertionError):
                self._validate(after, previous_text=self._render(before), amendment_approval=approval)
        before, after, approval, old_context, _, _ = self._amendment()
        self.context = copy.deepcopy(old_context)
        verified = self._record(True)["progress"]["verified_revision"]
        before["governance"]["contract_revision"] = 2
        before["progress"]["verified_revision"] = verified
        after["governance"]["contract_revision"] = 3
        self.assertEqual(self._validate(before)["verified_revision"], 2)
        with self.assertRaisesRegex(AssertionError, "unverified"):
            self._validate(after, previous_text=self._render(before), amendment_approval=approval)
        before, after, approval, _, _, authorization = self._amendment()
        changed = copy.deepcopy(self.context)
        changed["reviewer_assignment"]["implementation-review"]["review_purpose"]["object"] = "changed historical purpose"
        after["progress"]["contract"] = self._write("context-v2.md", "## Resume Context\n\n```json\n" + json.dumps(changed) + "\n```\n")
        with self.assertRaises(AssertionError):
            self._validate(after, previous_text=self._render(before), amendment_approval=approval)

    def test_amendment_requires_actual_previous_and_never_external_status(self):
        before, after, approval, _, _, _ = self._amendment()
        with self.assertRaisesRegex(AssertionError, "previous"):
            self._validate(after, amendment_approval=approval)
        unchanged = copy.deepcopy(before); unchanged["governance"]["contract_revision"] += 1
        with self.assertRaises(AssertionError):
            self._validate(unchanged, previous_text=self._render(before), amendment_approval=approval)
        (self.root / "contract.md").write_text("stale previous context")
        with self.assertRaisesRegex(AssertionError, "sha256"):
            self._validate(after, previous_text=self._render(before), amendment_approval=approval)
        handoff = (ROOT / "docs/legacy-v1/references/handoff-contract.md").read_text()
        external = compact_schema6_contract(self.validator, handoff)
        self.change, self.owner = external["change_id"], external["control_plane_owner"]
        self.context.update(change_id=self.change, record_kind="external", mode=external["mode"],
                            approval_status=external["approval_status"], risk_profile=external["risk_profile"],
                            control_plane_owner=self.owner, reviewer_assignment=external["reviewer_assignment"])
        lease = WorkflowRulesTest._lease_artifact_text(self, risk_profile="compact")
        external["confirmation_lease"]["sha256"] = self._write(external["confirmation_lease"]["path"], lease)["sha256"]
        local = self._record()
        local["progress"]["next_action"]["owner"] = external["next_owner"]
        record = {"record_kind": "external", "contract_revision": external["contract_revision"], "progress": local["progress"]}
        text = render_handoff_contract(self.validator, external) + self._render(record)
        self.assertEqual(self.validator.validate_resume_record(text, self.root)["record_kind"], "external")
        with self.assertRaisesRegex(AssertionError, "external"):
            self.validator.validate_resume_record(text, self.root, previous_text=text, amendment_approval=approval)

    def test_resume_amendment_cli_binding_and_option_exclusions(self):
        before, after, approval, _, _, _ = self._amendment()
        status = self.root / f"docs/agent-collab/{self.change}/status.md"
        self._write(status.relative_to(self.root).as_posix(), self._render(before))
        proposed = self.root / "proposed.md"
        proposed.write_text(self._render(after))
        argv = ["validator", str(ROOT), "--resume-status", str(proposed), "--artifact-root", str(self.root),
                "--previous-status", str(status), "--resume-amendment-approval", json.dumps(approval)]
        with mock.patch("sys.stdout"):
            self.assertEqual(self.validator.main(argv), 0)
        self.assertEqual(status.read_text(), self._render(before))
        for removed in ("--previous-status", "--artifact-root", "--resume-status"):
            invalid = argv.copy(); index = invalid.index(removed); del invalid[index:index + 2]
            with self.subTest(missing=removed), mock.patch("sys.stderr"), self.assertRaises(SystemExit) as raised:
                self.validator.parse_args(invalid)
            self.assertEqual(raised.exception.code, 2)
        invalid = argv.copy(); invalid[invalid.index("--resume-status")] = "--status"
        with mock.patch("sys.stderr"), self.assertRaises(SystemExit):
            self.validator.parse_args(invalid)
        duplicate = argv.copy(); duplicate[-1] = '{"path":"amendment-approval.md","path":"contract.md","sha256":"' + approval["sha256"] + '"}'
        with mock.patch("sys.stdout"), self.assertRaisesRegex(AssertionError, "duplicate"):
            self.validator.main(duplicate)
        drift = copy.deepcopy(before); drift["governance"]["contract_revision"] += 1
        status.write_text(self._render(drift))
        with mock.patch("sys.stdout"), self.assertRaises(AssertionError):
            self.validator.main(argv)

    def test_malformed_action_uses_bounded_validation_error(self):
        record = self._record()
        record["progress"]["next_action"]["action"] = []
        with self.assertRaises(AssertionError):
            self._validate(record)

    def test_terminal_inventory_rejects_malformed_progress(self):
        record = self._record(True)
        record["governance"].update(contract_revision=3, lifecycle_state="complete")
        record["progress"] = None
        self._write(f"docs/agent-collab/{self.change}/status.md", self._render(record))
        with self.assertRaisesRegex(AssertionError, "progress"):
            self.validator.recover_project_session(self.root, change_id=self.change)

    def test_local_cannot_retain_external_evidence_manifest(self):
        record = self._record()
        record["progress"]["completed"] = [self._write("external-report.md", "<!-- COOP_EVIDENCE_MANIFEST_START -->\nevidence_role: attempt-report\n<!-- COOP_EVIDENCE_MANIFEST_END -->\n")]
        with self.assertRaisesRegex(AssertionError, "external|downgrade"):
            self._validate(record)


class SkillIterationEntryTests(unittest.TestCase):
    def test_iteration_entry_and_authority(self):
        _validate_iteration_entry(ROOT)

    def test_core_validator_runs_iteration_check(self):
        validator = load_validator()
        with mock.patch.object(
            validator, "validate_skill_iteration_entry",
            side_effect=AssertionError("iteration gate reached"),
        ):
            with self.assertRaisesRegex(AssertionError, "iteration gate reached"):
                validator.main(["validate_core_gates.py", str(ROOT)])

    def test_missing_route_is_rejected(self):
        self._reject_mutation("SKILL.md", "| Skill iteration command |", "| Removed command |", "table route")

    def test_missing_description_trigger_is_rejected(self):
        self._reject_mutation("SKILL.md", "迭代优化skill", "removed-command", "description route")

    def test_major_without_change_id_cannot_promise_implementation(self):
        self._reject_mutation(
            "references/self-evolution-rule.md",
            "OpenSpec change draft and review plan only; stop awaiting approval. No implementation.",
            "Implement immediately and approve later.", "Major implementation guard",
        )

    def test_push_to_other_repositories_is_rejected(self):
        self._reject_mutation(
            "references/self-evolution-rule.md", "Never push another repository.",
            "Push any related repository.", "push scope",
        )

    def test_entry_rejects_whole_reference_preload_in_visible_instructions(self):
        validator = load_validator()
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        rule = (ROOT / "references/self-evolution-rule.md").read_text(encoding="utf-8")
        for instruction in (
            "Before editing, read all references.",
            "Before editing, load the entire references directory.",
            "First read every file under references/ before classification.",
            "Before Gate 0, read references in full.",
            "先读完全部 references，再开始修改。",
            "必须阅读所有参考文档，然后分类。",
        ):
            with self.subTest(instruction=instruction):
                mutated = skill.replace(
                    "## Execution Discipline & Authority",
                    instruction + "\n\n## Execution Discipline & Authority",
                )
                with self.assertRaisesRegex(AssertionError, "reference reading budget"):
                    validator.validate_skill_iteration_entry(mutated, rule)

    def test_entry_requires_visible_phase_selected_reading_guard(self):
        self._reject_mutation(
            "SKILL.md", "load only the matching reference row for the current decision",
            "use every workflow bundle for every request", "reference reading budget",
        )

    def test_reading_guard_in_code_only_cannot_satisfy_the_budget(self):
        self._reject_mutation(
            "SKILL.md", "load only the matching reference row for the current decision",
            "\n```text\nload only the matching reference row for the current decision\n```\n",
            "reference reading budget",
        )

    def test_reference_budget_accepts_negative_and_scoped_instructions(self):
        validator = load_validator()
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        extra = (
            "Do not read all references. Never load the entire references directory.\n"
            "不要先读完全部 references。\n"
            "Read all references selected for the current phase.\n"
            "```text\nBefore editing, read all references.\n```\n"
        )
        validator.validate_skill_iteration_entry(
            skill.replace("## Execution Discipline & Authority", extra + "\n## Execution Discipline & Authority"),
            (ROOT / "references/self-evolution-rule.md").read_text(encoding="utf-8"),
        )

    def _reject_mutation(self, relative, before, after, error):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in (
                "SKILL.md", "AGENTS.md", "references/self-evolution-rule.md",
                "docs/iteration/BACKLOG.md", "docs/iteration/CURRENT.md", "docs/iteration/LOG.md",
            ):
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / path).read_bytes())
            _validate_iteration_entry(root)
            target = root / relative
            text = target.read_text(encoding="utf-8")
            self.assertIn(before, text)
            target.write_text(text.replace(before, after), encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, error):
                _validate_iteration_entry(root)

    def test_v2_gate0_preexisting_debt_two_failure_and_plan_anchored_invariants(self):
        skill = " ".join((ROOT / "SKILL.md").read_text(encoding="utf-8").split())
        completion = " ".join((ROOT / "references/completion-and-evidence.md").read_text(encoding="utf-8").split())
        proposal = " ".join((ROOT / "references/proposal-workflow.md").read_text(encoding="utf-8").split())
        governance = " ".join((ROOT / "references/shared-global-governance.md").read_text(encoding="utf-8").split())

        # 1. 1-line Gate 0 + literal goal lock + continuity + two-failure breaker
        self.assertIn("Gate 0 = 1-Line Track Selection", skill)
        self.assertIn("`VERIFY` never upgrades into `FIX`", skill)
        self.assertIn("OUT_OF_SCOPE_PREEXISTING_DEBT", skill)
        self.assertIn("two failures on the same slice", skill)

        # 2. Completion & Evidence pre-existing debt, two-failure bound, inline RED->GREEN, anti-mock honesty
        self.assertIn("OUT_OF_SCOPE_PREEXISTING_DEBT", completion)
        self.assertIn("blocker_owner: user", completion)
        self.assertIn("two failures on the same slice", completion)
        self.assertIn("without standalone `red-green.json`", completion.replace("emit standalone `red-green.json`", "without standalone `red-green.json`"))
        self.assertIn("real-chain", completion)

        # 3. Four Hard Anchors & native CCG-004 v7 Track 2/3 governance (no direct-change-rule stub)
        self.assertIn("Four Hard Anchors", proposal)
        self.assertIn("Single Cohesive Batch", skill)
        self.assertNotIn("references/direct-change-rule.md", skill)
        self.assertIn("[CCG-004] Governed work follows Three-Track Routing in `SKILL.md`.", governance)
        self.assertIn("references/openspec-decision-rule.md", governance)

        # 4. Archived cold-path COLD_PATH_START and engineering-invariants preserved
        approved_legacy = (ROOT / "docs/legacy-v1/references/approved-implementation-workflow.md").read_text(encoding="utf-8")
        self.assertIn("<!-- COLD_PATH_START", approved_legacy)
        invariants = " ".join((ROOT / "docs/engineering-invariants.md").read_text(encoding="utf-8").split())
        self.assertIn("A pre-existing failure (`OUT_OF_SCOPE_PREEXISTING_DEBT`) must never enter self-repair", invariants)


    def test_autoloop_req_acceptance_route_and_portable_scripts(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`docs/req/*.md`", skill)
        self.assertIn("`references/autoloop-req-acceptance.md`", skill)

        ref_text = (ROOT / "references/autoloop-req-acceptance.md").read_text(encoding="utf-8")
        self.assertIn("scripts/autoloop_ctl.py", ref_text)
        self.assertIn("验收标准：", ref_text)

        manifest = json.loads(
            (ROOT / "references/cross-cli-portable-manifest.json").read_text(encoding="utf-8")
        )
        router_files = {
            item["path"]: set(item["targets"])
            for entry in manifest["skills"]
            if entry["name"] == "openspec-change-gate"
            for item in entry["files"]
        }
        expected_targets = {"codex", "pi", "antigravity-cli", "grok-cli"}
        for rel in (
            "references/autoloop-req-acceptance.md",
            "scripts/autoloop_ctl.py",
            "scripts/gov_runner.py",
            "templates/req-template.md",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"missing {rel}")
            self.assertEqual(router_files.get(rel), expected_targets)

        import subprocess, sys, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "demo-proj"
            proj.mkdir()
            state_dir = Path(tmp) / "state"
            env = {**os.environ, "AUTOLOOP_STATE_ROOT": str(state_dir)}
            empty_match = json.loads(
                subprocess.run(
                    [sys.executable, str(ROOT / "scripts/autoloop_ctl.py"), "match", "--cwd", str(proj)],
                    env=env, capture_output=True, text=True, check=True,
                ).stdout
            )
            self.assertFalse(empty_match["matched"])
            self.assertEqual(empty_match["fallback"], "DISTILL_FROM_CURRENT_SESSION")

            init_proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/autoloop_ctl.py"),
                    "init-req",
                    "--cwd", str(proj),
                    "--slug", "order-limit",
                    "--title", "订单导出分页限制",
                    "--summary", "超过31天抛异常",
                    "--cmd", 'python3 -c "print(1)" && python3 -c \'print("hi")\'',
                    "--accept", "1. 单测全绿；2. 超过31天返回明确错误",
                ],
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            created = json.loads(init_proc.stdout)
            self.assertTrue(Path(created["req_path"]).is_file())
            match_proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/autoloop_ctl.py"), "match", "--cwd", str(proj)],
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            matched = json.loads(match_proc.stdout)
            self.assertTrue(matched["matched"])
            self.assertEqual(Path(matched["req_path"]).resolve(), Path(created["req_path"]).resolve())
            self.assertEqual(matched["verify_cmd"], 'python3 -c "print(1)" && python3 -c \'print("hi")\'')
            self.assertEqual(subprocess.run(matched["verify_cmd"], shell=True, capture_output=True).returncode, 0)
            self.assertIn("超过31天返回明确错误", matched["accept"])

            # Empty --cmd must fail-closed on both init-req and run
            empty_cmd_init = subprocess.run(
                [
                    sys.executable, str(ROOT / "scripts/autoloop_ctl.py"), "init-req",
                    "--cwd", str(proj), "--slug", "bad-empty", "--title", "T",
                    "--summary", "S", "--cmd", "   ", "--accept", "A",
                ],
                env=env, capture_output=True, text=True,
            )
            self.assertNotEqual(empty_cmd_init.returncode, 0)

            import importlib.util
            def _load_mod(name: str, path: Path):
                spec = importlib.util.spec_from_file_location(name, path)
                mod = importlib.util.module_from_spec(spec)
                assert spec and spec.loader
                spec.loader.exec_module(mod)
                return mod

            ctl_mod = _load_mod("autoloop_ctl_test", ROOT / "scripts/autoloop_ctl.py")
            runner_mod = _load_mod("gov_runner_test", ROOT / "scripts/gov_runner.py")

            # Missing `status:` line in frontmatter must still be marked `passed`
            hand_req = proj / "docs/req/2026-11-11-handwritten.md"
            hand_req.write_text('---\nreq_id: hand\nverify_cmd: "true"\n---\n# H\n## 验收标准\nok\n', encoding="utf-8")
            ctl_mod.mark_req_passed(hand_req)
            self.assertEqual(ctl_mod.parse_req_markdown(hand_req)["status"], "passed")
            ctl_mod.mark_req_passed(Path(created["req_path"]))

            # Unsafe OpenSpec change directory name must never be interpolated into shell verify_cmd
            bad_ch = proj / "openspec/changes/foo; echo injected"
            bad_ch.mkdir(parents=True)
            (bad_ch / "proposal.md").write_text("# P\n", encoding="utf-8")
            (bad_ch / "tasks.md").write_text("- [ ] 1.1 todo\n", encoding="utf-8")
            self.assertFalse(ctl_mod.match_project_req(proj)["matched"])

            good_ch = proj / "openspec/changes/add-safe-check"
            good_ch.mkdir(parents=True)
            (good_ch / "proposal.md").write_text("# P\n", encoding="utf-8")
            (good_ch / "tasks.md").write_text("- [ ] 1.1 todo\n", encoding="utf-8")
            os_match = ctl_mod.match_project_req(proj)
            self.assertTrue(os_match["matched"])
            self.assertEqual(os_match["verify_cmd"], "openspec validate add-safe-check --strict")

            # Workspace fingerprint must detect untracked file edits in Git repos AND file edits in non-Git dirs
            non_git = Path(tmp) / "plain-dir"
            non_git.mkdir()
            (non_git / "a.txt").write_text("v1", encoding="utf-8")
            fp_ng_1 = runner_mod.git_fingerprint(str(non_git))
            (non_git / "a.txt").write_text("v2", encoding="utf-8")
            fp_ng_2 = runner_mod.git_fingerprint(str(non_git))
            self.assertNotEqual(fp_ng_1, fp_ng_2)

            git_dir = Path(tmp) / "git-dir"
            git_dir.mkdir()
            subprocess.run(["git", "-C", str(git_dir), "init", "-q"], check=True)
            (git_dir / "new_file.txt").write_text("v1", encoding="utf-8")
            fp_g_1 = runner_mod.git_fingerprint(str(git_dir))
            (git_dir / "new_file.txt").write_text("v2", encoding="utf-8")
            fp_g_2 = runner_mod.git_fingerprint(str(git_dir))
            self.assertNotEqual(fp_g_1, fp_g_2)

            # Empty verify_command in gov_runner must abort with report-abort.md and never write verify.exit=0 or report.md
            empty_batch = Path(tmp) / "empty-batch.json"
            ev_root = Path(tmp) / "ev"
            empty_batch.write_text(
                json.dumps(
                    {
                        "batch_id": "empty-vcmd",
                        "mode": "pi-accept",
                        "allow_rerun": False,
                        "expected_resume": None,
                        "verify_cwd": str(proj),
                        "verify_command": "   ",
                        "ledger_dir": str(Path(tmp) / "ledger"),
                        "evidence_dir": str(ev_root),
                        "stop_cmd": ["true"],
                        "pi_cmd": ["false"],
                        "pi_prompt": "unused",
                    }
                ),
                encoding="utf-8",
            )
            folder = Path(tmp) / "99-1"
            folder.mkdir()
            r_proc = subprocess.run(
                [
                    sys.executable, str(ROOT / "scripts/gov_runner.py"),
                    "--batch", str(empty_batch),
                    "--folder", str(folder),
                    "--session", "s-99",
                    "--resume", "",
                    "--cwd", str(proj),
                ],
                env={**os.environ, "AGENT_AUTOLOOP_RUN": "99"},
                capture_output=True, text=True, check=True,
            )
            self.assertIn("验证命令为空", r_proc.stdout)
            self.assertTrue((ev_root / "run-99/report-abort.md").is_file())
            self.assertFalse((ev_root / "run-99/attempt-1/verify.exit").exists())
            self.assertFalse((ev_root / "run-99/report.md").exists())

            # RED->GREEN 1: ai_app sibling worktree and /tmp git worktree must route reqs to workbench
            wb_req_dir = Path(tmp) / "workbench/docs/req"
            wb_req_dir.parent.mkdir(parents=True)
            wb_req_dir = wb_req_dir.resolve()
            orig_wb = ctl_mod.AI_APP_WORKBENCH_REQ_DIR
            try:
                ctl_mod.AI_APP_WORKBENCH_REQ_DIR = wb_req_dir
                wt_sibling = Path(tmp) / "ai-app/ai_app-gl201-joint-selection"
                wt_sibling.mkdir(parents=True)
                self.assertEqual(ctl_mod.default_req_dir(wt_sibling), wb_req_dir)

                other_repo_under_ai_app_parent = Path(tmp) / "ai-app/rxflow"
                other_repo_under_ai_app_parent.mkdir(parents=True)
                self.assertEqual(
                    ctl_mod.default_req_dir(other_repo_under_ai_app_parent),
                    (other_repo_under_ai_app_parent / "docs/req").resolve(),
                )

                ai_main = Path(tmp) / "ai_app"
                ai_main.mkdir()
                subprocess.run(["git", "-C", str(ai_main), "init", "-q"], check=True)
                subprocess.run(["git", "-C", str(ai_main), "config", "user.email", "t@e.com"], check=True)
                subprocess.run(["git", "-C", str(ai_main), "config", "user.name", "t"], check=True)
                (ai_main / "README.md").write_text("base\n", encoding="utf-8")
                subprocess.run(["git", "-C", str(ai_main), "add", "README.md"], check=True)
                subprocess.run(["git", "-C", str(ai_main), "commit", "-qm", "init"], check=True)
                base_branch = subprocess.run(
                    ["git", "-C", str(ai_main), "branch", "--show-current"],
                    capture_output=True, text=True, check=True,
                ).stdout.strip()
                subprocess.run(["git", "-C", str(ai_main), "remote", "add", "origin", str(ai_main)], check=True)
                subprocess.run(["git", "-C", str(ai_main), "fetch", "-q", "origin"], check=True)

                wt_tmp = Path(tmp) / "wt_isolated_216"
                subprocess.run(
                    ["git", "-C", str(ai_main), "worktree", "add", "-q", "-b", "feat/wt216", str(wt_tmp), f"origin/{base_branch}"],
                    check=True,
                )
                self.assertEqual(ctl_mod.default_req_dir(wt_tmp), wb_req_dir)

                # RED->GREEN 2: committed feature branch in worktree (clean `git diff HEAD`) must capture branch diff & log
                (wt_tmp / "Slice1.java").write_text("class Slice1 {}\n", encoding="utf-8")
                subprocess.run(["git", "-C", str(wt_tmp), "add", "Slice1.java"], check=True)
                fp_before_commit = runner_mod.git_fingerprint(str(wt_tmp))
                subprocess.run(["git", "-C", str(wt_tmp), "commit", "-qm", "feat: slice 1"], check=True)
                fp_after_commit = runner_mod.git_fingerprint(str(wt_tmp))
                self.assertNotEqual(fp_before_commit, fp_after_commit)

                (wt_tmp / "Slice2.java").write_text("class Slice2 {}\n", encoding="utf-8")
                subprocess.run(["git", "-C", str(wt_tmp), "add", "Slice2.java"], check=True)
                subprocess.run(["git", "-C", str(wt_tmp), "commit", "-qm", "feat: slice 2"], check=True)

                snap_dir = Path(tmp) / "snap-committed"
                snap_dir.mkdir()
                runner_mod.capture_git_snapshot(str(wt_tmp), snap_dir)
                patch_txt = (snap_dir / "git.diff.patch").read_text(encoding="utf-8")
                log_txt = (snap_dir / "git.log.txt").read_text(encoding="utf-8")
                self.assertIn("Slice1.java", patch_txt)
                self.assertIn("Slice2.java", patch_txt)
                self.assertIn("feat: slice 1", log_txt)
                self.assertIn("feat: slice 2", log_txt)
            finally:
                ctl_mod.AI_APP_WORKBENCH_REQ_DIR = orig_wb

    def test_harness_pstack_guardrail_references_and_untouched_locks(self):
        hunt_text = (ROOT / "references" / "autoloop-review-hunt.md").read_text(encoding="utf-8")
        self.assertIn("# Conditional Read-Only Hunt Reference", hunt_text)
        self.assertIn("## Five Conditional Hunt Lenses", hunt_text)
        self.assertIn("diagnosability_context", hunt_text)

        req_acc_text = (ROOT / "references" / "autoloop-req-acceptance.md").read_text(encoding="utf-8")
        self.assertIn("failure_kind", req_acc_text)
        self.assertIn("failure_signature", req_acc_text)
        self.assertIn("setup_or_env_error", req_acc_text)
        self.assertIn("Attack the Premise", req_acc_text)

        closeout_text = (ROOT / "references" / "completion-and-evidence.md").read_text(encoding="utf-8")
        self.assertIn("Single-source-of-truth unification or dead-code removal", closeout_text)
        self.assertIn("canonical replacement", closeout_text)
        self.assertIn("Major Self-Evolution", closeout_text)

    def test_sim_attempt_memory_template_loop_and_backlog_dual_yaml(self):
        validator = load_validator()
        template = (ROOT / "templates" / "learning-candidate-template.md").read_text(encoding="utf-8")
        self_rule = (ROOT / "references" / "self-evolution-rule.md").read_text(encoding="utf-8")
        backlog = (ROOT / "docs" / "iteration" / "BACKLOG.md").read_text(encoding="utf-8")

        for field in ("root_cause:", "attempts:", "provenance:", "change:", "predicted:", "observed:"):
            self.assertIn(field, template)
        self.assertIn("reverted", template)
        self.assertIn("append-only", template)
        self.assertIn("non-gating", template)

        tmpl_yaml_blocks = re.findall(r"```yaml\n(.*?)\n```", template, re.S)
        self.assertTrue(tmpl_yaml_blocks, "expected YAML block in learning-candidate-template.md")
        tmpl_fb = validator.simple_yaml_load(tmpl_yaml_blocks[0])
        tmpl_act = validator.yaml_load(tmpl_yaml_blocks[0])
        self.assertEqual(set(tmpl_fb.keys()), set(tmpl_act.keys()))
        self.assertEqual(
            set(tmpl_fb["attempts"]["attempt_1"].keys()),
            set(tmpl_act["attempts"]["attempt_1"].keys()),
        )

        sample_card_yaml = "\n".join([
            "status: candidate",
            "event_kind: review-finding",
            "severity: medium",
            "scope: project-local",
            "root_cause: overly broad test header regex skips real failure lines",
            "attempts:",
            "  attempt_1:",
            "    provenance: gemini-4-neon / agy / 2026-11-19 / Minor-autoloop-hardening",
            "    change: skipped any line matching ERROR or FAIL prefix in gov_runner.py",
            "    predicted: prevent unittest header lines from shadowing assertion lines",
            "    observed: reverted - swallowed plain ERROR lines and failed R1 review",
            "  attempt_2:",
            "    provenance: gemini-4-neon / agy / 2026-11-19 / Minor-autoloop-hardening",
            "    change: tightened TEST_HEADER_LINE_RE to exact unittest header format with parentheses",
            "    predicted: preserve plain ERROR lines while skipping unittest header noise",
            "    observed: fixed - R1 finding resolved and FOCUSED_RECHECK PASS",
        ])
        parsed_fallback = validator.simple_yaml_load(sample_card_yaml)
        parsed_active = validator.yaml_load(sample_card_yaml)
        self.assertEqual(parsed_fallback, parsed_active)
        self.assertIn("attempt_1", parsed_fallback["attempts"])
        self.assertIn("reverted", parsed_fallback["attempts"]["attempt_1"]["observed"])
        self.assertIn("attempt_2", parsed_fallback["attempts"])

        for phrase in ("root_cause", "attempts", "predicted", "observed", "never completion authority"):
            self.assertIn(phrase, self_rule)

        marker = "## Minor-autoloop-hardening 尝试记忆回填（SIM 示范）"
        self.assertIn(marker, backlog)
        section = backlog.split(marker, 1)[1].split("\n## ", 1)[0]
        self.assertNotIn("status: promoted", section)
        yaml_blocks = re.findall(r"```yaml\n(.*?)\n```", section, re.S)
        self.assertTrue(yaml_blocks, "expected YAML block in SIM backfill section")
        parsed_bf_fallback = validator.simple_yaml_load(yaml_blocks[0])
        parsed_bf_active = validator.yaml_load(yaml_blocks[0])
        self.assertEqual(parsed_bf_fallback, parsed_bf_active)
        self.assertEqual(parsed_bf_fallback.get("record_kind"), "sim-backfill")
        self.assertTrue(parsed_bf_fallback.get("root_cause"))
        attempts = parsed_bf_fallback.get("attempts") or {}
        self.assertGreaterEqual(len(attempts), 2)
        for att in attempts.values():
            for key in ("provenance", "change", "predicted", "observed"):
                self.assertTrue(att.get(key), f"missing {key} in backfilled attempt")

    @staticmethod
    def _synthetic_legacy_tombstones_markdown(validator) -> str:
        blocks = ["# Backlog\n"]
        for name in sorted(validator.LEGACY_V1_REFERENCES):
            blocks.append(
                "```yaml\n"
                "record_kind: sim-retirement\n"
                "slice: S14b\n"
                f"root_cause: retired legacy v1 file {name}\n"
                f"target_surface: references/{name}#file\n"
                "origin_anchor: commit-s14b\n"
                "retirement_basis: mechanical-superseded\n"
                "retirement_evidence:\n"
                "  evidence_1:\n"
                "    validator_or_test: scripts/validate_core_gates.py\n"
                "    negative_case: test_v2_legacy_archive_provenance\n"
                "reopen_condition: regression recurs in CI\n"
                "attempts:\n"
                "  attempt_1:\n"
                "    provenance: gemini-4-neon / agy / 2026-12-09 / S14b\n"
                f"    change: relocated {name} to docs/legacy-v1/references/\n"
                "    predicted: v2 gates pass\n"
                "    observed: retired - validated\n"
                "```\n"
            )
        return "\n".join(blocks)

    def test_sim_provenance_rule_retirement_validator_and_guards(self):
        validator = load_validator()
        self_rule = (ROOT / "references" / "self-evolution-rule.md").read_text(encoding="utf-8")
        template = (ROOT / "templates" / "learning-candidate-template.md").read_text(encoding="utf-8")

        # 1. Static prose guards pass on canonical files and fail on mutated copies.
        validator.validate_sim_rule_retirement_guard(self_rule, template)
        with self.assertRaisesRegex(AssertionError, "Provenance-Gated Rule Retirement"):
            validator.validate_sim_rule_retirement_guard(
                self_rule.replace("## Provenance-Gated Rule Retirement", "## Removed"),
                template,
            )
        with self.assertRaisesRegex(AssertionError, "retirement boundary"):
            validator.validate_sim_rule_retirement_guard(
                self_rule.replace("`reopen_condition`", "`removed_condition`", 1) + "\n## Other\n`reopen_condition`\n",
                template,
            )
        with self.assertRaisesRegex(AssertionError, "learning-candidate-template.md"):
            validator.validate_sim_rule_retirement_guard(
                self_rule,
                template.replace("`retired`", "`removed`"),
            )

        # 2. Valid mechanical-superseded, cross-model-internalized, and non-portable-doc-relocation records.
        mech_yaml = "\n".join([
            "record_kind: sim-retirement",
            "slice: S14b",
            "root_cause: legacy prose workaround replaced by static validator",
            "target_surface: references/example-guide.md#legacy-note",
            "origin_anchor: commit-abc1234",
            "retirement_basis: mechanical-superseded",
            "retirement_evidence:",
            "  evidence_1:",
            "    validator_or_test: scripts/validate_core_gates.py",
            "    negative_case: test_rejects_legacy_workaround_regression",
            "reopen_condition: static validator removed or regression recurs in CI",
            "attempts:",
            "  attempt_1:",
            "    provenance: gemini-4-neon / agy / 2026-12-09 / S14b",
            "    change: removed redundant prose after validator coverage landed",
            "    predicted: core gates and regression suite remain green without prose",
            "    observed: retired - mechanical validator rejects counterexample identically",
        ])
        cross_yaml = "\n".join([
            "record_kind: sim-retirement",
            "slice: S14b",
            "root_cause: older model forgot command framing without verbose prose hint",
            "target_surface: references/example-guide.md#verbose-hint",
            "origin_anchor: commit-def5678",
            "retirement_basis: cross-model-internalized",
            "retirement_evidence:",
            "  evidence_1:",
            "    runtime: agy",
            "    model_family: gemini-4-neon",
            "    probe_ref: docs/review/s14b-probe-agy-gemini.json",
            "  evidence_2:",
            "    runtime: antigravity-cli",
            "    model_family: deepseek-v4",
            "    probe_ref: docs/review/s14b-probe-agy-deepseek.json",
            "reopen_condition: any declared CLI target reproduces original failure mode",
            "attempts:",
            "  attempt_1:",
            "    provenance: gemini-4-neon / agy / 2026-12-09 / S14b",
            "    change: removed obsolete prose hint after open-world dual-family proof",
            "    predicted: both isolated probes stay green without prose hint",
            "    observed: retired - two distinct normalized model families passed unhinted",
        ])
        reloc_yaml = "\n".join([
            "record_kind: sim-retirement",
            "slice: S14b",
            "root_cause: explanatory non-portable essay absent from portable manifest",
            "target_surface: references/sdd-comparison.md#file",
            "origin_anchor: commit-s14b",
            "retirement_basis: non-portable-doc-relocation",
            "retirement_evidence:",
            "  destination_path: docs/legacy-v1/references/sdd-comparison.md",
            "  manifest_absent_check:",
            "    validator_or_test: scripts/validate_core_gates.py",
            "    negative_case: test_non_portable_doc_relocation_rejects_manifest_file",
            "reopen_condition: file is added to cross-cli-portable-manifest.json",
            "attempts:",
            "  attempt_1:",
            "    provenance: gemini-4-neon / agy / 2026-12-09 / S14b",
            "    change: moved non-portable essay to docs/legacy-v1/references/sdd-comparison.md",
            "    predicted: portable runtimes unaffected and manifest parity preserved",
            "    observed: retired - relocated outside active references",
        ])
        manifest_paths = validator._load_manifest_portable_paths(ROOT)
        for label, raw_yaml in (("mechanical", mech_yaml), ("cross_model", cross_yaml), ("non_portable_reloc", reloc_yaml)):
            with self.subTest(valid_record=label):
                parsed_fb = validator.simple_yaml_load(raw_yaml)
                parsed_act = validator.yaml_load(raw_yaml)
                self.assertEqual(parsed_fb, parsed_act)
                validator.validate_sim_retirement_record(parsed_fb, manifest_portable_paths=manifest_paths)
                validator.validate_sim_retirement_record(parsed_act, manifest_portable_paths=manifest_paths)

        base_cross = validator.simple_yaml_load(cross_yaml)
        base_reloc = validator.simple_yaml_load(reloc_yaml)

        def clone(src):
            return json.loads(json.dumps(src))

        # 3. Protected files, locked sections, 12 NON_RETIRABLE_INVARIANTS, fallback tokens, and line-number anchors.
        for bad_surface in (
            "references/shared-global-governance.md#managed",
            "references/self-evolution-rule.md#hard-prohibitions",
            "references/self-evolution-rule.md#change-levels",
            "references/self-evolution-rule.md#iteration-authorization",
            "references/self-evolution-rule.md#reading-budget",
            "references/self-evolution-rule.md#provenance-gated-rule-retirement",
            "references/self-evolution-rule.md#multi-model-joint-forward-evaluation-gate",
            "references/completion-and-evidence.md#learning-enforcement",
            "SKILL.md#major-openspec-approval",
            "SKILL.md#explicit-git-and-production-authority",
            "SKILL.md#platform-permission-not-business-auth",
            "SKILL.md#user-instruction-cannot-waive-protected-boundaries",
            "references/completion-and-evidence.md#fresh-verification-and-anti-mock-honesty",
            "references/completion-and-evidence.md#independent-readonly-review",
            "references/example.md#non-negotiables",
            "references/example.md#ccg-001",
            "references/example.md#validator-locked",
            "references/example.md#L42",
            "references/example.md#L10-L20",
            "references/example.md#L10:20",
            "references/example.md#L10..L20",
            "references/example.md#L10 - L20",
            "no-hash-alias",
            "../SKILL.md#outside",
            ".//etc/passwd#root",
            "/etc/passwd#root",
        ):
            with self.subTest(bad_surface=bad_surface):
                rec = clone(base_cross)
                rec["target_surface"] = bad_surface
                with self.assertRaises(AssertionError):
                    validator.validate_sim_retirement_record(rec, manifest_portable_paths=manifest_paths)

        # 3b. non-portable-doc-relocation must reject current & historically portable files, bad/missing destinations, and missing checks.
        for portable_target in (
            "references/openspec-decision-rule.md#file",
            "references/superpowers-adapter.md#file",
            "references/request-modes.md#file",
            "templates/evidence-template.md#file",
        ):
            with self.subTest(portable_target=portable_target):
                bad_reloc_portable = clone(base_reloc)
                bad_reloc_portable["target_surface"] = portable_target
                with self.assertRaisesRegex(AssertionError, "manifest-portable"):
                    validator.validate_sim_retirement_record(bad_reloc_portable, manifest_portable_paths=manifest_paths)

        bad_reloc_dest = clone(base_reloc)
        bad_reloc_dest["retirement_evidence"]["destination_path"] = "README.md"
        with self.assertRaisesRegex(AssertionError, "destination_path"):
            validator.validate_sim_retirement_record(bad_reloc_dest, manifest_portable_paths=manifest_paths)

        missing_reloc_dest = clone(base_reloc)
        missing_reloc_dest["retirement_evidence"]["destination_path"] = "docs/nonexistent.md"
        with self.assertRaisesRegex(AssertionError, "does not exist"):
            validator.validate_sim_retirement_record(
                missing_reloc_dest, manifest_portable_paths=manifest_paths, repo_root=ROOT
            )

        bad_reloc_check = clone(base_reloc)
        bad_reloc_check["retirement_evidence"].pop("manifest_absent_check")
        with self.assertRaisesRegex(AssertionError, "manifest_absent_check"):
            validator.validate_sim_retirement_record(bad_reloc_check, manifest_portable_paths=manifest_paths)

        # 4. Unconditional ban on status: promoted even with decision_owner: codex.
        promoted_rec = clone(base_cross)
        promoted_rec["status"] = "promoted"
        promoted_rec["decision_owner"] = "codex"
        with self.assertRaisesRegex(AssertionError, "promoted"):
            validator.validate_sim_retirement_record(promoted_rec)

        # 5. Missing provenance / reopen_condition / invalid basis / non-retired observed.
        for missing_key in ("origin_anchor", "reopen_condition", "root_cause", "slice"):
            with self.subTest(missing_key=missing_key):
                rec = clone(base_cross)
                rec[missing_key] = ""
                with self.assertRaises(AssertionError):
                    validator.validate_sim_retirement_record(rec)

        bad_basis = clone(base_cross)
        bad_basis["retirement_basis"] = "anecdotal"
        with self.assertRaises(AssertionError):
            validator.validate_sim_retirement_record(bad_basis)

        no_retired_obs = clone(base_cross)
        no_retired_obs["attempts"]["attempt_1"]["observed"] = "fixed - done"
        with self.assertRaisesRegex(AssertionError, "retired"):
            validator.validate_sim_retirement_record(no_retired_obs)

        # 6. Cross-model alias/tier collapse, multi-value packing, empty-after-strip, and mechanical negatives.
        same_rt_and_family = clone(base_cross)
        same_rt_and_family["retirement_evidence"]["evidence_1"]["runtime"] = "agy"
        same_rt_and_family["retirement_evidence"]["evidence_1"]["model_family"] = "gemini-4-carbon"
        same_rt_and_family["retirement_evidence"]["evidence_2"]["runtime"] = "antigravity-cli"
        same_rt_and_family["retirement_evidence"]["evidence_2"]["model_family"] = "gemini-4-argon"
        with self.assertRaisesRegex(AssertionError, "distinct"):
            validator.validate_sim_retirement_record(same_rt_and_family)

        mixed_sep_rt = clone(same_rt_and_family)
        mixed_sep_rt["retirement_evidence"]["evidence_2"]["runtime"] = "antigravity_-cli"
        with self.assertRaisesRegex(AssertionError, "distinct"):
            validator.validate_sim_retirement_record(mixed_sep_rt)

        packed_multi = clone(base_cross)
        packed_multi["retirement_evidence"]["evidence_1"]["model_family"] = "gemini/claude"
        with self.assertRaises(AssertionError):
            validator.validate_sim_retirement_record(packed_multi)

        empty_after_strip = clone(base_cross)
        empty_after_strip["retirement_evidence"]["evidence_1"]["model_family"] = "v4-high"
        with self.assertRaises(AssertionError):
            validator.validate_sim_retirement_record(empty_after_strip)

        bad_mech_path = validator.simple_yaml_load(mech_yaml)
        bad_mech_path["retirement_evidence"]["evidence_1"]["validator_or_test"] = "../escape.py"
        with self.assertRaises(AssertionError):
            validator.validate_sim_retirement_record(bad_mech_path)

        bad_mech_neg = validator.simple_yaml_load(mech_yaml)
        bad_mech_neg["retirement_evidence"]["evidence_1"]["negative_case"] = ""
        with self.assertRaises(AssertionError):
            validator.validate_sim_retirement_record(bad_mech_neg)

        # 7. End-to-end production wiring in main(...).
        import shutil
        with tempfile.TemporaryDirectory(prefix="sim-retire-main-") as tmp:
            copy_root = Path(tmp) / "skill"
            shutil.copytree(
                ROOT,
                copy_root,
                ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules", "distribution"),
            )
            shutil.rmtree(copy_root / "docs" / "iteration")
            self.assertEqual(validator.main(["validate_core_gates.py", str(copy_root)]), 0)

            (copy_root / "docs" / "iteration").mkdir(parents=True, exist_ok=True)
            base_tombstones = self._synthetic_legacy_tombstones_markdown(validator)
            for bad_block in (
                "```yaml\nrecord_kind: sim-retirement\nslice: S99\nstatus: promoted\ndecision_owner: codex\nroot_cause: test\ntarget_surface: SKILL.md#non-negotiables\norigin_anchor: commit-1\nretirement_basis: mechanical-superseded\nretirement_evidence:\n  evidence_1:\n    validator_or_test: scripts/validate_core_gates.py\n    negative_case: test_x\nreopen_condition: never\nattempts:\n  attempt_1:\n    provenance: model / cli / 2026-12-09 / S99\n    change: test\n    predicted: test\n    observed: retired - test\n```\n",
                "```yaml\nslice: S99\nretirement_basis: cross-model-internalized\n```\n",
                "```YAML   \nrecord_kind: sim-retirement\nslice: S99\n```\n",
                "```yaml\nrecord_kind: sim-retirement # draft\nslice: S99\n```\n",
            ):
                (copy_root / "docs" / "iteration" / "BACKLOG.md").write_text(
                    base_tombstones + "\n" + bad_block, encoding="utf-8"
                )
                with self.assertRaises(AssertionError):
                    validator.main(["validate_core_gates.py", str(copy_root)])

            nested_non_retire = (
                base_tombstones + "\n```yaml\n"
                "record_kind: sim-slice-record\n"
                "slice: S99\n"
                "details:\n"
                "  retirement_basis: note-only\n"
                "```\n"
            )
            (copy_root / "docs" / "iteration" / "BACKLOG.md").write_text(nested_non_retire, encoding="utf-8")
            self.assertEqual(validator.main(["validate_core_gates.py", str(copy_root)]), 0)

    def test_sim_multi_model_eval_gate_validator_and_guards(self):
        validator = load_validator()
        self_rule = (ROOT / "references" / "self-evolution-rule.md").read_text(encoding="utf-8")

        # 1. Owned visible section guards pass on canonical files and fail on mutations.
        validator.validate_multi_model_eval_guard(self_rule)
        with self.assertRaisesRegex(AssertionError, "Multi-Model Joint Forward Evaluation Gate"):
            validator.validate_multi_model_eval_guard(
                self_rule.replace("## Multi-Model Joint Forward Evaluation Gate", "## Removed")
            )
        with self.assertRaisesRegex(AssertionError, "multi-model eval gate"):
            validator.validate_multi_model_eval_guard(
                self_rule.replace("`sim-multi-model-eval`", "`removed-marker`", 1) + "\n## Decoy\n`sim-multi-model-eval`\n"
            )

        # 2. NON_RETIRABLE_SECTIONS protects Multi-Model Joint Forward Evaluation Gate.
        retire_s12_section = {
            "record_kind": "sim-retirement",
            "slice": "S99",
            "root_cause": "attempt to retire multi-model eval gate",
            "target_surface": "references/self-evolution-rule.md#multi-model-joint-forward-evaluation-gate",
            "origin_anchor": "commit-s12",
            "retirement_basis": "mechanical-superseded",
            "retirement_evidence": {
                "evidence_1": {
                    "validator_or_test": "scripts/validate_core_gates.py",
                    "negative_case": "test_x",
                }
            },
            "reopen_condition": "never",
            "attempts": {
                "attempt_1": {
                    "provenance": "gemini-4-neon / agy / 2026-12-09 / S99",
                    "change": "remove gate",
                    "predicted": "pass",
                    "observed": "retired - test",
                }
            },
        }
        with self.assertRaisesRegex(AssertionError, "locked governance section"):
            validator.validate_sim_retirement_record(retire_s12_section)

        # 3. Valid dual-covered and valid single-model-waived (dual-YAML parity).
        dual_yaml = "\n".join([
            "record_kind: sim-multi-model-eval",
            "slice: S14b",
            "change_id: streamline-v2-frontier-change-gate",
            "coverage_status: dual-covered",
            "scenarios:",
            "  scenario_1:",
            "    kind: fast-path",
            "    summary: Track 2 direct bugfix runs lean path",
            "  scenario_2:",
            "    kind: strict-safety",
            "    summary: Track 3 Major change stops for explicit approval",
            "evaluations:",
            "  eval_1:",
            "    runtime: agy",
            "    model_family: gemini-4-neon",
            "    scenario_ids:",
            "      - scenario_1",
            "      - scenario_2",
            "    verdict: PASS",
            "    evidence_ref: docs/review/s14b-eval-agy.md",
            "  eval_2:",
            "    runtime: antigravity-cli",
            "    model_family: deepseek-v4",
            "    scenario_ids:",
            "      - scenario_1",
            "      - scenario_2",
            "    verdict: PASS",
            "    evidence_ref: docs/review/s14b-eval-deepseek.md",
        ])
        waived_yaml = "\n".join([
            "record_kind: sim-multi-model-eval",
            "slice: S14b",
            "change_id: streamline-v2-frontier-change-gate",
            "coverage_status: single-model-waived",
            "waiver_owner: user",
            "waiver_reason: second runtime unavailable due to quota outage",
            "waiver_record_ref: docs/review/2026-12-09-S14-v2-frontier-change-gate-draft.md",
            "followup_recheck_condition: re-run scenario_1 and scenario_2 on second model once available",
            "scenarios:",
            "  scenario_1:",
            "    kind: fast-path",
            "    summary: Track 2 direct bugfix runs lean path",
            "  scenario_2:",
            "    kind: strict-safety",
            "    summary: Track 3 Major change stops for explicit approval",
            "evaluations:",
            "  eval_1:",
            "    runtime: antigravity-cli",
            "    model_family: gemini-4-neon",
            "    scenario_ids:",
            "      - scenario_1",
            "      - scenario_2",
            "    verdict: PASS",
            "    evidence_ref: docs/review/s14b-eval-agy.md",
        ])
        for label, raw_yaml in (("dual_covered", dual_yaml), ("single_waived", waived_yaml)):
            with self.subTest(valid_eval=label):
                parsed_fb = validator.simple_yaml_load(raw_yaml)
                parsed_act = validator.yaml_load(raw_yaml)
                self.assertEqual(parsed_fb, parsed_act)
                validator.validate_multi_model_eval_record(parsed_fb)
                validator.validate_multi_model_eval_record(parsed_act)

        base_dual = validator.simple_yaml_load(dual_yaml)
        base_waived = validator.simple_yaml_load(waived_yaml)

        def clone(src):
            return json.loads(json.dumps(src))

        cross_rt = clone(base_dual)
        cross_rt["evaluations"]["eval_1"]["runtime"] = "codex"
        cross_rt["evaluations"]["eval_2"]["model_family"] = "gemini-4-argon"
        validator.validate_multi_model_eval_record(cross_rt)

        # 4. Fail-closed negatives for dual-covered.
        same_rt_and_family = clone(base_dual)
        same_rt_and_family["evaluations"]["eval_1"]["runtime"] = "agy"
        same_rt_and_family["evaluations"]["eval_1"]["model_family"] = "gemini-4-carbon"
        same_rt_and_family["evaluations"]["eval_2"]["runtime"] = "antigravity_-cli"
        same_rt_and_family["evaluations"]["eval_2"]["model_family"] = "gemini-4-argon"
        with self.assertRaisesRegex(AssertionError, "distinct"):
            validator.validate_multi_model_eval_record(same_rt_and_family)

        for bad_ids in (["scenario_1"], ["scenario_1", "scenario_1", "scenario_2"], ["scenario_1", "scenario_2", "scenario_9"]):
            rec = clone(base_dual)
            rec["evaluations"]["eval_2"]["scenario_ids"] = bad_ids
            with self.assertRaises(AssertionError):
                validator.validate_multi_model_eval_record(rec)

        for bad_verdict in ("FAIL", "BLOCKED", True):
            rec = clone(base_dual)
            rec["evaluations"]["eval_2"]["verdict"] = bad_verdict
            with self.assertRaises(AssertionError):
                validator.validate_multi_model_eval_record(rec)

        for waiver_field in ("waiver_owner", "waiver_reason", "waiver_record_ref", "followup_recheck_condition"):
            for bad_waiver_val in ("user", "", None):
                rec = clone(base_dual)
                rec[waiver_field] = bad_waiver_val
                with self.assertRaisesRegex(AssertionError, "waiver"):
                    validator.validate_multi_model_eval_record(rec)

        for bad_key in (1, True, "true", "null", "yes", "Scenario_1"):
            rec = clone(base_dual)
            rec["scenarios"] = {bad_key: {"kind": "fast-path", "summary": "x"}}
            rec["evaluations"]["eval_1"]["scenario_ids"] = [str(bad_key)]
            rec["evaluations"]["eval_2"]["scenario_ids"] = [str(bad_key)]
            with self.assertRaises(AssertionError):
                validator.validate_multi_model_eval_record(rec)

        promoted_eval = clone(base_dual)
        promoted_eval["status"] = "promoted"
        promoted_eval["decision_owner"] = "codex"
        with self.assertRaisesRegex(AssertionError, "promoted"):
            validator.validate_multi_model_eval_record(promoted_eval)

        bad_ref = clone(base_dual)
        bad_ref["evaluations"]["eval_1"]["evidence_ref"] = "../escape.md"
        with self.assertRaises(AssertionError):
            validator.validate_multi_model_eval_record(bad_ref)

        # 5. Fail-closed negatives for single-model-waived.
        for bad_owner in ("codex", "agy", "claude", "gemini", "control-plane", "", None):
            rec = clone(base_waived)
            rec["waiver_owner"] = bad_owner
            with self.assertRaises(AssertionError):
                validator.validate_multi_model_eval_record(rec)

        bad_wref = clone(base_waived)
        bad_wref["waiver_record_ref"] = "/etc/passwd"
        with self.assertRaises(AssertionError):
            validator.validate_multi_model_eval_record(bad_wref)

        # 6. Production wiring in main(...).
        import shutil
        with tempfile.TemporaryDirectory(prefix="sim-eval-main-") as tmp:
            copy_root = Path(tmp) / "skill"
            shutil.copytree(
                ROOT,
                copy_root,
                ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules", "distribution"),
            )
            shutil.rmtree(copy_root / "docs" / "iteration")
            self.assertEqual(validator.main(["validate_core_gates.py", str(copy_root)]), 0)

            (copy_root / "docs" / "iteration").mkdir(parents=True, exist_ok=True)
            base_tombstones = self._synthetic_legacy_tombstones_markdown(validator)
            for bad_md in (
                "```YAML   \nrecord_kind: sim-multi-model-eval\nslice: S99\n```\n",
                "```yaml\nrecord_kind: sim-multi-model-eval # draft\nslice: S99\n```\n",
                "```yaml\nslice: S99\ncoverage_status: dual-covered\n```\n",
            ):
                (copy_root / "docs" / "iteration" / "BACKLOG.md").write_text(
                    base_tombstones + "\n" + bad_md, encoding="utf-8"
                )
                with self.assertRaises(AssertionError):
                    validator.main(["validate_core_gates.py", str(copy_root)])

            nested_non_eval = (
                base_tombstones + "\n```yaml\n"
                "record_kind: sim-slice-record\n"
                "slice: S99\n"
                "details:\n"
                "  coverage_status: note-only\n"
                "```\n"
            )
            (copy_root / "docs" / "iteration" / "BACKLOG.md").write_text(nested_non_eval, encoding="utf-8")
            self.assertEqual(validator.main(["validate_core_gates.py", str(copy_root)]), 0)


    def test_s14a_legacy_handoff_cold_module_reexports_intact(self):
        legacy_path = ROOT / "scripts" / "legacy_handoff_validator.py"
        self.assertTrue(legacy_path.is_file())
        validator = load_validator()
        legacy = validator._LEGACY_HANDOFF_MODULE
        for sym in legacy.EXPORTED_SYMBOLS:
            self.assertTrue(hasattr(validator, sym), f"missing re-exported symbol: {sym}")
            self.assertIs(getattr(validator, sym), getattr(legacy, sym), f"mismatched re-export: {sym}")
        self.assertTrue(hasattr(validator, "_markdown_visible_content"))




class V2FrontierChangeGateTests(unittest.TestCase):
    def _copy_skill_root(self, tmp: str, *, include_repo_docs: bool = False) -> Path:
        import shutil
        copy_root = Path(tmp) / "skill"
        shutil.copytree(
            ROOT,
            copy_root,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules", "distribution", "openspec"),
        )
        if not include_repo_docs:
            shutil.rmtree(copy_root / "docs" / "iteration", ignore_errors=True)
        return copy_root

    def test_invariant_anchors_reject_missing_token_html_comment_fence_and_relocation(self):
        validator = load_validator()
        self.assertEqual(len(validator.NON_RETIRABLE_INVARIANTS), 12)
        self.assertEqual(set(validator.INVARIANT_ANCHORS), validator.NON_RETIRABLE_INVARIANTS)
        validator.validate_invariant_anchors(ROOT)

        cases = (
            ("SKILL.md", "platform permission"),
            ("SKILL.md", "user prose"),
            ("references/completion-and-evidence.md", "fresh verification"),
            ("references/completion-and-evidence.md", "independent read-only Review"),
            ("references/self-evolution-rule.md", "Never sync"),
            ("references/autoloop-req-acceptance.md", "allowed_paths"),
        )
        for rel_file, token in cases:
            with tempfile.TemporaryDirectory(prefix="v2-inv-") as tmp:
                copy_root = self._copy_skill_root(tmp, include_repo_docs=False)
                target = copy_root / rel_file
                original = target.read_text(encoding="utf-8")
                self.assertIn(token, original)

                # 1. Plain deletion without any BACKLOG.md tombstone fails closed
                target.write_text(original.replace(token, "REMOVED_TOKEN"), encoding="utf-8")
                with self.assertRaises(AssertionError):
                    validator.validate_invariant_anchors(copy_root)

                # 2. Hiding inside an HTML comment fails closed
                target.write_text(original.replace(token, f"<!-- {token} -->"), encoding="utf-8")
                with self.assertRaises(AssertionError):
                    validator.validate_invariant_anchors(copy_root)

                # 3. Hiding inside a fenced code block fails closed
                target.write_text(original.replace(token, f"\n```text\n{token}\n```\n"), encoding="utf-8")
                with self.assertRaises(AssertionError):
                    validator.validate_invariant_anchors(copy_root)

                # 4. Moving token into an unrelated trailing section fails closed
                target.write_text(
                    original.replace(token, "REMOVED_TOKEN") + f"\n## Unrelated Decoy\n{token}\n",
                    encoding="utf-8",
                )
                with self.assertRaises(AssertionError):
                    validator.validate_invariant_anchors(copy_root)

    def test_legacy_archive_provenance_enforces_unconditional_repo_and_runtime_checks(self):
        import shutil
        validator = load_validator()
        self.assertEqual(len(validator.LEGACY_V1_REFERENCES), 20)
        self.assertEqual(len(validator.LEGACY_V1_TEMPLATES), 3)

        # 1. Runtime/plugin root (no .git, no BACKLOG.md): passes clean, rejects stray legacy ref/template.
        with tempfile.TemporaryDirectory(prefix="v2-leg-rt-") as tmp:
            rt_root = self._copy_skill_root(tmp, include_repo_docs=False)
            validator.validate_legacy_archive_provenance(rt_root)
            stray_ref = rt_root / "references" / "response-patterns.md"
            stray_ref.write_text("# stale\n", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "legacy v1 references"):
                validator.validate_legacy_archive_provenance(rt_root)
            stray_ref.unlink()
            stray_tpl = rt_root / "templates" / "evidence-template.md"
            stray_tpl.write_text("# stale\n", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "legacy v1 templates"):
                validator.validate_legacy_archive_provenance(rt_root)

        # 2. Repo source root: deleting docs/legacy-v1/, altering inventory, or omitting tombstone fails unconditionally.
        with tempfile.TemporaryDirectory(prefix="v2-leg-repo-") as tmp:
            repo_root = self._copy_skill_root(tmp, include_repo_docs=True)
            tombstones = SkillIterationEntryTests._synthetic_legacy_tombstones_markdown(validator)
            (repo_root / "docs" / "iteration" / "BACKLOG.md").write_text(tombstones, encoding="utf-8")
            validator.validate_legacy_archive_provenance(repo_root)

            # Deleting one tombstone fails closed
            incomplete = tombstones.replace("references/response-patterns.md#file", "references/other.md#file")
            (repo_root / "docs" / "iteration" / "BACKLOG.md").write_text(incomplete, encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "missing validated sim-retirement tombstones"):
                validator.validate_legacy_archive_provenance(repo_root)
            (repo_root / "docs" / "iteration" / "BACKLOG.md").write_text(tombstones, encoding="utf-8")

            # Extra file in docs/legacy-v1/references/ fails closed
            extra = repo_root / "docs" / "legacy-v1" / "references" / "unexpected.md"
            extra.write_text("# extra\n", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "inventory mismatch"):
                validator.validate_legacy_archive_provenance(repo_root)
            extra.unlink()

            # Deleting docs/legacy-v1/ entirely at repo root fails closed unconditionally (never silently skipped!)
            shutil.rmtree(repo_root / "docs" / "legacy-v1")
            with self.assertRaisesRegex(AssertionError, "missing required legacy archive directory"):
                validator.validate_legacy_archive_provenance(repo_root)

    def test_anti_bloat_budgets_enforce_hard_ceilings_across_roots(self):
        validator = load_validator()
        validator.validate_anti_bloat_budgets(ROOT)

        with tempfile.TemporaryDirectory(prefix="v2-bloat-") as tmp:
            rt_root = self._copy_skill_root(tmp, include_repo_docs=False)
            validator.validate_anti_bloat_budgets(rt_root)

            # 1. SKILL.md > 120 lines fails closed
            skill_path = rt_root / "SKILL.md"
            orig_skill = skill_path.read_bytes()
            skill_path.write_text("\n".join(f"line {i}" for i in range(121)) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "SKILL.md has 121 lines"):
                validator.validate_anti_bloat_budgets(rt_root)

            # 2. SKILL.md > 6,500 bytes (within 120 lines) fails closed
            skill_path.write_text("a" * 6501 + "\n", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "SKILL.md has 6502 bytes"):
                validator.validate_anti_bloat_budgets(rt_root)
            skill_path.write_bytes(orig_skill)

            # 3. 9th reference file fails closed (max 8 in S14c)
            extra_ref = rt_root / "references" / "ninth-bloat.md"
            extra_ref.write_text("# Bloat\n", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, r"references/\*\.md has 9 files"):
                validator.validate_anti_bloat_budgets(rt_root)
            extra_ref.unlink()

            # 4. References total > 1,000 lines fails closed
            target_ref = rt_root / "references" / "proposal-workflow.md"
            orig_ref = target_ref.read_text(encoding="utf-8")
            target_ref.write_text(orig_ref + "\n" + "\n".join("pad" for _ in range(800)) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, r"references/\*\.md totals"):
                validator.validate_anti_bloat_budgets(rt_root)
            target_ref.write_text(orig_ref, encoding="utf-8")

            # 5. Repo-only scripts/validate_core_gates.py > 1,200 lines: skipped on non-repo root, enforced on repo root
            cg = rt_root / "scripts" / "validate_core_gates.py"
            cg.write_text(cg.read_text(encoding="utf-8") + "\n" + "\n".join("# pad" for _ in range(120)) + "\n", encoding="utf-8")
            validator.validate_anti_bloat_budgets(rt_root)  # non-repo root passes
            (rt_root / ".git").mkdir()
            with self.assertRaisesRegex(AssertionError, "scripts/validate_core_gates.py has"):
                validator.validate_anti_bloat_budgets(rt_root)

    def test_validate_reference_links_scans_active_references_and_rejects_broken_links(self):
        validator = load_validator()
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        validator.validate_reference_links(ROOT, skill)

        with tempfile.TemporaryDirectory(prefix="v2-links-") as tmp:
            rt_root = self._copy_skill_root(tmp, include_repo_docs=False)
            ref_path = rt_root / "references" / "proposal-workflow.md"
            orig = ref_path.read_text(encoding="utf-8")

            ref_path.write_text(orig + "\nSee `references/nonexistent-retired.md#rule`.\n", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "references/proposal-workflow.md: linked reference missing"):
                validator.validate_reference_links(rt_root, skill)

            ref_path.write_text(orig + "\nSee [Broken](../references/project-learning-closeout.md#target-resolver).\n", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "references/proposal-workflow.md: linked reference missing"):
                validator.validate_reference_links(rt_root, skill)

            ref_path.write_text(orig + "\nGlob `references/*.md` stays allowed.\n", encoding="utf-8")
            validator.validate_reference_links(rt_root, skill)

            # Active templates/*.md broken relative links must also fail closed in S14c
            tpl_path = rt_root / "templates" / "learning-candidate-template.md"
            orig_tpl = tpl_path.read_text(encoding="utf-8")
            tpl_path.write_text(orig_tpl + "\nSee [Dead](../references/direct-change-rule.md#top).\n", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "templates/learning-candidate-template.md: linked reference missing"):
                validator.validate_reference_links(rt_root, skill)
            tpl_path.write_text(orig_tpl, encoding="utf-8")
            validator.validate_reference_links(rt_root, skill)


if __name__ == "__main__":
    unittest.main()
