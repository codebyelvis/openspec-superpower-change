# skill-workflow-governance-v2 Specification

## Purpose
Define the frontier-model v2.0 project change gate for `openspec-superpower-change`: Three-Track Routing (`Track 1` Read-Only, `Track 2` Direct Change + `/autoloop`, `Track 3` Major OpenSpec Gate) with full OpenSpec boundary preservation and `CCG v6` compatibility, bidirectional exact-token `INVARIANT_ANCHORS` + unconditional `LEGACY_V1_INVENTORY` enforcement, root-self-contained Anti-Bloat size budgets, S12 dual-model classifier forward evaluation, and clean runtime stale-file quarantine.

## Requirements

### Requirement: Frontier three-track routing with full OpenSpec boundary preservation and CCG v8 alignment

`openspec-change-gate` v2.0 (renamed from `openspec-superpower-change`) SHALL
organize governed work into three minimal tracks inside `SKILL.md` (`<= 120`
lines, `<= 6,500` UTF-8 bytes, frontmatter `name: openspec-change-gate`,
heading `# OpenSpec Change Gate (v2.0)`) aligned natively with **`CCG v8`**
(`references/shared-global-governance.md`, `managed_rules.version = 8`,
retaining `CCG-001..CCG-016` with zero temporary `direct-change-rule.md` bridge
stub):

1. **Track 1 (Read-Only)**: Q&A, diagnosis, and standalone read-only review
   SHALL remain strictly mutation-free with zero workflow ceremony and SHALL
   never silently persist standalone advisory files to disk without Router
   classification (`CCG-014`).
2. **Track 2 (Everyday Direct Change & Local Restoration)**: localized internal
   bugfixes restoring intended behavior, low-impact config tweaks without
   protected effects, typo/comment/formatting edits, non-contractual docs, and
   existing-behavior tests SHALL proceed directly to root-cause implementation,
   proportional regression testing, and `/autoloop` mechanical verification
   plus independent read-only review (`references/autoloop-req-acceptance.md`,
   including an explicit non-AGY copyable Review Prompt fallback sentence, and
   `references/autoloop-review-hunt.md`), governed directly by `SKILL.md`
   Track 2 and `CCG-004` (with `references/direct-change-rule.md` retired to
   `docs/legacy-v1/references/direct-change-rule.md`).
3. **Track 3 (Major / Contract / Architecture / Workflow Gate)**: all changes
   covered by `references/openspec-decision-rule.md` — including **new
   functionality**, architecture/pattern changes, behavior-changing performance
   work, security/permission model changes, user- or operator-visible behavior
   or migrations, API/schema/data lifecycle changes, broad refactors, agent
   runtime control flow / routing / tool exposure / cache strategy changes, and
   skill workflow governance changes — SHALL align via a single-page
   Four-Hard-Anchor OpenSpec contract (`references/proposal-workflow.md`), stop
   for explicit user approval before mutating production or governed code,
   execute in a `Single Cohesive Batch` by default, and close with fresh
   verification, independent read-only Final Review PASS, and OpenSpec archive.

Under `CCG v8`, `references/shared-global-governance.md`, `SKILL.md`, and
`references/completion-and-evidence.md` SHALL keep `CCG-001..CCG-013`,
`CCG-015`, and `CCG-016` byte-identical to `CCG v7` and update `CCG-014` so
governed entry targets `` `openspec-change-gate` ``:
- `CCG-014`: explicit entry into `openspec-change-gate` and 1-line Track classification satisfy Gate 0 without broad Superpowers `$superpowers:*` meta-entry prose, while preserving refusal of silent native-default file persistence;
- `CCG-004`: Track 2 (direct root-cause fix + regression + `/autoloop` / focused review outside `references/openspec-decision-rule.md`) and Track 3 (Four-Hard-Anchor Proposal Review → Implement → Verify → independent read-only Review) govern all changes;
- `CCG-001`: cross-CLI external Handoff canonical authority remains strictly bound to the Codex `control-plane` (`control-plane-high`) owner, while single-session local runs execute Track 1/2/3 verification and independent read-only Review gates locally without self-authorizing cross-CLI handoffs or bypassing protected boundaries;
- `CCG-007`, `CCG-011`, `CCG-012`, `CCG-015`: portable sync honors audited `not-applicable` exclusions and independent Final Review, and `references/completion-and-evidence.md` defines `Confirmation Lease`, `Learning Candidate Pipeline`, and `Project Learning Closeout`.

#### Scenario: Track 1 read-only task performs zero file mutations

- **WHEN** the user requests a technical explanation, read-only diagnosis, or standalone diff review
- **THEN** the agent SHALL remain read-only with zero file edits and SHALL NOT emit Gate 0 eight-field forms or workflow plans

#### Scenario: Track 2 localized restoration runs lean direct fix plus autoloop with non-AGY fallback

- **WHEN** the user requests a localized internal bugfix restoring intended behavior outside `openspec-decision-rule.md` protected boundaries
- **THEN** the agent SHALL proceed directly to root-cause fix, regression test, and `/autoloop` governed verification plus independent read-only review (or emit a copyable Review Prompt fallback per `references/autoloop-req-acceptance.md` when `agy-readonly-review` is unavailable)
- **AND** SHALL align natively with `CCG-004` v8 in `SKILL.md` without requiring retired `references/direct-change-rule.md`, standalone Plans, Preflight JSONs, or 12-part evidence templates

#### Scenario: Track 3 Major change enforces complete OpenSpec boundary before editing

- **WHEN** a request introduces new functionality, changes public/operator-visible behavior, modifies APIs/schemas/permissions/runtime control flow, or alters skill workflow governance
- **THEN** the agent SHALL produce a single-page Four-Hard-Anchor OpenSpec proposal (satisfying `CCG-004` v8 Proposal Review) and stop for explicit user approval before modifying governed or production files

#### Scenario: CCG v7 separates single-session local completion from cross-CLI Codex Handoff ownership

- **WHEN** a single-session local runtime executes an authorized Track 2 or Track 3 change vs a cross-CLI schema-6 external Handoff
- **THEN** single-session local runs MAY verify and close locally with fresh verification and independent read-only Review PASS while never waiving Git, production, or OpenSpec redlines
- **AND** cross-CLI external Handoff canonical transitions and completion SHALL remain strictly owned by the bound Codex `control-plane` instance under `CCG-001` (preserved unchanged in `CCG v8`)

#### Scenario: CCG v8 binds canonical explicit entry to openspec-change-gate

- **WHEN** `SKILL.md`, `references/cross-cli-portable-manifest.json`, and `references/shared-global-governance.md` (`managed_rules.version = 8`) are loaded
- **THEN** canonical entry SHALL identify `openspec-change-gate` in `SKILL.md` frontmatter and `CCG-014` with zero external `obra/superpowers` dependency

### Requirement: Exact-token positive invariant anchor checks and unconditional legacy-archive provenance enforcement

`scripts/validate_core_gates.py` SHALL enforce bidirectional mechanical defense
against silent deletion or weakening of all **12 non-retirable invariants**
(`NON_RETIRABLE_INVARIANTS`), enforce canonical `SKILL.md` frontmatter `name == "openspec-change-gate"` and manifest entry `"openspec-change-gate"`, validate `CCG v8` semantics via
`validate_ccg_v8_governance` (`scripts/validate_cross_cli_sync.py` `version=8`),
and scan all active portable Markdown surfaces (`SKILL.md`, `references/*.md`,
and `templates/*.md`) via `validate_reference_links` so zero concrete relative
links to retired or missing files can survive anywhere in the active skill tree.

`scripts/validate_core_gates.py` SHALL freeze `LEGACY_V1_REFERENCES` (**20**
relocated references including `direct-change-rule.md`) and `LEGACY_V1_TEMPLATES`
(`3` templates), blocking both current and historically portable files from
using `non-portable-doc-relocation` and verifying `destination_path` regular-file
existence at the repository source root. On every root (repository, plugin, or
runtime), `validate_legacy_archive_provenance(root)` SHALL fail closed if any
`LEGACY_V1_REFERENCES` file appears under `root / "references"` or any
`LEGACY_V1_TEMPLATES` file appears under `root / "templates"`. Unconditionally at
the repository source root, it SHALL verify exact set equality of
`docs/legacy-v1/references/*.md` (`20` files) and `docs/legacy-v1/templates/*.md`
(`3` files) plus a validated `references/<name>#file` `sim-retirement` tombstone
in `docs/iteration/BACKLOG.md` for every file in `LEGACY_V1_REFERENCES`.

`NON_RETIRABLE_SLUG_TOKENS = ("non-negotiables", "ccg-", "validator-locked")`
SHALL remain enforced alongside `NON_RETIRABLE_INVARIANTS` and
`NON_RETIRABLE_SECTIONS`. The fixed one-round repository push lease (`固定迭代口令`)
SHALL remain anchored canonically at `references/self-evolution-rule.md#iteration-authorization`
and verified by `validate_skill_iteration_entry` across `SKILL.md`, `AGENTS.md`
(when present at repo root), and `references/self-evolution-rule.md`.

The frozen shared Handoff/Evidence/Lease validator core (`START = ...` through
`_validate_legacy_transition`, exact `75,245` B) and cold-path CLI branches
(`--legacy-inventory-root`, `--resume-status`, `--status`) SHALL remain hosted
in `scripts/legacy_handoff_validator.py` (untouched in Slice 1, preserving 100%
byte-identical parity with `codex-brief-antigravity-review/scripts/validate_templates.py`
and historical schema-4/5/6 audit compatibility), re-exported in full by
`scripts/validate_core_gates.py`.

#### Scenario: Silently deleting or commenting out a protected invariant fails closed

- **WHEN** an edit removes required visible tokens for `platform-permission-not-business-auth`, `self-evolution-backup-before-edit`, or `independent-readonly-review` (or hides them inside an HTML comment) without adding any `BACKLOG.md` record
- **THEN** `validate_core_gates.py` SHALL fail closed via `validate_invariant_anchors`

#### Scenario: Deleting docs/legacy-v1 or omitting a tombstone fails closed unconditionally at repo root

- **WHEN** `docs/legacy-v1/` is deleted or mismatched, `references/direct-change-rule.md` reappears in an active root, or any of the 20 `LEGACY_V1_REFERENCES` lacks a validated `references/<name>#file` `sim-retirement` tombstone in `docs/iteration/BACKLOG.md`
- **THEN** `validate_core_gates.py` SHALL fail closed via `validate_legacy_archive_provenance`

#### Scenario: Iteration push-lease anchor validates at its consolidated location

- **WHEN** `SKILL.md`, `AGENTS.md`, and `references/self-evolution-rule.md#iteration-authorization` declare the one-round repo-only push lease
- **THEN** `validate_skill_iteration_entry` SHALL pass and reject any missing Major-approval or force-push prohibition

#### Scenario: Broken relative link in active SKILL.md, references, or templates fails closed

- **WHEN** `SKILL.md`, any active `references/*.md`, or any active `templates/*.md` contains a concrete relative link to a missing or retired `references/` or `templates/` Markdown file
- **THEN** `validate_core_gates.py` SHALL fail closed via `validate_reference_links`

#### Scenario: Relocated shared Handoff core preserves companion byte parity and caller re-exports

- **WHEN** `scripts/legacy_handoff_validator.py` hosts the shared Handoff core between `START =` and `# END_SHARED_HANDOFF_CORE`
- **THEN** its byte slice SHALL match `codex-brief-antigravity-review/scripts/validate_templates.py` verbatim without modifying the companion repository
- **AND** `scripts/validate_core_gates.py` SHALL re-export every shared and cold-path symbol so `scripts/next_action.py` and existing schema-4/5/6/resume tests pass unchanged

### Requirement: Root-self-contained anti-bloat size budget, isolated classifier forward eval, and clean runtime quarantine

`scripts/validate_core_gates.py` SHALL enforce deterministic anti-bloat size
budgets directly on the validated skill root:

- `root / "SKILL.md"` SHALL NOT exceed `120` lines or `6,500` UTF-8 bytes;
- `root / "references"` SHALL contain at most **`8`** Markdown (`*.md`) files
  (`7` v2 core references + `1` `shared-global-governance.md` `CCG v8` SSOT)
  totaling at most **`1,000`** lines;
- At the repository source root, `scripts/validate_core_gates.py` SHALL NOT
  exceed **`1,200`** lines.

`scripts/validate_cross_cli_sync.py` SHALL support `managed_rules.version == 6`
and `managed_rules.version == 7` (preserving backward-compatible synthetic
v6/v7 tests) AND `managed_rules.version == 8` (four-target order, schema-v2
scoped plans for `version in (6, 7, 8)`, `v7 → v8` managed-block upgrade,
`v8 → v7` downgrade rejection, strict `V8_MANAGED_RULE_BODIES` /
`V8_NATIVE_CONSUMPTION_BODIES` semantic checks binding `CCG-014` to
`openspec-change-gate`, and fail-closed rejection on unsupported `version >= 9`).

Distribution metadata (`package.json`, `scripts/build_codex_plugin.py`,
`scripts/build_skillsmp_adapter.py`, `scripts/validate_distribution.py`),
`distribution/codex-plugin/skills/openspec-change-gate/`, and
`skills/openspec-change-gate/SKILL.md` SHALL bind canonically to
`openspec-change-gate` and `https://github.com/codebyelvis/openspec-change-gate`
with zero stale `skills/openspec-superpower-change/` residue.

Coordinated `S18` Slice 1 runtime rollout SHALL:
1. Run transactional 3-target sync (`codex`, `pi`, `grok-cli` with `--select-managed-rule`, all 25 portable `--select-file openspec-change-gate:<path>` entries, and `--exclude-target antigravity-cli` with explicit `--exclude-reason`/`--exclude-evidence`/`--exclude-resume`);
2. Reversibly quarantine legacy `<target>/skills/openspec-superpower-change/` directories from `codex`, `pi`, and `grok-cli` into non-volatile `$BACKUP_DIR/quarantined-legacy-skill/<target>/` (`~/.codex/self-evolution-backups/s18-rename-openspec-change-gate-<ts>/`) so zero dual-skill collision survives;
3. Atomically upgrade `~/.codex-account-a/AGENTS.md` from `CCG v7` to `CCG v8` (preserving `0o644` mode and zero outside-byte change), repoint `~/.claude/skills/openspec-change-gate` to `/Users/elvis/.codex/skills/openspec-change-gate` (removing the old dangling symlink), and update `/Users/elvis/.codex/scripts/sync_user_global.py` markers to `version=8` and `EXCLUDED_SKILLS` to `"openspec-change-gate"`;
4. Verify `validate_cross_cli_sync.py verify-all`, `codex-account-a` v8 parity, exact `8` references + `5` templates + dual-parser `validate_core_gates.py` exit `0` and old-name residue scan on every synced `<target>/skills/openspec-change-gate` root, zero `<target>/skills/openspec-superpower-change` residue, zero dangling symlinks across non-AGY skill roots, and `sync_user_global.py --check` exit `0`.

#### Scenario: Exceeding SKILL.md or references/*.md budget fails closed in source, plugin, and runtime roots

- **WHEN** `SKILL.md` exceeds `120` lines or `6,500` bytes, `references/*.md` exceeds `8` files or `1,000` total lines (or contains any `LEGACY_V1_REFERENCES` file including `direct-change-rule.md`) in the repository root, `distribution/codex-plugin/skills/openspec-change-gate`, or a synced runtime root, or repo `scripts/validate_core_gates.py` exceeds `1,200` lines
- **THEN** `scripts/validate_core_gates.py` SHALL fail closed with an explicit anti-bloat budget or legacy-contamination error

#### Scenario: Synced runtime roots pass clean 9-file parity and core-gate checks after stale-file quarantine

- **WHEN** `S18` syncs all 25 portable `openspec-change-gate` files to `codex`, `pi`, and `grok-cli` (`--exclude-target antigravity-cli` with explicit exclusion metadata) and quarantines legacy `openspec-superpower-change/` directories into `$BACKUP_DIR/quarantined-legacy-skill/<target>/`
- **THEN** every synced runtime root under `openspec-change-gate/` SHALL have exact `8` `references/*.md` files and `5` `templates/*.md` files, zero `LEGACY_V1_INVENTORY` files, zero sibling `openspec-superpower-change/` collision, zero unallowlisted old-name residue, and dual-parser `validate_core_gates.py` exit `0`
- **AND** `validate_distribution.py`, companion byte-identical core checks, host dangling-symlink audit, and `sync_user_global.py --check` SHALL all pass

#### Scenario: Coordinated CCG v7 rollout passes 3-target sync, quarantine, and sync_user_global parity

- **WHEN** `S14c` / `S18` preserves `CCG v7` backward-compatible validator parity alongside `CCG v8` upgrade support in `validate_cross_cli_sync.py`
- **THEN** synthetic `v7` fixtures and `v7 → v8` upgrade / `v8 → v7` downgrade rejection checks SHALL continue to pass
- **AND** `codex-brief-antigravity-review` and `~/.claude/CLAUDE.md` zero-`CROSS_CLI_GOVERNANCE` isolation SHALL remain untouched

#### Scenario: Coordinated CCG v8 rename rollout passes 3-target sync, legacy quarantine, residue, and symlink parity

- **WHEN** `S18` upgrades `codex`, `pi`, `grok-cli`, `~/.codex-account-a/AGENTS.md`, `~/.claude/skills/openspec-change-gate`, and `/Users/elvis/.codex/scripts/sync_user_global.py` from `CCG v7` to `CCG v8` and quarantines legacy `openspec-superpower-change/` runtime directories
- **THEN** all 3 synced runtime roots SHALL pass `validate_cross_cli_sync.py verify-all`, zero unallowlisted old-name residue, zero dangling symlinks across non-AGY roots, and `sync_user_global.py --check` exit `0`
- **AND** `codex-brief-antigravity-review` and `~/.claude/CLAUDE.md` zero-`CROSS_CLI_GOVERNANCE` isolation SHALL remain untouched
