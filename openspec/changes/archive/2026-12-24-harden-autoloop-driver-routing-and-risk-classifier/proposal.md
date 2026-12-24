# Change: Harden Autoloop Cross-Runtime Driver Routing, Pi Read-Only Parity, and Shared Risk Classifier (Proposal A)

Author: elvis. Revision: draft-v2 (incorporating independent Proposal Review R1 P1-1..P1-4 and P2/P3 findings). Status: pending approval.

## Why

Production review sessions and independent source-level adversarial auditing surfaced three mechanical gaps in `openspec-superpower-change`'s autoloop review runtime:

1. **Cross-runtime driver lock-in and identity loss (`scripts/autoloop_ctl.py:1558-1598, 1912, 1929, 1954, 2002-2008`, `scripts/gov_runner.py:340-386, 1378, 1737-1796, 1970-2043`, `scripts/pre_mr_review.py:1273, 1315, 1431, 1471`)**:
   - `build_agy_cmd()` strips any `<provider>/` prefix unconditionally, and `cmd_run()` hardcodes `"reviewer_driver": "agy"` and `build_agy_cmd()` for every role (`fast`, `fast_escalated`, `pre_mr`, `pre_mr_reviewer_a/b`, `pre_mr_arbiter`, `fallback`), forcing non-`antigravity/` specs (e.g., Pi-routed providers such as `openai-codex/<model>:<effort>`) into `agy-readonly-review` and collapsing cross-family fallback back into the same model family during HTTP 429 cooldowns.
   - `_extract_model_arg()` and `_select_dedup_fallback_cmd()` compare only `--model` (ignoring `--provider` and `--thinking`/effort), conflate identical-config dedup with same-family and dual-model-coverage predicates, branch on batch-level `reviewer_driver` across both `fast` (`L1737-1766`) and `pre-mr` (`L1971`), hardcode static `read_file` in prompts (breaking tool names on cross-driver escalation/fallback), and lack `expected_resume_driver` tracking for cross-driver session boundaries.
2. **Pi `1.10.0` read-only security boundary and prompt-isolation inequality (verified in installed Pi `1.10.0` `dist/core/tools/{path-utils,read,grep,find,ls}.js`, `dist/core/resource-loader.js:489-515, 967-988`, `dist/cli/args.js:109-115, 193-199`, `dist/main.js:54-73`)**:
   - Enabling Pi via `--tools read,grep,find,ls` alone does NOT confine file reads to the workspace (all four built-in tools resolve arbitrary absolute, `@`-prefixed, and `~/` paths), and `gov_runner.py:498-520` `git_fingerprint` cannot prove absence of out-of-workspace or `$HOME` reads. Furthermore, when Pi's `tool_call` hook blocks a call, Pi returns the block as a `toolResult` and may still finish with `exit_code == 0` and `stopReason == "stop"`—so `gov_runner.py` must scan all Pi JSONL `toolResult` / `tool_execution_end` events to enforce fail-closed `guard_denied`.
   - `--no-context-files` does NOT disable `discoverSystemPromptFile()` / `discoverAppendSystemPromptFile()` (`.pi/SYSTEM.md` / `.pi/APPEND_SYSTEM.md`), allowing an audited repository to inject reviewer system prompts.
   - Passing large review prompts via CLI argv risks OS `ARG_MAX` failures and duplicates full prompt text in `argv.json`, while synchronous stdin piping risks macOS 64 KB pipe deadlocks without file-backed stdin redirection and bounded process-group `killpg` timeout.
3. **Drifting high-risk path rules and diff/manifest parser blind spots (`scripts/gov_runner.py:135, 243-294`, `scripts/pre_mr_review.py:29-49, 265-375`)**:
   - `gov_runner.py:135` exempts any path containing a `/docs/` segment (`docs/agent/*_IDENTITY.md`), `L252` skips root `.md` files (`SKILL.md`, `AGENTS.md`) before governance checks, `L281` splits `diff --git` headers via `line.split()` (breaking on spaces or Git C-quoting), `L286` ignores all `.md` files, and `L290` scans only `+` lines (missing deletions of `@Transactional` / `FOR UPDATE`).
   - `pre_mr_review.py:266-269` drops the source path `parts[1]` on `R*` rename entries in `git.changed_files.txt` (allowing 100% renames such as `R100 SKILL.md -> docs/notes.md` to bypass mandatory dual review) and scans raw diffs globally for `ASSERTION_WEAKENING_DIFF_RE` without excluding `trivial_prose`.

## What Changes

Strictly **Proposal A (mechanical scripts, L0 Pi guard extension, pinned Pi system prompt file, and tests only)**; portable behavioral prose refinements (`<= 12` lines in `references/`) are explicitly split into a separate later **Proposal B** with `dual-covered` forward evaluation so runtime security and routing guarantees land first.

1. **Shared Semantic Risk Classifier, Changed-File Manifest & Hardened Diff Parser (`scripts/risk_classifier.py`, `scripts/gov_runner.py`, `scripts/pre_mr_review.py`)**:
   - Extract a single-source stdlib-only module `scripts/risk_classifier.py` providing:
     - Git-unquoting `parse_changed_files()` (preserving BOTH old and new paths on `R*`/`C*` rename/copy lines so 100% pure renames never bypass classification);
     - 5-category semantic path classification (`governance_contract`, `runtime_prompt_skill`, `business_code`, `test_or_fixture`, `trivial_prose`) consumed by both `gov_runner.py` (`fast` escalation) and `pre_mr_review.py` (`pre-mr` mandatory dual-blind) with stage-specific policies;
     - Hardened `parse_diff_signals()` parsing `diff --git`, `rename from`/`rename to`, and `---`/`+++` headers (handling unquoted spaces and Git C-quoting), scanning `+` and `-` hunks for `HIGH_RISK_DIFF_SIGNAL_RE` (`business_code` + `runtime_prompt_skill`) and `ASSERTION_WEAKENING_DIFF_RE` (`test_or_fixture` + `business_code`, excluding `trivial_prose`).
2. **Unified Per-Command 4-Tuple Driver Dispatch (`fast` + `pre-mr`), Dynamic `{READ_TOOL}` Rendering & Honest Telemetry (`scripts/autoloop_ctl.py`, `scripts/gov_runner.py`, `scripts/pre_mr_review.py`)**:
   - Represent every role spec as a structured 4-tuple `(driver, provider, model, effort)` with explicit effort enums (`agy`: `low|medium|high|xhigh|max`; `pi`: `off|minimal|low|medium|high|xhigh`); `antigravity` or bare -> `agy`, any other explicit `<provider>/` -> `pi` (**dormant by default** when `models.json` uses only `antigravity/*`).
   - Extract one shared per-command execution & 1-hop fallback primitive in `gov_runner.py` used by BOTH `fast` (`fast -> fast_escalated -> fallback`) and `pre-mr` (`_invoke_role()`).
   - Render `{READ_TOOL}` dynamically (`read_file` for `agy`; `read` for `pi`) right before subprocess execution so cross-driver escalation or fallback always instructs the exact tool name of the executed driver.
   - Separate three distinct predicates (`is_same_invocation_config`, `is_same_model_family`, `dual_model_coverage`), enforce strict precedence of the 5 non-fallback error classes (`guard_denied`, `permission_denied`, `context_overflow`, `parse_error`, `incomplete_evidence`) ahead of `MODEL_FALLBACK_ERR_RE`, track `session_driver` / `expected_resume_driver` + `session_reset_reason: "driver_switch"`, preserve `COOP_EVIDENCE_MANIFEST` `agent_product` compatibility (`antigravity-cli` or `pi`) while recording `executed_drivers` and `mixed_driver_execution` in `receipt.json`.
3. **Pi `1.10.0` L0 Security Parity, System-Prompt Isolation & File-Backed Stdin Transport (`scripts/pi_readonly_guard.ts`, `scripts/pi_readonly_system_prompt.txt`, `scripts/autoloop_ctl.py`, `scripts/gov_runner.py`)**:
   - Add L0 extension `scripts/pi_readonly_guard.ts` (`--no-extensions -e <guard.ts> --tools read`) hooking `tool_call` to allow ONLY `read`, stripping/rejecting leading `@` and `~user`, rejecting multi-key path smuggling, and enforcing separator-safe `realpathSync` containment within `GOV_PI_ALLOWED_ROOTS` (`BLOCKED (pi-readonly-guard): ...`).
   - Full-scan Pi JSONL `toolResult` / `tool_execution_end` events and `stderr` against expanded `GUARD_DENY_ERR_RE` (including `pi-readonly-guard`), failing closed as `guard_denied` (zero fallback) even if Pi exits `0` with `stopReason == "stop"`.
   - Pin controlled system prompt file `scripts/pi_readonly_system_prompt.txt` (`--system-prompt <file>`) plus a non-empty controlled `--append-system-prompt "<non-empty guard line>"` so Pi `1.10.0` `resource-loader.js` short-circuits both `.pi/SYSTEM.md` and `.pi/APPEND_SYSTEM.md` without JS falsy fallthrough.
   - Deliver Pi prompts via file-backed stdin (`raw/<role>.prompt.txt`, avoiding both OS `ARG_MAX` limits and macOS 64 KB pipe deadlocks, and keeping `argv.json` sanitized), enforce wall-clock timeout + `killpg`, and load sibling `risk_classifier.py` via `Path(__file__).resolve().parent` inside `PLUG_DIR`.
   - Package `risk_classifier.py`, `pi_readonly_guard.ts`, and `pi_readonly_system_prompt.txt` in `ensure_installed()` and register all three in `references/cross-cli-portable-manifest.json`.

## Impact

- **Classification**: **Major Self-Evolution** (modifies runtime control flow, per-role routing, tool exposure, fallback semantics, and read-only enforcement).
- **SIM Applicability (`references/self-evolution-rule.md:70-73`)**: Proposal A modifies **zero** portable behavioral prose surfaces (`SKILL.md`, `references/*.md`, portable `templates/*.md`), so the portable-prose `dual-covered` forward-eval gate does not apply to Proposal A (deferred to Proposal B). Instead, Proposal A requires Major OpenSpec approval, Self-Evolution backup, `quick_validate.py`, dual-parser `validate_core_gates.py`, full `unittest`, **controlled two-driver (`agy` + `pi`) integration acceptance**, and independent read-only Final Review `PASS`.
- **Affected specs**: `skill-workflow-governance` (`MODIFIED`: 1 requirement; `ADDED`: 2 requirements).
- **Affected repository files**: `scripts/{risk_classifier.py,pi_readonly_guard.ts,pi_readonly_system_prompt.txt,autoloop_ctl.py,gov_runner.py,pre_mr_review.py}`, `references/cross-cli-portable-manifest.json`, `tests/{test_risk_classifier.py,test_autoloop_driver_routing.py,test_autoloop_intent_scope_gates.py,test_gov_runner_git_capture.py,test_pre_mr_review.py}`, rebuilt `distribution/codex-plugin/**` and `skills/**`, and closeout ledgers.
- **Strictly unchanged**: `SKILL.md` (47/120 lines), all 8 `references/*.md` files (461/1,000 lines), `templates/*.md`, `Non-Negotiables`, `INVARIANT_ANCHORS`, `CCG v7`, `scripts/legacy_handoff_validator.py`, `package.json`, and live host `~/.gemini/harness/config/models.json`.
- **Risks**: Pi `1.10.0` CLI flag or extension API drift across future Pi upgrades (mitigated by pinned controlled integration test, strict guard self-check before enabling Pi routing, and dormant-by-default activation).

## Approval Status

- Change-id presented to user: `harden-autoloop-driver-routing-and-risk-classifier`
- Strict validation result: `PASS` (`openspec validate harden-autoloop-driver-routing-and-risk-classifier --strict`, exit `0`)
- [x] Proposal reviewed (independent read-only Proposal Review R2 `VERDICT: PASS`, 0 blocking items on `draft-v2`)
- [x] This specific scoped change-id approved for implementation (`已批准 harden-autoloop-driver-routing-and-risk-classifier`)
