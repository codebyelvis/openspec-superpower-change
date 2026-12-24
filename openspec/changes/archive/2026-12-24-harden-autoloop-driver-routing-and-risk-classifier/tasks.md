# Tasks: harden-autoloop-driver-routing-and-risk-classifier

## 1. Proposal and Contract (Proposal-Only)

- [x] 1.1 Inspect existing `openspec/specs/skill-workflow-governance/spec.md`, `autoloop_ctl.py`, `gov_runner.py`, `pre_mr_review.py`, `legacy_handoff_validator.py`, and installed Pi `1.10.0` runtime primitives
- [x] 1.2 Draft `proposal.md`, Four Hard Anchors in `design.md`, `tasks.md`, and delta `specs/skill-workflow-governance/spec.md` (`draft-v2` incorporating Proposal Review R1 P1-1..P1-4 and P2/P3 fixes)
- [x] 1.3 Pass `openspec validate harden-autoloop-driver-routing-and-risk-classifier --strict` and independent read-only Proposal Review `PASS`
- [x] 1.4 Stop and obtain explicit user approval (`已批准 harden-autoloop-driver-routing-and-risk-classifier`)

## 2. Implementation (Strictly Post-Approval)

- [x] 2.1 Create Self-Evolution backup before modifying any governed file
- [x] 2.2 Milestone A1: Implement `scripts/risk_classifier.py` (Git-unquoting `parse_changed_files()` preserving rename old/new paths, 5-category semantic path classifier, and space/rename-safe `parse_diff_signals()` scanning `+`/`-` hunks with file-scoped assertion weakening), wire into `gov_runner.py` and `pre_mr_review.py` via sibling path load, and add 4-tuple identity/dedup/telemetry (`executed_drivers`, `mixed_driver_execution`, `dual_blind_sessions`, `dual_model_coverage`, `COOP_EVIDENCE_MANIFEST` parity)
- [x] 2.3 Milestone A1 tests: Add `tests/test_risk_classifier.py` covering the positive/negative matrix, pure 100% renames, quoted/spaced paths, `-` line deletions, and file-scoped assertion weakening
- [x] 2.4 Milestone A2: Implement `scripts/pi_readonly_guard.ts` (`read`-only `tool_call` hook with `@`/`~user` handling, multi-key check, and separator-safe `GOV_PI_ALLOWED_ROOTS` `realpathSync` containment) and `scripts/pi_readonly_system_prompt.txt` (paired with non-empty controlled `--append-system-prompt`), unified per-command executor for BOTH `fast` and `pre-mr` with dynamic `{READ_TOOL}` rendering, file-backed stdin (`raw/<role>.prompt.txt`), watchdog timeout + `killpg`, full Pi JSONL `toolResult` guard scan, 5-class non-fallback precedence, and `expected_resume_driver` + `session_reset_reason`
- [x] 2.5 Update `ensure_installed()` plugin packaging (`risk_classifier.py`, `pi_readonly_guard.ts`, `pi_readonly_system_prompt.txt`), update `references/cross-cli-portable-manifest.json`, and rebuild `distribution/codex-plugin/**` and `skills/**`
- [x] 2.6 Milestone A2 tests: Add `tests/test_autoloop_driver_routing.py` covering unified `fast` + `pre-mr` 4-tuple routing, `{READ_TOOL}` switching, Pi `toolResult` `exit 0` `guard_denied` override, `@`/prefix-collision/symlink escapes, `.pi/SYSTEM.md` + `.pi/APPEND_SYSTEM.md` isolation, >64 KB file-backed stdin, watchdog `killpg`, `expected_resume_driver`, and telemetry

## 3. Verification, Sync and Closeout

- [x] 3.1 Run Anchor 4 Stage 1 & Stage 2 commands (`quick_validate.py`, dual-parser `validate_core_gates.py`, `validate_distribution.py`, full `python3 -m unittest discover -s tests -v`) and verify `SKILL.md` / `references/*.md` / `package.json` / `legacy_handoff_validator.py` have 0-byte diff
- [x] 3.2 Run Anchor 4 Stage 3 controlled two-driver integration acceptance (AGY-only dormant-Pi check + isolated Pi `1.10.0` `.pi/SYSTEM.md` & `.pi/APPEND_SYSTEM.md` + out-of-workspace/`@` read denial smoke)
- [x] 3.3 Run independent read-only Implementation Review (`PASS`); fix, re-verify, and re-review any actionable findings
- [x] 3.4 Run scoped 3-target cross-CLI runtime sync (`codex`, `pi`, `grok-cli` with `--exclude-target antigravity-cli`) and independent read-only Final Review (`PASS`)
- [x] 3.5 Reconcile `tasks.md` and closeout ledgers, archive via `openspec archive harden-autoloop-driver-routing-and-risk-classifier`, and pass `openspec validate --specs --strict`
