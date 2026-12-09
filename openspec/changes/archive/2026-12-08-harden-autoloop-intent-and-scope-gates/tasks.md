# Tasks: harden-autoloop-intent-and-scope-gates

Author: elvis

## 1. Proposal and Contract

- [x] 1.1 Inspect `origin/main` (`ee311c2`), `scripts/{autoloop_ctl.py,gov_runner.py}`, `templates/req-template.md`, `references/{autoloop-req-acceptance.md,self-evolution-rule.md,cross-cli-portable-manifest.json}`, and the independent research Review findings
- [x] 1.2 Draft `proposal.md`, `design.md`, `tasks.md`, and `specs/skill-workflow-governance/spec.md`
- [x] 1.3 Run `openspec validate harden-autoloop-intent-and-scope-gates --strict` (draft-v1 PASS) and independent read-only proposal review R1 (`FAIL`, 3×P1/2×P2/1×P3, `docs/review/2026-12-08-S13-proposal-review-r1.md`)
- [x] 1.4 Revise to draft-v2 addressing all R1 findings; re-run strict validation
- [x] 1.5 R2 focused recheck (`FAIL`, `docs/review/2026-12-08-S13-proposal-review-r2.md`: R1-4 partially open + new P1 untracked scan base, new P2 trailing-`/` wildcard); revise to draft-v3 (Decision 3.6, trailing-`/` normalization); re-run strict validation
- [x] 1.6 R3 focused recheck `PASS` (0 new P1/P2, `docs/review/2026-12-08-S13-proposal-review-r3.md`)
- [x] 1.7 Halt awaiting explicit `已批准 harden-autoloop-intent-and-scope-gates` (approved 2026-12-08)

## 2. Approved Implementation

- [x] 2.1 Record approval in `proposal.md`; create structured backup `/tmp/osc-backup-<ts>/` (repo in-scope files and companion `${CODEX_HOME:-$HOME/.codex}/skills/autoloop/SKILL.md`); write CURRENT `predicted` in `docs/iteration/` per `references/skill-iteration-loop.md`
- [x] 2.2 Write RED tests in `tests/test_autoloop_intent_scope_gates.py` (7 cases in design §Validation 1) and observe failures
- [x] 2.3 Implement Decision 1, 2, 3.1, 3.2 in `scripts/autoloop_ctl.py` (`init-req` args, rendering, `agent_assumptions`, prompt rules, raw `allowed_paths` parsing, shared validator, resolved req path, payload)
- [x] 2.4 Implement Decision 3.3–3.6 and 4 in `scripts/gov_runner.py` (path glob helper with trailing-`/` normalization, fail-closed scope veto, `scope_violation` precedence, receipt field, rename-source preservation, top-level untracked scan, data-access + `impl` escalation)
- [x] 2.5 Implement Decision 5 in `references/autoloop-req-acceptance.md` and `templates/req-template.md`
- [x] 2.6 Rebuild `distribution/codex-plugin` via `python3 scripts/build_codex_plugin.py .`

## 3. Verification, Review, Sync, Closeout

- [x] 3.1 Run required commands (quick_validate, validate_core_gates, full unittest discover, no-PyYAML parity run, validate_distribution, openspec strict) and record exact counts
- [x] 3.2 Run 2 isolated forward-tests on two distinct model families; persist `sim-multi-model-eval` (`dual-covered`) and `sim-slice-record` in `docs/iteration/BACKLOG.md`
- [x] 3.3 Independent read-only Implementation Review R1 (`agy-readonly-review --effort high`, conv `1060e03f-c6b6-4a87-9f18-3af1bb54d973`, `IMPL_REVIEW_VERDICT: PASS`, 0 blocking, `docs/review/2026-12-08-S13-impl-review-r1.md`)
- [x] 3.3b User-approved draft-v4 scope extension: implement Decision 6 (mechanical `allowed_paths` scope-lock + `update-scope` + L0 `harness-guard.py` protection), Decision 7 (mechanical real-chain verification gate + post-review override), Decision 8 (`models.json` single-source convergence + `~/.gemini/harness/autoloop` symlinks + `validate_cross_cli_sync.py --exclude-target` `not-applicable` plumbing), RED→GREEN tests, `build_codex_plugin.py`, `check_harness.py`, dual-parse full suites, dual-model forward-test refresh, and independent Implementation Review R2/R3 PASS (`b1378796`, 0 blocking)
- [x] 3.4 Scoped cross-CLI sync transaction across active targets (`codex`, `pi`, `grok-cli`, with `--exclude-target antigravity-cli` for AGY Harness 2.0 decoupling, plan SHA-256 `f48d4b0a`, `verify-all` PASS) via `validate_cross_cli_sync.py`; updated `~/.codex/skills/autoloop/SKILL.md` + `sync_user_global.py --apply --converge-skills && --check` PASS; updated `~/.gemini/harness/skills/autoloop/SKILL.md` + `check_harness.py` PASS
- [x] 3.5 Fresh final verification (523/523 no-PyYAML & 523/523 PyYAML 6.0, py3.9.6 10 passed / 1 skipped, quick_validate, dual-parse validate_core_gates, validate_distribution, openspec strict, check_harness PASS) and independent Final Review R1/R2 PASS (`69115cdb`, 0 blocking, refreshed 3-target sync SHA-256 `b2939355`); reconcile this file; archive and run `openspec validate --specs --strict` on the merged main spec; clean temporary backups
- [x] 3.6 Report changed files, evidence, Review IDs, residual risks; do not `git add/commit/push` without explicit user authorization
