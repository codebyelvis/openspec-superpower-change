# skill-workflow-governance-v2 Specification

## Purpose
Define the frontier-model v2.0 project change gate for `openspec-superpower-change`: Three-Track Routing (`Track 1` Read-Only, `Track 2` Direct Change + `/autoloop`, `Track 3` Major OpenSpec Gate) with full OpenSpec boundary preservation and `CCG v6` compatibility, bidirectional exact-token `INVARIANT_ANCHORS` + unconditional `LEGACY_V1_INVENTORY` enforcement, root-self-contained Anti-Bloat size budgets, S12 dual-model classifier forward evaluation, and clean runtime stale-file quarantine.

## Requirements

### Requirement: Frontier three-track routing with full OpenSpec boundary preservation and CCG v7 alignment

`openspec-superpower-change` v2.0 SHALL organize governed work into three
minimal tracks inside `SKILL.md` (`<= 120` lines, `<= 6,500` UTF-8 bytes)
aligned natively with **`CCG v7`** (`references/shared-global-governance.md`,
`managed_rules.version = 7`, retaining `CCG-001..CCG-016` with zero temporary
`direct-change-rule.md` bridge stub):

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

Under `CCG v7`, `references/shared-global-governance.md`, `SKILL.md`, and
`references/completion-and-evidence.md` SHALL enforce four clean v2.0 alignments:
- `CCG-014`: explicit entry and 1-line Track classification satisfy Gate 0 without broad Superpowers `$superpowers:*` meta-entry prose, while preserving refusal of silent native-default file persistence;
- `CCG-004`: Track 2 (direct root-cause fix + regression + `/autoloop` / focused review outside `references/openspec-decision-rule.md`) and Track 3 (Four-Hard-Anchor Proposal Review → Implement → Verify → independent read-only Review) replace the retired `references/direct-change-rule.md` bridge;
- `CCG-001`: cross-CLI external Handoff canonical authority remains strictly bound to the Codex `control-plane` (`control-plane-high`) owner, while single-session local runs execute Track 1/2/3 verification and independent read-only Review gates locally without self-authorizing cross-CLI handoffs or bypassing protected boundaries;
- `CCG-007`, `CCG-011`, `CCG-012`, `CCG-015`: portable sync honors audited `not-applicable` exclusions and independent Final Review, and `references/completion-and-evidence.md` defines `Confirmation Lease`, `Learning Candidate Pipeline`, and `Project Learning Closeout`.

#### Scenario: Track 1 read-only task performs zero file mutations

- **WHEN** the user requests a technical explanation, read-only diagnosis, or standalone diff review
- **THEN** the agent SHALL remain read-only with zero file edits and SHALL NOT emit Gate 0 eight-field forms or workflow plans

#### Scenario: Track 2 localized restoration runs lean direct fix plus autoloop with non-AGY fallback

- **WHEN** the user requests a localized internal bugfix restoring intended behavior outside `openspec-decision-rule.md` protected boundaries
- **THEN** the agent SHALL proceed directly to root-cause fix, regression test, and `/autoloop` governed verification plus independent read-only review (or emit a copyable Review Prompt fallback per `references/autoloop-req-acceptance.md` when `agy-readonly-review` is unavailable)
- **AND** SHALL align natively with `CCG-004` v7 in `SKILL.md` without requiring retired `references/direct-change-rule.md`, standalone Plans, Preflight JSONs, or 12-part evidence templates

#### Scenario: Track 3 Major change enforces complete OpenSpec boundary before editing

- **WHEN** a request introduces new functionality, changes public/operator-visible behavior, modifies APIs/schemas/permissions/runtime control flow, or alters skill workflow governance
- **THEN** the agent SHALL produce a single-page Four-Hard-Anchor OpenSpec proposal (satisfying `CCG-004` v7 Proposal Review) and stop for explicit user approval before modifying governed or production files

#### Scenario: CCG v7 separates single-session local completion from cross-CLI Codex Handoff ownership

- **WHEN** a single-session local runtime executes an authorized Track 2 or Track 3 change vs a cross-CLI schema-6 external Handoff
- **THEN** single-session local runs MAY verify and close locally with fresh verification and independent read-only Review PASS while never waiving Git, production, or OpenSpec redlines
- **AND** cross-CLI external Handoff canonical transitions and completion SHALL remain strictly owned by the bound Codex `control-plane` instance under `CCG-001`

### Requirement: Exact-token positive invariant anchor checks and unconditional legacy-archive provenance enforcement

`scripts/validate_core_gates.py` SHALL enforce bidirectional mechanical defense
against silent deletion or weakening of all **12 non-retirable invariants**
(`NON_RETIRABLE_INVARIANTS`), validate `CCG v7` semantics via
`validate_ccg_v7_governance` (`scripts/validate_cross_cli_sync.py` `version=7`),
and scan all active portable Markdown surfaces (`SKILL.md`, `references/*.md`,
and `templates/*.md`) via `validate_reference_links` so zero concrete relative
links to retired or missing files can survive anywhere in the active skill tree.

`scripts/validate_core_gates.py` SHALL freeze `LEGACY_V1_REFERENCES` (now **20**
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
(`--legacy-inventory-root`, `--resume-status`, `--status`) SHALL be relocated
into `scripts/legacy_handoff_validator.py` (with required `PurePosixPath`/`yaml`
imports above `START =` and `# END_SHARED_HANDOFF_CORE` preserving 100%
byte-identical parity with `codex-brief-antigravity-review/scripts/validate_templates.py`),
re-exported in full by `scripts/validate_core_gates.py`, and documented truthfully
in `scripts/legacy_handoff_validator.py`.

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

`scripts/validate_core_gates.py` SHALL enforce tightened `S14c` deterministic
anti-bloat size budgets directly on the validated skill root:

- `root / "SKILL.md"` SHALL NOT exceed `120` lines or `6,500` UTF-8 bytes;
- `root / "references"` SHALL contain at most **`8`** Markdown (`*.md`) files
  (`7` v2 core references + `1` `shared-global-governance.md` `CCG v7` SSOT)
  totaling at most **`1,000`** lines;
- At the repository source root, `scripts/validate_core_gates.py` SHALL NOT
  exceed **`1,200`** lines (after relocating the 1,580-line shared Handoff core
  into `scripts/legacy_handoff_validator.py`).

`scripts/validate_cross_cli_sync.py` SHALL support both `managed_rules.version == 6`
(preserving backward-compatible synthetic v6 tests) and `managed_rules.version == 7`
(four-target order, schema-v2 scoped plans, `v6 → v7` managed-block upgrade,
`v7 → v6` downgrade rejection, strict `V7_MANAGED_RULE_BODIES` /
`V7_NATIVE_CONSUMPTION_BODIES` semantic checks, and fail-closed rejection on
unsupported `version >= 8`).

Coordinated `S14c` runtime rollout SHALL:
1. Reversibly pre-quarantine stale `references/direct-change-rule.md` from `codex`, `pi`, and `grok-cli` into `/tmp/osc-s14c-backup-<ts>/quarantined-runtime-stale/<target>/references/` **before** running `validate_cross_cli_sync.py` `plan`/`apply` so no `refs=9` violation window exists;
2. Run transactional 3-target sync (`codex`, `pi`, `grok-cli` with `--select-managed-rule`, the exact 10 changed portable `--select-file` entries, and `--exclude-target antigravity-cli`);
3. Atomically upgrade `~/.codex-account-a/AGENTS.md` from `CCG v6` to `CCG v7` (preserving `0o644` mode and zero outside-byte change) and update `/Users/elvis/.codex/scripts/sync_user_global.py` markers to `version=7` (preserving `~/.claude/CLAUDE.md` zero-`CROSS_CLI_GOVERNANCE` isolation and `~/.claude/skills/openspec-superpower-change` symlink inheritance);
4. Verify `validate_cross_cli_sync.py verify-all`, `codex-account-a` mode and inside/outside SHA-256 parity, exact `8` references + `5` templates and dual-parser `validate_core_gates.py` exit `0` on every synced target, and `sync_user_global.py --check` exit `0`.

#### Scenario: Exceeding SKILL.md or references/*.md budget fails closed in source, plugin, and runtime roots

- **WHEN** `SKILL.md` exceeds `120` lines or `6,500` bytes, `references/*.md` exceeds `8` files or `1,000` total lines (or contains any `LEGACY_V1_REFERENCES` file including `direct-change-rule.md`) in the repository root, `distribution/codex-plugin/skills/openspec-superpower-change`, or a synced runtime root, or repo `scripts/validate_core_gates.py` exceeds `1,200` lines
- **THEN** `scripts/validate_core_gates.py` SHALL fail closed with an explicit anti-bloat budget or legacy-contamination error

#### Scenario: Synced runtime roots pass clean 9-file parity and core-gate checks after stale-file quarantine

- **WHEN** `S14c` tightens the `S14b` 9-file runtime quarantine invariant to `8` references + `5` templates by running scoped 3-target sync (`codex`, `pi`, `grok-cli` with `--exclude-target antigravity-cli`) and moving stale `references/direct-change-rule.md` into `/tmp/osc-s14c-backup-<ts>/quarantined-runtime-stale/<target>/references/`
- **THEN** every synced runtime root SHALL have exact `8` `references/*.md` files and `5` `templates/*.md` files, zero `LEGACY_V1_INVENTORY` files, and dual-parser `validate_core_gates.py` exit `0`
- **AND** `validate_distribution.py`, companion byte-identical core checks, S13 runtime tests, and `sync_user_global.py --check` SHALL all pass

#### Scenario: Coordinated CCG v7 rollout passes 3-target sync, quarantine, and sync_user_global parity

- **WHEN** `S14c` upgrades `codex`, `pi`, `grok-cli`, `~/.codex-account-a/AGENTS.md`, and `/Users/elvis/.codex/scripts/sync_user_global.py` to `CCG v7` and quarantines `references/direct-change-rule.md`
- **THEN** all 3 synced runtime roots SHALL pass `validate_cross_cli_sync.py verify-all` and `sync_user_global.py --check` exit `0`
- **AND** `codex-brief-antigravity-review` and `~/.claude/CLAUDE.md` SHALL remain untouched
