# S13 Independent Final Review R1 (`draft-v4`, Full Diff + Sync + Harness 2.0)

- Reviewer: `agy-readonly-review --effort high` (`gemini-4-carbon-high`, fresh independent instance)
- Conversation ID: `69115cdb-0750-4dab-bfa0-427e1d756ebc`
- Date: 2026-12-08
- Workspace Integrity: `git status --porcelain` before/after `diff` exit `0` (zero mutations)
- Verdict: `FINAL_REVIEW_VERDICT: FAIL` (0×P1, 2×P2, 1×P3)

---

## Findings

### P2-1: Silent unlock & hidden `update_history` after `update-scope` clear or subset re-init (`scripts/autoloop_ctl.py:928-954`)
- When `update-scope` clears `allowed_paths` (`locked_allowed_paths == []`), `if lock and lock.get("locked_allowed_paths"):` evaluates `False`, reverting `scope_lock_status` to `"unlocked"` and omitting `scope_update_note` from the reviewer prompt.
- When `update-scope` is followed by subset `init-req` (changing `origin` back to `"init-req"`) or multiple `update-scope` calls, `cmd_run` only checked `origin == "user-confirmed-update"` and `hist[-1]`.
- Fix: split `if lock is not None:` from `bool(locked_paths)`, retain lock metadata on empty `locked_allowed_paths`, set `scope_lock_status = "user_updated"` whenever `update_history` is non-empty or `origin == "user-confirmed-update"`, and surface all `update_history` entries into `scope_update_note`.

### P2-2: Missing `FAST_HUNT_ESCALATION_ADDENDUM` when `fast` escalates solely via `require_real_chain` (`scripts/gov_runner.py:1146`)
- `gov_runner.py` mounted `references/` and upgraded model on `risk_escalated_paths or require_real_chain`, but guarded `prompt += FAST_HUNT_ESCALATION_ADDENDUM` with `if risk_escalated_paths:`.
- Fix: remove redundant `if risk_escalated_paths:` guard so `FAST_HUNT_ESCALATION_ADDENDUM` is appended whenever `risk_escalated_paths or require_real_chain`.

### P3: Stale help/doc wording alignment
- `proposal.md:97` (`auto|real` -> `auto|real|unit`), `autoloop_ctl.py:1161` (`--model` help text), `references/autoloop-req-acceptance.md:61,73`, `~/.codex/skills/autoloop/SKILL.md:55`.

FINAL_REVIEW_VERDICT: FAIL
