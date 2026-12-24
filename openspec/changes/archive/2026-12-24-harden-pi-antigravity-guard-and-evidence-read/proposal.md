# Change: Harden Pi Antigravity Guard and Bounded Review Evidence Reading

Author: elvis. Revision: draft-v2 (Proposal Review R2 PASS; R1 P1-1/P2-1..P2-4/P3-1..P3-5 & R2 P3-1..P3-4 anchored). Status: approved.

## Why

An independent architecture review and 7-day local telemetry audit of `openspec-superpower-change` surfaced two targeted, high-leverage gaps that fit cleanly inside existing boundaries without expanding session-reuse or log-summarization machinery:

1. **Residual third-party Antigravity OAuth extension mount and serialized-batch execution gap (`scripts/autoloop_ctl.py:179,1640-1660`, `scripts/gov_runner.py:141-145,400-410,2149-2270,2588,2663`)**:
   - Although `build_role_cmd()` currently routes `antigravity/*` and bare specs to `build_agy_cmd()`, `build_pi_cmd()` still retains `PI_ANTIGRAVITY_EXT` (`~/.pi/agent/npm/node_modules/pi-antigravity/src/index.ts`) and mounts `-e <PI_ANTIGRAVITY_EXT>` when called directly with an Antigravity model spec.
   - Worse, `scripts/gov_runner.py` reads already-serialized command arrays (`pi_cmd`, `escalated_pi_cmd`, `fallback_pi_cmd`, `pre_mr_reviewer*_pi_cmd`, `pre_mr_arbiter_pi_cmd`) directly from persisted batch JSON files without passing through `build_pi_cmd()`. Legacy or misconfigured batches containing `--provider antigravity`, `--provider=antigravity` (including value case variants or repeated `--provider` flags), or third-party extension mounts (`-e` / `--extension` other than `pi_readonly_guard.ts`, such as `pi-antigravity`) can still reach subprocess execution.
   - In addition, `gov_runner.py:400-410` (`_infer_cmd_driver`) checks `"--provider" in cmd` (missing `--provider=...`), `gov_runner.py:2249` adds to `executed_drivers_set` before checking `pre_err`, and single-path `gov_runner.py:2663` reads only `res["started"]` instead of `res["started"] or meta_started_emitted` (diverging from dual-path `L2588` when a started primary falls back to a preflight-blocked command).
2. **Repeated full-file reads of large verification logs and equivalent diffs in review prompts (`scripts/autoloop_ctl.py:2024-2052`, `scripts/pre_mr_review.py:1313-1320,1468-1470`)**:
   - Local telemetry across 215 autoloop sessions showed 397 `verify.stdout` reads (193 unbounded) and 890 patch reads (307 unbounded), with ~84% of `pre-mr` dual-arbiter misses occurring on warm steps that introduce large new inputs.
   - Introducing synthetic `verify.summary` files or log parsers creates high false-PASS and parser-maintenance risk; instead, refining the existing verification and diff material bullets in the 4 review prompts with concise bounded-reading instructions preserves full raw evidence and strict PASS / `require_real_chain` gates while discouraging redundant full-file re-reads.

## What Changes

Strictly **two approved slices inside `openspec-superpower-change`** (Security Slice A1–A4 + Review Efficiency Slice A5–A6 + regression tests A7–A8 + generated `distribution/codex-plugin` mirror):

1. **Remove third-party `pi-antigravity` mount and fail closed on Antigravity in `build_pi_cmd()` (`scripts/autoloop_ctl.py:179,1640-1660`)**:
   - Delete `PI_ANTIGRAVITY_EXT` and its `-e` mount branch.
   - Keep `build_pi_cmd(model_spec: str) -> list[str]` signature; reject any spec resolving to `parsed["driver"] != "pi"` (including `antigravity/*`, case variants, and bare providerless specs) with `ValueError`.
   - Retain all existing Pi L0 isolation flags (`--no-mcp`, `--no-extensions`, `-e <pi_readonly_guard.ts>`, `--no-skills`, `--no-context-files`, `--no-prompt-templates`, `--system-prompt`, `--append-system-prompt`, `--tools read`).
2. **Enforce pre-execution command guard in `gov_runner.py` (`scripts/gov_runner.py:141-145,400-410,2149-2270,2542-2550,2583,2663`)**:
   - Validate every serialized command argv at the top of `_prepare_driver_invocation()` (before driver branching, Pi prompt file writes, and subprocess launch) across ALL argv tokens:
     - Reject any `--provider <val>` or `--provider=<val>` whose stripped lowercase value equals `antigravity` (scanning repeated flags exhaustively).
     - Apply a closed extension allowlist on `-e` / `--extension` / `-e=` / `--extension=`: every extension argument MUST resolve to basename `pi_readonly_guard.ts` (rejecting dangling extension flags, `pi-antigravity`, `pi-antigravity-*`, and any other third-party extension without blacklist regex or false positives).
   - Return a deterministic `pre_err` (`BLOCKED (autoloop-driver-guard): ...`) matching `GUARD_DENY_ERR_RE` (adding `autoloop-driver-guard`) so `_classify_invocation_error()` classifies it as `guard_denied` strictly ahead of `MODEL_FALLBACK_ERR_RE`, preventing fallback and subprocess launch.
   - Reuse the existing `pre_err` contract cleanly without fabricating `started=True`:
     - Move `executed_drivers_set.add(...)` after `if pre_err is not None:` and write `pre_err` to per-role `stderr_file`.
     - Align single-path `started = res["started"] or meta_started_emitted` (`L2663`) with dual-path `L2588` so a preflight-blocked fallback after a started primary preserves `started=True` truthfully (while a preflight-blocked primary with zero started CLI stays `started=False`, exiting `4` consistent with `context_overflow` preflight).
     - Avoid surfacing a preflight-blocked command into `last_role_argv` or `cli.argv.json` fallback (`L2583`) when roles are blocked before launch.
3. **Tighten evidence-reading instructions in existing review prompts (`scripts/autoloop_ctl.py:2024-2052`, `scripts/pre_mr_review.py:1313-1320,1468-1470`)**:
   - Refine the existing verification-log and diff material bullets (without creating new prompt sections or summary files) across pre-mr single, fast, pre-mr dual blind reviewers, and arbiter so reviewers inspect exit codes, summaries, and failure context first in bounded ranges, read full raw evidence whenever needed, never pass on summary/fragment/exit-code alone, preserve full `require_real_chain` verification (`pre_mr_review.py:1460-1461`), and avoid redundant full reads of equivalent diff copies.
   - Preserve every raw file path, role marker (`role=reviewer_a`, `role=reviewer_b`, `role=arbiter`, `profile=fast`, `profile=pre-mr`), JSON Schema, `AUTOLOOP_VERDICT:` rule, `require_real_chain`, and `{READ_TOOL}` placeholder.
4. **Regression tests and generated mirror (`tests/test_autoloop_driver_routing.py`, `tests/test_pre_mr_review.py`, `distribution/codex-plugin/**`)**:
   - Add full SEC-01..SEC-09, GOV-01..GOV-06, and LOG-01..LOG-04 regressions (including `require_real_chain=True` and started-primary -> blocked-fallback alignment) and regenerate `distribution/codex-plugin` via `python3 scripts/build_codex_plugin.py .`.

## Impact

- **Classification**: **Major Self-Evolution** (modifies autoloop driver-routing rejection boundary, serialized command execution guard, and review prompt contracts).
- **SIM Applicability (`references/self-evolution-rule.md:66-73`)**: Zero portable behavioral Markdown prose (`SKILL.md`, `references/*.md`, `templates/*.md`) is modified; therefore `sim-multi-model-eval` does not apply. Major OpenSpec approval, structured pre-edit backup, `quick_validate.py` (PyYAML), dual-parser `validate_core_gates.py`, full `unittest` (normal + `-S`), `validate_distribution.py`, scoped cross-CLI runtime sync (`references/cross-cli-sync.md`), and independent read-only Implementation/Final Review `PASS` remain mandatory.
- **Affected specs**: `skill-workflow-governance` (`ADDED`: 2 requirements).
- **Affected repository files**: `scripts/{autoloop_ctl.py,gov_runner.py,pre_mr_review.py}`, `tests/{test_autoloop_driver_routing.py,test_pre_mr_review.py}`, generated `distribution/codex-plugin/**`, and post-approval closeout ledgers.
- **Strictly excluded**: `SKILL.md`, `references/*.md`, `templates/*.md`, `scripts/legacy_handoff_validator.py`, `scripts/risk_classifier.py`, `scripts/pi_readonly_guard.ts`, `scripts/pi_readonly_system_prompt.txt`, cross-batch `warm_resume*`, 210s TTL heuristics, `expected_resume` contract changes, full prompt static reordering, `verify.summary` generators, and keepalive pings.
- **Limitation**: `AUTOLOOP_AGY_REVIEW_BIN` (`scripts/autoloop_ctl.py:180-181`) remains configurable for tests and deployment, and this guard addresses legacy serialized batches and misconfiguration rather than hostile batch-file tampering (someone with write access to batch JSON can alter `argv[0]`). Governed paths reject Antigravity provider flags and non-allowlisted Pi extensions, but cannot guarantee arbitrary externally replaced binaries.

## Approval Status

- Change-id presented to user: `harden-pi-antigravity-guard-and-evidence-read`
- Strict validation result: `PASS` (`openspec validate harden-pi-antigravity-guard-and-evidence-read --strict`, exit `0`)
- [x] Proposal reviewed (independent read-only Proposal Review R2 `VERDICT: PASS`, Claude Sonnet `aa234449-ec73-4ac7-b8d3-74120e31157c`, 0 blocking items)
- [x] This specific scoped change-id approved for implementation (`已批准 harden-pi-antigravity-guard-and-evidence-read`)
