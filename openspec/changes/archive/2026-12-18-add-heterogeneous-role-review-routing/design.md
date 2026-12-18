# Design: Add Heterogeneous Role-Level Pre-MR Review Routing (Four Hard Anchors)

Author: elvis. Change ID: `add-heterogeneous-role-review-routing`.

## Anchor 1: Allowed & Forbidden File Scope

### Allowed (Source Repository — `openspec-superpower-change`)

- `scripts/autoloop_ctl.py`
- `scripts/gov_runner.py`
- `references/proposal-workflow.md` (`<= +8` lines)
- `references/autoloop-req-acceptance.md` (`<= +8` lines)
- `tests/test_autoloop_intent_scope_gates.py`
- `tests/test_pre_mr_review.py`
- `docs/iteration/{BACKLOG,CURRENT,LOG}.md`, `CHANGELOG.md`
- Rebuilt distribution trees via `scripts/build_codex_plugin.py` and `scripts/build_skillsmp_adapter.py`

### Allowed (Coordinated Local Host Surfaces — Kept Decoupled & Zero Private Leakage Into Repo)

- `~/.gemini/harness/scripts/{check_harness.py,review_bench.py}`
- `~/.gemini/harness/tests/test_harness_v2.py`
- `~/.gemini/harness/skills/autoloop/SKILL.md`
- `~/.gemini/harness/docs/{rules-reference.md,SIM.md}`
- `~/.gemini/harness/config/models.json` (ONLY if offline benchmark passes all 4 promotion gates)
- `~/.gemini/config/plugins/review-model-router/{bin/server.py,scripts/build-ui.mjs,ui/src/app.ts,ui/app.html,test/test_server.py}`

### Hard Forbidden Scope & Non-Goals

- NEVER edit `SKILL.md`, `references/openspec-decision-rule.md`, `references/completion-and-evidence.md`, `references/shared-global-governance.md`, `references/self-evolution-rule.md`, or add a 9th `.md` file under `references/`.
- NEVER edit `~/.gemini/GEMINI.md` (`3,474 / 3,500 B`), `~/.gemini/harness/hooks/harness-guard.py`, or `~/.gemini/antigravity-cli/bin/agy-readonly-review`.
- NEVER weaken Git/push/production redlines, add automatic merge/push/tag/release, introduce external orchestrators (`Paseo`), or allow raw `pi -p` review invocations.
- NEVER hardcode vendor-specific unavailable model names (e.g. `Astra`) or private machine paths inside portable repository files.

## Anchor 2: Target Interfaces, Code Facts & Consumer Symmetry

### Code Fact Anchors

- `scripts/autoloop_ctl.py:36-49` (`load_models_config`), `:1106-1121` (role model resolution), `:1208-1213` (`batch_payload` command fields).
- `scripts/gov_runner.py:1428-1565` (dual-arbiter dispatch, `_invoke_role`, `role_effective_base`, fallback handling), `:1566-1603` (`single` review branch).
- `scripts/pre_mr_review.py:1333-1408` (`reviewer_a` Spec/Standards axis || `reviewer_b` Runtime/Counterfactual axis), `:1461-1480` (`arbiter`).
- `references/proposal-workflow.md:19,27` (`Cohesive Execution Batch` and `Proposal Review`).
- `references/autoloop-req-acceptance.md:56-73` (Step 2 minimal implementation, Step 3 `run` review routing).

### Consumer Symmetry Inventory (`models.json` & `receipt.json`)

1. `scripts/autoloop_ctl.py`: reads `pre_mr`, `pre_mr_reviewer`, `pre_mr_reviewer_a`, `pre_mr_reviewer_b`, `pre_mr_arbiter`; emits `pre_mr_reviewer_a_pi_cmd`, `pre_mr_reviewer_b_pi_cmd`, `pre_mr_arbiter_pi_cmd`, and backward-compatible `pre_mr_reviewer_pi_cmd`.
2. `scripts/gov_runner.py`: consumes role-specific commands by `role_root`, executes deduplicated 1-hop fallback chain `[fallback_pi_cmd, effective_pi_cmd]`, accumulates `fallback_used` across supplement turns, and writes `pre_mr_execution.role_models` in both dual and `single` modes.
3. `~/.gemini/harness/scripts/check_harness.py:183-192`: validates optional `pre_mr_reviewer_a` and `pre_mr_reviewer_b` alongside `manual_default`, `pre_mr_reviewer`, `pre_mr_arbiter`.
4. `~/.gemini/harness/scripts/review_bench.py:117-235`: supports `--reviewer-a`/`--reviewer-b`/`--arbiter`, resolves identical precedence, and mirrors `role_effective_base` + deduplicated fallback chain + per-role timing/model summary.
5. `~/.gemini/config/plugins/review-model-router/bin/server.py`: manages all 4 optional role keys (`pre_mr_reviewer`, `pre_mr_reviewer_a`, `pre_mr_reviewer_b`, `pre_mr_arbiter`), preserves unspecified keys on write, deletes keys explicitly set to `""`, ensures all presets explicitly specify all 4 keys (preventing legacy key resurrection), sets `heterogeneous-zero-opus-pre-mr` `fallback` to `antigravity/claude-sonnet-5-5:high`, and formats `recentRuns` from `receipt.json` `pre_mr_execution.role_models`.
6. `~/.gemini/config/plugins/review-model-router/ui/src/app.ts` + `ui/app.html`: updates `RouterConfig`, `cloneConfig`, `countDirty`, `matchesPreset`, `saveConfig` symmetrically for the 4 optional keys and renders a compact per-preset role summary line; rebuilt offline via `scripts/build-ui.mjs` using `~/.gemini/config/plugins/html-preview/node_modules/{esbuild,@modelcontextprotocol/ext-apps}`.

### Failure-Path Pre-Mortem (Anchored Counterexamples)

1. **Explicit `--model` leakage (`scripts/autoloop_ctl.py:1107-1120`)**: explicit `--model` MUST override `reviewer_a`, `reviewer_b`, `arbiter`, and `single` uniformly and set `model_explicit=true`.
2. **Same-model fallback deadlock (`scripts/gov_runner.py:1491-1497`)**: when `reviewer_b` equals `fallback` (e.g., both `claude-sonnet-5-5:high`), the deduplicated chain `[fallback_pi_cmd, effective_pi_cmd]` skips the identical entry and falls back to `effective_pi_cmd` (`pre_mr`), max 1 retry per call, never bypassing `GUARD_DENY_ERR_RE`.
3. **Supplement turn `fallback_used` clobber (`scripts/gov_runner.py:1475-1519`)**: `role_models[role_root]` pins `configured` on first turn and computes `fallback_used = prev_fallback_used or used_fb` so a clean supplement turn reusing `role_effective_base` never resets `fallback_used` back to `false`.
4. **Legacy `pre_mr_reviewer` resurrection & UI strip (`server.py:465-483`, `app.ts:108-142`)**: both `server.py` and `app.ts` manage all 4 optional role keys and every homogeneous preset explicitly clears them via `""`.
5. **Stale deployed `govpi` runner**: `autoloop_ctl.py` keeps emitting `pre_mr_reviewer_pi_cmd`, and deployment runs `autoloop_ctl.py ensure` followed by 3-way `shasum -a 256` verification.

## Anchor 3: Cohesive Execution Batch

Execute in one approved sequential batch after explicit `已批准 add-heterogeneous-role-review-routing`:

1. Create structured backup outside all skill discovery directories (`/tmp/openspec-self-evo-backup-<ts>/`).
2. Implement Modules A, B, and C with inline RED->GREEN unit tests, offline Router UI build, and `autoloop_ctl.py ensure` deployment + 3-way SHA-256 check.
3. Record pre-test `predicted` in `~/.gemini/harness/docs/SIM.md`, run offline 4-case `review_bench.py` comparison (Arm 1: `neon:high + opus:high + neon:xhigh`; Arm 2: `neon:high + sonnet:high + neon:xhigh`; conditional `Arb=opus:high` ablation only if `arbiter.json` rejects a valid Reviewer B defect), record `observed`, and promote live `models.json` default ONLY if all 4 quantitative gates pass.
4. Implement Module D portable docs + AGY local docs (including 4 Worktree handoff return-gate anchors in `rules-reference.md#openspec`), rebuild distributions, run dual-model (`gemini` + `claude`) forward eval (`sim-multi-model-eval` `dual-covered`), run scoped 3-target cross-CLI sync (`codex`/`pi`/`grok-cli`, `--exclude-target antigravity-cli`) + `verify-all`, pass independent Implementation & Final Review, archive OpenSpec, and clean temporary backups without running unauthorized Git writes.

## Anchor 4: Exact Verification Commands & Pass/Fail Assertions

```bash
openspec validate add-heterogeneous-role-review-routing --strict
"${PYTHON_BIN:-python3}" "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py" .
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py .
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_distribution.py .
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

- Incremental diff privacy check (`git diff -- scripts/ references/ templates/ SKILL.md | grep -E '^\+.*(<private-repo-or-internal-ip-patterns>)'`) MUST return 0 matches.
- Pure generic module privacy check (`grep -rnE "<private-repo-or-internal-ip-patterns>" scripts/pre_mr_review.py scripts/gov_runner.py references/proposal-workflow.md SKILL.md`) MUST return 0 matches.
- Host checks (`check_harness.py` with `warnings=0`, Harness `unittest`, Router `node scripts/build-ui.mjs` + `unittest`, 3-way `gov_runner.py` SHA-256 equality) MUST all exit `0`.
- Rollback: `git checkout -- .` + restore from `/tmp/openspec-self-evo-backup-<ts>/` + `autoloop_ctl.py ensure` + `validate_cross_cli_sync.py` transactional preimage restore.
