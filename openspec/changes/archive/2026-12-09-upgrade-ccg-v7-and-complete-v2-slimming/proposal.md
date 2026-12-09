# Proposal: upgrade-ccg-v7-and-complete-v2-slimming (`S14c` · `draft-v2`)

Author: elvis. Change Level: **Major Self-Evolution** (modifies `managed_rules` `v6 → v7` with frozen verbatim text, retires temporary `references/direct-change-rule.md` bridge, tightens anti-bloat ceilings, updates retained portable templates, delegates cold-path Handoff core + CLI checks to `scripts/legacy_handoff_validator.py`, and coordinates out-of-repo `sync_user_global.py` + `~/.codex-account-a/AGENTS.md` v7 parity).

## Why

`S14b` (`2026-12-09-streamline-v2-frontier-change-gate`) established the v2.0 frontier change gate (`SKILL.md` 48 L, `9` portable references 420 L, 12 positive `INVARIANT_ANCHORS`, unconditional `LEGACY_V1_INVENTORY`), but intentionally deferred four residual debts that required a cross-runtime `managed_rules` version bump or out-of-repo coordination:
1. **`CCG v6` legacy wording & temporary bridge stub**: `references/shared-global-governance.md` (`version=6`) still references `references/direct-change-rule.md` (`CCG-004`), broad Superpowers `$superpowers:*` metadata (`CCG-014`), Codex-only final Review (`CCG-007`), and Codex-only canonical completion even for solo single-session runs (`CCG-001`), forcing `S14b` to retain a temporary 9th portable reference (`direct-change-rule.md`).
2. **Dead relative link & v1 terminology in retained templates**: `templates/learning-candidate-template.md:39` still points to retired `../references/project-learning-closeout.md#target-resolver`, `templates/tasks-template.md:11-15` still names v1 Superpowers/Preflight/evidence-gate ceremony, and `validate_reference_links` only scans `SKILL.md` + `references/*.md` (not `templates/*.md`).
3. **1,580-line cold companion core + 52-line cold CLI branches still embedded in `scripts/validate_core_gates.py`**: `validate_core_gates.py` is `2,780` lines because frozen L21–1600 schema-4/5/6 Handoff validation and L2719–2770 cold CLI branches remain inline; meanwhile `scripts/legacy_handoff_validator.py:6-8` docstring overstates arbitrary monkeypatch reflection.
4. **Coordinated host v7 parity (`sync_user_global.py` & `codex-account-a`)**: `/Users/elvis/.codex/scripts/sync_user_global.py:19-20` pins `CROSS_CLI_GOVERNANCE` `version=6` and checks SHA-256 parity across `codex`, `pi`, `grok`, and `codex_a` (`~/.codex-account-a/AGENTS.md`). Upgrading `CCG v6 → v7` must reversibly pre-quarantine stale `direct-change-rule.md` before `apply` and atomically align `validate_cross_cli_sync.py`, the 3 synced targets (`codex`/`pi`/`grok-cli`), `~/.codex-account-a/AGENTS.md`, and `sync_user_global.py` together—while documenting read-only/passive dispositions for `codex-brief-antigravity-review` and `~/.claude`.

## What Changes

1. **Upgrade Managed Rules `CCG v6 → v7` (Verbatim Text Frozen in `design.md` §2.1)**:
   - Update `references/shared-global-governance.md` to frozen `CCG v7` (`CCG-001..CCG-016`, preserving all 16 IDs and keeping the other 12 clauses byte-identical to `CCG v6`): update only `CCG-001`, `CCG-004`, `CCG-007`, and `CCG-014` to the exact paragraphs frozen in `design.md` §2.1.
   - Update `references/cross-cli-portable-manifest.json` (`managed_rules.version: 6 → 7`, remove `references/direct-change-rule.md` → 8 references + 5 templates + 7 scripts).
   - Update `scripts/validate_cross_cli_sync.py`: add `7: 16` to `MANAGED_RULE_INVARIANT_COUNT`, switch `rules["version"] >= 6` for 4-target order (`L214`) and `in (6, 7)` for schema-v2 scoped plans (`L6086`, `L6409`), preserve `version == 6` semantics verbatim, add strict `V7_MANAGED_RULE_BODIES` (5 IDs) + `V7_NATIVE_CONSUMPTION_BODIES` (2 full paragraphs) for `version == 7`, and fail closed (`ValueError`) on `version >= 8`.
2. **Retire `references/direct-change-rule.md` (`9 → 8` Portable References)**:
   - Relocate `references/direct-change-rule.md` → `docs/legacy-v1/references/direct-change-rule.md` (`LEGACY_V1_REFERENCES` `19 → 20`), tighten `PORTABLE_REFS_MAX_FILES` `9 → 8` and `PORTABLE_REFS_MAX_LINES` `1,100 → 1,000`, delete dead constant `DIRECT_CHANGE_STUB_MAX_LINES`, remove `direct-change-rule.md` pointers from `SKILL.md` / `README*.md` / `docs/{architecture,workflow}.md`, upgrade `validate_ccg_v6_bridge` → `validate_ccg_v7_governance`, and persist `record_kind: sim-retirement` (`mechanical-superseded`) in `docs/iteration/BACKLOG.md`.
3. **Align Retained Templates & Full Active Link Enforcement**:
   - Update `templates/learning-candidate-template.md:38-39` to `[Learning Enforcement](../references/completion-and-evidence.md#learning-enforcement)` and update `templates/tasks-template.md:11-22` to v2.0 Four-Hard-Anchor / `Single Cohesive Batch` / inline RED-to-GREEN / independent read-only Review terminology.
   - Extend `validate_reference_links` in `scripts/validate_core_gates.py` to scan `SKILL.md`, all `references/*.md`, AND all `templates/*.md` fail-closed.
4. **Relocate Frozen L21–1600 Shared Core + Cold CLI Branches into `scripts/legacy_handoff_validator.py` (`validate_core_gates.py <= 1,200` L with ~50-Line Headroom)**:
   - Move lines 21–1600 (`START = ...` through `_validate_legacy_transition`, exact `75,245` B byte-identical to `codex-brief-antigravity-review/scripts/validate_templates.py`) verbatim into `scripts/legacy_handoff_validator.py` (adding required `PurePosixPath` + `yaml` fallback imports above `START =`), delegate `validate_core_gates.py:2719-2770` cold CLI branches (`--legacy-inventory-root` / `--resume-status` / `--status`) to `legacy_handoff_validator.run_legacy_cli_checks(args)`, fix `scripts/legacy_handoff_validator.py:6-8` docstring truthfully, keep full symbol re-exports in `scripts/validate_core_gates.py`, and tighten `CORE_GATES_MAX_LINES` `2,800 → 1,200` (expected `~1,150` L).
5. **S12 Dual-Model Forward Eval (`--slice S14c`) + Pre-Quarantined Coordinated 3-Target Sync & Host v7 Parity**:
   - Extend `tests/run_v2_frontier_forward_tests.py` (removing retired `direct-change-rule.md`, adding `--slice S14c` so `2026-12-09-S14c-eval-agy-{gemini,claude}.md` never overwrites `S14b` evidence, and freezing 4 new `CCG v7` scenarios `s9..s12` alongside `s1..s8`) and run isolated `dual-covered` evaluation (`gemini-4-neon-xhigh` + `claude-opus-5-5-high`).
   - Post-Implementation-Review PASS: create backup → **pre-quarantine** stale `references/direct-change-rule.md` from `codex`, `pi`, and `grok-cli` into `/tmp/osc-s14c-backup-<ts>/quarantined-runtime-stale/<target>/references/` → execute transactional 3-target sync (`--select-managed-rule` + exact 10 changed portable files + `--exclude-target antigravity-cli`) → atomically upgrade `~/.codex-account-a/AGENTS.md` to `CCG v7` (`0o644`, zero outside-byte diff) and update `/Users/elvis/.codex/scripts/sync_user_global.py:19-20` to `version=7` → pass `validate_cross_cli_sync.py verify-all`, per-target dual-parser `validate_core_gates.py`, `codex-account-a` assertions, and `sync_user_global.py --check`.
   - Document explicit dispositions: `codex-brief-antigravity-review` untouched (read-only parity verified); `~/.claude/CLAUDE.md` keeps zero `CROSS_CLI_GOVERNANCE` and `~/.claude/skills/openspec-superpower-change` inherits v2.0 via symlink to `~/.codex/skills/openspec-superpower-change`.

## Impact

- **Affected Capabilities**: `skill-workflow-governance-v2` (`1 RENAMED + 3 MODIFIED`), `skill-workflow-governance` (`1 MODIFIED`).
- **Out-of-Repo Coordinated Files (strictly post-approval, with reversible backup)**:
  - `~/.codex/AGENTS.md`, `~/.pi/agent/APPEND_SYSTEM.md`, `~/.grok/AGENTS.md` (via `validate_cross_cli_sync.py` transactional `apply` with `--select-managed-rule`);
  - `~/.codex/skills/openspec-superpower-change`, `~/.pi/agent/skills/openspec-superpower-change`, `~/.grok/skills/openspec-superpower-change` (pre-quarantine of `direct-change-rule.md` + synced 10 changed portable files);
  - `~/.codex-account-a/AGENTS.md` (atomic `install_managed_block` `version=6 → 7`, preserving outside bytes and `0o644` mode);
  - `/Users/elvis/.codex/scripts/sync_user_global.py` (lines 19–20 `version=6 → 7`).
- **Hard Non-Goals**: No edits to `codex-brief-antigravity-review`, `~/.gemini/GEMINI.md`, `~/.gemini/harness/**`, `~/.claude/**`, `scripts/{autoloop_ctl,gov_runner,check_commit_text,next_action,validate_distribution}.py`, `package.json`, `tests/test_{autoloop_intent_scope_gates,gov_runner_git_capture,next_action,external_grok_control_plane,distribution}.py`, `openspec/changes/archive/**`, or unauthorized `git add/commit/push/reset/clean`.

## Approval Status

- `change-id`: `upgrade-ccg-v7-and-complete-v2-slimming`
- Revision: **`draft-v2`** (closing all 3×P1 + 2×P2 + 1×Observation from Proposal Review R1 `2026-12-09-S14c-proposal-review-r1.md`)
- Status: **APPROVED (`已批准 upgrade-ccg-v7-and-complete-v2-slimming`, 2026-12-09 13:46 +08:00; Proposal Review R2 PASS)**
- Scope covered by explicit user approval: in-repo `S14c` implementation + pre-apply `direct-change-rule.md` runtime quarantine + coordinated `CCG v7` upgrade across `codex`, `pi`, `grok-cli`, `~/.codex-account-a/AGENTS.md`, and `/Users/elvis/.codex/scripts/sync_user_global.py` (excludes any Git commit/push authority).
