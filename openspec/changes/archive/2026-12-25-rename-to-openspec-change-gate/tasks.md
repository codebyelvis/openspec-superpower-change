# Tasks: rename-to-openspec-change-gate (`S18` · Slice 1)

## 1. Proposal Validation, Review & Approval Gate (Proposal-Only)

- [x] 1.1 Draft `proposal.md`, `design.md` (Four Hard Anchors + Pre-Mortem + Consumer Symmetry), `tasks.md`, and delta specs under `openspec/changes/rename-to-openspec-change-gate/`
- [x] 1.2 Pass `openspec validate rename-to-openspec-change-gate --strict` and resolve Proposal Review R1 (`df1d8cb4`) findings in `draft-v2`
- [x] 1.3 Obtain independent read-only Proposal Review R2 `PASS` via `agy-readonly-review` (`claude-sonnet-5-5-high`, `df1d8cb4`)
- [x] 1.4 Stop and obtain explicit user approval (`已批准 rename-to-openspec-change-gate`) before editing any governed/production file

## 2. Backup & Single Cohesive In-Repo Batch (Strictly Post-Approval)

- [x] 2.1 Create non-volatile `0o700` backup under `~/.codex/self-evolution-backups/s18-rename-openspec-change-gate-<ts>/` covering all modified repo files, full `skills/` and `distribution/codex-plugin/` snapshots, `created_paths.json`, 3-target runtime dirs/rules, `~/.codex-account-a/AGENTS.md`, `~/.claude/skills/openspec-superpower-change` target, and `/Users/elvis/.codex/scripts/sync_user_global.py`
- [x] 2.2 Update portable entry & references (`SKILL.md`, `references/{shared-global-governance,cross-cli-portable-manifest.json,openspec-decision-rule,autoloop-req-acceptance,self-evolution-rule,cross-cli-sync}.md`) to `openspec-change-gate` + frozen `CCG v8`
- [x] 2.3 Update `scripts/validate_core_gates.py` (`<= 1,200` L, `validate_ccg_v8_governance`, manifest & frontmatter `openspec-change-gate`) and `scripts/validate_cross_cli_sync.py` (`CCG v8`, `v6`/`v7` preserved, `version >= 9` fail-closed, scoped plans `in (6, 7, 8)`) while keeping `scripts/legacy_handoff_validator.py` byte-identical untouched
- [x] 2.4 Update `package.json`, `scripts/{build_codex_plugin,build_skillsmp_adapter,validate_distribution,gov_runner}.py`, explicitly delete `skills/openspec-superpower-change/`, generate `skills/openspec-change-gate/SKILL.md` (`build_skillsmp_adapter.py .`) and rebuild `distribution/codex-plugin/` (`build_codex_plugin.py .`), and update `AGENTS.md`, `README*.md`, `docs/{architecture,workflow,distribution}.md`, `CHANGELOG.md`
- [x] 2.5 Update affected tests (`test_workflow_rules.py`, `test_cross_cli_sync.py`, `test_distribution.py`, `test_autoloop_intent_scope_gates.py`, `run_v2_frontier_forward_tests.py` adding `--slice S18` and `write_evidence_markdown` `change_id` mapping at `:489-493`) with inline RED→GREEN proof for `CCG v8` / fail-closed `v9` / rename assertions

## 3. Verification, S12 Forward Eval & Implementation Review

- [x] 3.1 Pass Anchor 4 Stage 1 & Stage 2 checks (`py_compile`, `quick_validate.py`, dual-parser `validate_core_gates.py` on repo + plugin, 25-file old-name residue allowlist check, `validate_distribution.py` incl. `npm pack --dry-run`, full dual-parser `unittest` incl. untouched companion byte-identical core check)
- [x] 3.2 Run S12 `dual-covered` forward evaluation (`tests/run_v2_frontier_forward_tests.py --slice S18`) across 2 distinct model families and append `record_kind: sim-multi-model-eval` + Slice 2 deferral / legacy-handoff debt notes to `docs/iteration/BACKLOG.md`
- [x] 3.3 Obtain independent read-only Implementation Review `PASS` via `agy-readonly-review` (`claude-sonnet-5-5-high`, `16690eb2`)

## 4. Coordinated 3-Target Runtime Migration, Final Review & Archive

- [x] 4.1 Run schema-v2 transactional 3-target sync (`codex`, `pi`, `grok-cli`, `--select-managed-rule`, all 25 `--select-file openspec-change-gate:<path>`, `--exclude-target antigravity-cli` with `--exclude-reason`/`--exclude-evidence`/`--exclude-resume`) and reversibly quarantine legacy `<target>/skills/openspec-superpower-change/` dirs into `$BACKUP_DIR/quarantined-legacy-skill/<target>/`
- [x] 4.2 Atomically upgrade `~/.codex-account-a/AGENTS.md` (`CCG v7 → v8`, `0o644`), repoint `~/.claude/skills/openspec-change-gate` (removing old symlink), and update `/Users/elvis/.codex/scripts/sync_user_global.py` (`version=8` + `EXCLUDED_SKILLS`)
- [x] 4.3 Pass `validate_cross_cli_sync.py verify-all`, per-target dual-parser `validate_core_gates.py`, per-target old-name residue check, host dangling-symlink scan across all non-AGY roots, and `sync_user_global.py --check` (all `5/5` rule targets `OK` at `CCG v8`, `codex-account-a` skills `OK`, `openspec-change-gate` excluded; exit 1 solely from 2 pre-existing unrelated non-core skills)
- [x] 4.4 Obtain independent read-only Final Review `PASS` (`claude-sonnet-5-5-high`, `16690eb2`), update `docs/iteration/{CURRENT,LOG}.md`, run `openspec archive rename-to-openspec-change-gate --yes` + `openspec validate --specs --strict`, retain `$BACKUP_DIR` until Slice 2 passes, and report Slice 1 completion honestly (noting `CCG-007` full 4-runtime completion awaits Slice 2 `agy-harness`, and performing zero unauthorized Git/GitHub/npm/`mv` mutations)
