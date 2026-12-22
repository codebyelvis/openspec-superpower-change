# Design: Harden v3.0 Batch 1 Authorization & Evidence Closure (Four Hard Anchors)

Author: elvis. Change ID: `harden-v3-batch1-auth-evidence-closure`. Revision: `draft-v2`.

## State-Flow Pre-Mortem

```text
discover contract (docs/req | track3_derived docs/req | openspec/changes | workbench specs)
  -> normalize effective execution policy (scope, verify_mode, verify_cmd, accept, delta specs)
  -> checkpoint 1 [pre-dispatch]: verify external approval & semantic contract_digest (BEFORE ensure_installed)
  -> ensure_installed() [isolated across files, state, LAUNCHD_LABEL service, and daemon events]
  -> checkpoint 2 [pre-verification]: gov_runner re-verifies contract_digest & scope lock before verify_cmd
  -> verify + git snapshot + positive-allowlist pre-mr tiering (high-risk precedes single; missing engine blocks)
       -> raw P0/P1 tracking (with raw candidate mapping):
          blocking | refutation-backed rejected | needs_verification (<=1 turn) -> needs_human_verify
  -> checkpoint 3 [pre-signoff]: re-verify approval/digest before PASS or mark_req_passed
  -> receipt + collect_result + run + status (propagate auto_repair_allowed & unresolved_high_severity_count)
```

### Anchored Failure / Race Counterexamples

1. **Worktree test mutates live daemon or events (`scripts/autoloop_ctl.py:72, 127, 815-900, 1133`)**: Even with a custom `AUTOLOOP_HOME`, `LAUNCHD_LABEL = f"gui/{os.getuid()}/agent-autoloop"` stays fixed and `launchctl kickstart -k` restarts the production service; `AL_CMD emit` can also inject events into the production daemon.
2. **Unapproved / drifted / overridden Track 3 bypass (`scripts/autoloop_ctl.py:627-657, 737-789, 1015-1135`, `openspec/specs/skill-workflow-governance/spec.md:1668-1669`)**: Unapproved `proposal.md` matches as `status: "ready"`; delta spec edits under `specs/<capability>/spec.md` bypass digest checks; external-workbench-derived `docs/req/*.md` files can lose parent Track 3 binding; `run --cmd`/`--accept`/`update-scope` can weaken checks/scope; and the existing main spec explicitly forbids OpenSpec `allowed_paths` (`test_autoloop_intent_scope_gates.py:401` locks that old behavior).
3. **Silent `P0`/`P1` loss & consumer auto-repair gap (`scripts/pre_mr_review.py:694-770, 816-822`, `scripts/gov_runner.py:1022`, `scripts/autoloop_ctl.py:988-1007`, `autoloop/SKILL.md:82-88`)**: `validate_arbitration()` only gets candidate counts and accepts bare `"证据不足"` rejections; `conf=79` `P1` drops into `filtered_out`; and even if `receipt.json` sets `auto_repair_allowed: false`, `collect_result()` drops the field so callers/Skill still auto-repair as ordinary `FAIL`.

## Anchor 1: Allowed & Forbidden File Scope

### Allowed (Source Repository — `openspec-superpower-change`)

- `scripts/autoloop_ctl.py`
- `scripts/pre_mr_review.py`
- `scripts/gov_runner.py`
- `references/autoloop-req-acceptance.md`
- `references/autoloop-review-hunt.md`
- `references/proposal-workflow.md`
- `tests/test_autoloop_intent_scope_gates.py` (update `:401` legacy assertion + add Batch 1 regressions)
- `tests/test_pre_mr_review.py`
- `tests/test_gov_runner_git_capture.py`
- Rebuilt `distribution/codex-plugin/**` and `skills/**` via `scripts/build_codex_plugin.py` and `scripts/build_skillsmp_adapter.py`
- Closeout ledgers (`CHANGELOG.md`, `docs/iteration/{BACKLOG,CURRENT,LOG}.md`)

### Allowed (Coordinated Local Host Surfaces — Decoupled From Repo)

- `~/.gemini/harness/scripts/review_bench.py` (B1.5)
- `~/.gemini/harness/scripts/ablation_bench.py` (B1.7 prompt-framing-only downgrade)
- `~/.gemini/harness/scripts/check_harness.py` (linked-worktree / branch / HEAD / dirty warning + reject prompt-framing ablation for `ablation-internalized` retirement)
- `~/.gemini/harness/hooks/harness-guard.py` (protect `STATE_ROOT/approvals/` with same rules as `scope-locks/`)
- `~/.gemini/harness/skills/autoloop/SKILL.md` (B1.3 minimal consumer stop rule for `auto_repair_allowed: false` / `needs_human_verify`)
- `~/.gemini/harness/tests/test_harness_v2.py`
- `~/.gemini/harness/docs/SIM.md`

### Hard Forbidden Scope & Non-Goals

- NEVER edit `SKILL.md`, `references/openspec-decision-rule.md`, `references/completion-and-evidence.md`, `references/shared-global-governance.md`, `references/self-evolution-rule.md`, `references/cross-cli-sync.md`, `scripts/validate_cross_cli_sync.py`, `scripts/legacy_handoff_validator.py`, or add a 9th `.md` file under `references/`.
- NEVER add `--allow-prod-install`, `AUTOLOOP_ALLOW_PROD_INSTALL`, or `allow_experimental_single` bypass switches.
- NEVER execute Batch 2 (`GEMINI.md` reduction, `glab humanizer-zh` L0 removal, `Stop` guard refactor, `gov_runner.py:launch()` split) or Batch 3 (default Tier 1 production downgrade, Arbiter skipping, syncer rewrite).
- NEVER introduce a `stable/dev` symlink release manager, database, approval daemon, or credential-copying hack for `ablation_bench.py`.
- NEVER embed private repository identifiers, internal IPs, or hardcoded personal paths in repository files.

## Anchor 2: Target Interfaces, Code Facts & Consumer Symmetry Inventory

### Code Facts & Targeted Changes

1. **B1.1 · Four-Boundary Runtime Isolation (`scripts/autoloop_ctl.py:72-81, 127, 815-900`)**
   - Resolve `AL_HOME = Path(os.environ.get("AUTOLOOP_HOME") or (Path.home() / ".agent-autoloop"))` and track `IS_DEFAULT_AL_HOME` and `IS_DEFAULT_STATE_ROOT` plus whether the script's own source root is a linked Git worktree (`.git` is a file).
   - Isolate ALL four boundaries whenever running from a linked worktree or with non-default `AUTOLOOP_STATE_ROOT` / `AUTOLOOP_HOME`: (a) plugin/rule file paths, (b) state directory, (c) service lifecycle (never invoke `launchctl` on the fixed production `LAUNCHD_LABEL`), (d) daemon event emission (never call `AL_CMD emit` targeting the production daemon).
   - Remove all generic production-install bypass flags (`--allow-prod-install` / `AUTOLOOP_ALLOW_PROD_INSTALL`). When an isolated runtime is unavailable, fail closed with a deterministic `BLOCKED` diagnostic.

2. **B1.2 · Unified Approval Contract (`scripts/autoloop_ctl.py:627-657, 737-789, 1015-1135`, `scripts/gov_runner.py`)**
   - Store external Track 3 approval records under `APPROVALS_DIR = STATE_ROOT / "approvals"` (`<sha256(project_identity + "::" + change_id)>.json`) with: `project_identity`, `change_id`, `contract_digest`, `approved_scope`, `verification_policy`, `approval_source`, `approved_at`, `approval_reference`, and `state_root_isolated` (`true` whenever `not IS_DEFAULT_STATE_ROOT`, rejected by production checks).
   - Compute canonical semantic `contract_digest` over: `proposal.md`, `design.md`, extracted `verify_cmd` list from `tasks.md`, **all active `specs/<capability>/spec.md` delta spec files**, `allowed_paths`, `verify_mode`, `real_evidence_pattern`, acceptance text, and user constraints. Strip ONLY `- [ ]` / `- [x]` checkbox markers and explicit audit-header timestamps (`approved_at`, `updated_at`); **preserve** all semantic business dates/deadlines.
   - Bind protected-repo external-workbench-derived `docs/req/*.md` files via frontmatter keys `contract_kind: track3_derived`, `parent_change_id`, `approval_reference`, and `contract_digest` AND register canonical derived mappings in `STATE_ROOT/approvals/_derived_registry.json`. Stripping all or part of those binding metadata fields from a registered derived requirement MUST fail closed `BLOCKED` (never degrading to an ordinary Track 2 requirement). When the parent Track 3 contract declares non-empty `allowed_paths`, a derived req omitting `allowed_paths` inherits the parent scope, declaring `[]` SHALL NOT clear the parent scope, and widening/deleting locked scope requires `update-scope` + re-approval.
   - Implement `autoloop_ctl.py approve-change --cwd <cwd> --change-id <id> --reference <ref>`: passing `--source host-confirmed` as a raw CLI string SHALL NOT self-certify trusted host confirmation authority (downgrade provenance to `user-cli-unverified` or reject).
   - Make approval & `contract_digest` checks **mandatory** (never optional `"when present"`) for all Track 3 / OpenSpec / Track-3-derived batches at 3 checkpoints: (1) pre-dispatch (`autoloop_ctl.py run`, strictly before `ensure_installed()`) across `match`, `run --req`, `run --cmd`, `run --accept`, `update-scope`, external workbench `specs/<change-id>/`, and derived `docs/req/*.md`; (2) pre-verification (`gov_runner.py` before executing `verify_cmd`); (3) pre-signoff (`gov_runner.py` and `autoloop_ctl.py` before writing `PASS` or calling `mark_req_passed`).
   - Revise `openspec/specs/skill-workflow-governance/spec.md` via `MODIFIED Requirements` and update `tests/test_autoloop_intent_scope_gates.py:401` (currently expecting OpenSpec to ignore `allowed_paths`).

3. **B1.3 · End-to-End `P0`/`P1` Tracking & Consumer Propagation (`scripts/pre_mr_review.py:694-770, 788-855, 1494-1587`, `scripts/gov_runner.py:974-1046, 1700-1715`, `scripts/autoloop_ctl.py:988-1007`)**
   - Change `validate_arbitration()` to accept raw Reviewer A and Reviewer B candidate lists (with stable index mapping) rather than only `a_count`/`b_count`. Allow `disposition` in `{"incorporated", "rejected", "needs_verification"}`; reject bare `"insufficient evidence"` / `"证据不足"` reasons on raw `P0`/`P1` candidates lacking verifiable source/fact refutation (file/symbol/line or concrete counter-fact).
   - Update `partition_pre_mr_findings()` so in-scope `P0`/`P1` findings with `confidence < confidence_threshold` NEVER enter `filtered_out`; route them to intermediate `needs_verification` (max 1 targeted supplement turn within `MAX_SUPPLEMENT_TURNS`), and promote any still-unresolved `P0`/`P1` to terminal `needs_human_verify`.
   - Keep `gov_runner.py` top-level `verdict` two-valued (`PASS`/`FAIL`): when `unresolved_high_severity_count >= 1`, emit `"verdict": "FAIL"`, `"failure_kind": "needs_human_verify"`, `"unresolved_high_severity_count": n`, `"auto_repair_allowed": false`.
   - Propagate `auto_repair_allowed` and `unresolved_high_severity_count` inside `autoloop_ctl.py` `collect_result()` (`L988-1007`), synchronous `run`, asynchronous `status`, and rendered reports. Update both `references/autoloop-req-acceptance.md` (`L81`) and `~/.gemini/harness/skills/autoloop/SKILL.md` (`L82-88`) to forbid auto-repair when `auto_repair_allowed` is `false` or `failure_kind == "needs_human_verify"`.

4. **B1.4 · Positive-Allowlist `should_use_dual_pre_mr()` (`scripts/pre_mr_review.py:230-251`, `scripts/gov_runner.py:1417, 1458-1465`)**
   - Replace broad `.md`/`tests/` exclusions with a strict positive allowlist (plain documentation/notes/formatting only). Exclude governance files (`SKILL.md`, `AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, `references/*.md`, prompt templates), `*.sql`, `*schema*`, `*migration*`, deploy/security/permission configs, shared test fixtures, and diffs removing/weakening assertions or adding skip/disable markers; conservatively keep dual review when absence of weakening cannot be proven from diff evidence.
   - Remove `allow_experimental_single` completely from formal execution paths (experimental single-pass runs belong solely in `review_bench.py` and never call `mark_req_passed`). Mandatory high-risk escalation precedes ordinary `single`, and the fail-closed missing-engine check (`gov_runner.py:1417`) covers `single` alongside `auto` and `dual` when mandatory high-risk signals match.

5. **B1.5 · Structured Per-Item Golden Scoring & `--engine-root` (`~/.gemini/harness/scripts/review_bench.py`)**
   - Add `--engine-root <dir>` CLI flag defaulting to `AUTOLOOP_DIR` so benchmark replays can explicitly load `autoloop_ctl.py`, `pre_mr_review.py`, and `gov_runner.py` from `/tmp/osc_wt_v3_batch1/scripts` without modifying production symlinks or introducing a release manager.
   - Record loaded `engine_root`, `git_head`, SHA-256 of the three core scripts, `effective_routing`, and effective models in `benchmark_summary.json` and per-case summaries.
   - Route replays through the real tier-selection entrypoint (no direct bypass of `should_use_dual_pre_mr()`).
   - Define golden item schema: `golden_id`, `severity`, `root_cause`, `affected_symbol`, `expected_trigger`.
   - Classify each outcome strictly into `matched`, `missed`, `evidence_gap_blocked`, `additional_confirmed`, `false_positive`, or `inconclusive`. Forbid counting total count equality, overall verdict match, or CLI execution errors as recall success; add offline scoring unit tests against fixed historical artifacts in `test_harness_v2.py`.

6. **B1.6 · Portable Reference Precision Refinement**
   - `references/autoloop-review-hunt.md`: refine `new ⊇ old` to preserve unchanged input domains with positive/negative controls on new branches; refine timeout wording to single total time-budget authority where nested resource guards inherit remaining budget with explicit cleanup ownership.
   - `references/autoloop-req-acceptance.md` & `references/proposal-workflow.md`: retain Issue entry, worktree re-match, vertical small-MR principle, seam/baseline conservation, and real-entrypoint adversarial tests; drop rigid numeric thresholds (`>2x`, `>80 lines`, `>=3 branches`, `20-30 line` helper); add consumer stop rule for `auto_repair_allowed: false` / `needs_human_verify`.

7. **B1.7 · Empirical Probe Narrowed Conclusion & Retirement Guard (`~/.gemini/harness/scripts/ablation_bench.py:364-375`, `check_harness.py:444-451`)**
   - Observed (`2026-12-21`): this single run using a temporary `HOME` with zero credential copying (`agy --no-server --disable-slash-commands --model gemini-4-carbon-low --output-format json --print-timeout 30s`) failed at authentication (`EXIT_A=1`, `"authentication failed or timed out"`). Rule-file isolation therefore **remains unverified in this run** (no broader claim about all possible native configurations).
   - Downgrade `ablation_bench.py` to prompt-framing comparison only (tag emitted `ablation_ref` with `prompt_framing_only=true`) AND update `check_harness.py:444-451` so prompt-framing-only ablation entries CANNOT satisfy `retirement_basis: "ablation-internalized"`, locked with a regression test in `test_harness_v2.py`.

### Consumer Symmetry Inventory

| Surface | Role & Required Symmetry |
|---|---|
| `scripts/autoloop_ctl.py` | 4-boundary isolation (no prod-install bypass), `STATE_ROOT/approvals/` + semantic digest (incl. delta specs) + derived-req binding, 3-checkpoint mandatory checks before `ensure_installed()`, `collect_result()` / `run` / `status` passthrough of `auto_repair_allowed` & `unresolved_high_severity_count` |
| `scripts/gov_runner.py` | Pre-verification and pre-signoff contract digest re-check, mandatory high-risk & missing-engine guard covering `single`, `needs_human_verify` receipt with `auto_repair_allowed: false` |
| `scripts/pre_mr_review.py` | Positive-allowlist `should_use_dual_pre_mr()`, raw candidate mapping into `validate_arbitration()`, zero silent `P0`/`P1` drop, `needs_verification -> needs_human_verify` bounded supplement |
| `references/*.md` + `distribution/codex-plugin/**` + `skills/**` | Tightened B1.6 wording + `auto_repair_allowed: false` consumer rule (`8` files, `<= 1,000` lines, all 12 `INVARIANT_ANCHORS`) |
| `~/.gemini/harness/skills/autoloop/SKILL.md` | Stops immediately without auto-repair when `auto_repair_allowed` is `false` or `failure_kind == "needs_human_verify"` |
| `~/.gemini/harness/scripts/review_bench.py` | Real routing entrypoint + 6-class per-item golden scoring verified against fixed artifacts |
| `~/.gemini/harness/scripts/ablation_bench.py` + `check_harness.py` | Prompt-framing-only tagging + blocks prompt-framing records from satisfying `ablation-internalized` retirement; warns on dirty/drifted symlinked main skill repo |
| `~/.gemini/harness/hooks/harness-guard.py` | Protects `STATE_ROOT/approvals/` with identical rules to `scope-locks/` |

## Anchor 3: Cohesive Execution Batch & Safe Worktree Migration

Execute as a `Single Cohesive Batch` after explicit `已批准 harden-v3-batch1-auth-evidence-closure`:

1. **Safe Worktree Migration (P2-01 — preserving current main workspace state)**:
   - Record base commit (`bcc732e`) and SHA-256 checksums of all 10 pending main-repo files (6 modified `2026-12-21` files + 4 untracked OpenSpec proposal files).
   - Copy all 10 files into an external structured backup directory (`/tmp/osc-v3-b1-backup-<ts>/`).
   - Create isolated worktree from `bcc732e` (`git worktree add -b feat/v3-batch1 /tmp/osc_wt_v3_batch1 bcc732e`).
   - Copy the approved 4 proposal files and 6 pending `2026-12-21` files into `/tmp/osc_wt_v3_batch1` and verify byte-for-byte SHA-256 parity.
   - Leave the main workspace untouched until final merge/review decision.
2. Land **B1.1** first so no subsequent test can touch live production plugin, rules, service, or daemon events.
3. Land **B1.2 -> B1.3 -> B1.4 -> B1.6** with inline RED->GREEN unit tests (updated `test_autoloop_intent_scope_gates.py:401` + `26+` Batch 1 deterministic cases covering: 8 approval/delta-spec/derived-req/3-checkpoint/provenance, 7 Tier 0 allowlist & mis-downgrade, 6 `P0`/`P1` raw-mapping/refutation/confidence/receipt/passthrough, 5 worktree 4-boundary isolation & engine-missing `single` guard; note: Batch 3 Tier 1 dynamic escalation cases remain deferred to Batch 3).
4. Rebuild distributions (`build_codex_plugin.py`, `build_skillsmp_adapter.py`), run Anchor 4 verification, complete coordinated host updates (`B1.5`, `B1.7`, `autoloop/SKILL.md`, `check_harness.py`, `harness-guard.py`, `test_harness_v2.py`, `SIM.md`), and run S12 `dual-covered` forward eval for B1.6 portable reference edits.
5. Complete independent Implementation Review -> scoped 3-target cross-CLI sync (`codex`/`pi`/`grok-cli`, `--exclude-target antigravity-cli`) -> independent Final Review -> OpenSpec archive -> clean temporary backups.

## Anchor 4: Exact Verification Commands & Three-Stage Assertions

### A. Auto-Extracted Contract Verification Commands

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py .
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_distribution.py .
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

### B. Explicit Release & Multi-Environment Checks (Run & Record Separately)

1. **OpenSpec & Skill Metadata**:
   - `openspec validate harden-v3-batch1-auth-evidence-closure --strict`
   - `"${PYTHON_BIN:-python3}" "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py" .`
2. **Dual-Parser Verification (Dependency-Free Fallback + PyYAML)**:
   - Run `PYTHONDONTWRITEBYTECODE=1 python3 -c "import yaml; print(yaml.__version__)"` (confirm PyYAML environment) followed by `PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py .` and `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v` in BOTH a PyYAML-enabled Python and a PyYAML-absent Python (or verified `simple_yaml_load` fallback).
3. **Privacy & Hardcoded-Path Audit (Baseline `bcc732e`)**:
   - Check added/modified lines against `bcc732e` covering personal home directories, internal IPs, and private repository identifiers -> MUST return `0` **new** matches.
   - Log pre-existing baseline hits (`scripts/validate_cross_cli_sync.py:4745,5029`, `scripts/autoloop_ctl.py:206`, `references/autoloop-req-acceptance.md:25`) separately without expanding scope into frozen syncer files.
4. **Coordinated Host Checks (incl. B1.5 scoring & B1.7 SIM retirement block)**:
   - `python3 ~/.gemini/harness/scripts/check_harness.py` — during isolated worktree development, require `errors=0` and allow ONLY the expected main-repo dirty warning matching the initial 10-file SHA-256 snapshot; require `errors=0, warnings=0` after final merge and runtime switch.
   - `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s ~/.gemini/harness/tests -p 'test_*.py' -v`
5. **S12 `dual-covered` Forward Eval & Scoped 3-Target Cross-CLI Sync**:
   - Run isolated forward eval across `>= 2` distinct runtimes/model families for B1.6 portable reference edits and record `record_kind: sim-multi-model-eval` in `docs/iteration/BACKLOG.md`.
   - Plan/apply/verify scoped sync across `codex`, `pi`, `grok-cli` with `--exclude-target antigravity-cli --exclude-reason "AGY harness decoupled SSOT symlink" --exclude-evidence "check_harness.py" --exclude-resume "Only if AGY adopts managed CCG sync"`, running `scripts/validate_cross_cli_sync.py verify-all` and per-target `validate_core_gates.py`.
   - Archive via `openspec archive harden-v3-batch1-auth-evidence-closure` and run `openspec validate --specs --strict`.
6. **Rollback**: Remove `/tmp/osc_wt_v3_batch1` or restore from `/tmp/osc-v3-b1-backup-<ts>/` and transactional sync preimages; B1.1 guarantees zero production runtime mutation during isolated runs.
