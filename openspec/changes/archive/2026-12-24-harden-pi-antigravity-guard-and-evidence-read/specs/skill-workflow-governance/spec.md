## ADDED Requirements

### Requirement: Fail-closed Antigravity exclusion in Pi command builder and serialized batch execution guard

`scripts/autoloop_ctl.py` SHALL remove the third-party `PI_ANTIGRAVITY_EXT`
constant and its `-e` extension mount branch from `build_pi_cmd()`. While
preserving the `build_pi_cmd(model_spec: str) -> list[str]` signature and all
existing Pi L0 read-only isolation flags (`--no-mcp`, `--no-extensions`,
`-e <pi_readonly_guard.ts>`, `--no-skills`, `--no-context-files`,
`--no-prompt-templates`, `--system-prompt`, `--append-system-prompt`,
`--tools read`), `build_pi_cmd()` SHALL fail closed with `ValueError` whenever
`parse_model_spec(model_spec)` resolves `driver != "pi"` (including
`antigravity/*`, case variants such as `ANTIGRAVITY/*`, and bare providerless
specs).

`scripts/gov_runner.py` SHALL enforce an execution-boundary guard at the entry
of `_prepare_driver_invocation()` before driver branching, Pi stdin file
creation, `executed_drivers_set` recording, or subprocess launch. The guard
SHALL scan every token of the serialized command argv (`pi_cmd`,
`escalated_pi_cmd`, `fallback_pi_cmd`, `pre_mr_reviewer_pi_cmd`,
`pre_mr_reviewer_a_pi_cmd`, `pre_mr_reviewer_b_pi_cmd`, and
`pre_mr_arbiter_pi_cmd`) and reject:
1. any `--provider antigravity` or `--provider=antigravity` occurrence
   (case-insensitive stripped provider value, scanning all repeated provider
   flags);
2. any `-e`, `--extension`, `-e=`, or `--extension=` argument whose target is
   empty/missing or whose basename is not `pi_readonly_guard.ts` (closed
   allowlist rejecting `pi-antigravity`, `pi-antigravity-*`, and any other
   third-party extension without false-positiving on `pi_readonly_guard.ts`).

When rejected, `_prepare_driver_invocation()` SHALL return a `pre_err` matching
`GUARD_DENY_ERR_RE` (`BLOCKED (autoloop-driver-guard): ...`) so
`_classify_invocation_error()` classifies the failure as `guard_denied` strictly
ahead of `MODEL_FALLBACK_ERR_RE`, never launches the forbidden command, never
triggers fallback, skips `executed_drivers_set` recording for the blocked
command, writes the diagnostic to per-role `stderr`, avoids overwriting
`last_role_argv` with a never-started blocked command, and preserves honest
`started` semantics across single and dual paths:
- when no CLI subprocess has started (`meta_started_emitted == False`),
  `gov_runner.py` SHALL exit `4` with `meta(started=False)` and zero
  `receipt.json` (consistent with existing `context_overflow` preflight);
- when a primary or sibling role has already started
  (`meta_started_emitted == True`), single-path (`started = res["started"] or meta_started_emitted`)
  and dual-path (`started = meta_started_emitted`) SHALL preserve
  `started = True` truthfully and abort fail-closed via `report-abort.md`
  (when `allow_rerun` is false) without emitting `receipt.json`.

#### Scenario: Direct Pi builder rejects Antigravity, case variants, and bare specs while allowing Pi providers

- **WHEN** `build_pi_cmd()` is invoked directly with `antigravity/gemini-4-neon:xhigh`, `ANTIGRAVITY/gemini-4-neon:high`, or bare `gemini-4-neon-high`
- **THEN** it SHALL raise `ValueError` without constructing a Pi command
- **AND WHEN** `build_pi_cmd()` is invoked with a non-Antigravity Pi spec such as `openai-codex/gpt-6.3:high`
- **THEN** it SHALL construct a Pi command mounting only `pi_readonly_guard.ts` with all existing L0 isolation flags

#### Scenario: Serialized legacy batch carrying forbidden provider or non-allowlisted extension is blocked pre-launch

- **WHEN** a persisted batch supplies a primary, escalated, fallback, `reviewer_a`, `reviewer_b`, or `arbiter` command containing `--provider antigravity`, `--provider=Antigravity`, repeated `--provider openai-codex --provider antigravity`, or `-e`/`--extension` targeting `pi-antigravity` or any extension other than `pi_readonly_guard.ts`
- **THEN** `gov_runner.py` SHALL reject the command before spawning any subprocess, writing Pi stdin files, or adding to `executed_drivers_set`
- **AND** `_classify_invocation_error()` SHALL classify the failure as `guard_denied` even if model-unavailable error strings also appear, with zero fallback execution and zero `receipt.json`
- **AND** when no prior CLI role has started, `gov_runner.py` SHALL exit `4` with `meta(started=False)` and the guard diagnostic on `stderr`

#### Scenario: Fallback pointing to a forbidden command after a started primary aborts cleanly without launching fallback

- **WHEN** a primary review command starts (`meta_started_emitted = True`) and fails with HTTP 429 (`model_unavailable`) and the batch `fallback_pi_cmd` contains a forbidden Antigravity provider or non-allowlisted extension
- **THEN** `gov_runner.py` SHALL block the fallback before process launch with `error_class = "guard_denied"`, preserve `started = True` via `meta_started_emitted`, write `report-abort.md` (when `allow_rerun` is false) without emitting `receipt.json`, and never execute the forbidden fallback

### Requirement: Bounded evidence-reading guidance in autoloop review prompts without summary artifacts

`scripts/autoloop_ctl.py` (pre-mr single and fast prompts) and
`scripts/pre_mr_review.py` (`build_blind_reviewer_prompt()` and
`build_arbiter_prompt()`) SHALL refine their existing verification and diff
material bullets to instruct read-only reviewers to inspect verification logs in
bounded ranges starting from exit codes, summaries, and failure context,
continue reading raw logs whenever evidence is insufficient, never issue `PASS`
from summaries, partial fragments, or exit codes alone, preserve full
`require_real_chain` verification, and prioritize diff files matching the active
change scope while avoiding redundant full-file reads of equivalent diff copies
(with Arbiter locating candidate evidence first and reading further raw context
whenever evidence is missing).

This change SHALL NOT introduce synthetic verification summary files
(`verify.summary`, `verify.compact.json`), log regex filters, or raw
`verify.stdout` truncation, and SHALL preserve all raw evidence paths, role
identifiers (`role=reviewer_a`, `role=reviewer_b`, `role=arbiter`,
`profile=fast`, `profile=pre-mr`), `AUTOLOOP_VERDICT:` and JSON Schema output
contracts, `require_real_chain` checks, `{READ_TOOL}` placeholders, and
`expected_resume` session isolation boundaries.

#### Scenario: Review prompts preserve full raw evidence paths, role markers, require_real_chain, and strict PASS gates

- **WHEN** single-pass (`fast` / `pre-mr`) and dual-arbiter (`reviewer_a` / `reviewer_b` / `arbiter`, including `require_real_chain=True`) prompts are constructed
- **THEN** every prompt SHALL retain all raw verification and diff paths, role markers, `{READ_TOOL}` placeholders, JSON Schema or `AUTOLOOP_VERDICT:` constraints, and `require_real_chain` rules
- **AND** every prompt SHALL include bounded reading guidance prohibiting `PASS` from partial snippets or exit codes alone

#### Scenario: Raw verification and truncation gates remain enforced without synthetic summary files

- **WHEN** verification output contains failure evidence buried inside verbose logs, `verify.exit` is `0` while required real-chain evidence is missing, or `git.meta.json` reports patch truncation or unresolved base ref
- **THEN** `gov_runner.py` and `pre_mr_review.py` SHALL preserve full raw `verify.stdout`/`verify.stderr` without generating `verify.summary` and SHALL continue preventing false `PASS` verdicts
