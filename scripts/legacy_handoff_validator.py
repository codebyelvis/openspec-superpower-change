#!/usr/bin/env python3
"""Cold-path legacy Handoff probe, Project Session Resume, and External Rebind validators.

Author: elvis
Extracted from scripts/validate_core_gates.py (S14a) with zero behavioral change.
All public and internal symbols are re-exported by validate_core_gates.py via
bind_core_globals() so existing CLI callers, next_action.py, and test monkeypatches
continue working identically under any import mechanism.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from pathlib import Path

_CORE_NS: dict | None = None

RESUME_LOCAL_FIELDS = {
    "schema_version", "change_id", "mode", "approval_status", "risk_profile",
    "contract_revision", "lifecycle_state", "control_plane_owner", "blocked_reason",
    "blocker_owner", "resume_condition", "next_owner", "readonly_fields",
}
RESUME_CONTEXT_FIELDS = {
    "change_id", "record_kind", "mode", "approval_status", "risk_profile",
    "control_plane_owner", "allowed_actions", "verification_commands", "reviewer_assignment",
}
RESUME_REVIEW_PHASES = {"implementation-review", "final-review"}
EXTERNAL_REBIND_PIN_KEYS = {
    "amendment_kind", "scope", "change_id", "previous_control_plane_owner",
    "control_plane_owner", "previous_status_sha256",
}
EXTERNAL_MOVE_DIFF = {
    "control_plane_owner", "contract_revision", "blocked_reason", "resume_condition",
}

EXPORTED_SYMBOLS = (
    "RESUME_LOCAL_FIELDS",
    "RESUME_CONTEXT_FIELDS",
    "RESUME_REVIEW_PHASES",
    "EXTERNAL_REBIND_PIN_KEYS",
    "EXTERNAL_MOVE_DIFF",
    "probe_transition_candidate",
    "_resume_bytes",
    "_resume_json",
    "_resume_section",
    "extract_resume_record",
    "_resume_keys",
    "_resume_ref",
    "_resume_local_assignment",
    "_resume_amendment",
    "_resume_governance",
    "_resume_verification",
    "_resume_review",
    "_resume_loaded",
    "_external_rebind_pin_path",
    "_load_external_rebind_pin",
    "_validate_external_rebind_entry",
    "_external_grok_owner_allowed",
    "require_external_control_plane_section",
    "_external_owner_move",
    "validate_resume_record",
    "recover_project_session",
)


def bind_core_globals(core_ns: dict) -> dict[str, object]:
    """Bind host validate_core_gates globals dict and return re-exported symbols."""
    global _CORE_NS
    _CORE_NS = core_ns
    ns = globals()
    return {name: ns[name] for name in EXPORTED_SYMBOLS}


def _core(name: str):
    if _CORE_NS is None:
        raise RuntimeError("legacy_handoff_validator.bind_core_globals() has not been called")
    return _CORE_NS[name]


def probe_transition_candidate(before: dict, next_state: str) -> dict | None:
    """Return a valid post-transition contract using validate_transition as sole authority."""
    if next_state not in _core("ALLOWED_TRANSITIONS").get(before.get("lifecycle_state"), set()):
        return None
    report_choices = (
        (before["attempt_report_artifact"], None)
        if before["attempt_report_artifact"] is not None
        else (None, {"path": "docs/review/probe-report.md", "sha256": "a" * 64})
    )
    for target_tuple in sorted(_core("STATE_TUPLES")[next_state]):
        for candidate_batch in (before["current_batch"], before["current_batch"] + 1):
            for candidate_attempt in (1, before["attempt"], before["attempt"] + 1):
                for report_ref in report_choices:
                    after = dict(before)
                    after.update({
                        "lifecycle_state": next_state,
                        "contract_revision": before["contract_revision"] + 1,
                        "current_batch": candidate_batch,
                        "attempt": candidate_attempt,
                        "last_review_result": target_tuple[0],
                        "final_verification": target_tuple[1],
                        "final_review_result": target_tuple[2],
                        "next_owner": sorted(_core("EXPECTED_OWNERS")[next_state])[0],
                        "attempt_report_artifact": report_ref,
                        "last_review_artifact": (
                            None
                            if target_tuple[0] == "not-run"
                            else (
                                before["last_review_artifact"]
                                or {"path": "docs/review/probe-review.md", "sha256": "b" * 64}
                            )
                        ),
                        "final_verification_artifact": (
                            None
                            if target_tuple[1] == "pending"
                            else (
                                before["final_verification_artifact"]
                                or {"path": "docs/review/probe-verify.md", "sha256": "c" * 64}
                            )
                        ),
                        "final_review_artifact": (
                            None
                            if target_tuple[2] == "pending"
                            else (
                                before["final_review_artifact"]
                                or {"path": "docs/review/probe-final-review.md", "sha256": "d" * 64}
                            )
                        ),
                    })
                    if next_state == "blocked":
                        after.update({
                            "blocked_reason": "probe",
                            "blocker_owner": "openspec-superpower-change",
                            "resume_condition": "probe",
                        })
                    else:
                        after.update({
                            "blocked_reason": None,
                            "blocker_owner": "none",
                            "resume_condition": None,
                        })
                    try:
                        _core("validate_transition")(before, after, "probe")
                        return after
                    except AssertionError:
                        continue
    return None


def _resume_bytes(root: Path, path: str, label: str, *, missing=False) -> bytes | None:
    """Bind every component and hash/parse the same regular-file bytes."""
    _core("_validate_artifact_ref")({"path": path, "sha256": "0" * 64}, True, "reference", label)
    descriptors = []
    try:
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        descriptor = os.open(root.resolve(), flags)
        descriptors.append(descriptor)
        parts = path.split("/")
        for part in parts[:-1]:
            descriptor = os.open(part, flags, dir_fd=descriptor)
            descriptors.append(descriptor)
        leaf = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                       dir_fd=descriptor)
        with os.fdopen(leaf, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise AssertionError(f"{label}: reference must be a regular file")
            return stream.read()
    except FileNotFoundError as exc:
        if missing:
            return None
        raise AssertionError(f"{label}: missing reference") from exc
    except (OSError, AttributeError) as exc:
        raise AssertionError(f"{label}: unsafe/symlink reference or unsupported secure reader") from exc
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)


def _resume_json(text: str, label: str) -> dict:
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise AssertionError(f"{label}: duplicate JSON key")
            value[key] = item
        return value
    try:
        data = json.loads(text, object_pairs_hook=unique)
    except (ValueError, UnicodeError) as exc:
        raise AssertionError(f"{label}: invalid JSON record") from exc
    if not isinstance(data, dict):
        raise AssertionError(f"{label}: record must be a mapping")
    return data


def _resume_section(text: str, heading: str, label: str) -> dict:
    body, _, _ = _core("_markdown_owned_section")(text, "## " + heading, label)
    fence = re.fullmatch(r"\s*```json[ \t]*\n(.*?)\n```[ \t]*\s*", body, re.S)
    if fence is None:
        raise AssertionError(f"{label}: expected exactly one JSON fence")
    return _resume_json(fence[1], label)


def extract_resume_record(text: str, label: str) -> dict:
    return _resume_section(text, "Session Resume", label)


def _resume_keys(data, keys: set[str], label: str) -> None:
    if not isinstance(data, dict) or set(data) != keys:
        raise AssertionError(f"{label}: expected exactly {sorted(keys)}")


def _resume_ref(ref, root: Path, label: str) -> bytes:
    _core("_validate_artifact_ref")(ref, True, "reference", label)
    payload = _resume_bytes(root, ref["path"], label)
    if not payload or hashlib.sha256(payload).hexdigest() != ref["sha256"]:
        raise AssertionError(f"{label}: reference sha256 mismatch or empty artifact")
    return payload


def _resume_local_assignment(context: dict) -> None:
    """Validate both strict stage entries; legacy shapes retain their meaning."""
    assignment = context["reviewer_assignment"]
    if context["risk_profile"] == "compact":
        if assignment is not None:
            raise AssertionError("local compact: use existing inline Review applicability")
        return
    stages = isinstance(assignment, dict) and set(assignment) == RESUME_REVIEW_PHASES
    if stages and context["risk_profile"] != "strict":
        raise AssertionError("local Review: stage assignments require strict risk")
    entries = assignment.items() if stages else [(None, assignment)]
    identities = []
    for phase, entry in entries:
        _resume_keys(entry, _core("REVIEWER_ASSIGNMENT_FIELDS"), "local independent Review")
        _core("_validate_review_purpose")(entry["review_purpose"], "local Review")
        targets = {"control_plane_owner", "executor_assignment"}
        if phase == "final-review":
            targets.add("implementation_reviewer")
        _core("_validate_independence")(entry["independence_requirement"], targets, "local Review")
        identity = {key: entry[key] for key in ("agent_product", "agent_instance_id", "agent_role", "capability_profile")}
        _core("_validate_assignment")(identity, "reviewer", "independent-reviewer", {"control-plane-high"}, _core("SCHEMA6_AGENT_PRODUCTS"), "local Review")
        instance = identity["agent_instance_id"]
        if instance == context["control_plane_owner"]["agent_instance_id"] or instance in identities or entry["result_authority"] != "governed-review-evidence":
            raise AssertionError("local Review: independent identity and governed authority required")
        identities.append(instance)


def _resume_amendment(record: dict, context: dict, previous_text: str,
                      root: Path, approval: dict) -> None:
    """Check a scoped blocked binding amendment, without granting authority."""
    old_record, old_data, old_progress, old_context, _ = _resume_loaded(previous_text, root)
    data, progress = record["governance"], record["progress"]
    for current in (old_record, record):
        governance = current.get("governance", {})
        if current["record_kind"] != "local" or any(governance.get(k) != v for k, v in (
            ("risk_profile", "strict"), ("approval_status", "approved"), ("lifecycle_state", "blocked"),
        )) or current["progress"]["verified_revision"] is not None:
            raise AssertionError("resume amendment: only approved strict local blocked unverified states")
    _resume_keys(old_context["reviewer_assignment"], _core("REVIEWER_ASSIGNMENT_FIELDS"), "previous amendment assignment")
    _resume_keys(context["reviewer_assignment"], RESUME_REVIEW_PHASES, "next amendment assignment")
    if context["reviewer_assignment"]["implementation-review"] != old_context["reviewer_assignment"]:
        raise AssertionError("resume amendment: preserve the original Implementation assignment")
    if {k: v for k, v in old_context.items() if k != "reviewer_assignment"} != {k: v for k, v in context.items() if k != "reviewer_assignment"}:
        raise AssertionError("resume amendment: context facts other than reviewer_assignment must remain equal")
    expected = {**old_record,
                "governance": {**old_data, "contract_revision": old_data["contract_revision"] + 1},
                "progress": {**old_progress, "contract": progress["contract"]}}
    if record != expected or old_progress["contract"] == progress["contract"]:
        raise AssertionError("resume amendment: preserve canonical facts except contract ref and revision+1")
    payload = _resume_ref(approval, root, "amendment approval").decode()
    parent = _resume_section(payload, "Resume Context", "amendment approving context")
    _resume_keys(parent, RESUME_CONTEXT_FIELDS, "amendment approving context")
    if any(parent[k] != v for k, v in (
        ("record_kind", "local"), ("mode", "self-evolution"), ("approval_status", "approved"),
        ("risk_profile", "strict"), ("control_plane_owner", data["control_plane_owner"]),
    )) or not isinstance(parent["change_id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", parent["change_id"]):
        raise AssertionError("resume amendment: approved strict self-evolution context with same owner required")
    actions = parent["allowed_actions"]
    is_nonblank = _core("_is_nonblank")
    if not isinstance(actions, dict) or not all(is_nonblank(k) and is_nonblank(v) for k, v in actions.items()) or actions.get("amend-review-binding") != "local-edit":
        raise AssertionError("resume amendment: approving context must explicitly allow amend-review-binding/local-edit")
    _core("_validate_string_list")(parent["verification_commands"], "verification_commands", "amendment approving context")
    if len(parent["verification_commands"]) != len(set(parent["verification_commands"])):
        raise AssertionError("resume amendment: duplicate approving verification commands")
    _resume_local_assignment(parent)
    authorization = _resume_section(payload, "Resume Amendment Authorization", "resume amendment authorization")
    _resume_keys(authorization, {"amendment_kind", "change_id", "previous_contract", "next_contract_path", "reviewer_assignment"}, "resume amendment authorization")
    next_path = authorization["next_contract_path"]
    _core("_validate_artifact_ref")({"path": next_path, "sha256": progress["contract"]["sha256"]}, True, "reference", "amendment next path")
    if any(authorization[k] != v for k, v in (
        ("amendment_kind", "strict-local-reviewer-binding"), ("change_id", data["change_id"]),
        ("previous_contract", old_progress["contract"]), ("next_contract_path", progress["contract"]["path"]),
        ("reviewer_assignment", context["reviewer_assignment"]),
    )) or next_path == old_progress["contract"]["path"]:
        raise AssertionError("resume amendment: approval must bind exact target, old contract, new path and stage assignments")


def _resume_governance(record: dict, text: str) -> dict:
    kind = record.get("record_kind")
    if kind == "external":
        _resume_keys(record, {"record_kind", "contract_revision", "progress"}, "external resume")
        data = _core("extract_handoff_contract")(text, "external resume")
        _core("validate_handoff_contract")(data, "external resume")
        if type(record["contract_revision"]) is not int or record["contract_revision"] != data["contract_revision"]:
            raise AssertionError("external resume: stale contract revision")
        return data
    if kind != "local" or _core("START") in text or _core("END") in text:
        raise AssertionError("local resume: invalid kind or external marker; no downgrade")
    _resume_keys(record, {"record_kind", "governance", "progress"}, "local resume")
    data = record["governance"]
    _resume_keys(data, RESUME_LOCAL_FIELDS, "local governance")
    if data["schema_version"] != 6 or type(data["schema_version"]) is not int:
        raise AssertionError("local governance: schema 6 subset required")
    is_nonblank = _core("_is_nonblank")
    if not is_nonblank(data["change_id"]) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", data["change_id"]):
        raise AssertionError("local governance: invalid change_id")
    for field, choices in (
        ("mode", _core("MODES")), ("approval_status", _core("APPROVAL_STATUSES")),
        ("risk_profile", _core("RISK_PROFILES")), ("lifecycle_state", _core("LIFECYCLE_STATES")),
        ("next_owner", _core("NEXT_OWNERS")), ("blocker_owner", _core("BLOCKER_OWNERS")),
    ):
        if not isinstance(data[field], str) or data[field] not in choices:
            raise AssertionError(f"local governance: invalid {field}")
    _core("_require_positive_int")(data, "contract_revision", "local governance")
    _core("_validate_assignment")(data["control_plane_owner"], "control_plane_owner", "control-plane",
                                  {"control-plane-high"}, {"codex"}, "local governance")
    immutable = RESUME_LOCAL_FIELDS & _core("SCHEMA6_IMMUTABLE_FIELDS")
    readonly = data["readonly_fields"]
    if not isinstance(readonly, list) or not all(isinstance(key, str) for key in readonly) or len(readonly) != len(set(readonly)) or set(readonly) != immutable:
        raise AssertionError("local governance: readonly_fields must match applicable immutable subset")
    if data["lifecycle_state"] == "blocked":
        if not all(is_nonblank(data[k]) for k in ("blocked_reason", "resume_condition")) or data["blocker_owner"] == "none":
            raise AssertionError("local governance: blocker reason/owner/resume_condition required")
    elif data["blocked_reason"] is not None or data["resume_condition"] is not None or data["blocker_owner"] != "none":
        raise AssertionError("local governance: nonblocked state has contradictory blocker")
    return data


def _resume_verification(progress: dict, data: dict, context: dict, root: Path) -> dict | None:
    verified = progress["verified_revision"]
    if verified is None:
        return None
    _resume_keys(verified, {"revision", "inputs", "fingerprint", "commands"}, "verified_revision")
    if type(verified["revision"]) is not int or not 1 <= verified["revision"] <= data["contract_revision"]:
        raise AssertionError("verified_revision: invalid revision")
    inputs = verified["inputs"]
    if not isinstance(inputs, dict) or not inputs:
        raise AssertionError("verified_revision: nonempty scoped inputs required")
    command_records = verified["commands"]
    if not isinstance(command_records, list) or not command_records:
        raise AssertionError("verified_revision: commands required")
    excluded = {f"docs/agent-collab/{data['change_id']}/status.md"}
    commands = set()
    is_nonblank = _core("_is_nonblank")
    for entry in command_records:
        _resume_keys(entry, {"command", "result", "evidence"}, "verification command")
        if not is_nonblank(entry["command"]) or entry["command"] in commands or entry["result"] != "pass":
            raise AssertionError("verification: duplicate/invalid command result")
        commands.add(entry["command"])
        evidence = _resume_json(_resume_ref(entry["evidence"], root, "verification evidence"), "verification evidence")
        excluded.add(entry["evidence"]["path"])
        for key, value in (("evidence_role", "final-verification"), ("evidence_result", "pass"),
                           ("change_id", data["change_id"]), ("contract_revision", verified["revision"]),
                           ("source_fingerprint", verified["fingerprint"]),
                           ("agent_identity", data["control_plane_owner"])):
            if evidence.get(key) != value:
                raise AssertionError(f"verification evidence: mismatched {key}")
        exits = evidence.get("commands")
        if not isinstance(exits, dict) or type(exits.get(entry["command"])) is not int or exits[entry["command"]] != 0:
            raise AssertionError("verification evidence: command exit must be 0")
    if not set(context["verification_commands"]) <= commands:
        raise AssertionError("verification: missing required command coverage")
    digest = hashlib.sha256(json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if verified["fingerprint"] != digest:
        raise AssertionError("verified_revision: fingerprint mismatch")
    for path, expected in inputs.items():
        if path in excluded:
            raise AssertionError("verified_revision: self/evidence input creates hash cycle")
        if expected is not None and (not isinstance(expected, str) or not re.fullmatch(r"[a-f0-9]{64}", expected)):
            raise AssertionError("verified_revision: invalid input hash/absence")
        payload = _resume_bytes(root, path, "verified input", missing=True)
        actual = hashlib.sha256(payload).hexdigest() if payload is not None else None
        if actual != expected:
            raise AssertionError("verified inputs changed: preserve checkpoint/edits; verify current inputs before resume")
    return verified


def _resume_review(refs: list, role: str, data: dict, context: dict, root: Path,
                   fingerprint: str, previous_text: str | None = None) -> dict:
    found = []
    for ref in refs:
        payload = _resume_ref(ref, root, "completed reference")
        if not payload.lstrip().startswith(b"{"):
            continue
        evidence = _resume_json(payload, "local Review")
        if evidence.get("evidence_role") != role:
            continue
        found.append(evidence)
    if len(found) != 1:
        raise AssertionError(f"local Review: exactly one {role} PASS required")
    evidence = found[0]
    expected = context["reviewer_assignment"]
    if isinstance(expected, dict) and set(expected) == RESUME_REVIEW_PHASES:
        expected = expected[role]
    identity = data["control_plane_owner"] if expected is None else {
        key: expected[key] for key in ("agent_product", "agent_instance_id", "agent_role", "capability_profile")
    }
    if evidence.get("reviewer_assignment") != expected or evidence.get("agent_identity") != identity:
        raise AssertionError("local Review: identity/independent assignment mismatch")
    if evidence.get("change_id") != data["change_id"] or evidence.get("evidence_result") != "pass" or evidence.get("source_fingerprint") != fingerprint:
        raise AssertionError("local Review: stale or non-PASS evidence")
    revision = evidence.get("contract_revision")
    if type(revision) is not int or not 1 <= revision < data["contract_revision"] or not isinstance(evidence.get("canonical_sha256"), str) or not re.fullmatch(r"[a-f0-9]{64}", evidence["canonical_sha256"]):
        raise AssertionError("local Review: prior revision and canonical SHA required")
    if previous_text is not None:
        previous = _resume_governance(extract_resume_record(previous_text, "previous"), previous_text)
        if evidence.get("contract_revision") != previous["contract_revision"] or evidence.get("canonical_sha256") != hashlib.sha256(previous_text.encode()).hexdigest():
            raise AssertionError("local Review: actual previous revision/SHA required")
    return evidence


def _resume_loaded(text: str, root: Path, actor: dict | None = None) -> tuple:
    """Validate recorded facts/references, including read-only terminal inventory."""
    root = root.resolve()
    record = extract_resume_record(text, "session resume")
    data = _resume_governance(record, text)
    progress = record["progress"]
    _resume_keys(progress, {"goal", "contract", "plan", "completed", "next_action", "verified_revision"}, "progress/next_action")
    is_nonblank = _core("_is_nonblank")
    if not is_nonblank(progress["goal"]):
        raise AssertionError("progress: goal required")
    context = _resume_section(_resume_ref(progress["contract"], root, "contract context").decode(), "Resume Context", "contract context")
    _resume_keys(context, RESUME_CONTEXT_FIELDS, "contract context")
    for key in ("change_id", "mode", "approval_status", "risk_profile", "control_plane_owner"):
        if context[key] != data[key]:
            raise AssertionError(f"contract context: mismatched {key}")
    if context["record_kind"] != record["record_kind"]:
        raise AssertionError("contract context: external/local kind cannot downgrade")
    _core("_validate_string_list")(context["verification_commands"], "verification_commands", "contract context")
    if len(context["verification_commands"]) != len(set(context["verification_commands"])):
        raise AssertionError("contract context: duplicate verification command")
    if not isinstance(context["allowed_actions"], dict) or not context["allowed_actions"] or not all(is_nonblank(k) and is_nonblank(v) for k, v in context["allowed_actions"].items()):
        raise AssertionError("contract context: explicit allowed actions/permissions required")
    assignment = context["reviewer_assignment"]
    if record["record_kind"] == "external":
        if assignment != data["reviewer_assignment"]:
            raise AssertionError("external contract context: reviewer_assignment must match full Handoff")
    else:
        _resume_local_assignment(context)
    if progress["plan"] is not None:
        _resume_ref(progress["plan"], root, "plan")
    if not isinstance(progress["completed"], list):
        raise AssertionError("progress: completed references must be a list")
    start_bytes = _core("START").encode()
    end_bytes = _core("END").encode()
    for ref in progress["completed"]:
        payload = _resume_ref(ref, root, "completed")
        if record["record_kind"] == "local" and (b"COOP_EVIDENCE_MANIFEST_START" in payload or b"COOP_EVIDENCE_MANIFEST_END" in payload or start_bytes in payload or end_bytes in payload):
            raise AssertionError("local resume: retained external artifact cannot downgrade")
    action = progress["next_action"]
    if data["lifecycle_state"] == "complete":
        if action is not None:
            raise AssertionError("complete: no pending next_action")
    else:
        _resume_keys(action, {"action", "owner", "permission", "inputs"}, "next_action")
        if not all(is_nonblank(action[key]) for key in ("action", "owner", "permission")):
            raise AssertionError("next_action: nonblank action/owner/permission required")
        if action["owner"] != data["next_owner"] or context["allowed_actions"].get(action["action"]) != action["permission"]:
            raise AssertionError("next_action: owner/action/permission not authorized by context")
        if not isinstance(action["inputs"], list):
            raise AssertionError("next_action: inputs must be hashed references")
        for ref in action["inputs"]:
            _resume_ref(ref, root, "next_action input")
        if data["lifecycle_state"] == "blocked" and action["action"] != "wait":
            raise AssertionError("blocked: next_action must wait for resume_condition")
    if data["approval_status"] not in {"approved", "not-required"} and data["lifecycle_state"] != "blocked":
        raise AssertionError("approval: cannot advance proposed/blocked scope")
    if actor is not None and actor != data["control_plane_owner"]:
        raise AssertionError("resume assignment: new actor cannot impersonate owner")
    verified = _resume_verification(progress, data, context, root)
    if record["record_kind"] == "local" and data["risk_profile"] != "compact" and data["lifecycle_state"] in {"awaiting-final-verification", "complete"}:
        if verified is None:
            raise AssertionError("local Review: verified scoped inputs required")
        _resume_review(progress["completed"], "implementation-review", data, context, root, verified["fingerprint"])
        if data["lifecycle_state"] == "complete" and set(context["reviewer_assignment"]) == RESUME_REVIEW_PHASES:
            final = _resume_review(progress["completed"], "final-review", data, context, root, verified["fingerprint"])
            if final["contract_revision"] != verified["revision"]:
                raise AssertionError("local Review: Final revision must match persisted verified revision")
    return record, data, progress, context, verified


def _external_rebind_pin_path() -> Path:
    return Path(__file__).resolve().parent.parent / "references" / "external-control-plane-rebinds.json"


def _load_external_rebind_pin() -> dict | None:
    """Read the one external owner move. Absence keeps the Codex-only owner."""
    pin_path_fn = _CORE_NS.get("_external_rebind_pin_path", _external_rebind_pin_path) if _CORE_NS else _external_rebind_pin_path
    path = pin_path_fn()
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        raise AssertionError("external control-plane rebind: pin must be a regular non-symlink file")
    if stat.S_IMODE(metadata.st_mode) != 0o600:
        raise AssertionError("external control-plane rebind: pin mode must be 0600")
    payload = path.read_bytes()
    if not payload.strip():
        return None

    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise AssertionError("external control-plane rebind pin: duplicate JSON key")
            value[key] = item
        return value

    try:
        data = json.loads(payload.decode(), object_pairs_hook=unique)
    except (ValueError, UnicodeError) as exc:
        raise AssertionError("external control-plane rebind pin: invalid JSON") from exc
    if isinstance(data, list):
        if len(data) != 1:
            return None
        _validate_external_rebind_entry(data[0])
        return data[0]
    raise AssertionError("external control-plane rebind: pin must be a one-entry JSON array")


def _validate_external_rebind_entry(entry) -> None:
    if not isinstance(entry, dict) or set(entry) != EXTERNAL_REBIND_PIN_KEYS:
        raise AssertionError("external control-plane rebind: pin entry keys are invalid")
    if entry["amendment_kind"] != "external-control-plane-rebind" or entry["scope"] != "this-change-only":
        raise AssertionError("external control-plane rebind: kind and scope must stay task-scoped")
    if not isinstance(entry["change_id"], str) or re.fullmatch(
        r"[a-z0-9]+(?:-[a-z0-9]+)*", entry["change_id"]
    ) is None:
        raise AssertionError("external control-plane rebind: invalid change_id")
    validate_assignment = _core("_validate_assignment")
    validate_assignment(
        entry["previous_control_plane_owner"], "previous_control_plane_owner",
        "control-plane", {"control-plane-high"}, {"codex"}, "external control-plane rebind",
    )
    validate_assignment(
        entry["control_plane_owner"], "control_plane_owner",
        "control-plane", {"control-plane-high"}, {"grok-cli"}, "external control-plane rebind",
    )
    digest = entry["previous_status_sha256"]
    if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
        raise AssertionError("external control-plane rebind: previous_status_sha256 is invalid")


def _external_grok_owner_allowed(data: dict) -> bool:
    """True when the current owner is exactly the single pinned Grok owner."""
    plane = data.get("control_plane_owner")
    if not isinstance(plane, dict) or plane.get("agent_product") != "grok-cli":
        return False
    entry = _load_external_rebind_pin()
    if entry is None or entry["change_id"] != data.get("change_id"):
        return False
    if plane != entry["control_plane_owner"]:
        raise AssertionError("external control-plane rebind: owner does not match the pin")
    reviewer = data.get("reviewer_assignment") or {}
    owner_id = plane["agent_instance_id"]
    if owner_id == reviewer.get("agent_instance_id"):
        raise AssertionError(
            "external control-plane rebind: new owner must differ from the reviewer"
        )
    return True


def require_external_control_plane_section(text: str, data: dict, label: str) -> None:
    """The active Grok owner status must repeat the single pin entry."""
    plane = data.get("control_plane_owner")
    if not isinstance(plane, dict) or plane.get("agent_product") != "grok-cli":
        return
    entry = _load_external_rebind_pin()
    if entry is None or entry["change_id"] != data.get("change_id") or entry["control_plane_owner"] != plane:
        return
    observed = _resume_section(text, "External Control Plane Rebind", label)
    if observed != entry:
        raise AssertionError(f"{label}: external control-plane rebind section must equal the pin entry")


def _external_owner_move(
    before: dict,
    after: dict,
    previous_status_sha256: str | None,
    *,
    legacy_parent: bool,
) -> bool:
    """Accept only the pinned owner move. Any other owner change stays readonly."""
    if legacy_parent or not isinstance(before, dict) or not isinstance(after, dict):
        return False
    entry = _load_external_rebind_pin()
    if entry is None:
        return False
    if before.get("change_id") != entry["change_id"] or after.get("change_id") != entry["change_id"]:
        return False
    if (
        before.get("control_plane_owner") != entry["previous_control_plane_owner"]
        or after.get("control_plane_owner") != entry["control_plane_owner"]
    ):
        return False
    if previous_status_sha256 != entry["previous_status_sha256"]:
        raise AssertionError("external control-plane rebind: previous status hash mismatch")
    if (
        before.get("lifecycle_state") != "awaiting-final-verification"
        or after.get("lifecycle_state") != "awaiting-final-verification"
    ):
        raise AssertionError(
            "external control-plane rebind: lifecycle must stay awaiting-final-verification"
        )
    pending = ("pass", "pending", "pending")
    result_tuple = _core("_result_tuple")
    if result_tuple(before) != pending or result_tuple(after) != pending:
        raise AssertionError("external control-plane rebind: final gates must stay pending")
    if after.get("contract_revision") != before.get("contract_revision") + 1:
        raise AssertionError("external control-plane rebind: revision must increase by exactly one")
    for key in set(before) | set(after):
        if key not in EXTERNAL_MOVE_DIFF and before.get(key) != after.get(key):
            raise AssertionError(f"external control-plane rebind: unexpected field change: {key}")
    return True


def validate_resume_record(text: str, root: Path, *, previous_text: str | None = None,
                           actor: dict | None = None, amendment_approval: dict | None = None) -> dict:
    """Read/validate facts; never authenticate an actor or grant write/signoff."""
    root = root.resolve()
    record, data, progress, context, verified = _resume_loaded(text, root, actor)
    action = progress["next_action"]
    previous = None
    if amendment_approval is not None:
        if previous_text is None:
            raise AssertionError("resume amendment: actual previous canonical text required")
        if record["record_kind"] != "local":
            raise AssertionError("resume amendment: external records cannot select local amendment")
        _resume_amendment(record, context, previous_text, root, amendment_approval)
    if previous_text is not None:
        previous_record = extract_resume_record(previous_text, "previous resume")
        previous = _resume_governance(previous_record, previous_text)
        if previous_record["record_kind"] != record["record_kind"] or (amendment_approval is None and previous_record["progress"]["contract"] != progress["contract"]):
            raise AssertionError("resume: readonly kind/context cannot change in place")
        if record["record_kind"] == "local":
            for key in RESUME_LOCAL_FIELDS & _core("SCHEMA6_IMMUTABLE_FIELDS"):
                if previous[key] != data[key]:
                    raise AssertionError(f"resume: readonly field changed: {key}")
            if previous["lifecycle_state"] == "complete" or data["contract_revision"] != previous["contract_revision"] + 1:
                raise AssertionError("resume: terminal state or invalid revision increment")
            permitted = set(_core("ALLOWED_TRANSITIONS")[previous["lifecycle_state"]]) | {previous["lifecycle_state"]}
            if data["risk_profile"] == "compact" and previous["lifecycle_state"] == "ready-for-execution":
                permitted.add("awaiting-final-verification")
            if data["lifecycle_state"] not in permitted:
                raise AssertionError("resume: invalid lifecycle transition")
            if data["lifecycle_state"] == "awaiting-final-verification" and previous["lifecycle_state"] != "awaiting-final-verification":
                if verified is None:
                    raise AssertionError("local Review: verified scoped inputs required")
                if data["risk_profile"] != "compact":
                    _resume_review(progress["completed"], "implementation-review", data, context, root, verified["fingerprint"], previous_text)
    if record["record_kind"] == "external":
        validate_evidence = _core("validate_evidence_artifacts")
        if previous is not None:
            validate_evidence(previous, root, "previous external")
        validate_evidence(data, root, "external resume", previous,
                          hashlib.sha256(previous_text.encode()).hexdigest() if previous_text is not None else None)
    elif data["lifecycle_state"] == "complete":
        if previous is None or previous["lifecycle_state"] != "awaiting-final-verification":
            raise AssertionError("complete: actual previous persisted final-verification snapshot required")
        old_verified = previous_record["progress"]["verified_revision"]
        if verified is None or old_verified != verified or verified["revision"] != previous["contract_revision"]:
            raise AssertionError("complete: verification must already be persisted at previous revision")
        _resume_review(progress["completed"], "final-review", data, context, root, verified["fingerprint"], previous_text)
    return {"change_id": data["change_id"], "record_kind": record["record_kind"],
            "state": data["lifecycle_state"], "next_action": action,
            "verified_revision": verified["revision"] if verified else None,
            "authority_granted": False}


def recover_project_session(root: Path, *, change_id: str | None = None,
                            actor: dict | None = None) -> dict:
    root = root.resolve()
    base = root / "docs/agent-collab"
    for parent in (root / "docs", base):
        if parent.is_symlink():
            raise AssertionError("resume inventory: unsafe symlink directory")
    candidates = []
    for path in sorted(base.glob("*/status.md")):
        relative = path.relative_to(root).as_posix()
        text = _resume_bytes(root, relative, "canonical status").decode()
        record = extract_resume_record(text, "canonical status")
        governance = _resume_governance(record, text)
        if governance["change_id"] != path.parent.name:
            raise AssertionError("canonical status: directory/change_id mismatch")
        if governance["lifecycle_state"] != "complete":
            candidates.append((governance["change_id"], text))
        elif governance["change_id"] == change_id:
            _resume_loaded(text, root, actor)
            return {"change_id": change_id, "state": "recorded-complete", "next_action": None, "authority_granted": False}
    selected = [(key, text) for key, text in candidates if change_id is None or key == change_id]
    if len(selected) != 1:
        raise AssertionError("resume: select one of multiple unfinished changes, or no resumable state exists")
    return validate_resume_record(selected[0][1], root, actor=actor)
