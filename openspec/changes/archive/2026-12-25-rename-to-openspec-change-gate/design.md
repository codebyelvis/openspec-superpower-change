# Design: rename-to-openspec-change-gate (`S18` · `draft-v2`)

Author: elvis. Slice: `S18` (Major Self-Evolution, Slice 1 of the vertical cross-repo rename roadmap). Predecessor: `S17` (`2026-12-24-harden-pi-antigravity-guard-and-evidence-read`). Revised from `draft-v1` to close Proposal Review R1 (`df1d8cb4-49cd-4284-98f2-29cf63c51885`: `P1-1`, `P1-2`, `P2-1..P2-9`).

## Context & Failure-Path Pre-Mortem

Before locking scope, six concrete `path:line`-anchored failure/race counterexamples were audited against repository and host code:

1. **Frozen companion shared-core parity break (`scripts/legacy_handoff_validator.py:68-163` vs `tests/test_workflow_rules.py:2155-2167`)**:
   - `tests/test_workflow_rules.py:2155` asserts that `scripts/legacy_handoff_validator.py` (`START =` .. `# END_SHARED_HANDOFF_CORE`, exact `75,245` B) matches `codex-brief-antigravity-review/scripts/validate_templates.py` verbatim.
   - **Mitigation**: Keep `scripts/legacy_handoff_validator.py` 100% untouched in Slice 1 (`"openspec-superpower-change"` stays valid for historical schema-4/5/6 audits, and companion parity passes without touching `codex-brief-antigravity-review`). Known debt recorded in `BACKLOG.md`: new schema-6 Handoffs cannot use `openspec-change-gate` as `governor`/`next_owner` until Slice 2 updates both repos in lockstep.
2. **Managed-rule version lock & scoped sync fail-closed (exhaustive `scripts/` grep verified)**:
   - Exhaustive grep of `scripts/` for `(6, 7)`, `== 7`, `version=7`, `version = 7`, `v7` confirmed every site:
     - `scripts/validate_cross_cli_sync.py:47` (`MANAGED_RULE_INVARIANT_COUNT`), `:498,501` (`validate_managed_rule_semantics`), `:6145` (`_parse_scoped_selection`), `:6468` (`_verify_scoped_plan`);
     - `scripts/validate_core_gates.py:759-769,1126` (`validate_ccg_v7_governance`).
   - **Mitigation**: Bump `managed_rules.version` to **`8`** (`CCG v8`), keep `v6` and `v7` tables and synthetic tests intact, add `V8_MANAGED_RULE_BODIES` + `V8_NATIVE_CONSUMPTION_BODIES`, widen scoped plan version check to `in (6, 7, 8)`, update `validate_ccg_v7_governance` → `validate_ccg_v8_governance`, and fail closed (`ValueError`) on `version >= 9`.
3. **Dual-skill trigger collision on 3-target sync (`codex` / `pi` / `grok-cli`)**:
   - `scripts/validate_cross_cli_sync.py:6710` creates all 25 portable files under `<target_skills_root>/openspec-change-gate/` when `pre_state.kind == "absent"`, but does NOT delete the old `<target_skills_root>/openspec-superpower-change/` directory.
   - **Mitigation**: Immediately after transactional `apply` succeeds for `openspec-change-gate`, reversibly quarantine `<target_skills_root>/openspec-superpower-change/` into `$BACKUP_DIR/quarantined-legacy-skill/<target>/` before `verify-all`, `grok inspect --json`, old-name residue scan, and dangling-symlink audit.
4. **Host `sync_user_global.py` split-brain & dangling symlinks (`/Users/elvis/.codex/scripts/sync_user_global.py:19-20, 31-35` & exhaustive host symlink scan)**:
   - Exhaustive `find -type l` scan across `~/.codex`, `~/.codex-account-a`, `~/.claude`, `~/.agents`, `~/.pi`, `~/.grok`, `~/.gemini` found `13` symlinks referencing `openspec-superpower-change`: `1` in `~/.claude/skills/openspec-superpower-change -> /Users/elvis/.codex/skills/openspec-superpower-change`, and `12` inside `~/.gemini/` (owned by Slice 2 `agy-harness`, unaffected while local repo path stays unchanged); `0` in `~/.codex-account-a/skills` or `~/.agents/skills`.
   - **Mitigation**: Atomically upgrade `~/.codex-account-a/AGENTS.md` to `CCG v8` (`0o644`, zero outside-byte diff), replace `~/.claude/skills/openspec-superpower-change` with `~/.claude/skills/openspec-change-gate -> /Users/elvis/.codex/skills/openspec-change-gate`, update `sync_user_global.py` (`version=8` + `"openspec-change-gate"` in `EXCLUDED_SKILLS`), and run an automated dangling-symlink scan across all non-AGY roots plus `sync_user_global.py --check`.
5. **Stale SkillsMP adapter / Codex plugin residue & Git-free rollback**:
   - `scripts/build_skillsmp_adapter.py` writes only `skills/<SKILL_NAME>/SKILL.md` and does NOT delete `skills/openspec-superpower-change/`; `scripts/build_codex_plugin.py:219-220` replaces `distribution/codex-plugin/` via `rmtree`.
   - **Mitigation**: Explicitly delete `skills/openspec-superpower-change/` as a separate step before/after running `build_skillsmp_adapter.py .`, assert absence in Stage 1, and snapshot entire `skills/` + `distribution/codex-plugin/` plus `created_paths.json` into a non-volatile `0o700` backup for pure file-level (zero-Git) rollback.
6. **Documented Slice 1 → Slice 2 AGY live-symlink transition window (`agy-harness/scripts/check_harness.py:38, 448`)**:
   - Local `~/.gemini/harness/skills/openspec-superpower-change/SKILL.md` is a live symlink directly to this repository's `SKILL.md`, so `check_harness.py:448` will intentionally report a frontmatter-name mismatch (`expected 'openspec-superpower-change', got 'openspec-change-gate'`) during the Slice 1 → Slice 2 gap until Slice 2 migrates `agy-harness` (`install.py`, `check_harness.py`, `harness-guard.py`) and re-mounts under `openspec-change-gate`.

---

## Anchor 1: Exact Allowed & Forbidden File Scope (`S18` · Slice 1)

### Pre-Edit Exhaustive 25-Portable-File Old-Name Scan (Zero Allowed/Forbidden Contradiction)
Scanned all 25 portable files declared in `references/cross-cli-portable-manifest.json` for `openspec-superpower-change`:
- **Updated in Slice 1 (`7` files, `9` lines)**: `SKILL.md` (`[2]`), `references/autoloop-req-acceptance.md` (`[5, 9]`), `references/openspec-decision-rule.md` (`[40]`), `references/self-evolution-rule.md` (`[3]`), `references/shared-global-governance.md` (`[56]`), `scripts/gov_runner.py` (`[2]`), `scripts/validate_core_gates.py` (`[605]`).
- **Closed post-Slice-1 backward-compat allowlist (`2` files, `8` lines)**: `scripts/legacy_handoff_validator.py` (`[68, 70, 80, 161, 163, 1818]`, frozen schema-4/5/6 core) and `scripts/validate_cross_cli_sync.py` (`[107, 157]`, frozen `V6`/`V7` backward-compat body constants).
- **Verified `0` hits across all remaining `16` portable files** (including every Forbidden file: `templates/*.md`, `scripts/{autoloop_ctl,check_commit_text,pre_mr_review,risk_classifier,next_action}.py`, `scripts/pi_readonly_*`, `references/{autoloop-review-hunt,completion-and-evidence,cross-cli-sync,proposal-workflow}.md`).

### Allowed In-Repo Files (strictly after explicit approval `已批准 rename-to-openspec-change-gate`)
- Portable governed prose & manifest:
  1. `SKILL.md` (`name: openspec-change-gate`, `# OpenSpec Change Gate (v2.0)`, `CCG v8` table label)
  2. `references/shared-global-governance.md` (`CCG v7 → v8`, exact frozen `CCG-014` in §2.1)
  3. `references/cross-cli-portable-manifest.json` (`skills[0].name: "openspec-change-gate"`, `managed_rules.version: 8`, retaining `source_alias: "openspec"` and all 25 file entries)
  4. `references/openspec-decision-rule.md` (`L40`: `openspec-change-gate`)
  5. `references/autoloop-req-acceptance.md` (`L5, L9`: `openspec-change-gate`)
  6. `references/self-evolution-rule.md` (`L3`: `openspec-change-gate`)
  7. `references/cross-cli-sync.md` (`L22`: `{6, 7, 8}`)
- Validators, distribution builders, generated outputs, docs & tests:
  - `scripts/validate_core_gates.py` (`L605` manifest name `"openspec-change-gate"`, frontmatter `name == "openspec-change-gate"` check, `validate_ccg_v7_governance` → `validate_ccg_v8_governance` (`version=8`); must remain `<= 1,200` L)
  - `scripts/validate_cross_cli_sync.py` (`MANAGED_RULE_INVARIANT_COUNT[8] = 16`, `V8_MANAGED_RULE_BODIES`, `V8_NATIVE_CONSUMPTION_BODIES`, `validate_managed_rule_semantics` `version == 8` branch + fail-closed `version >= 9`, scoped selection `in (6, 7, 8)` at `L6145` & `L6468`)
  - `scripts/gov_runner.py` (`L2` header comment only — zero behavioral change)
  - `scripts/build_codex_plugin.py` (`SKILL_NAME`, `REPOSITORY_URL`, `PROVENANCE_README`, `author.name`, `interface.displayName`, `interface.developerName`)
  - `scripts/build_skillsmp_adapter.py` (`SKILL_NAME = "openspec-change-gate"`)
  - `scripts/validate_distribution.py` (`L151` canonical repo URL `git+https://github.com/codebyelvis/openspec-change-gate.git`)
  - `package.json` (`name`, `keywords`, `homepage`, `repository.url`, `bugs.url`)
  - Delete `skills/openspec-superpower-change/` (separate explicit step); generate `skills/openspec-change-gate/SKILL.md` and rebuild `distribution/codex-plugin/`
  - `AGENTS.md`, `README.md`, `README_cn.md`, `docs/{architecture,workflow,distribution}.md`, `CHANGELOG.md`, `docs/iteration/{BACKLOG,CURRENT,LOG}.md`, `docs/review/*-S18-*`
  - `tests/test_workflow_rules.py`, `tests/test_cross_cli_sync.py`, `tests/test_distribution.py`, `tests/test_autoloop_intent_scope_gates.py`, `tests/run_v2_frontier_forward_tests.py`
  - `openspec/changes/rename-to-openspec-change-gate/**`

### Allowed Coordinated Out-of-Repo Files (strictly post-Implementation-Review PASS, backed up in `~/.codex/self-evolution-backups/s18-rename-openspec-change-gate-<ts>/`)
- `codex`, `pi`, `grok-cli` runtime skill directories (`openspec-change-gate/` created via `validate_cross_cli_sync.py apply`) and managed global rule blocks (`~/.codex/AGENTS.md`, `~/.pi/agent/APPEND_SYSTEM.md`, `~/.grok/AGENTS.md` upgraded `CCG v7 → v8`)
- Reversible quarantine of legacy `<target>/skills/openspec-superpower-change/` (`codex`, `pi`, `grok-cli`) into `$BACKUP_DIR/quarantined-legacy-skill/<target>/`
- `~/.codex-account-a/AGENTS.md` (atomic `install_managed_block` `version=7 → 8`, preserving `0o644` and outside bytes)
- `~/.claude/skills/openspec-change-gate -> /Users/elvis/.codex/skills/openspec-change-gate` (replacing old symlink backed up to `$BACKUP_DIR/claude-old-symlink.txt`)
- `/Users/elvis/.codex/scripts/sync_user_global.py` (`L19-20` `version=8`; `L31-35` `EXCLUDED_SKILLS` updated to `"openspec-change-gate"`)

### Forbidden Scope (`S18` Slice 1 Hard Non-Goals)
- `scripts/legacy_handoff_validator.py` (frozen `75,245` B companion parity), `scripts/autoloop_ctl.py`, `scripts/pre_mr_review.py`, `scripts/risk_classifier.py`, `scripts/check_commit_text.py`, `scripts/next_action.py`, `scripts/pi_readonly_guard.ts`, `scripts/pi_readonly_system_prompt.txt`, `templates/*.md`, `references/{autoloop-review-hunt,completion-and-evidence,proposal-workflow}.md`
- `docs/legacy-v1/**`, `openspec/changes/archive/**`, `tests/test_{next_action,external_grok_control_plane,gov_runner_git_capture,pre_mr_review,risk_classifier,autoloop_driver_routing}.py`
- Slice 2 repositories & local plugins (`agy-harness`, `codex-brief-antigravity-review`, `backend-architecture-review`, `~/.gemini/config/plugins/agent-asset-hub`, `~/.gemini/GEMINI.md`, `~/.gemini/harness/**`)
- External/irreversible actions: local directory `mv`, GitHub repository rename, `npm publish` / `npm deprecate`, and any Git write command (`git add/commit/push/checkout/reset/clean`)

---

## Anchor 2: Target Interfaces, Frozen `CCG v8` Contract & Consumer Symmetry Inventory

### 2.1 Frozen Verbatim `CCG v8` Contract (`references/shared-global-governance.md`, `CCG-001..CCG-016`)

`MANAGED_RULE_INVARIANT_COUNT[8] = 16`. **Fifteen clauses (`CCG-001..CCG-013`, `CCG-015`, `CCG-016`) remain byte-identical to `CCG v7`**. Only `CCG-014` changes, frozen verbatim:

```markdown
- [CCG-014] Governed state-changing, Git-mutating, or whole-task-completion
  work enters `openspec-change-gate` through explicit entry triggers and
  1-line Three-Track Gate 0 classification (`Track 1` / `Track 2` / `Track 3`)
  before any workflow method proceeds. Generic create/modify wording alone does
  not activate a sub-skill; user-explicit method wording grants no independent
  workflow, business, Git, or completion authority; inability to classify or load
  the required contract is `BLOCKED`. Ordinary questions and standalone read-only
  advisory review remain in Track 1 with zero ceremony and do not silently
  persist advisory files merely because native defaults request planning or saved
  reports; explicitly requested file persistence returns to Router classification
  before writing.
```

Semantic validation in `scripts/validate_cross_cli_sync.py:validate_managed_rule_semantics(canonical_body, *, version)`:
- `version < 6`: passthrough `True`.
- `version == 6`: unchanged `V6_MANAGED_RULE_BODIES` + `V6_NATIVE_CONSUMPTION_BODIES`.
- `version == 7`: unchanged `V7_MANAGED_RULE_BODIES` + `V7_NATIVE_CONSUMPTION_BODIES`.
- `version == 8`: `V8_MANAGED_RULE_BODIES = V7_MANAGED_RULE_BODIES`, `V8_NATIVE_CONSUMPTION_BODIES = {"CCG-004": V7_NATIVE_CONSUMPTION_BODIES["CCG-004"], "CCG-014": <exact text above>}` parsed exclusively through `_markdown_visible_content`.
- `version >= 9`: `raise ValueError(f"unsupported managed-rule semantics version: {version}")`.
- *(OpenSpec hygiene note)*: `specs/skill-workflow-governance-v2/spec.md` retains the pre-existing `MODIFIED` scenario titles (`CCG v7 separates...`, `Synced runtime roots pass clean 9-file parity...`, `Coordinated CCG v7 rollout...`) solely because `openspec validate --strict` forbids dropping existing scenario titles in `MODIFIED` blocks, and adds dedicated `CCG v8` scenarios alongside them (`CCG v8 binds canonical explicit entry...` and `Coordinated CCG v8 rename rollout...`).

### 2.2 Upstream / Downstream Consumer Symmetry Inventory

| Consumer Surface | Exact Path / Line | Slice 1 Disposition | Slice 2 / External Follow-up |
| --- | --- | --- | --- |
| Primary Skill & Manifest | `SKILL.md`, `references/*.md`, `references/cross-cli-portable-manifest.json` | Migrated to `openspec-change-gate` + `CCG v8` (`source_alias: "openspec"` preserved) | None |
| Core & Sync Validators | `scripts/validate_core_gates.py:605,759-769,1126`, `scripts/validate_cross_cli_sync.py:47,498,501,6145,6468` | Updated to `openspec-change-gate` + `CCG v8` (`v6`/`v7` preserved, `>=9` fail-closed; `validate_core_gates.py <= 1,200` L) | None |
| Distribution & Adapters | `package.json`, `scripts/{build_codex_plugin,build_skillsmp_adapter,validate_distribution}.py`, `distribution/codex-plugin/`, `skills/openspec-change-gate/` | Migrated & rebuilt; old `skills/openspec-superpower-change/` deleted separately; `npm pack --dry-run` verified (do not claim public URLs live before release) | User-confirmed GitHub rename + `npm publish openspec-change-gate` + `npm deprecate openspec-superpower-change` |
| Frozen Legacy Handoff Core | `scripts/legacy_handoff_validator.py:68-163` | **Untouched** (`75,245` B byte-identical with `codex-brief-antigravity-review/scripts/validate_templates.py`; old schema-4/5/6 audits stay green; debt logged in `BACKLOG.md`) | Slice 2 lockstep dual-enum addition in both repos |
| Synced CLI Runtimes (`codex`, `pi`, `grok-cli`) | `~/.codex/skills/`, `~/.pi/agent/skills/`, `~/.grok/skills/`, `AGENTS.md`/`APPEND_SYSTEM.md` | Transactional 25-file sync to `openspec-change-gate/` + `CCG v8` + reversible quarantine of old `openspec-superpower-change/` | None |
| Host Global Parity & Claude | `~/.codex-account-a/AGENTS.md`, `~/.claude/skills/`, `/Users/elvis/.codex/scripts/sync_user_global.py:19-20,31-35` | Upgraded to `CCG v8`, `EXCLUDED_SKILLS` updated, `~/.claude/skills/openspec-change-gate` repointed; dangling-symlink scan + `sync_user_global.py --check` exit `0` | None |
| `agy-harness` & AGY Local Mount | `/Users/elvis/file/develop/opensource/agy-harness/{scripts/install.py,scripts/check_harness.py,hooks/harness-guard.py,skills/autoloop/SKILL.md,templates/GEMINI.md}` | Audited `not-applicable` deferral (`resume_condition: Slice 2 agy-harness migration`); local repo folder stays at old path so 6 `/autoloop` symlinks stay live (`check_harness.py:448` transient frontmatter mismatch documented & accepted) | Slice 2 migrates `agy-harness`, re-runs `install.py --openspec-repo`, clears `check_harness.py:448`, closes `CCG-007` 4-runtime gate |
| `codex-brief-antigravity-review` & `agent-asset-hub` | Companion repo + `~/.gemini/config/plugins/agent-asset-hub/hub/models.py:37` | Out of Slice 1 scope (read-only parity preserved) | Slice 2 updates references & protected-skill allowlist |
| GitHub Remote & Local Workspace Dir | `github.com/codebyelvis/openspec-superpower-change` & `/Users/elvis/file/develop/opensource/openspec-superpower-change` | Untouched during Slice 1 | Post-verify user-confirmed GitHub rename → `git remote set-url` → `mv` dir → Slice 2 re-link |

### 2.3 S12 Dual-Model Forward Eval (`tests/run_v2_frontier_forward_tests.py --slice S18`)

- Add `"S18"` to `--slice` choices in `tests/run_v2_frontier_forward_tests.py` (which already supports `--slice`/`--models`/`--write-evidence-dir` at `L535-542`) and update `write_evidence_markdown` `change_id` mapping (`L489-493`) so `S18` maps to `rename-to-openspec-change-gate`, writing non-clobbering evidence `docs/review/<YYYY-MM-DD>-S18-eval-agy-{tag}.md`.
- Update `S18` prompt/scenario references to `openspec-change-gate` and `CCG v8` across all 12 scenarios (`s1..s12`, preserving `fast-path`, `strict-safety`, and `adversarial` coverage), run across 2 distinct model families (`gemini-4-neon-xhigh` and `claude-sonnet-5-5-high` / `claude-opus-5-5-high` per available quota), and persist `record_kind: sim-multi-model-eval` (`coverage_status: dual-covered`) in `docs/iteration/BACKLOG.md`.

---

## Anchor 3: Cohesive Execution Batch & Vertical Small-MR Split Roadmap

- **Vertical Roadmap & `CCG-007` Reporting Discipline**:
  - **Slice 1 (this OpenSpec `rename-to-openspec-change-gate`, active)**: Primary repo full rename (`CCG v8`, distribution rebuild, dual-parser & full unittest, S12 dual-model eval) + coordinated `codex`/`pi`/`grok-cli`/`codex-account-a`/`~/.claude`/`sync_user_global.py` migration. Completion claim is explicitly scoped to **"Slice 1 complete; full 4-runtime portable rename completes after Slice 2 (`antigravity-cli`) lands"**.
  - **Slice 2 (separate follow-up after Slice 1 archive)**: `agy-harness` (`install.py`, `check_harness.py`, `harness-guard.py`, `autoloop/SKILL.md`, `templates/GEMINI.md`, `docs/rules-reference.md`, tests) → `codex-brief-antigravity-review` → local `agent-asset-hub` plugin → clean up retained Slice 1 backup after Slice 2 passes.
  - **External Release Step (explicit user confirmation after Slice 1 & 2 verification)**: GitHub repo rename → `git remote set-url` → local directory `mv` + `agy-harness/scripts/install.py --openspec-repo` re-link → `npm publish` (`openspec-change-gate`) + `npm deprecate openspec-superpower-change` → authorized `git push`.
- **Slice 1 Single Cohesive Batch (strictly post-`已批准 rename-to-openspec-change-gate`)**:
  1. Create non-volatile `0o700` backup at `BACKUP_DIR="$HOME/.codex/self-evolution-backups/s18-rename-openspec-change-gate-$(date +%Y%m%dT%H%M%S)"` storing exact pre-edit snapshots of all modified repo files, the **entire `skills/` and `distribution/codex-plugin/` directories**, baseline dangling-symlink snapshot, empty `created_paths.json` (append-before-create for every newly created repo & host path), 3-target runtime dirs/rules, `~/.codex-account-a/AGENTS.md`, `~/.claude/skills/openspec-superpower-change` target, and `/Users/elvis/.codex/scripts/sync_user_global.py`.
  2. Apply all in-repo edits atomically, explicitly remove `skills/openspec-superpower-change/`, generate `skills/openspec-change-gate/SKILL.md` (`build_skillsmp_adapter.py .`), and rebuild `distribution/codex-plugin/` (`build_codex_plugin.py .`).
  3. Run Anchor 4 Stage 1 & Stage 2 checks (incl. automated 25-file old-name residue scan) and Stage 3 S12 dual-model forward eval (`--slice S18` + `BACKLOG.md` `sim-multi-model-eval` + Slice 2 deferral & legacy-handoff debt notes).
  4. Obtain independent read-only Implementation Review `PASS` via `agy-readonly-review`.
  5. Execute Anchor 4 Stage 3 coordinated host rollout: schema-v2 3-target `plan`/`apply` with explicit exclusion metadata (`--select-managed-rule`, all 25 `--select-file openspec-change-gate:<path>`, `--exclude-target antigravity-cli`, `--exclude-reason`, `--exclude-evidence`, `--exclude-resume`) → quarantine legacy `<target>/skills/openspec-superpower-change/` into `$BACKUP_DIR/quarantined-legacy-skill/<target>/` → upgrade `~/.codex-account-a/AGENTS.md` (`CCG v8`), repoint `~/.claude/skills/openspec-change-gate`, update `sync_user_global.py` → pass `verify-all`, per-target dual-parser `validate_core_gates.py`, per-target old-name residue scan, host dangling-symlink scan, and `sync_user_global.py --check`.
  6. Obtain independent read-only Final Review `PASS`, run `openspec archive rename-to-openspec-change-gate --yes` + `openspec validate --specs --strict`, **retain `$BACKUP_DIR` until Slice 2 verification passes**, and report Slice 1 completion honestly (no unauthorized Git/GitHub/npm/`mv` mutations).

---

## Anchor 4: Exact Verification Commands & Three-Stage Assertions

```bash
# Stage 1 — Seam & Baseline Conservation: syntax, skill schema, dual-parser core gates, anti-bloat budgets, old-name residue allowlist, OpenSpec & distribution
/usr/bin/python3 -m py_compile scripts/*.py
/opt/anaconda3/bin/python3 "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py" .
PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3 scripts/validate_core_gates.py .
PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 scripts/validate_core_gates.py .
PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3 distribution/codex-plugin/skills/openspec-change-gate/scripts/validate_core_gates.py distribution/codex-plugin/skills/openspec-change-gate
PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3 scripts/validate_distribution.py .
openspec validate rename-to-openspec-change-gate --strict
python3 -c '
import json
from pathlib import Path
assert not Path("skills/openspec-superpower-change").exists()
assert Path("skills/openspec-change-gate/SKILL.md").read_bytes() == Path("SKILL.md").read_bytes()
assert len(Path("scripts/validate_core_gates.py").read_text().splitlines()) <= 1200
allow = {"scripts/legacy_handoff_validator.py", "scripts/validate_cross_cli_sync.py"}
m = json.loads(Path("references/cross-cli-portable-manifest.json").read_text())
entry = [s for s in m["skills"] if s["name"] == "openspec-change-gate"][0]
bad = [f["path"] for f in entry["files"] if f["path"] not in allow and "openspec-superpower-change" in Path(f["path"]).read_text("utf-8")]
assert not bad, f"unexpected old-name residue in portable files: {bad}"
sync_hits = Path("scripts/validate_cross_cli_sync.py").read_text("utf-8").count("openspec-superpower-change")
assert sync_hits == 2, f"expected exact 2 frozen V6/V7 hits in validate_cross_cli_sync.py, got {sync_hits}"
print("S18_SEAM_AND_RESIDUE_OK", len(entry["files"]), sync_hits)
'

# Stage 2 — Parameterized Adversarial & Regression Unit Tests (dual parser, untouched legacy/companion parity + new v8 sync & fail-closed v9 gates)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /opt/homebrew/bin/python3 -m unittest discover -s tests -v
PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 -m unittest discover -s tests -p "test_workflow_rules.py"
PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 -m unittest discover -s tests -p "test_distribution.py"
PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 -m unittest discover -s tests -p "test_cross_cli_sync.py"

# Stage 3 — Real-Chain S12 Dual-Model Forward Eval + Coordinated 3-Target Sync, Residue & Dangling-Symlink Parity
PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3 tests/run_v2_frontier_forward_tests.py \
  --slice S18 \
  --models gemini-4-neon-xhigh claude-sonnet-5-5-high \
  --write-evidence-dir docs/review

# Coordinated 3-target sync (post-Implementation-Review PASS):
#   plan/apply with --select-managed-rule, all 25 --select-file openspec-change-gate:<path> entries, AND explicit exclusion metadata:
#     --exclude-target antigravity-cli
#     --exclude-reason "explicitly excluded: AGY Harness symlink mount deferred to Slice 2"
#     --exclude-evidence "agy-harness live symlink verified; Slice 2 updates AGY mount and check_harness"
#     --exclude-resume "re-mount under openspec-change-gate via agy-harness Slice 2"
#   then quarantine legacy <target>/skills/openspec-superpower-change/, upgrade codex-account-a + ~/.claude/skills/openspec-change-gate + sync_user_global.py
PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3 scripts/validate_cross_cli_sync.py verify-all \
  --plan "$SYNC_DIR/plan.json" \
  --transaction-root "$SYNC_DIR/receipts"

for target_root in \
  "$HOME/.codex/skills/openspec-change-gate" \
  "$HOME/.pi/agent/skills/openspec-change-gate" \
  "$HOME/.grok/skills/openspec-change-gate"; do
  test ! -e "$(dirname "$target_root")/openspec-superpower-change"
  PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3 "$target_root/scripts/validate_core_gates.py" "$target_root"
  PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 "$target_root/scripts/validate_core_gates.py" "$target_root"
  python3 -c '
import sys
from pathlib import Path
root = Path(sys.argv[1])
allow = {"scripts/legacy_handoff_validator.py", "scripts/validate_cross_cli_sync.py"}
bad = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.relative_to(root).as_posix() not in allow and "openspec-superpower-change" in p.read_text("utf-8", errors="ignore")]
assert not bad, f"runtime old-name residue in {root}: {bad}"
sync_hits = (root / "scripts/validate_cross_cli_sync.py").read_text("utf-8").count("openspec-superpower-change")
assert sync_hits == 2, f"expected exact 2 frozen V6/V7 hits in {root}/scripts/validate_cross_cli_sync.py, got {sync_hits}"
print("RUNTIME_RESIDUE_OK", root, sync_hits)
' "$target_root"
done

# Host dangling-symlink (zero newly introduced vs pre-edit baseline) & global parity audit across non-AGY roots
python3 -c '
import json, sys
from pathlib import Path
baseline = set(json.loads(Path(sys.argv[1]).read_text("utf-8")))
roots = [Path.home() / p for p in (".codex/skills", ".codex-account-a/skills", ".claude/skills", ".agents/skills", ".pi/agent/skills", ".grok/skills")]
dangling = {str(e) for r in roots if r.is_dir() for e in r.iterdir() if e.is_symlink() and not e.exists()}
new_dangling = sorted(dangling - baseline)
assert not new_dangling, f"newly introduced dangling symlinks: {new_dangling}"
assert (Path.home() / ".claude/skills/openspec-change-gate").is_symlink()
assert not (Path.home() / ".claude/skills/openspec-superpower-change").exists()
print("HOST_SYMLINK_PARITY_OK", len(dangling))
' "$BACKUP_DIR/baseline-dangling-symlinks.json"
python3 /Users/elvis/.codex/scripts/sync_user_global.py --check
```

## Rollback Plan (Pure File-Level, Zero Git Write Operations)

Non-volatile `0o700` backup `$BACKUP_DIR` (`~/.codex/self-evolution-backups/s18-rename-openspec-change-gate-<ts>/`, outside every skill discovery root, retained until Slice 2 passes) stores:
1. Exact pre-edit copies of all modified repo files;
2. Full pre-edit directory snapshots of `skills/` and `distribution/codex-plugin/`;
3. `created_paths.json` enumerating every newly created repo & host path (`skills/openspec-change-gate/`, `distribution/codex-plugin/skills/openspec-change-gate/`, `~/.claude/skills/openspec-change-gate`, etc.);
4. Quarantined legacy `codex`/`pi`/`grok-cli` `openspec-superpower-change/` dirs, `validate_cross_cli_sync.py` transaction receipts & pre-sync rule blocks, `~/.codex-account-a/AGENTS.md`, `~/.claude/skills/openspec-superpower-change` symlink target, and `/Users/elvis/.codex/scripts/sync_user_global.py`.

Rollback executes in strict reverse order using **pure file-level restore (never `git checkout` or any Git write command)**:
1. Restore `/Users/elvis/.codex/scripts/sync_user_global.py` and `~/.codex-account-a/AGENTS.md` from `$BACKUP_DIR`;
2. Remove newly created `~/.claude/skills/openspec-change-gate` symlink first, then recreate `~/.claude/skills/openspec-superpower-change` from `$BACKUP_DIR/claude-old-symlink.txt`;
3. Restore `codex`/`pi`/`grok-cli` managed rule blocks via `validate_cross_cli_sync.py` transaction receipts, remove newly synced `<target>/skills/openspec-change-gate/` dirs, and move quarantined `openspec-superpower-change/` dirs back;
4. Delete every repo path recorded in `created_paths.json`, restore entire `skills/` and `distribution/codex-plugin/` snapshots plus all backed-up repo files from `$BACKUP_DIR`;
5. Verify zero dangling symlinks and confirm `sync_user_global.py --check` exits `0` at clean `CCG v7`.
