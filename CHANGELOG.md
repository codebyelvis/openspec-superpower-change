# Changelog

## Unreleased

- Rename canonical skill & distribution identity to `openspec-change-gate` and upgrade managed rules to `CCG v8` (`S18`, Major `rename-to-openspec-change-gate`, Slice 1):
  - **Canonical Identity & `CCG v8` Managed Rules (`SKILL.md`, `references/*.md`, `references/cross-cli-portable-manifest.json`, `scripts/validate_core_gates.py`, `scripts/validate_cross_cli_sync.py`)**: Renamed skill frontmatter `name` to `openspec-change-gate` and heading to `# OpenSpec Change Gate (v2.0)` removing legacy `Superpowers` naming ambiguity; bumped `managed_rules.version` `7 → 8` updating only `CCG-014` to `` `openspec-change-gate` `` while keeping all other 15 clauses byte-identical to `CCG v7`, preserving `v6`/`v7` validator semantics, accepting schema-v2 scoped plans for versions `{6, 7, 8}`, and failing closed on `version >= 9`; enforced `SKILL.md` frontmatter `name == "openspec-change-gate"` and `validate_ccg_v8_governance` in `scripts/validate_core_gates.py` (`1,146 <= 1,200` L); kept frozen `75,245` B `scripts/legacy_handoff_validator.py` byte-identical with `codex-brief-antigravity-review/scripts/validate_templates.py` for historical schema-4/5/6 compatibility.
  - **Distribution, Adapters & Tests (`package.json`, `scripts/{build_codex_plugin,build_skillsmp_adapter,validate_distribution}.py`, `skills/openspec-change-gate/`, `distribution/codex-plugin/`, `README*.md`, `docs/{architecture,workflow,distribution}.md`, `tests/`)**: Updated canonical package/plugin/adapter metadata to `openspec-change-gate` and `codebyelvis/openspec-change-gate`, removed stale `skills/openspec-superpower-change/`, regenerated `skills/openspec-change-gate/SKILL.md` and `distribution/codex-plugin/`, added `CCG v8` upgrade/downgrade/drift/v9-fail-closed unit tests, and passed S12 `dual-covered` 12-scenario forward evaluation (`12/12` on both `gemini-4-neon-xhigh` and `claude-sonnet-5-5-high`).

- Harden Pi Antigravity exclusion guard and bounded review evidence reading (`S17`, Major `harden-pi-antigravity-guard-and-evidence-read`):
  - **Builder & Serialized-Batch Execution Guard (`scripts/autoloop_ctl.py`, `scripts/gov_runner.py`, `tests/test_autoloop_driver_routing.py`)**: Deleted `PI_ANTIGRAVITY_EXT` and its `-e` mount branch; made `build_pi_cmd()` fail closed with `ValueError` on any spec resolving to `driver != "pi"` (`antigravity/*`, case variants, and bare specs) while preserving all Pi L0 isolation flags; added `_check_forbidden_driver_cmd()` at the top of `_prepare_driver_invocation()` enforcing exhaustive `--provider` / `--provider=` `antigravity` rejection across all commands and a closed `pi_readonly_guard.ts` extension allowlist for Pi (plus global `pi-antigravity` rejection); expanded `GUARD_DENY_ERR_RE` with `autoloop-driver-guard` and `_infer_cmd_driver()` for `--provider=`; moved `executed_drivers_set.add(...)` after `pre_err`, persisted preflight errors to per-role `stderr`, and added `final_preflight_blocked` so preflight-blocked commands (including started-primary -> forbidden-fallback in dual mode) never contaminate `role_effective_base`, `last_role_argv`, `final_driver`, or `cli.argv.json`.
  - **Bounded Evidence-Reading Review Prompts & Real-Chain Fix (`scripts/autoloop_ctl.py`, `scripts/pre_mr_review.py`, `tests/test_pre_mr_review.py`)**: Refined existing verification and diff material bullets across `pre-mr` single, `fast`, `pre-mr` dual blind reviewers, and Arbiter to prioritize bounded log inspection and non-redundant diff reading while prohibiting `PASS` from summaries/fragments/exit-codes alone and preserving all raw paths, role markers, `{READ_TOOL}`, JSON Schema, `AUTOLOOP_VERDICT:`, and `require_real_chain` (zero summary files or log truncation); fixed a literal-brace `.format()` crash in `build_arbiter_prompt(..., require_real_chain=True)`.
  - **Zero Portable-Prose Drift, Mirror Parity & 3-Target Scoped Sync**: Preserved `0`-byte diff across `SKILL.md` (`47` L / `5,995` B), all `8` `references/*.md` (`498` L), and `templates/*.md`; rebuilt `distribution/codex-plugin/**` (`cmp` 3/3 OK, `validate_distribution` PASS); passed `quick_validate.py` (PyYAML), dual-parser `validate_core_gates.py`, `553/553` `unittest` (Python 3.14.2 + Python 3.11 `-S`), 3-file 3-target transactional sync (`codex`/`pi`/`grok-cli`, `antigravity-cli:not-applicable` live-symlinked, Plan SHA-256 `0bc898fd`, `verify-all` & 4-target dual-parser gates PASS), and independent read-only Proposal Review R2 (`aa234449`), Implementation Review (`63d5a477`), and Final Review (`63d5a477`) `PASS`.

- Harden cross-driver `/autoloop` routing, Pi `1.10.0` L0 read-only guard, and shared semantic risk classification (`S16`, Major `harden-autoloop-driver-routing-and-risk-classifier`):
  - **Shared Semantic Risk Classifier (`scripts/risk_classifier.py`, `scripts/gov_runner.py`, `scripts/pre_mr_review.py`, `tests/test_risk_classifier.py`)**: Extracted stdlib-only Git-unquoting `parse_changed_files()` (retaining both old & new paths on `R*`/`C*`), 5-category `classify_path()` (fixing top-level `.md` and nested `/docs/agent/*_IDENTITY.md` blind spots while avoiding blanket prose false positives), and hunk-bounded `parse_diff_signals()` scanning both `+` and `-` lines with file-scoped assertion-weakening detection; loaded by both `gov_runner.py` and `pre_mr_review.py` via sibling path resolution.
  - **Pi `1.10.0` L0 Read-Only Guard & Unified Per-Command Cross-Driver Execution (`scripts/pi_readonly_guard.ts`, `scripts/pi_readonly_system_prompt.txt`, `scripts/autoloop_ctl.py`, `scripts/gov_runner.py`, `tests/test_autoloop_driver_routing.py`)**: Added 4-tuple `(driver, provider, model, effort)` parsing/dedup/telemetry (`executed_drivers`, `mixed_driver_execution`, `dual_blind_sessions`, `dual_model_coverage`, `role_models[*].attempts`, preserving `COOP_EVIDENCE_MANIFEST` `agent_product ∈ {"antigravity-cli", "pi"}`), `read`-only Pi L0 extension enforcing separator-safe `GOV_PI_ALLOWED_ROOTS` `realpathSync` containment (`@`/`~user`/multi-key conflict/symlink fail-closed), pinned controlled `--system-prompt` + non-empty `--append-system-prompt` blocking `.pi/SYSTEM.md` & `.pi/APPEND_SYSTEM.md` override, unified `_execute_with_driver_and_fallback()` for both `fast` and `pre-mr` with dynamic `{READ_TOOL}` rendering, file-backed Pi stdin (`raw/<role>_attempt<n>.prompt.txt`), watchdog `killpg`, `isError: true` Pi JSONL guard scan, strict 5-class non-fallback precedence, and cross-driver/supplement fresh-session resets.
  - **Zero Portable-Prose Drift, Distribution Rebuild & 3-Target Scoped Sync**: Preserved `0`-byte diff across `SKILL.md`, all 8 `references/*.md`, `templates/*.md`, `package.json`, and `scripts/legacy_handoff_validator.py`; registered the 3 new portable assets in `references/cross-cli-portable-manifest.json` and rebuilt `distribution/codex-plugin/**` & `skills/**`; passed governed `/autoloop` Implementation Review (`run-247`, `f41ef45d`, `548/548` tests incl. Stage 1 dual-parser gates & installed Pi `1.10.0` `DefaultResourceLoader` + guard probe), 6-file 3-target transactional sync (`codex`/`pi`/`grok-cli`, `antigravity-cli:not-applicable`, Plan SHA-256 `4d100ae3`, `verify-all` & per-target dual-parser gates PASS), and independent Final Review (`93300785`) PASS.

- Add optional per-role heterogeneous Pre-MR review routing, cross-family-first fallback, cumulative role telemetry, and cross-model workflow discipline (`S15`, Major `add-heterogeneous-role-review-routing`):
  - **Per-Role Pre-MR Routing (`scripts/autoloop_ctl.py`)**: Added `load_models_config()` support for optional flat string keys `pre_mr_reviewer_a` and `pre_mr_reviewer_b` alongside `pre_mr_reviewer`, `pre_mr_arbiter`, and `pre_mr`, plus shared `resolve_pre_mr_role_models()` implementing strict precedence (`pre_mr_reviewer_a/b -> pre_mr_reviewer -> pre_mr`, `pre_mr_arbiter -> pre_mr`) with uniform `--model` override (`model_explicit=true`) and backward-compatible `pre_mr_reviewer_pi_cmd` emission.
  - **Cross-Family-First 1-Hop Fallback & Cumulative Telemetry (`scripts/gov_runner.py`, `tests/test_pre_mr_review.py`)**: Dispatched `reviewer_a`, `reviewer_b`, and `arbiter` (and `_supplement_` turns via `role_root`) to their respective base commands; added `_select_dedup_fallback_cmd()` preferring cross-family candidates first across `[fallback_pi_cmd, effective_pi_cmd]` (max 1 retry per invocation, never bypassing `GUARD_DENY_ERR_RE`); persisted cumulative `pre_mr_execution.role_models` (`configured`, `effective`, logical-OR `fallback_used`) in `receipt.json` for both dual and `single` modes; fixed `effective_pi_cmd` initialization for `mode="stub"` with regression coverage.
  - **Portable Workflow Refinements (`references/proposal-workflow.md`, `references/autoloop-req-acceptance.md`)**: Documented **Heterogeneous Proposal Sandwich**, **Multi-Slice Milestone Alignment**, **Reasoning-Tier Discipline**, and optional per-role Pre-MR routing while preserving `SKILL.md`, all 12 `INVARIANT_ANCHORS`, and the 8-file / 1,000-line `references/*.md` budget (`8` files, `452` lines).
  - **Dual-Covered Forward Evaluation, Distribution Rebuild & 3-Target Scoped Sync**: Verified `12/12 PASS` across two distinct runtimes/families (`antigravity-cli/gemini-4-neon-xhigh` and `codex/gpt-6-luna`, recorded in `docs/iteration/BACKLOG.md` & `docs/review/2026-12-18-S15-eval-*.md`), rebuilt `distribution/codex-plugin/` and `skills/`, completed 6-file transactional 3-target sync (`codex`/`pi`/`grok-cli`, `antigravity-cli:not-applicable`, Plan SHA-256 `4a927363`), and passed independent Implementation Review R2 (`ef8c15d5`) and Final Review (`7c615ebe`).

- Add dual-blind + adversarial Arbiter `pre-mr` engine, extended invariant hunt lenses, and proposal/autoloop alignment:
  - **Dual-Blind + Adversarial Arbiter Pre-MR Engine (`scripts/pre_mr_review.py`, `tests/test_pre_mr_review.py`)**: Added standalone dual-blind read-only reviewer + neutral adversarial Arbiter orchestration with changed-file inventory, repository fact-source discovery (`discover_repo_context_manifest`), pre-indexed cross-repo consumer symbol lookup (`consumer_refs_manifest.json`), structured coverage/disposition verification, and `confidence >= 80` blocking filter; registered in `references/cross-cli-portable-manifest.json` and rebuilt `distribution/codex-plugin/`.
  - **Runtime Hardening (`scripts/autoloop_ctl.py`, `scripts/gov_runner.py`)**: Added `--pre-mr-mode auto|dual|single`, automatic `govpi` deployment of `pre_mr_review.py` with Fail-Closed abort when dual/auto engine is unavailable, 60-minute daemon timeout & tiered synchronous wait deadlines, `exit 0` JSON rate-limit (`429/503`) fallback across single and dual modes, per-role supplement fallback model stickiness, `user_constraints`/`agent_assumptions`/`scope_update_note` propagation, and extended high-risk path/SQL-diff fast escalation (`gateway`/`executor` and SQL patterns).
  - **Extended Hunt Lenses & Minor Reference Alignment (`references/autoloop-review-hunt.md`, `references/proposal-workflow.md`, `references/autoloop-req-acceptance.md`)**: Added `## Extended Pre-MR Invariant Lenses` (`rolling_upgrade_compat`, `snapshot_lifecycle_isolation`, `resource_budget_accounting`) plus Post-Fix Counterfactual Closure while preserving `## Five Conditional Hunt Lenses` anchor parity; folded `Anchor-at-Ends, Free-in-Middle`, plain-language restatement, state-flow counterexamples, and consumer symmetry inventory into `proposal-workflow.md`; aligned `autoloop-req-acceptance.md` with `Bias-to-Execute` and removed the stale `G3 40-action pause checkpoints` prose.
- Add mechanical stale & missing-workdir req filtering in `scripts/autoloop_ctl.py match`:
  - Added `_assess_req_staleness()` to skip expired (`>7d`, configurable via `AUTOLOOP_MATCH_STALE_DAYS` / `--stale-days`) or missing-workdir `verify_cmd` reqs automatically into `skipped_stale`, while preserving `--include-stale` and variable-containing paths; covered by `AutoloopMatchStaleFilterTests` in `tests/test_autoloop_intent_scope_gates.py`.

- Upgrade `CCG v6 → v7` and complete v2.0 slimming (`S14c`, Major `upgrade-ccg-v7-and-complete-v2-slimming`):
  - **Frozen `CCG v7` Managed Rules (`references/shared-global-governance.md`, `managed_rules.version = 7`)**: Updated `CCG-001` (separating cross-CLI external Handoff `Codex` `control-plane` ownership from single-session local governed execution), `CCG-004` (native `SKILL.md` Track 2/3 without `references/direct-change-rule.md`), `CCG-007` (audited `not-applicable` exclusions + independent Final Review), and `CCG-014` (explicit entry + 1-line Three-Track Gate 0 without broad Superpowers metadata), keeping the other 12 clauses byte-identical to `v6`; updated `scripts/validate_cross_cli_sync.py` to retain synthetic `v6` compatibility, enforce strict `V7_MANAGED_RULE_BODIES` / `V7_NATIVE_CONSUMPTION_BODIES`, allow schema-v2 scoped plans for versions `{6, 7}`, and fail closed on `version >= 8`.
  - **Retire `references/direct-change-rule.md` (`9 → 8` Portable References) & Full Template Link Alignment**: Relocated `references/direct-change-rule.md` → `docs/legacy-v1/references/direct-change-rule.md` (`LEGACY_V1_REFERENCES` `19 → 20`), tightened `PORTABLE_REFS_MAX_FILES = 8` & `PORTABLE_REFS_MAX_LINES = 1000`, deleted dead constant `DIRECT_CHANGE_STUB_MAX_LINES`, fixed `templates/learning-candidate-template.md:38-39` to `../references/completion-and-evidence.md#learning-enforcement`, aligned `templates/tasks-template.md` to v2.0, and extended `validate_reference_links` to scan `SKILL.md`, `references/*.md`, and `templates/*.md`.
  - **Relocate Frozen `75,245` B Shared Core & Cold CLI Branches (`scripts/validate_core_gates.py` `2,780 → 1,144 <= 1,200` L)**: Moved L21–1600 verbatim shared Handoff core (preserving 100% byte-identical parity with `codex-brief-antigravity-review/scripts/validate_templates.py` without editing the companion repo) plus cold CLI checks (`--legacy-inventory-root` / `--resume-status` / `--status`) into `scripts/legacy_handoff_validator.py` with truthful `L6-9` docstring and full re-exports.
  - **S12 `dual-covered` 12-Scenario Forward Eval (`--slice S14c`) & Coordinated Host v7 Parity**: Extended `tests/run_v2_frontier_forward_tests.py` with `--slice S14c` (non-clobbering evidence output) and 4 `CCG v7` scenarios (`s9..s12`), passing `12/12` on both `gemini-4-neon-xhigh` and `claude-opus-5-5-high`, and persisted `sim-retirement` + `sim-multi-model-eval` records in `docs/iteration/BACKLOG.md`.

- Streamline `openspec-superpower-change` into v2.0 frontier change gate (`S14a` + `S14b`, Major `streamline-v2-frontier-change-gate`):
  - **S14a (`scripts/legacy_handoff_validator.py`)**: Extracted cold-path schema-4/5/6 handoff, resume, and external-rebind validation (`~631` lines) into `scripts/legacy_handoff_validator.py` with exact re-exports in `scripts/validate_core_gates.py`, keeping L21–1600 companion-identical core untouched.
  - **S14b Core v2.0 Slimming & `CCG v6` Bridge**: Rewrote `SKILL.md` (`48` lines / `6,017` B, `<= 120` L / `6,500` B) around Three-Track Routing (`Track 1` Read-Only / `Track 2` Direct Change + `/autoloop` / `Track 3` Major OpenSpec Gate with Four Hard Anchors); converged `27 → 9` portable `references/*.md` (`420` lines total, `<= 1,100` L: `7` v2 core including consolidated `completion-and-evidence.md` + non-AGY copyable Review Prompt fallback in `autoloop-req-acceptance.md`, plus `2` temporary `CCG v6` bridge files: untouched `shared-global-governance.md` and slim `16`-line `direct-change-rule.md`); relocated `19` retired references and `3` legacy templates to `docs/legacy-v1/`; updated `AGENTS.md` (4 legacy pointers), `README*.md`, `docs/{architecture,workflow}.md`, `skills/openspec-superpower-change/SKILL.md`, and `distribution/codex-plugin/`.
  - **Bidirectional Invariant Defense & Anti-Bloat Gate (`scripts/validate_core_gates.py`, `2,780 <= 2,800` lines)**: Replaced whole-file prose locks with 12-item `NON_RETIRABLE_INVARIANTS`, positive exact-token `_markdown_visible_content` `INVARIANT_ANCHORS` checks, active `SKILL.md` + `references/*.md` relative link validation, unconditional repository-root `LEGACY_V1_INVENTORY` reverse checks, narrow `non-portable-doc-relocation` basis blocking both current and historically portable files plus verifying `destination_path` existence at repo root, and root-self-contained Anti-Bloat budgets.
  - **S12 `dual-covered` 8-Scenario Forward Eval, Tombstones & Scoped 3-Target Sync + Quarantine**: Added isolated prompt-invisible closed-enum JSON classifier probe `tests/run_v2_frontier_forward_tests.py` passing `8/8` on both `gemini-4-neon-xhigh` and `claude-opus-5-5-high`, persisted `19` `sim-retirement` tombstones (`10` `mechanical-superseded`, `5` `cross-model-internalized`, `4` `non-portable-doc-relocation`) and `sim-multi-model-eval` (`dual-covered`) in `docs/iteration/BACKLOG.md`, synced `codex`, `pi`, and `grok-cli` (`antigravity-cli` audited `not-applicable`, Plan SHA-256 `dce19d05`), and reversibly quarantined retired runtime references/templates so all 3 synced runtimes pass exact `9`-reference / `5`-template parity and `validate_core_gates.py`.

- Add multi-model joint forward evaluation gate for Major Self-Evolution prose
  changes (`S12`, Major `add-multi-model-eval-gate`):
  - `references/self-evolution-rule.md` & `references/skill-iteration-loop.md`:
    add `## Multi-Model Joint Forward Evaluation Gate` and bind Step 6 of the
    one-round sequence to it — scoped exclusively to Major Self-Evolution
    changes that touch portable behavioral prose (`SKILL.md` or portable
    `references/*.md` / `templates/*.md` in
    `references/cross-cli-portable-manifest.json`), while keeping Patch/Minor
    changes and script/test/docs-only changes exempt; require `dual-covered`
    unanimous full-scenario `PASS` across >=2 distinct normalized runtimes or
    open-world model families (reusing S11's `_normalize_runtime_name` /
    `_normalize_model_family`), or explicit user-approved
    `single-model-waived` (`waiver_owner: user`, never agent self-waiver),
    persisted as `record_kind: sim-multi-model-eval` in
    `docs/iteration/BACKLOG.md` before Implementation Review (never
    `status: promoted`).
  - `scripts/validate_core_gates.py` & `tests/test_workflow_rules.py`: protect
    `"references/self-evolution-rule.md#multi-model-joint-forward-evaluation-gate"`
    in `NON_RETIRABLE_SECTIONS`, add `validate_multi_model_eval_record`,
    `validate_multi_model_eval_guard`, and conditional `BACKLOG.md` scanning
    (`_validate_backlog_sim_multi_model_evals`) wired into `main(...)` with
    canonical key-parity checks (rejecting numeric/boolean/YAML-literal keys),
    key-presence waiver bans in `dual-covered`, and dual-YAML (`PyYAML` +
    `simple_yaml_load`) regression tests.
  - Dogfooded S12's own `dual-covered` evaluation sequentially across two
    distinct model families (`gemini-4-neon-xhigh` -> `gemini` and
    `claude-opus-5-5-medium` -> `claude`) with redacted evidence in
    `docs/review/2026-11-20-S12-eval-agy-{gemini,claude}.md` and persisted the
    validated `sim-multi-model-eval` block in `docs/iteration/BACKLOG.md`.

- Add provenance-gated rule retirement with SIM append-only tombstones
  (`S11`, Major `add-sim-provenance-rule-retirement`):
  - `references/self-evolution-rule.md`: add `## Provenance-Gated Rule
    Retirement` codifying Major-only approval, repository-anchored
    non-retirable files/sections (`SKILL.md`, `shared-global-governance.md`,
    `completion-contract.md`, `step-evidence-gate.md`, `handoff-contract.md`,
    `confirmation-lease.md`, `agent-capability-routing.md`,
    `openspec-decision-rule.md`, locked governance sections, and
    `Non-Negotiables`/`CCG-*`/`validator-locked` phrases), `origin_anchor`
    provenance, structured bidirectional proof (`mechanical-superseded` >=1
    entry or `cross-model-internalized` >=2 distinct normalized runtimes/model
    families without a closed model allowlist), and `BACKLOG.md` append-only
    `record_kind: sim-retirement` tombstones with `reopen_condition`.
  - `references/skill-iteration-loop.md` &
    `templates/learning-candidate-template.md`: add the 5th optimizer-memory
    guideline forbidding silent resurrection of `retired` rules unless fresh
    evidence triggers `reopen_condition`, and document `retired` alongside
    `reverted` as non-gating attempt memory.
  - `scripts/validate_core_gates.py` & `tests/test_workflow_rules.py`: add
    `NON_RETIRABLE_FILES`, `NON_RETIRABLE_SECTIONS`,
    `NON_RETIRABLE_SLUG_TOKENS`, `validate_sim_retirement_record`,
    `validate_sim_rule_retirement_guard`, and conditional `BACKLOG.md`
    retirement-block scanning wired into `main(...)` (compatible with
    distribution/runtime roots without `docs/iteration/`), with dual-YAML
    (`PyYAML` + `simple_yaml_load`) regression tests and isolated 2-scenario
    forward-tests.

- Add Self-Evolution attempt memory (`S10`, SIM-inspired Minor slice):
  - `templates/learning-candidate-template.md`: add optional, append-only
    `root_cause` and `attempts` (`provenance` / `change` / `predicted` /
    `observed`) fields compatible with both PyYAML and `simple_yaml_load`,
    retaining failed/reverted attempts as non-gating optimizer memory under
    existing redaction rules.
  - `references/skill-iteration-loop.md`: instruct Self-Evolution runs to read
    relevant BACKLOG `attempts` before modifying rules/scripts, record pre-eval
    `predicted` and post-eval `observed` in `CURRENT` and append attempts on
    closeout, apply four concise optimizer-memory reuse rules (from
    `arXiv:2611.18856v1` Appendix D.2), and explicitly keep SIM memory
    non-gating and out of everyday hot paths.
  - `docs/iteration/BACKLOG.md` & `tests/test_workflow_rules.py`: add one
    backfilled demonstration record (`Minor-autoloop-hardening`), track `S10`,
    and cover template/loop/BACKLOG dual-YAML parsing and non-gating guards
    with deterministic regression tests and an isolated forward-test.

- Harden `/autoloop` runtime guardrails, commit hygiene, and cold-path
  partitioning (`2026-11-19` Minor slice):
  - `scripts/gov_runner.py`: extend credential redaction to compound key
    prefixes (`access_token`, `DB_PASSWORD`, `OPENAI_API_KEY`), `Basic`/`Token`
    auth schemes, password-only URLs (`redis://:pwd@host`), raw token prefixes,
    and full/truncated PEM private key blocks without swallowing query emails or
    trailing error lines; fix `review_rejected` `failure_signature` collapse,
    Maven spaced duration (`0.421 s`) normalization, `FAILED (` footer leakage,
    and overly broad `TEST_HEADER_LINE_RE`; enforce exact-line anchored
    `_is_pass_verdict_line` to prevent False-PASS while tolerating plain `模型：`
    headers; isolate reviewer CLI in its own process group with `SIGTERM`
    `killpg`, `OSError` handling (`127`/`126` for list-form `verify_command` as
    well), and malformed JSON line tolerance; tighten `SHELL_CMD_MISSING_RE` to
    real shell errors; and inspect rename source paths (`parts[1:]`) for fast
    high-risk escalation.
  - `scripts/autoloop_ctl.py`: tighten `OPENSPEC_TEST_CMD_RE` (`mvn` safe
    charset and `[ \t]` whitespace only), ignore `README.md`/`INDEX.md`/
    `TEMPLATE.md` and terminal statuses in `match_project_req`, support CRLF and
    trailing `\n---` frontmatter symmetrically in `parse_req_markdown` and
    `mark_req_passed`, lock `project-index.json` updates via `fcntl.flock`, and
    stop in-flight `run_id` on wait timeout.
  - `scripts/check_commit_text.py`: exempt standard `Merge:` + `Merge ` commits
    in `git log` from Conventional Commit formatting while keeping secret/key
    and `Co-authored-by:` checks intact and applying `profile_cfg` to the first
    non-merge commit.
  - `references/approved-implementation-workflow.md`: relocate
    `<!-- COLD_PATH_START ... -->` and `## Project Session Resume` losslessly to
    the end of the file so everyday hot-path sections precede the cold-path
    marker as specified.
  - `tests/test_gov_runner_git_capture.py`: remove hardcoded personal path
    assertion, fix 14.5% SHA-256 hex collision flakiness (`123` -> `z9w8q7`),
    and add targeted regressions covering all fixes above.

- Fuse deterministic verification guardrails, diagnosability hunt lens, and
  learning enforcement hierarchy (`fuse-harness-pstack-guardrails`): pass caller
  `PATH` (`verify_env_path`) into `gov_runner.py`, isolate verification process
  groups (`start_new_session=True` + `os.killpg` on timeout/SIGTERM), short-circuit
  non-zero verification exits before launching the read-only reviewer CLI with
  4-way `failure_kind` (`timeout` / `setup_or_env_error` / `empty_test_execution`
  / `verification_failed`), mask URL `@`-containing passwords and quoted JSON
  secrets in `verify_error_excerpt`, and compute test-ID-aware non-collapsing
  `failure_signature` hashes; veto zero-test `v_code == 0` runs unless at least
  one positive test count ran; add 5th conditional hunt lens
  `diagnosability_context` and snapshot-sourced `fast` high-risk path/stem
  escalation (`-high` + `autoloop-review-hunt.md`); and codify `Attack the
  Premise` repair convergence and the 4-tier mechanical learning hierarchy.

- Align `/autoloop` OpenSpec test extraction, review manifest roles, portability,
  and cold-path/overview docs: extract deterministic test/validator commands from
  `openspec/changes/<id>/{proposal,tasks,design}.md` when matching active OpenSpec
  changes; align `gov_runner.py` `pi-accept` manifest output to `batch-review` /
  `independent-reviewer` / `control-plane-high` (and `pi-verify` to
  `cohesive-medium`); remove hardcoded personal machine paths in
  `scripts/autoloop_ctl.py` in favor of environment overrides and dynamic host
  probing; extract rare blocked-context/control-plane rebind rules into
  `references/resume-context-amendments.md`; and refresh
  `references/workflow-overview.md` and `docs/workflow.md` for schema-6 and
  Four Hard Anchors.

- Add deterministic read-only next-action query and dual-mode Headless CLI
  cross-review (`add-next-action-query` & `optimize-closed-loop-runtime-routing`):
  add `scripts/next_action.py` (`--status <path>`) delegating transition
  legality exclusively to `validate_transition` via `probe_transition_candidate`
  and `EXPECTED_OWNERS` in `scripts/validate_core_gates.py` (with zero-transition
  strict `blocked` resume echo, fail-closed `BLOCKED` on invalid status, and
  advisory-only non-promotable output); and add dual-mode cross-verification
  routing (`pi -p` / `agy -p` direct Headless CLI invocation by default with
  copyable Review Prompt fallback and closed-loop `FULL_PREFLIGHT -> Fix ->
  FOCUSED_RECHECK` / `Review -> Fix -> Verify -> Review` chaining).

- Streamline plan-anchored execution (`streamline-plan-anchored-execution`):
  unify approved four-anchor OpenSpec (`design.md` + `tasks.md`) with the
  executable Plan without duplicate Superpowers plans or standalone local
  Preflight JSONs; default to coarse-grained `Single Cohesive Batch` execution
  with inline RED-to-GREEN proof instead of intermediate `red-green.json` /
  `native-green.json` file sprawl; allow three-condition localized bugfixes to
  use Direct Change without a pre-existing spec path; keep `status.md` lazy for
  `compact`/`standard` work and exclude `CHANGELOG.md`/ledgers/historical
  reports from `verified_revision.inputs`; add in-place `<!-- COLD_PATH_START`
  partitioning in `references/approved-implementation-workflow.md`; and remove
  deprecated `grok-cc` references.

- Close anti-drift hanging references, task type recording, and completion deadlocks:
  record Gate 0 task type (`task: VERIFY|DIAGNOSE|FIX|REVIEW`); add fallback for
  missing local numeric round budgets; route pre-existing debt to `BLOCKED` instead
  of self-repair; bound completion loops by the two-failure stop across re-entries;
  and enable uninterrupted closed-loop execution when delegated review or closed-loop
  intent is authorized.

- Reuse exact existing authorization before asking again; distinguish immutable
  approval bindings from refreshed execution evidence and scoped blocker repair
  from gate advancement. Accept complete inline facts where compact reporting
  already applies, and keep grok-cc advice separate from implementation handoff.
  Preserve approval, actor, transport, independent Review and completion gates.

- Align shared native instruction consumption: expose the compact-local
  Preflight exception and ordinary advisory route, preserve required plan timing
  and bound artifact paths, and distinguish actual-entry qualification from
  four-target portable parity. Keep both skills, schema/product sets and native
  hook/config exclusions; add owner-bound negative regressions and a bounded
  native Codex projected-instruction probe.

- S8: resolve ordinary document placement from explicit project contracts and
  established conventions before purpose-directory fallbacks. Centralize the
  ownership rule and engineering learning target; preserve protected artifact
  locations and require authorized reference closure for document moves.

- S9: add strict-local stage-specific resume reviewer binding and an explicit,
  approved blocked-context amendment check; preserve legacy and external gates.

- Add approved S7 project-session checkpoints in the existing canonical status,
  an explicit local schema-6 subset, hashed verification/review bindings and
  read-only recovery diagnostics. Preserve full external Handoff APIs, approval
  and instance ownership; stale inputs require verification without rollback.
  Strict recovery retains implementation Review before final completion.

- Add S6 quarterly upstream-entry notes and a reusable observation template
  with commit-pinned primary sources. Notes do not approve upgrades or rule
  adoption; no dependency or runtime content changes. Keep the next review
  window at 2027 Q1.

- Document S5 workspace boundaries: edit the known repository-root source,
  treat distribution and nested catalog adapters as generated output, and
  write installed runtime content through reviewed sync transactions.
  No new mandatory worktree flow or synchronization target is introduced.

- Add S4 phase-selected reading budgets and a lightweight entry lint that
  rejects affirmative whole-reference preloading while preserving scoped,
  negative, and fenced example text. Static evidence does not claim native
  prompt-load measurements or change business evidence gates.

- Add S3's narrow iteration-candidate capture rule and a fictional backlog/Card
  example: two independent same-mechanism corrections record a future candidate,
  repeated reminders do not count, duplicates retain their scope and priority,
  and capture grants no implementation or publication authority. Reuse the
  existing learning template without an automatic rule rewriter; required
  project-learning promotion and Major approval remain intact.

- Add S2 selection evidence to four existing isolated Superpowers routing
  probes: ordinary-question bypass, proposal-only, compact Direct Change,
  and explicit method requests without Git or completion authority. Record
  bounded selection reasons, reject missing/mismatched records, and preserve
  the legacy six-field route schema. Probes use gpt-6.1-sol/high; Router rules
  and default-loaded Skill bodies are unchanged.

- Add the bounded S1 skill-iteration entry, persistent backlog/current/log,
  and one-round repository Git lease. Validate its routing, Major approval
  guard, and repository-only push scope; synchronize the portable entry to
  Codex, Pi, Antigravity CLI, and Grok CLI. S2–S8 remain backlog items, with
  S7/S8 awaiting separate Major proposals and approval.

- Keep authorized same-scope work moving, name the blocking skill rule when
  pausing, keep default prose plain, and keep tests proportional to the change.
  OpenSpec, evidence signoff, and completion gates are unchanged.

- Add a generated, byte-identical
  `skills/openspec-superpower-change/SKILL.md` compatibility adapter for nested
  catalog indexers, with fail-closed generation/validation and explicit
  asynchronous search-visibility guidance.
- Add Pi/npm package metadata, skills.sh and SkillsMP discovery guidance, and
  a generated skill-only Codex plugin adapter with package-boundary and source
  parity validation.
- Add schema-6 role-first Reviewer Assignments with structured purpose and
  independence, four-product executor/reviewer eligibility, frozen schema-4/5
  legacy audit, and Codex-instance-bound canonical authority.
- Add Pi as the fourth required portable/runtime target, upgrade the managed
  governance block to version 6 (`CCG-001` through `CCG-016`), and add durable
  target-local transaction receipts, recovery, discovery, and verify-all gates.
- Add six isolated natural Review-routing forward cases with private oracles and
  sanitized mode-`0600` evidence.

- Make Codex `superpowers:using-superpowers` explicit-only while keeping its
  complete body available to explicit invocation and leaving Router-required
  child Skills implicit until native nested loading is proven.
- Give the Router sole zero-or-more Superpowers method selection for governed
  work; explicit method requests grant no workflow, business, Git, or completion
  authority, cyclic selection is blocked, and ordinary questions bypass the
  meta-entry. Strengthen portable `CCG-014` and managed-rule version 5; report
  prompt load as `UNKNOWN` when no supported path/hash trace exists.

- Add one Router-owned Completion Contract for whole-task success, evidence,
  stop conditions, learning/OpenSpec reconciliation, cross-CLI sync,
  Git/publication authority, and residual risk.
- Replace independent completion checklists with validated pointers while
  retaining slice- and batch-specific evidence rules.
- Add a static prompt-collision scenario catalog for proposal-only routing,
  material brainstorming, unauthorized/authorized Git plans, and selected
  HARD-GATE preservation; runtime forward-test evidence is tracked separately
  and the catalog is not treated as behavioral proof.

## 0.6.0 - 2026-07-15

- Add a conditional Domain Context Check before material-choice routing; clear
  work stays lean while unresolved language enters `grill-with-docs` or the
  complete portable Discovery First fallback.
- Add Project Learning Closeout with automatic project-local promotion after
  independent correction/Review evidence or one high-severity event.
- Make explicit archive-and-distill requests audit the whole task and promote
  every confirmed project-local key point before final completion.
- Keep `CONTEXT.md` glossary-only, route engineering traps to project guidance,
  and require deterministic regression tests/validators when practical; prose
  or a chat summary cannot substitute for executable enforcement.
- Add managed invariant `CCG-015`, manifest version 4, a portable Candidate Card
  template, qagent-shaped regression fixture, validators, and cross-CLI tests.
- Expose archive/distill routing in Skill frontmatter and bind closeout/template
  rules to their owning artifacts so relocation cannot produce a false PASS.
- Promote this change's own review lesson into project engineering guidance and
  deterministic regressions; synchronize and verify 37 portable files on each
  required Codex, Antigravity, and Grok runtime.

## 0.5.0 - 2026-07-15

- Route governed work through phase-aware Gate 0 classification before broad
  Superpowers metadata, using managed invariant `CCG-014` and manifest version 3.
- Add the `proposal-only` path, allow only explicit bounded assumptions, and
  require brainstorming with its intact HARD-GATE for material choices,
  including choices the user delegates to the agent.
- Keep approved implementation planning, TDD, Preflight, Review, evidence, and
  verification gates unchanged, independent of model identity or version.
- Make companion standalone Review explicit and request-scoped, findings-first,
  and non-automatic after OpenSpec artifact generation.
- Verify 117 router tests with zero skips, 72 companion tests, durable 5/5/25
  forward evidence, and all three declared runtime targets with 12 installed
  validators and target-appropriate discovery checks.
- Treat the first shared-workspace S2 result as invalid harness contamination,
  not a product bug. After reset, fix the real delegated authentication/
  compatibility brainstorming bypass, add regression coverage, and pass Review.
- Replace the earlier non-durable five-scenario behavior summaries with fresh
  per-scenario resets and 25 persisted evidence files.
- Record completed OpenSpec archival, post-archive strict validation, final High
  Review, verified temporary-resource cleanup, and separately authorized
  Router/Companion publication; retain Superpowers upstream reconciliation as a
  residual boundary.

## 0.4.0 - 2026-07-11

- Add stable High/Medium/Low capability profiles without binding authority to
  concrete model names.
- Upgrade new external contracts to schema 5 and schema-2 evidence with
  product/instance/role/profile separation and active schema-4 drain gating.
- Add layered authorization, hash-bound Confirmation Leases, decision
  provenance, governed Learning Candidates, and High mechanism Review.
- Upgrade the managed governance block to version 2 (`CCG-001` through
  `CCG-013`) and keep runtime publication separately authorized.

## 0.3.0 - 2026-07-11

- Upgrade external collaboration to schema 4 with immutable executor,
  independent-reviewer, and Codex decision-owner identities.
- Add allowlisted Codex, Antigravity CLI, and Grok CLI synchronization with
  atomic rollback, first-install support, deterministic discovery, and parity checks.
- Add the versioned `CCG-001` through `CCG-008` shared governance block while
  preserving every CLI-native rule outside the managed markers.
- Block completion on required-runtime drift and reject sensitive categories,
  unsafe paths, symlinks, non-regular files, or tampered sync plans.

## 0.2.0 - 2026-07-10

- Add Plan/Brief Preflight Review and an explicit OpenSpec-aware Superpowers adapter.
- Upgrade external Handoff state to schema 3 with hashed evidence references and sequential final gates.
- Reject blank verification/blocker values, boolean integers, and readonly-field drift.
- Add runtime role/result/batch/attempt/source-fingerprint manifests, transition
  history validation, and OpenSpec task/archive closeout rules.
- Strengthen adversarial routing/lifecycle tests and standalone-clone compatibility.
- Add caveman output-compression boundary: keep caveman as a presentation-only mode and
  prevent governance/closure fields from being compressed away.

## 0.1.0 - 2026-06-22

- Initialize `openspec-superpower-change` as a standalone open-source skill project.
- Define the project as an AI development change gate rather than ordinary SDD.
- Add core references, examples, templates, and design documents.
