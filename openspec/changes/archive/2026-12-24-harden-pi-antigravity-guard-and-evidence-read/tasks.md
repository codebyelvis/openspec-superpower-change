# Tasks: harden-pi-antigravity-guard-and-evidence-read

## 1. Proposal and contract (Proposal-Only)

- [x] 1.1 Inspect affected specs, active changes, and exact source/test anchors (`autoloop_ctl.py`, `gov_runner.py`, `pre_mr_review.py`, `tests/`)
- [x] 1.2 Draft `proposal.md`, Four-Hard-Anchor `design.md` (with failure-path pre-mortem), `tasks.md`, and `specs/skill-workflow-governance/spec.md` (`draft-v2` incorporating Proposal Review R1)
- [x] 1.3 Pass `openspec validate harden-pi-antigravity-guard-and-evidence-read --strict` and independent read-only Proposal Review `PASS` (R2 `aa234449-ec73-4ac7-b8d3-74120e31157c`)
- [x] 1.4 Stop and obtain explicit user approval (`已批准 harden-pi-antigravity-guard-and-evidence-read`)

## 2. Implementation (Strictly Post-Approval)

- [x] 2.1 Create temporary structured backup outside all skill discovery directories before editing (`/tmp/osc-sec-evidence-backup-20261224-163927`)
- [x] 2.2 Implement A1–A2 in `scripts/autoloop_ctl.py` (delete `PI_ANTIGRAVITY_EXT`, fail closed in `build_pi_cmd()`, keep Pi L0 isolation flags)
- [x] 2.3 Implement A3–A4 in `scripts/gov_runner.py` (`_check_forbidden_driver_cmd()` with closed `pi_readonly_guard.ts` extension allowlist for Pi + global `--provider`/legacy-ext guard, `GUARD_DENY_ERR_RE`, `_infer_cmd_driver()` `--provider=`, pre-launch guard in `_prepare_driver_invocation()`, `pre_err` stderr/driver-set/`final_preflight_blocked`/`last_role_argv`/`cli.argv.json` fixes; single-path `started = meta_started_emitted or bool(res["started"])` verified already active and locked by regressions)
- [x] 2.4 Implement A5–A6 in `scripts/autoloop_ctl.py` and `scripts/pre_mr_review.py` (refine evidence-reading bullets without adding summary files or weakening `require_real_chain` / PASS gates; fixed `build_arbiter_prompt()` `require_real_chain=True` literal-brace `.format()` crash)
- [x] 2.5 Implement A7–A8 regressions in `tests/test_autoloop_driver_routing.py` and `tests/test_pre_mr_review.py` (SEC-01..SEC-09, GOV-01..GOV-06, LOG-01..LOG-04 incl. `require_real_chain=True`, dual started-primary -> blocked-fallback Case 8, and positive PASS control) and record RED-to-GREEN proof
- [x] 2.6 Regenerate `distribution/codex-plugin` via `python3 scripts/build_codex_plugin.py .` and verify mirror parity (`cmp` 3/3 OK)

## 3. Verification, Sync, and Closeout

- [x] 3.1 Run all Anchor 4 Stage 1 & Stage 2 commands (`quick_validate.py`, `validate_core_gates.py` normal + `-S`, `validate_distribution.py`, targeted `16/16` + `14/14`, full `unittest` Python 3.14.2 `553/553` + Python 3.11 `-S` `553/553`, mirror `cmp`, `wc -lc`)
- [x] 3.2 Run independent read-only Implementation Review (`63d5a477-51bb-4b92-bce8-b73fb500bb0d`, `VERDICT: PASS`); resolved P2-1 (`final_preflight_blocked` + Case 8) and P2-2 (`veto_errors` + positive PASS control) and re-verified
- [x] 3.3 Execute scoped cross-CLI runtime sync (`references/cross-cli-sync.md`) for the 3 changed portable scripts (`codex`/`pi`/`grok-cli`, `antigravity-cli:not-applicable` live-symlinked, Plan SHA-256 `0bc898fd6b1e6c07ffd8ed1b25e2fd61ca40882b1cbbf31534ad3ac8a32585e1`, `grok inspect --json --consume`, `verify-all` PASS, 4-target `quick_validate` + dual-parser `validate_core_gates` + `cmp` PASS)
- [x] 3.4 Run independent read-only Final Review (`63d5a477-51bb-4b92-bce8-b73fb500bb0d`, `VERDICT: PASS`, 0 blocking items)
- [x] 3.5 Reconcile `tasks.md`, update closeout ledgers, archive via `openspec archive harden-pi-antigravity-guard-and-evidence-read`, pass `openspec validate --specs --strict`, and clean up temporary backup after closeout
