## REMOVED Requirements

### Requirement: Mandatory review correction loop
**Reason**: Legacy v1 `FULL_PREFLIGHT`, `FOCUSED_RECHECK`, and `CONTROL_PLANE_ADJUDICATION` multi-round preflight lineage prose is retired from daily active runtime instructions while historical schema-6 handoff validation remains preserved in `docs/legacy-v1/` and `scripts/legacy_handoff_validator.py`.
**Migration**: Governed Track 3 implementation uses single-page Four-Hard-Anchor Proposal Review (satisfying `CCG-004` Preflight Review) plus `/autoloop` bounded repair and independent read-only Final Review under `skill-workflow-governance-v2`.

### Requirement: Phase-aware Superpowers activation
**Reason**: Legacy v1 Superpowers phase-activation ceremony is retired from frontier daily routing prose.
**Migration**: Use three-track routing (`Track 1` Read-Only / `Track 2` Direct Change + `/autoloop` / `Track 3` Major OpenSpec Gate) in `skill-workflow-governance-v2`.

### Requirement: Governed Caveman Lite output profile
**Reason**: Verbose response-mode and Caveman Lite formatting tables in `references/response-patterns.md` are retired in v2.0.
**Migration**: Use concise factual reporting with fresh verification evidence under `skill-workflow-governance-v2`.

### Requirement: Evidence-bounded Router selection of Superpowers methods
**Reason**: Legacy 13-class Superpowers routing matrix in `references/superpowers-adapter.md` is retired in v2.0 (`cross-model-internalized` verified via S12 dual-model classifier probe scenarios `S2` and `S4`).
**Migration**: Frontier models apply root-cause debugging and regression testing directly under `skill-workflow-governance-v2`.

### Requirement: Explicit Gate 0 task type recording and numeric round budget fallback
**Reason**: Legacy 8-field Gate 0 form and standalone round-budget prose are retired in v2.0.
**Migration**: 1-line Track classification satisfies `CCG-014` Gate 0 entry and `/autoloop` enforces the 2-round auto-repair cap under `skill-workflow-governance-v2`.

### Requirement: Plan-anchored cohesive execution and lazy state
**Reason**: Legacy requirement referenced retired `references/approved-implementation-workflow.md`, standalone Preflight JSON artifacts, and lazy `status.md` ceremony.
**Migration**: Track 3 Four-Hard-Anchor OpenSpec contracts execute directly in a `Single Cohesive Batch` with inline RED-to-GREEN proof under `skill-workflow-governance-v2`.

## MODIFIED Requirements

### Requirement: Deterministic skill routing

`openspec-superpower-change` v2.0 SHALL load explicitly for OpenSpec, change
gating, routing, 「迭代优化skill」, or explicit archive/distillation requests.
Active v2.0 three-track routing, portable reference budgets, and bidirectional
invariant enforcement are normatively governed by the new capability
`skill-workflow-governance-v2`, while keeping explicit entry boundaries,
approval, fresh evidence, independent read-only review, real-chain anti-mock
honesty, S13 intent/scope guardrails, and user-owned Git/production/destructive
boundaries invariant.

#### Scenario: Explicit entry

- **WHEN** the user explicitly asks for OpenSpec, change gating, routing, says 「迭代优化skill」, or explicitly requests archive/distillation
- **THEN** the Router SHALL load
- **AND** existing governance boundaries SHALL remain in force

#### Scenario: Ordinary typo request

- **WHEN** the user asks to fix a typo without an explicit entry request
- **THEN** `openspec-superpower-change` SHALL NOT automatically load

#### Scenario: Other excluded requests

- **WHEN** the user requests ordinary implementation, formatting, comments, non-contractual documentation, already-authorized same-scope continuation, or standalone read-only Review without an explicit entry request
- **THEN** the Router SHALL NOT automatically load based on that request alone
- **AND** this exclusion SHALL NOT grant Git, production, credential, destructive-operation, or canonical-completion authority

#### Scenario: Other architecture Review

- **WHEN** the user asks for standalone architecture Review without an explicit Router entry request
- **THEN** the Router SHALL NOT automatically load
- **AND** this change SHALL NOT add an automatic backend specialist trigger

#### Scenario: Explicit backend architecture bounded exception

- **WHEN** the user explicitly requests backend architecture Review from an existing bounded specialty perspective
- **THEN** `backend-architecture-review` MAY still provide read-only specialist evidence
- **AND** that evidence SHALL NOT transfer canonical governance or completion authority
- **AND** the Router SHALL load only on an explicit entry request

#### Scenario: Explicit backend architecture Review and fix

- **WHEN** backend architecture Review is combined with a request to fix files without an explicit Router entry request
- **THEN** that wording alone SHALL NOT automatically load the Router
- **AND** specialist evidence SHALL remain read-only and SHALL NOT authorize implementation

#### Scenario: Ambiguous review-and-fix wording

- **WHEN** a request combines Review and fixing without an explicit Router entry request
- **THEN** the Router SHALL NOT automatically load merely because files may change
- **AND** the request SHALL NOT be handled as standalone lightweight read-only Review

#### Scenario: Final completion evidence

- **WHEN** a governed whole-task completion decision is requested
- **THEN** fresh verification evidence and independent read-only Review PASS SHALL remain mandatory
- **AND** a standalone review or external batch evidence SHALL NOT self-authorize final completion
- **AND** this authority boundary SHALL NOT broaden the explicit autoload triggers

### Requirement: Model-independent workflow weight

Model identity, vendor, or version SHALL NEVER grant authority to bypass
explicit user approval, OpenSpec Major boundaries, Git/production/destructive
redlines, fresh verification evidence, real-chain anti-mock honesty, or
independent read-only review.

Process ceremony weight MAY be reduced through approved Major Self-Evolution
under `skill-workflow-governance-v2` when deterministic mechanical guardrails
(`autoloop_ctl.py`, `gov_runner.py`, validators, hooks) supersede prose
policing or when S12 dual-model forward evaluation confirms frontier models
internalize the workflow discipline.

#### Scenario: Strong model is selected

- **WHEN** a stronger or newer model executes a proposal-only or implementation task
- **THEN** lean track routing applies without adding ceremony solely because the model changed
- **AND** the model identity does not remove any approval, Git, evidence, or independent Review gate required by the task's contract or risk

### Requirement: Pre-existing failure BLOCKED transition and bounded completion loops

A required-check failure classified as pre-existing debt (`OUT_OF_SCOPE_PREEXISTING_DEBT`) SHALL NOT enter self-repair and SHALL transition to `BLOCKED` with `blocker_owner: user`. The two-failure stop in `SKILL.md` SHALL bound every `fix -> verify -> Review` loop in `references/completion-and-evidence.md`.

#### Scenario: Pre-existing failure halts without repair loop

- **WHEN** a required verification check fails during task completion due to an out-of-scope pre-existing defect
- **THEN** the workflow SHALL NOT route the failure to self-repair
- **AND** the workflow SHALL record a `BLOCKED` status with `blocker_owner: user`
- **AND** the completion claim SHALL pause until the user confirms a separate fix slice or approves a baseline exception

#### Scenario: Completion loop respects two-failure stop

- **WHEN** an in-scope fix slice fails verification twice during completion verification
- **THEN** the workflow SHALL halt completion as `BLOCKED`
- **AND** the agent SHALL NOT attempt a third edit or alternate hypothesis in that round

### Requirement: Premise-checking auto-repair convergence and threshold-gated mechanical learning hierarchy

`references/autoloop-req-acceptance.md` SHALL require `/autoloop` repair loops on
`FAIL` to inspect `failure_kind` and `failure_signature`, repair environment/PATH
configuration rather than product code on `setup_or_env_error`, stop immediately
when two consecutive runs emit the identical `failure_signature`, state and verify
the shared premise (`Attack the Premise`) in one sentence before a second code
repair attempt, and never dismiss a same-scope `FAIL` finding citing an exact
diff `path:line` and concrete trigger path as "not reproduced locally".

`references/completion-and-evidence.md#learning-enforcement` SHALL specify that
once an item meets its mandatory promotion threshold and passes Learning
Candidate Pipeline scope classification, durable promotion SHALL prefer (1)
single-source-of-truth or dead-code removal, (2) static validators/types naming
the canonical replacement, (3) observable behavior regression tests, and (4)
prose guidance last, while keeping any condensation or retirement of governed
skill/workflow prose under Major Self-Evolution approval and preserving
`NON_RETIRABLE_INVARIANTS` and `CCG-*`.

#### Scenario: Consecutive identical failure signatures halt auto-repair loop

- **WHEN** two consecutive `/autoloop` runs fail with the identical `failure_signature`
- **THEN** the repair loop SHALL stop immediately rather than repeating edits
- **AND** before any second code repair attempt, the agent SHALL state and check the shared premise (`Attack the Premise`)

#### Scenario: Learning promotion prioritizes mechanical layers without weakening Major prose locks

- **WHEN** a recurring correction meets the mandatory promotion threshold
- **THEN** durable promotion SHALL prefer single-source-of-truth/dead-code removal, static validators/types, and observable regression tests before adding prose
- **AND** condensing or retiring governed workflow prose SHALL remain Major Self-Evolution under `NON_RETIRABLE_INVARIANTS` and `CCG-*`

### Requirement: Provenance-gated rule retirement with repository-anchored exclusions, production validation, and append-only SIM tombstones

`references/self-evolution-rule.md` and `scripts/validate_core_gates.py` SHALL
enforce provenance-gated rule retirement anchored to the 12-item
`NON_RETIRABLE_INVARIANTS` set, retained `NON_RETIRABLE_SLUG_TOKENS`, locked
v2 `NON_RETIRABLE_SECTIONS`, exact-token positive `INVARIANT_ANCHORS` presence
checks, and unconditional repository-root `LEGACY_V1_INVENTORY` reverse archive
provenance checks defined in `skill-workflow-governance-v2`, replacing permanent
whole-file bans on lengthy workflow prose files (while keeping
`references/shared-global-governance.md` protected until `S14c`).

Retiring governed workflow prose SHALL remain **Major Self-Evolution** requiring
an approved OpenSpec change, structured provenance (`origin_anchor`), structured
proof (`mechanical-superseded` with `>= 1` deterministic validator/test entry,
`cross-model-internalized` with `>= 2` distinct normalized runtimes or model
families citing exact scenario probe refs that test the retired rule's failure
mode, OR `non-portable-doc-relocation` strictly restricted to non-manifest
explanatory/historical docs absent from `cross-cli-portable-manifest.json` with
valid `destination_path` and `manifest_absent_check`), and an append-only
`record_kind: sim-retirement` entry in `docs/iteration/BACKLOG.md` (forbidding
`status: promoted`) with an explicit `reopen_condition`.

`scripts/validate_core_gates.py:main(...)` SHALL execute
`validate_sim_rule_retirement_guard`, `validate_invariant_anchors`, and
`validate_legacy_archive_provenance` on every validated root and, whenever
`(root / "docs" / "iteration" / "BACKLOG.md").is_file()`, SHALL scan all fenced
YAML blocks with `record_kind == "sim-retirement"` or key `retirement_basis`
through `validate_sim_retirement_record` identically under both `PyYAML` and
the dependency-free `simple_yaml_load` fallback.

#### Scenario: Retiring a real protected file, locked section, or line-number anchor fails closed

- **WHEN** a retirement record sets `target_surface` to a line-number anchor (`SKILL.md#L171`), a pathless/traversal anchor, `references/shared-global-governance.md`, a locked v2 governance section (`references/self-evolution-rule.md#hard-prohibitions`, `#change-levels`, `#iteration-authorization`, `#reading-budget`, `#provenance-gated-rule-retirement`, `#multi-model-joint-forward-evaluation-gate`, `references/completion-and-evidence.md#learning-enforcement`), or any slug matching `NON_RETIRABLE_INVARIANTS` or `NON_RETIRABLE_SLUG_TOKENS`
- **THEN** `validate_sim_retirement_record` SHALL reject the record fail-closed regardless of `retirement_evidence`

#### Scenario: Same-runtime alias or same-family tier variants cannot satisfy cross-model internalization

- **WHEN** a `"cross-model-internalized"` record cites `runtime: agy` + `model_family: gemini-4-carbon` in `evidence_1` and `runtime: antigravity-cli` + `model_family: gemini-4-argon` in `evidence_2` (or packs two models into one value like `gemini/claude`)
- **THEN** `validate_sim_retirement_record` SHALL reject the record fail-closed because normalized distinct runtimes and model families are both fewer than 2 (or multi-value syntax is disallowed)
- **AND** new model families such as `deepseek-v4` paired with `gemini-4-neon` SHALL pass without requiring a hardcoded model allowlist

#### Scenario: Production validation rejects a malformed or status-promoted retirement tombstone in BACKLOG.md

- **WHEN** `docs/iteration/BACKLOG.md` contains a fenced YAML block with `record_kind: sim-retirement` (or key `retirement_basis`) that sets `status: promoted` (even with `decision_owner: codex`), uses `non-portable-doc-relocation` on a manifest-portable file, or lacks `origin_anchor`/`reopen_condition`
- **THEN** `scripts/validate_core_gates.py:main(...)` SHALL fail closed under both `PyYAML` and `simple_yaml_load`
- **AND** roots without `docs/iteration/BACKLOG.md` (such as generated plugin or runtime skill directories) SHALL continue to pass `validate_core_gates.py`

#### Scenario: Valid dual-YAML retirement tombstones pass and prevent silent resurrection

- **WHEN** a non-invariant prose rule or relocated legacy file has a valid `references/<name>#file` or `<path>#<section-slug>` `target_surface`, `origin_anchor`, valid `mechanical-superseded`, `cross-model-internalized`, or `non-portable-doc-relocation` evidence, explicit `reopen_condition`, `record_kind: sim-retirement`, and an `attempts` entry starting with `retired`
- **THEN** `validate_sim_retirement_record` SHALL accept the record identically under both `PyYAML` and `simple_yaml_load`
- **AND** a fresh Self-Evolution session reading that tombstone without fresh `reopen_condition` failure evidence SHALL NOT silently reinstate the retired prose rule

### Requirement: Multi-model joint forward evaluation gate for Major portable behavior changes

`references/self-evolution-rule.md` (including its consolidated `#one-round-sequence`
section) and `scripts/validate_core_gates.py` SHALL enforce a proportionate
multi-model joint forward evaluation gate exclusively for **Major Self-Evolution
changes that modify portable behavioral prose** (`SKILL.md`, `references/*.md`,
or `templates/*.md` declared in `references/cross-cli-portable-manifest.json`),
without adding a new state file, modifying everyday hot paths, or slowing Patch,
Minor, or non-behavioral script/test-only edits.

Every qualifying Major portable prose change SHALL record an append-only,
dual-YAML compatible evaluation block (`record_kind: sim-multi-model-eval`) in
`docs/iteration/BACKLOG.md` satisfying `dual-covered` (`>= 2` distinct
normalized runtimes or model families with full scenario parity across
`fast-path`, `strict-safety`, and `adversarial` scenarios) or explicit
user-owned `single-model-waived`.

#### Scenario: Dual-covered evaluation passes across distinct runtimes or open-world model families with full scenario parity

- **WHEN** a `sim-multi-model-eval` record uses `coverage_status: dual-covered` with at least 2 distinct normalized runtimes or open-world model families covering identical `fast-path`, `strict-safety`, and `adversarial` scenario sets and all scenarios pass
- **THEN** `validate_multi_model_eval_record` SHALL accept the record identically under both `PyYAML` and `simple_yaml_load`

#### Scenario: Partial scenario coverage, same-family alias collapse, or one failing model fails closed

- **WHEN** a `dual-covered` record omits a scenario on one model, collapses distinct models to the same normalized runtime and model family, or reports any failing scenario
- **THEN** `validate_multi_model_eval_record` SHALL reject the record fail-closed

#### Scenario: Single-model waiver requires explicit user ownership and cannot be self-approved by an agent

- **WHEN** a `sim-multi-model-eval` record uses `coverage_status: single-model-waived` without explicit user `waiver_owner`, `waiver_reason`, `waiver_record_ref`, and `followup_recheck_condition`
- **THEN** `validate_multi_model_eval_record` SHALL reject the record fail-closed

#### Scenario: Production BACKLOG scanning enforces validity while exempting Patch/Minor and non-eval records

- **WHEN** `scripts/validate_core_gates.py:main(...)` runs on a root with `docs/iteration/BACKLOG.md`
- **THEN** every `sim-multi-model-eval` YAML block SHALL be validated under both `PyYAML` and `simple_yaml_load`
- **AND** Patch/Minor and non-eval records SHALL remain unaffected
