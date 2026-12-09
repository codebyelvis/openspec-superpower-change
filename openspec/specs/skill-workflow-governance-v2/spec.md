# skill-workflow-governance-v2 Specification

## Purpose
Define the frontier-model v2.0 project change gate for `openspec-superpower-change`: Three-Track Routing (`Track 1` Read-Only, `Track 2` Direct Change + `/autoloop`, `Track 3` Major OpenSpec Gate) with full OpenSpec boundary preservation and `CCG v6` compatibility, bidirectional exact-token `INVARIANT_ANCHORS` + unconditional `LEGACY_V1_INVENTORY` enforcement, root-self-contained Anti-Bloat size budgets, S12 dual-model classifier forward evaluation, and clean runtime stale-file quarantine.

## Requirements

### Requirement: Frontier three-track routing with full OpenSpec boundary preservation and CCG v6 compatibility

`openspec-superpower-change` v2.0 SHALL organize governed work into three
minimal tracks inside `SKILL.md` (`<= 120` lines, `<= 6,500` UTF-8 bytes)
superseding legacy v1 6-mode, 13-class Superpowers routing, Caveman Lite, and
12-part evidence-form prose while remaining 100% consistent with active `CCG v6`
(`references/shared-global-governance.md`) until `S14c`:

1. **Track 1 (Read-Only)**: Q&A, diagnosis, and standalone read-only review
   SHALL remain strictly mutation-free with zero workflow ceremony and SHALL
   never silently persist standalone advisory files to disk without Router
   classification.
2. **Track 2 (Everyday Direct Change & Local Restoration)**: localized internal
   bugfixes restoring intended behavior, low-impact config tweaks without
   protected effects, typo/comment/formatting edits, non-contractual docs, and
   existing-behavior tests SHALL proceed directly to root-cause implementation,
   proportional regression testing, and `/autoloop` mechanical verification
   plus independent read-only review (`references/autoloop-req-acceptance.md`,
   including an explicit non-AGY copyable Review Prompt fallback sentence, and
   `references/autoloop-review-hunt.md`), without mandatory Gate 0 eight-field
   tables, standalone Plans, Preflight JSONs, or `status.md`.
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

Throughout `S14b`, `SKILL.md` and `references/completion-and-evidence.md` SHALL
explicitly preserve four `CCG v6` compatibility mappings:
- 1-line Track classification satisfies `CCG-014` Gate 0 entry;
- Track 2 maps to `CCG-004` compact local Direct Change (`references/direct-change-rule.md`
  retained as a `<= 25`-line compatibility stub until `S14c`), and Track 3's
  single-page Four-Hard-Anchor Proposal Review satisfies `CCG-004` Preflight Review;
- Canonical completion authority remains strictly subordinate to `CCG-001`
  (bound `Codex` `control-plane` owner) until `S14c`, and standalone reviewer
  outputs never self-authorize completion;
- `references/completion-and-evidence.md` explicitly defines `Confirmation Lease`
  (`CCG-011`), `Learning Candidate Pipeline` (`CCG-012`), and `Project Learning
  Closeout` (`CCG-015`).

#### Scenario: Track 1 read-only task performs zero file mutations

- **WHEN** the user requests a technical explanation, read-only diagnosis, or standalone diff review
- **THEN** the agent SHALL remain read-only with zero file edits and SHALL NOT emit Gate 0 eight-field forms or workflow plans

#### Scenario: Track 2 localized restoration runs lean direct fix plus autoloop with non-AGY fallback

- **WHEN** the user requests a localized internal bugfix restoring intended behavior outside `openspec-decision-rule.md` protected boundaries
- **THEN** the agent SHALL proceed directly to root-cause fix, regression test, and `/autoloop` governed verification plus independent read-only review (or emit a copyable Review Prompt fallback per `references/autoloop-req-acceptance.md` when `agy-readonly-review` is unavailable)
- **AND** SHALL align with `CCG-004` via `references/direct-change-rule.md` without pausing for standalone Plans, Preflight JSONs, or 12-part evidence templates

#### Scenario: Track 3 Major change enforces complete OpenSpec boundary before editing

- **WHEN** a request introduces new functionality, changes public/operator-visible behavior, modifies APIs/schemas/permissions/runtime control flow, or alters skill workflow governance
- **THEN** the agent SHALL produce a single-page Four-Hard-Anchor OpenSpec proposal (satisfying `CCG-004` Preflight Review) and stop for explicit user approval before modifying governed or production files

### Requirement: Exact-token positive invariant anchor checks and unconditional legacy-archive provenance enforcement

`scripts/validate_core_gates.py` SHALL enforce bidirectional mechanical defense
against silent deletion or weakening of all **12 non-retirable invariants**
(`NON_RETIRABLE_INVARIANTS`):

1. `major-openspec-approval`
2. `explicit-git-and-production-authority`
3. `platform-permission-not-business-auth`
4. `user-instruction-cannot-waive-protected-boundaries`
5. `fresh-verification-and-anti-mock-honesty`
6. `independent-readonly-review`
7. `autoloop-intent-and-scope-guardrails`
8. `required-runtime-sync-before-completion`
9. `no-sensitive-data-sync`
10. `self-evolution-backup-before-edit`
11. `iteration-push-lease-scope`
12. `provenance-gated-retirement-and-multi-model-eval`

On every run, `validate_invariant_anchors(root)` SHALL extract each invariant's
exact owning Markdown section via `_markdown_owned_section` and verify all
frozen required visible tokens against `_markdown_visible_content` (rejecting
heading-only stubs, HTML comment decoys, and silent deletions even when no
`BACKLOG.md` tombstone was written).

`scripts/validate_core_gates.py` SHALL freeze `LEGACY_V1_REFERENCES` (the exact
19 relocated references) and `LEGACY_V1_TEMPLATES` (`evidence-template.md`,
`final-report-template.md`, `final-verification-template.md`). On every root
(repository, plugin, or runtime), `validate_legacy_archive_provenance(root)`
SHALL fail closed if any `LEGACY_V1_REFERENCES` file appears under
`root / "references"` or any `LEGACY_V1_TEMPLATES` file appears under
`root / "templates"`. Unconditionally at the repository source root (whenever
`(root / "docs" / "iteration" / "BACKLOG.md").is_file()` or `(root / ".git").exists()`,
never skipped when `docs/legacy-v1/` is absent), it SHALL verify exact set
equality of `docs/legacy-v1/references/*.md` against `LEGACY_V1_REFERENCES`,
exact set equality of `docs/legacy-v1/templates/*.md` against
`LEGACY_V1_TEMPLATES`, and a matching validated `record_kind: sim-retirement`
entry in `docs/iteration/BACKLOG.md` with canonical `target_surface == "references/<name>#file"`
for every file in `LEGACY_V1_REFERENCES`.

`NON_RETIRABLE_SLUG_TOKENS = ("non-negotiables", "ccg-", "validator-locked")`
SHALL remain enforced alongside `NON_RETIRABLE_INVARIANTS` and
`NON_RETIRABLE_SECTIONS`. The fixed one-round repository push lease (`固定迭代口令`)
SHALL be anchored canonically at `references/self-evolution-rule.md#iteration-authorization`
and verified by `validate_skill_iteration_entry` across `SKILL.md`, `AGENTS.md`
(when present at repo root), and `references/self-evolution-rule.md`.

#### Scenario: Silently deleting or commenting out a protected invariant fails closed

- **WHEN** an edit removes required visible tokens for `platform-permission-not-business-auth`, `self-evolution-backup-before-edit`, or `independent-readonly-review` (or hides them inside an HTML comment) without adding any `BACKLOG.md` record
- **THEN** `validate_core_gates.py` SHALL fail closed via `validate_invariant_anchors`

#### Scenario: Deleting docs/legacy-v1 or omitting a tombstone fails closed unconditionally at repo root

- **WHEN** a file is added to or deleted from `docs/legacy-v1/references/`, `docs/legacy-v1/` is deleted at the repository root, or any file in `LEGACY_V1_REFERENCES` lacks a validated `references/<name>#file` `sim-retirement` tombstone in `docs/iteration/BACKLOG.md`
- **THEN** `validate_core_gates.py` SHALL fail closed via `validate_legacy_archive_provenance`

#### Scenario: Iteration push-lease anchor validates at its consolidated location

- **WHEN** `SKILL.md`, `AGENTS.md`, and `references/self-evolution-rule.md#iteration-authorization` declare the one-round repo-only push lease
- **THEN** `validate_skill_iteration_entry` SHALL pass and reject any missing Major-approval or force-push prohibition

### Requirement: Root-self-contained anti-bloat size budget, isolated classifier forward eval, and clean runtime quarantine

`scripts/validate_core_gates.py` SHALL enforce deterministic anti-bloat size
budgets directly on the validated skill root (without requiring
`cross-cli-portable-manifest.json` to exist inside generated plugin or runtime
roots):

- `root / "SKILL.md"` SHALL NOT exceed `120` lines or `6,500` UTF-8 bytes;
- `root / "references"` SHALL contain at most `9` Markdown (`*.md`) files in
  `S14b` (`7` v2 core references + `2` temporary `CCG v6` compatibility bridge
  files: `shared-global-governance.md` and slim `<= 25`-line `direct-change-rule.md`;
  tightening to `<= 8` files in `S14c`) totaling at most `1,100` lines;
- At the repository source root, `scripts/validate_core_gates.py` SHALL NOT
  exceed `2,800` lines (`1,600` frozen L1–1600 companion-identical core plus
  at most `1,200` active post-L1600 lines preserving `_markdown_visible_content`,
  SIM/S12 validators, and `legacy_handoff_validator.py` re-exports until `S14c`,
  when total lines drop below `1,200`).

S12 `dual-covered` behavioral verification for `S14b` SHALL run via an isolated
8-scenario closed-enum JSON classifier probe (`tests/run_v2_frontier_forward_tests.py`)
across at least 2 distinct model families (`gemini-4-neon-xhigh` and
`claude-opus-5-5-high`) so every `cross-model-internalized` tombstone cites
exact scenario IDs (`S1..S8`) testing that retired rule's failure mode without
read-only write-hook tautology.

Historical v1 references and templates relocated to `docs/legacy-v1/` SHALL NOT
appear in `references/cross-cli-portable-manifest.json`, `distribution/codex-plugin/`,
or synced runtime skill roots (`codex`, `pi`, `grok-cli`). Because
`validate_cross_cli_sync.py` remains untouched in `S14b` and does not unlink
removed files, explicitly approved `S14b` runtime sync SHALL execute a
reversible Runtime Stale-File Quarantine step moving the exact `19` retired
references and `3` retired templates from each synced runtime root into
`/tmp/osc-s14b-backup-<ts>/quarantined-runtime-stale/<target>/`, followed by
per-target `len(references/*.md) == 9` and `validate_core_gates.py` exit `0`
verification.

#### Scenario: Exceeding SKILL.md or references/*.md budget fails closed in source, plugin, and runtime roots

- **WHEN** `SKILL.md` exceeds `120` lines or `6,500` bytes, or `references/*.md` exceeds `9` files or `1,100` total lines (or contains any `LEGACY_V1_REFERENCES` file) in the repository root, `distribution/codex-plugin/skills/openspec-superpower-change`, or a synced runtime root
- **THEN** `scripts/validate_core_gates.py` SHALL fail closed with an explicit budget or legacy-contamination error

#### Scenario: Synced runtime roots pass clean 9-file parity and core-gate checks after stale-file quarantine

- **WHEN** `S14b` executes scoped 3-target sync (`codex`, `pi`, `grok-cli` with `--exclude-target antigravity-cli`) and moves the 19 retired references + 3 retired templates into `/tmp/osc-s14b-backup-<ts>/quarantined-runtime-stale/<target>/`
- **THEN** every synced runtime root SHALL have exact `9` `references/*.md` files, zero `LEGACY_V1_INVENTORY` files, and `validate_core_gates.py` exit `0`
- **AND** `validate_distribution.py`, companion byte-identical core checks, S13 runtime tests, and `sync_user_global.py --check` SHALL all pass
