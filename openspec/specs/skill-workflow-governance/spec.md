# skill-workflow-governance Specification

## Purpose
Define deterministic ownership, approval, evidence, review, correction, and
completion rules for the `openspec-superpower-change` and
`codex-brief-antigravity-review` skill pair.

## Requirements

### Requirement: Deterministic skill routing

`openspec-superpower-change` SHALL load only when the user explicitly requests
OpenSpec, change gating, or routing, says 「迭代优化skill」, or explicitly requests
archive/distillation. Ordinary
implementation, typo correction, formatting, comments, non-contractual
documentation, already-authorized same-scope continuation, and standalone
read-only Review SHALL NOT automatically load this skill. Generic file or
behavior changes alone SHALL NOT be matching triggers.

This change SHALL preserve approval, evidence, completion, schema-6,
control-plane ownership, production, credential, and destructive Git
boundaries after entry. Not loading the skill SHALL NOT grant another actor
canonical authority or waive an existing authorization or evidence requirement.
Valid Handoff-backed batch governance SHALL remain available in the Companion
under its existing contract; batch evidence SHALL NOT authorize final completion.

The Router implementation target SHALL be
`/Users/elvis/file/develop/opensource/openspec-superpower-change/SKILL.md`.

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
- **THEN** existing control-plane ownership and completion evidence requirements SHALL remain unchanged
- **AND** the Companion SHALL NOT authorize final completion
- **AND** this authority boundary SHALL NOT broaden the explicit autoload triggers

### Requirement: Non-duplicated OpenSpec and Superpowers ownership
The workflow SHALL use OpenSpec as the single approved design contract and SHALL
map applicable Superpowers discovery, planning, TDD, Review, and verification
discipline onto that contract without creating a duplicate design approval or
granting Git permission.

#### Scenario: OpenSpec-backed brainstorming
- **WHEN** brainstorming applies to an OpenSpec-required change
- **THEN** its decisions are recorded in the OpenSpec proposal/design
- **AND** the same decision does not require a second `docs/superpowers/specs/`
  artifact or approval

#### Scenario: Plan contains Git steps
- **GIVEN** the current user has not explicitly authorized Git mutation
- **WHEN** a Superpowers plan is prepared for execution
- **THEN** `git add`, `git commit`, and `git push` steps are removed or blocked
- **AND** the plan itself does not count as authorization

### Requirement: Mandatory review correction loop

Every implementation path SHALL complete a current-revision Preflight Review,
verification, and post-implementation Review before completion. Gate-bearing
Preflight SHALL retain exactly `PASS` and `BLOCKED` results.
`FULL_PREFLIGHT` and `FOCUSED_RECHECK` are Review modes;
`CONTROL_PLANE_ADJUDICATION` is an existing-control-plane convergence route
outside Preflight Review, not a Review mode or canonical state.

The first review in a lineage SHALL be `FULL_PREFLIGHT`, cover the complete
prescribed matrix and an independent adversarial probe, and attest that all
findings reasonably discoverable from supplied evidence were reported. Every
blocking finding SHALL prevent execution.

A revised artifact MAY use `FOCUSED_RECHECK` only when mechanical self-check
passes; the same independent reviewer instance continues; scope, contract/spec,
acceptance, risk/evidence profile, authority, assignments, allowed/forbidden
files, branch/worktree, database/production, and Git/publication/deployment
boundaries are each verified unchanged; and the diff is limited to declared
finding corrections plus necessary adjacent edits.

The existing Preflight Review artifact SHALL record mode; safe project-relative
root/current artifact paths and whole-file SHA-256 values; safe project-relative
parent Review path and whole-file SHA-256; attempt; exact reviewer product,
contract-local instance ID, role, and capability profile; a same-reviewer value
derived from immutable parent identity; an explicit protected-boundary checklist;
declared finding IDs and section anchors;
mechanical evidence; completeness; blocking findings; and recommendations. SHA
values SHALL cover whole regular-file bytes exactly as stored without newline
normalization. Root/current paths SHALL be identical logical paths; path drift
and same-hash substitution at another path are invalid. Current SHA SHALL match
the current regular non-symlink file. At full root, root/current SHA values SHALL
match; after correction, the verified immutable parent Review SHALL anchor the
historical root SHA and reviewer identity without requiring historical bytes at
the mutated path. Every evidence reference SHALL resolve to a regular non-symlink
file within project root. Missing legacy fields SHALL select full review.
Invalid revision/parent binding, replacement reviewer, reviewer identity reused
from author/executor, changed boundary, or undeclared diff SHALL prevent focused
eligibility. This Review
evidence SHALL NOT become a schema, Handoff field, task ledger, or canonical
state.

After two blocked Review results in one lineage, reviewer conflict, expanding
correction scope, an unauthorized protected-boundary change, or a late ordinary
finding that should have been detected during full review, the workflow SHALL
route to `CONTROL_PLANE_ADJUDICATION`. An already-authorized boundary change
SHALL start a new lineage at full review; an unauthorized change SHALL remain
`BLOCKED` until adjudicated and then, if authorized, start a new full lineage.
Adjudication MAY permit one terminal focused recheck after one consolidated
correction bundle; terminal failure SHALL not reopen an unlimited loop.

A non-blocking recommendation SHALL be optional and SHALL NOT contradict
acceptance, safety, authority, evidence integrity, or deterministic execution.
A non-actionable observation with actual residual risk SHALL remain separately
classified as accepted residual risk with impact and owner or decision; it SHALL
NOT be relabeled as a recommendation or unresolved actionable finding. P0/P1,
security, integrity/data-loss, authority, scope, contract, risk, acceptance,
forbidden-effect, false-evidence, and non-executable-plan findings SHALL remain
blocking in every mode.

#### Scenario: First review is complete

- **WHEN** a Plan or Brief enters its first Preflight in a lineage
- **THEN** `FULL_PREFLIGHT` covers the complete matrix and adversarial probe
- **AND** reports all reasonably discoverable findings with completeness true

#### Scenario: Same-scope mechanical correction

- **GIVEN** a full review reported a bounded finding set
- **AND** the same reviewer and every protected boundary remain unchanged
- **WHEN** mechanical self-check passes and the diff only closes those findings
- **THEN** the next Review uses `FOCUSED_RECHECK`
- **AND** unaffected full-review work is not replayed

#### Scenario: Protected boundary changes

- **WHEN** any protected boundary or reviewer instance changes
- **THEN** focused eligibility ends
- **AND** an authorized revision starts a new full lineage while an unauthorized
  revision remains blocked for adjudication

#### Scenario: Legacy Review lacks convergence fields

- **WHEN** historical Preflight Review evidence lacks the new record fields
- **THEN** it remains historical evidence
- **AND** the next Review uses `FULL_PREFLIGHT`

#### Scenario: Safety finding appears during focused review

- **WHEN** focused review identifies P0/P1, security, integrity/data-loss, or
  authority risk
- **THEN** Preflight is `BLOCKED`
- **AND** completeness and retry limits do not suppress the finding

#### Scenario: Reviewer serially adds earlier-discoverable finding

- **GIVEN** full review attested completeness
- **WHEN** focused review adds an ordinary finding already discoverable in the
  root revision and not caused by correction
- **THEN** it records a completeness breach
- **AND** routes to adjudication instead of another serial Review loop

#### Scenario: Two blocked rounds do not converge

- **GIVEN** one full Review and one focused recheck are both blocked
- **WHEN** another retry would begin
- **THEN** control-plane adjudication consolidates the decision
- **AND** at most one terminal focused recheck may follow

#### Scenario: Non-blocking recommendation

- **WHEN** optional improvement affects no acceptance, safety, authority,
  evidence-integrity, or execution requirement
- **THEN** Review records impact and owner/decision
- **AND** recommendation alone does not change `PASS` to `BLOCKED`

#### Scenario: Non-actionable residual risk remains distinct

- **WHEN** Review observes actual residual risk that requires no current change
- **THEN** it records accepted residual risk with impact and owner or decision
- **AND** it is neither an optional recommendation nor unresolved finding

#### Scenario: Later Reviews remain mandatory

- **WHEN** Plan Preflight passes
- **THEN** profile-appropriate verification and Implementation Review remain
  mandatory
- **AND** completion still requires fresh final verification, Final Review, and
  Completion Contract

### Requirement: Canonical auditable handoff state
Handoff-backed external execution SHALL use schema version 3 with exactly one
canonical state block, non-empty critical checks, safe evidence references,
sequential final-gate persistence, and attempt history.

#### Scenario: Empty verification contract
- **WHEN** any external Handoff has an empty or blank `step_critical` or
  `final_critical` entry
- **THEN** both validators reject the contract

#### Scenario: Final verification passes before final Review
- **WHEN** final verification passes with non-empty evidence artifacts
- **THEN** canonical status persists that PASS while final Review remains pending
- **AND** completion is still forbidden

#### Scenario: Complete without evidence
- **WHEN** lifecycle claims `complete` without attempt Report, batch Review, final
  verification, and final Review hashed artifact references
- **THEN** both validators reject the contract

#### Scenario: Stale or mislabeled evidence
- **WHEN** an artifact manifest has the wrong role, result, batch, attempt, or
  source revision for the claimed state
- **THEN** runtime validation rejects it
- **AND** Preflight/timeout evidence cannot substitute for batch Review PASS

#### Scenario: Complete without previous canonical state
- **WHEN** runtime validation receives a `complete` snapshot without the actual
  immediately preceding canonical status
- **THEN** it rejects the completion claim
- **AND** the project still keeps exactly one canonical marker block

#### Scenario: Blank blocker or unsafe artifact
- **WHEN** blocker details are blank or an artifact path is absolute or traverses
  outside the project
- **THEN** both validators reject the contract

### Requirement: Executable validation without optional YAML dependency
Project validators SHALL enforce schema-3 semantics with and without PyYAML,
reject Python booleans as positive integers, and keep single-repository tests
independent of an absent sibling clone.

#### Scenario: Standalone repository clone
- **GIVEN** the companion repository is not checked out beside the project
- **WHEN** the default unittest suite runs
- **THEN** local workflow tests still execute and pass
- **AND** only explicit cross-repository parity checks are skipped

### Requirement: OpenSpec completion reconciliation
An OpenSpec-backed task SHALL reconcile contract tasks and repository closeout
state before it is called closed.

#### Scenario: Repository implementation is complete
- **WHEN** all implementation, verification, and Review gates pass
- **THEN** `tasks.md` is reconciled with no unexplained open task
- **AND** required design/closeout documentation is updated
- **AND** the change is archived when repository completion semantics allow it
- **AND** strict validation passes after archive

#### Scenario: Deployment or release remains
- **WHEN** repository policy requires deployment or release before archival
- **THEN** the change remains active with an explicit owner and resume condition
- **AND** the workflow does not claim the contract is closed

### Requirement: Codex-primary auxiliary-agent collaboration

The workflow SHALL keep Codex as the single owner of routing, approval,
canonical state transitions, evidence acceptance, final verification, and final
completion while allowing Antigravity CLI and Grok CLI to serve as explicitly
assigned batch executors or independent reviewers.

External collaboration SHALL use schema version 4 to bind immutable
`executor_agent`, `independent_reviewer_agent`, and `decision_owner` identities;
Report and Review evidence SHALL bind the producing agent identity and role.
Canonical agent identities SHALL be exactly `codex`, `antigravity-cli`, or
`grok-cli`, and `decision_owner` SHALL be `codex`.

#### Scenario: Auxiliary implementation and Review are separated
- **GIVEN** both auxiliary CLIs are available for a standard or strict external batch
- **WHEN** one auxiliary agent implements the batch
- **THEN** the other assigned auxiliary agent SHALL independently review its diff, Report,
  contract, and evidence
- **AND** Codex audits both outputs before recording the authoritative transition

#### Scenario: Second auxiliary reviewer is unavailable
- **GIVEN** a standard or strict external batch has an auxiliary executor
- **WHEN** the other auxiliary CLI cannot Review
- **THEN** Codex performs the distinct Review pass
- **AND** the batch is `BLOCKED` if no distinct reviewer is available
- **AND** the existing standard or strict contract is not downgraded by waiver

#### Scenario: Same auxiliary agent attempts independent self-review
- **WHEN** executor and independent reviewer identities are equal, or evidence
  identity/role does not match the canonical assignment
- **THEN** validation rejects the Report or Review
- **AND** the batch does not advance

#### Scenario: Unknown identity or non-Codex decision owner
- **WHEN** a contract uses an identity outside the canonical enum or sets
  `decision_owner` to a value other than `codex`
- **THEN** validation rejects the contract
- **AND** no evidence or state transition is accepted

#### Scenario: Auxiliary reviewer claims completion
- **WHEN** an auxiliary reviewer reports `PASS` or claims the whole task complete
- **THEN** its result remains advisory evidence
- **AND** canonical state and final completion do not advance until Codex runs the
  required verification and records its own Review decision

#### Scenario: Review finding requires correction
- **WHEN** either auxiliary Review or Codex Review contains an actionable finding
- **THEN** the same scope returns to correction and verification
- **AND** a fresh Review is required before promotion or completion

#### Scenario: Active schema-3 contract exists during upgrade
- **WHEN** pre-deployment inventory finds an active schema-3 canonical status
- **THEN** schema-4 deployment is `BLOCKED` until the v3 workflow reaches its
  existing `complete` terminal state
- **AND** immutable v3 state is not rewritten or silently migrated
- **AND** an ignore list or chat-only abandonment cannot bypass the block

### Requirement: Post-optimization cross-CLI synchronization gate

The workflow SHALL, after either core workflow skill or its shared governance
rules change, synchronize every declared required runtime target and verify
source parity or discovery before claiming the global skill optimization
complete.

#### Scenario: All three runtimes are required
- **GIVEN** Codex, Antigravity CLI, and Grok CLI are declared required targets
- **WHEN** source validation and Review pass
- **THEN** both core skills are synchronized to all three runtime roots
- **AND** each target passes its compatible validator or discovery check
- **AND** final completion remains blocked until cross-runtime parity passes

#### Scenario: A target is unavailable
- **WHEN** a required runtime is missing, stale, undiscoverable, or fails validation
- **THEN** synchronization status is `BLOCKED`
- **AND** the workflow records the target, reason, owner, and resume condition
- **AND** it does not claim global skill optimization complete

#### Scenario: Target is explicitly not applicable
- **WHEN** an uninstalled, unsupported, or user-excluded target is declared
  `not-applicable` before synchronization
- **THEN** the decision includes owner, evidence, non-blank reason, and resume condition
- **AND** completion may proceed without that target only if all remaining
  required targets pass

#### Scenario: Failure is mislabeled not applicable
- **WHEN** an installed required target is stale, undiscoverable, or fails validation
- **THEN** the target remains `BLOCKED` rather than `not-applicable`
- **AND** global skill optimization cannot be called complete

#### Scenario: Repository-only documentation changes
- **WHEN** only README, changelog, tests, design history, or archived OpenSpec files change
- **THEN** no runtime synchronization is required
- **AND** the ordinary repository validation and Review rules still apply

### Requirement: Safe semantic global-rule alignment

The workflow SHALL keep one versioned, stable-ID governance invariant block
aligned across Codex, Antigravity CLI, and Grok CLI while preserving native
overlays and excluding sensitive or runtime-owned configuration from synchronization.

#### Scenario: Global rule files use different native formats
- **WHEN** the three CLIs use different filenames, precedence rules, or tool syntax
- **THEN** the shared governance invariants remain equivalent
- **AND** only a single begin/end marker block is replaced
- **AND** CLI-specific bytes outside that block remain unchanged

#### Scenario: Portable skill parity
- **WHEN** a portable skill file is synchronized
- **THEN** its relative path and SHA-256 match the canonical source manifest
- **AND** drift blocks the sync gate

#### Scenario: Sensitive category enters a sync manifest
- **WHEN** a proposed sync includes credentials, auth/token files, sessions,
  history, logs, caches, model settings, hooks, MCP secrets, or CLI binaries
- **THEN** validation rejects the manifest
- **AND** no sensitive category is copied to another runtime

#### Scenario: Unsafe source or destination path
- **WHEN** a manifest path is absolute, traverses its declared root, resolves
  through a symlink outside that root, or is not a regular file
- **THEN** validation rejects the synchronization before any target replacement
- **AND** diagnostics identify only the path/category without printing sensitive content

### Requirement: Capability-profile routing and bounded authority

The workflow SHALL route agent work using stable capability profiles rather
than concrete model names and SHALL enforce each profile's decision-authority
ceiling.

#### Scenario: Low executor encounters ambiguity
- **GIVEN** a `mechanical-low` executor receives a bounded task
- **WHEN** it encounters an unexpected failure, contract ambiguity, security
  field, forbidden file, or required design decision
- **THEN** it returns `BLOCKED` to the control plane
- **AND** it does not expand scope or choose an architecture

#### Scenario: Medium executor reaches an authority boundary
- **GIVEN** a `cohesive-medium` executor implements an approved slice
- **WHEN** the work would change OpenSpec scope, risk, acceptance, production
  authority, or completion state
- **THEN** it stops and escalates to `control-plane-high`
- **AND** the existing approval is not silently broadened

#### Scenario: Model metadata changes
- **WHEN** the concrete model or vendor used for a profile changes
- **THEN** authorization and evidence identity remain unchanged
- **AND** model metadata does not grant decision authority

### Requirement: Schema-5 product, instance, and role identity

New governed external contracts SHALL use schema 5 to separate agent product,
instance, role, capability profile, and control-plane ownership.

#### Scenario: Same product uses separate instances
- **GIVEN** two Codex instances serve as executor and independent reviewer
- **WHEN** schema-5 evidence is validated
- **THEN** their `agent_instance_id` values differ and match their assigned roles
- **AND** product equality does not permit executor self-review

#### Scenario: Instance or role impersonation
- **WHEN** Report or Review evidence has the wrong product, instance, role, or
  capability profile for the canonical assignment
- **THEN** validation rejects the evidence
- **AND** canonical state does not advance

#### Scenario: Active schema-4 contract exists
- **WHEN** deployment inventory finds an active schema-4 Handoff
- **THEN** schema-5 deployment is `BLOCKED` until that contract reaches its
  existing terminal state
- **AND** the v4 contract is not rewritten, ignored, or silently migrated

### Requirement: Layered authorization and Confirmation Leases

The workflow SHALL distinguish tool/platform, scope/workflow, and
business/production authorization and SHALL reuse only a valid scope-bound
Confirmation Lease.

#### Scenario: Platform command permission already exists
- **GIVEN** the platform already permits a safe test command
- **WHEN** the same approved artifact revision and scope reruns that command
- **THEN** the workflow does not request a duplicate chat confirmation
- **AND** it still records the verification result

#### Scenario: Platform permission meets production deletion
- **GIVEN** a shell prefix can execute a deletion command
- **WHEN** the task would delete production data or perform another human-only
  business action
- **THEN** the workflow requires explicit business/production authorization
- **AND** platform permission cannot satisfy that gate

#### Scenario: Confirmation Lease remains valid
- **WHEN** read-only checks, tests, diff review, or the same finding's
  fix/verify/Review loop stay within the bound revision, scope, and risk
- **THEN** the lease is reused without repeated confirmation

#### Scenario: Confirmation Lease is invalidated
- **WHEN** scope, acceptance, risk, production impact, credentials, external
  side effects, destructive Git, evidence assumptions, or the user's decision changes
- **THEN** the lease expires
- **AND** the affected higher-level authorization is requested again

### Requirement: Decision provenance and governed learning candidates

Material decisions SHALL retain an allowed provenance value, and corrections
SHALL enter a Learning Candidate Pipeline before any global Skill evolution.

#### Scenario: User accepts an AI recommendation
- **WHEN** the control plane proposes an option and the user approves it
- **THEN** provenance is `ai-proposed/user-approved`
- **AND** it is not recorded as `user-originated`

#### Scenario: One low-risk correction occurs
- **WHEN** the user corrects task-local wording once
- **THEN** the workflow creates or updates a task-local Candidate Card
- **AND** it does not automatically modify a global Skill

#### Scenario: Global candidate meets evidence threshold
- **WHEN** an invariant has two independent reproductions or one high-severity
  security, integrity, or false-PASS event
- **THEN** the workflow may create a Self-Evolution proposal candidate
- **AND** implementation still requires explicit OpenSpec approval, TDD,
  forward-tests, Review, and runtime synchronization

#### Scenario: Decision is deferred or revoked
- **WHEN** the user defers or revokes a prior decision
- **THEN** provenance and lease status record that transition
- **AND** stale approval cannot authorize later work

### Requirement: Governed manual external execution

State-changing standard or strict work SHALL use the governed Handoff lifecycle
even when a Brief is manually copied to another CLI.

#### Scenario: User manually copies a standard Brief
- **WHEN** an external agent receives the Brief through copy/paste rather than a
  dispatch tool
- **THEN** the Brief still binds canonical status, instance, profile, allowed
  files, abort conditions, evidence, and Report path
- **AND** the work is not downgraded to standalone mode

#### Scenario: Executor reports DONE or PASS
- **WHEN** an executor claims its batch or the whole task is complete
- **THEN** the claim remains non-authoritative Report evidence
- **AND** only the control plane may record promotion or final completion after Review

### Requirement: High independent Review and claim-to-mechanism evidence

For standard and strict work, the control plane SHALL perform or consume a
distinct High Review that examines actual implementation mechanisms rather than
only replaying executor commands.

#### Scenario: Executor tests pass but a copied field is lost
- **WHEN** the executor Report says PASS and focused tests pass
- **THEN** High Review traces the copy/transform/wiring chain
- **AND** it returns `FAIL` if the actual diff loses a required field

#### Scenario: Unit tests miss an adversarial input
- **WHEN** existing tests pass but an independent bounded-input probe reproduces
  a crash or contract violation
- **THEN** High Review blocks promotion
- **AND** correction, verification, and a fresh Review are required

#### Scenario: Metadata claim lacks a mechanism
- **WHEN** a Report claims concurrency, restart, recovery, or another behavior
  based only on labels or metadata
- **THEN** Review traces the claim to the runner or production mechanism
- **AND** unsupported claims cannot pass

### Requirement: Profile-weighted workflow remains proportionate

The workflow SHALL preserve compact, standard, and strict evidence weight while
enforcing the same approval and completion invariants. Compact low-risk
mechanical work MAY remain inline with focused verification and concise Review
and SHALL NOT create an unnecessary canonical lease. Standard multi-step work
SHALL retain distinct Review and its required critical evidence. Strict real
evidence and explicit human business gates SHALL remain mandatory for its
triggering effects; mocks or platform permission SHALL NOT replace them.

The workflow SHALL use the smallest design, Plan detail, artifact set, and
verification effort adequate for approved behavior and actual changed effects.
It SHALL reuse existing rules, templates, validators, fixtures, and tests before
creating new machinery.

For OpenSpec-backed work, Plan completeness SHALL mean no unresolved material
choice and no non-executable step. Each business slice SHALL identify exact
files/responsibilities, interfaces or signatures, contract/acceptance references,
RED/GREEN intent, exact critical commands, rollback, and stop conditions. It
SHALL NOT require complete implementation bodies when those items make execution
deterministic; complete bodies remain required when omission leaves a material
choice unresolved.

Risk SHALL follow changed effects rather than mere substrate usage. Reading
persistence through an existing private read-only boundary SHALL NOT alone mean
persistence semantics change. Strict SHALL remain mandatory for changes to
security/auth, public API/schema, persistence semantics, migrations, write paths,
deployment/rollback, deletion/recovery, cross-tenant behavior, or production
authority. Any profile change SHALL end focused eligibility and require full
review.

#### Scenario: Compact mechanical task

- **WHEN** a low-risk deterministic task has no open architecture, security,
  persistence-semantics, production, or public-contract decision
- **THEN** it may remain inline with focused verification and concise Review
- **AND** no unnecessary canonical lease artifact is created

#### Scenario: Standard multi-step task

- **WHEN** a multi-step change has no strict trigger
- **THEN** standard critical evidence and distinct Review remain required
- **AND** Plan proportionality does not downgrade the Review gate

#### Scenario: Strict authorization-sensitive task

- **WHEN** work changes real credentials, authorization, production, migration,
  deletion, release, rollback, recovery, or another strict effect
- **THEN** strict real evidence and explicit human business gates apply
- **AND** mocks or platform permissions cannot replace them

#### Scenario: Executable slice does not duplicate implementation

- **GIVEN** a slice contains exact boundaries, interfaces, acceptance, TDD
  commands, rollback, and stop conditions
- **WHEN** no material implementation decision remains
- **THEN** the Plan may reference approved contract text instead of reproducing
  complete source bodies
- **AND** placeholder validation still rejects unresolved work

#### Scenario: Private read-only persistence consumer

- **GIVEN** a change uses an existing private read-only persistence boundary
- **AND** changes no strict-triggering effect
- **WHEN** evidence profile is classified
- **THEN** substrate usage alone does not force strict
- **AND** required real read-only probes remain mandatory

#### Scenario: Existing strict lineage cannot be downgraded silently

- **GIVEN** an approved lineage is strict
- **WHEN** correction proposes a lower profile
- **THEN** focused recheck is forbidden
- **AND** full control-plane review is required

### Requirement: Phase-aware Superpowers activation

The workflow SHALL select Superpowers sub-skills from the current task phase,
unresolved material decisions, and implementation risk. Generic creation or
modification wording alone SHALL NOT activate a sub-skill.

#### Scenario: Broad skill metadata also matches

- **GIVEN** a state-changing request matches both the change gate and broad Superpowers metadata
- **WHEN** skill routing begins
- **THEN** the shared managed governance rule routes the request through change-gate phase classification first
- **AND** only the Superpowers sub-skills selected by that classification apply to the current phase
- **AND** a selected sub-skill retains its complete rules and HARD-GATE behavior

#### Scenario: Fully specified proposal-only change

- **GIVEN** the user requests only OpenSpec proposal/spec/design/tasks artifacts
- **AND** repository facts plus the request define a testable contract without a material unresolved decision
- **WHEN** Gate 0 classifies the current phase
- **THEN** it records no implementation Superpowers sub-skill for proposal drafting
- **AND** the workflow creates and strictly validates the OpenSpec artifacts
- **AND** it stops for approval of the exact change-id before implementation

#### Scenario: Material proposal ambiguity remains

- **GIVEN** repository inspection cannot resolve a choice that changes scope, security, compatibility, data lifecycle, production authority, or testable acceptance
- **WHEN** the proposal contract would otherwise choose that behavior for the user
- **THEN** the workflow invokes `superpowers:brainstorming`
- **AND** preserves its HARD-GATE after invocation
- **AND** records the accepted decision in the single OpenSpec design/spec contract

#### Scenario: Bounded proposal assumption

- **GIVEN** a missing proposal detail is reversible at approval time
- **AND** it is visible in the proposal/design
- **AND** it does not decide security, compatibility, destructive migration, data lifecycle, production authority, or testable acceptance
- **WHEN** the proposal is drafted
- **THEN** the workflow MAY record that detail as an explicit bounded assumption
- **AND** SHALL NOT invoke brainstorming solely because that assumption exists

#### Scenario: Approved implementation begins

- **GIVEN** the user has approved the exact OpenSpec change-id and scoped contract
- **WHEN** the task transitions from proposal-only to implementation
- **THEN** Gate 0 is refreshed for the implementation phase
- **AND** multi-slice, strict, or external work retains its required planning, TDD, Preflight, Review, evidence, and verification discipline

### Requirement: Model-independent workflow weight

The workflow SHALL NOT use a concrete model, vendor, or version name as a reason
to bypass or require approval, evidence, Review, verification, or a Superpowers
sub-skill. Workflow weight SHALL follow task facts and stable capability/risk
profiles.

#### Scenario: Strong model is selected

- **WHEN** a stronger or newer model executes a proposal-only or implementation task
- **THEN** phase-aware routing applies without adding ceremony solely because the model changed
- **AND** the model identity does not remove any gate required by the task's contract or risk

### Requirement: Request-scoped brief OpenSpec Review

Standalone `codex-brief-antigravity-review` SHALL run only for the current
explicit wording or read-only Review request. It SHALL default to a concise,
findings-first OpenSpec artifact Review and SHALL NOT auto-chain after change
generation.

#### Scenario: Change generated without a Review request

- **GIVEN** OpenSpec artifacts have been produced and validated
- **WHEN** the current user request does not ask for standalone Review
- **THEN** the companion skill is not invoked automatically
- **AND** no duplicate Review ceremony or Handoff artifact is created

#### Scenario: Explicit standalone OpenSpec Review

- **WHEN** the user explicitly requests a read-only Review of proposal, spec, design, and tasks
- **THEN** the companion inspects proposal scope, spec scenarios, design decisions and risks, task traceability, and cross-artifact consistency
- **AND** reports scope/evidence, actionable findings, verdict, and next action in brief form
- **AND** omits governance narration that does not change the result or next action
- **AND** creates no Handoff and makes no implementation or final-completion decision

#### Scenario: Valid Handoff exists

- **GIVEN** a valid canonical Handoff Contract exists
- **WHEN** the request dispatches, audits, retries, recovers, or promotes that external batch
- **THEN** the complete handed-off lifecycle remains in force
- **AND** standalone brevity does not remove required artifacts, evidence, or state transitions

### Requirement: Conditional project context discovery

The workflow SHALL run a Domain Context Check before material-choice and
implementation routing whenever affected domain terms, actors, boundaries,
states, or lifecycle may change. It SHALL invoke `grill-with-docs` only when
repository inspection leaves domain language unclear or conflicting, and SHALL
use equivalent built-in Discovery First rules when that skill is unavailable.

#### Scenario: Clear localized task

- **GIVEN** repository context defines the affected language and boundaries
- **AND** the task introduces no new or conflicting domain concept
- **WHEN** Gate 0 classifies the request
- **THEN** the workflow records the scoped context result
- **AND** does not invoke `grill-with-docs` solely because files will change

#### Scenario: Domain language remains ambiguous

- **GIVEN** repository inspection cannot resolve a term, actor, boundary, state,
  or lifecycle meaning that affects the contract
- **WHEN** the workflow reaches the Domain Context Check
- **THEN** it invokes `grill-with-docs` when installed
- **AND** otherwise follows the complete portable Discovery First procedure
- **AND** stabilizes domain language before choosing material solution behavior

#### Scenario: Canonical context is intentionally ignored

- **GIVEN** a Git repository designates `CONTEXT.md` as shared project knowledge
- **WHEN** ignore rules exclude that file from the repository change surface
- **THEN** the context checkpoint reports a project-knowledge finding
- **AND** the ignored local copy cannot by itself satisfy durable promotion
- **AND** no staging, commit, or push occurs without separate user authorization

### Requirement: Governed project-local learning promotion

Corrections and Review findings SHALL enter a project learning audit. The
workflow SHALL require project-local promotion after two independent
correction/Review signals establish the same generalized invariant, or after one
high-severity security, integrity, data-loss, or false-PASS event establishes
it. A user request to archive and distill the session SHALL always run Project
Learning Closeout and SHALL promote every confirmed project-local key point.

#### Scenario: Repeated correction and independent Review find a foundation issue

- **GIVEN** one or more human corrections expose an agent's wrong assumption
- **AND** a distinct Review observation independently confirms the same
  foundational, easy-to-miss project invariant
- **WHEN** the Candidate Card classifies the evidence
- **THEN** the project-local promotion threshold is met
- **AND** final completion remains blocked until promotion and enforcement pass

#### Scenario: One high-severity event occurs

- **WHEN** a single correction or Review finding establishes a security,
  integrity, data-loss, or false-PASS invariant
- **THEN** project-local promotion is mandatory without waiting for recurrence
- **AND** the high-severity evidence does not automatically authorize a global
  Skill change

#### Scenario: One low-risk task-local correction occurs

- **WHEN** a single low-risk correction affects only the current task and does
  not establish a project-local invariant
- **THEN** it remains in the current Plan, Review, or session summary
- **AND** it does not force permanent project documentation or block completion

#### Scenario: User requests session archive and distillation

- **GIVEN** implementation and Review have produced correction history
- **WHEN** the user asks the current session to archive and distill its bug-fix
  experience
- **THEN** the workflow runs Project Learning Closeout before final completion
- **AND** promotes every confirmed project-local key point through the project's
  normal change path even if the automatic threshold was not reached
- **AND** a chat-only archive summary cannot substitute for repository promotion

### Requirement: Layered durable knowledge and executable enforcement

The workflow SHALL classify promoted knowledge by responsibility. It SHALL keep
domain semantics in `CONTEXT.md`, engineering or agent-operating invariants in
project guidance, qualifying hard-to-reverse trade-offs in ADRs, and
mechanically enforceable behavior in deterministic regression tests or
validators. Candidate evidence SHALL be summarized without persisting sensitive
conversation content.

#### Scenario: One lesson contains semantic and implementation knowledge

- **GIVEN** a corrected bug reveals both a project-specific semantic truth and
  an easy-to-miss implementation mechanism
- **WHEN** the lesson is promoted
- **THEN** `CONTEXT.md` receives only the term, meaning, relationship, or resolved
  ambiguity
- **AND** engineering guidance receives the generalized implementation invariant
- **AND** neither artifact duplicates the full incident chronology

#### Scenario: The invariant is mechanically enforceable

- **WHEN** a prior wrong assumption can be represented by a deterministic input,
  state transition, schema, or validator condition
- **THEN** promotion includes a regression test or validator that rejects it
- **AND** prose-only documentation cannot satisfy the completion gate

#### Scenario: Mechanical enforcement is impossible

- **WHEN** the Candidate Card demonstrates that deterministic enforcement is not
  practical
- **THEN** it records a non-empty reason and an explicit adversarial Review
  scenario
- **AND** the promotion still requires focused verification and Review PASS

### Requirement: Learning-aware completion and archive order

The workflow SHALL complete required Project Learning Closeout before fresh
final verification, final Review, OpenSpec task reconciliation/archive, and the
session archive summary. Learning artifacts added during closeout SHALL enter
the changed-file inventory and ordinary verification/Review loop.

#### Scenario: Required learning remains only in conversation

- **GIVEN** a mandatory or explicitly requested project-local promotion exists
- **WHEN** the generalized invariant remains only in chat, Report, or Review
  output
- **THEN** final completion is `BLOCKED`
- **AND** the workflow does not reconcile/archive the change as complete

#### Scenario: Learning closeout adds project artifacts

- **WHEN** Project Learning Closeout updates context, engineering guidance,
  Candidate Cards, tests, or validators
- **THEN** focused verification and Review cover those changes
- **AND** fresh final verification and final Review occur after that PASS
- **AND** the final session summary references the durable result rather than
  becoming its only storage location

#### Scenario: External reviewer identifies the candidate

- **WHEN** an external reviewer reports a potential project-local invariant
- **THEN** its finding remains an evidence input
- **AND** the Codex control plane classifies, promotes, and verifies the candidate
- **AND** the reviewer cannot self-authorize promotion or completion

### Requirement: Unambiguous branch-completion worktree policy

The workflow SHALL define one consistent worktree outcome for every
`finishing-a-development-branch` option. Option 2 SHALL preserve the feature
worktree after push/PR creation, and automatic worktree cleanup SHALL apply only
to Options 1 and 4. These rules SHALL NOT grant Git, publication, deletion, or
cleanup authority that the user has not explicitly provided.

#### Scenario: Option 2 creates a pull request

- **GIVEN** tests pass and the user explicitly selects and authorizes Option 2
- **WHEN** the branch is pushed and a pull request is created
- **THEN** the feature worktree is preserved
- **AND** no branch or worktree cleanup runs automatically

#### Scenario: Contradictory cleanup guidance returns

- **WHEN** any active Option 2 instruction says to clean up its worktree while
  another active instruction says to preserve it
- **THEN** deterministic validation or regression testing fails
- **AND** the workflow cannot claim the Superpowers contract synchronized

#### Scenario: Worktree cleanup lacks authority

- **WHEN** a plan or branch-finishing route includes worktree removal without
  the required selected option and user authority
- **THEN** Preflight is `BLOCKED`
- **AND** platform permission or skill text does not authorize the removal

### Requirement: Canonical result-oriented Completion Contract

The Router SHALL own one canonical whole-task Completion Contract. It SHALL
define the successful terminal result, fresh evidence, final Review, correction,
Project Learning, OpenSpec reconciliation/archive, runtime synchronization,
Git/publication, stop, and residual-risk obligations. Other workflow artifacts
MAY retain route-specific batch evidence and concise safety reminders, but SHALL
reference rather than independently redefine the normative whole-task checklist.

#### Scenario: Whole-task completion is evaluated

- **WHEN** the control plane decides whether the task is complete
- **THEN** it evaluates the canonical Completion Contract
- **AND** requires fresh final evidence, final Review PASS, no unresolved
  actionable finding, required learning promotion, OpenSpec reconciliation, and
  required runtime synchronization

#### Scenario: External batch Review passes

- **WHEN** the final external batch receives Review PASS
- **THEN** the Companion returns `awaiting-final-verification`
- **AND** batch PASS does not satisfy the Router-owned Completion Contract

#### Scenario: A secondary artifact diverges

- **WHEN** a secondary workflow artifact defines a conflicting whole-task
  completion condition or loses its canonical pointer
- **THEN** deterministic validation fails
- **AND** neither definition may be used to claim completion

#### Scenario: Entry discovery remains available

- **WHEN** a fresh session selects the Router for a completion decision
- **THEN** Router metadata/body identifies its final-completion ownership and
  the canonical Completion Contract
- **AND** moving detailed obligations to a reference does not hide the trigger

### Requirement: Evidence-gated Companion route isolation

`codex-brief-antigravity-review` SHALL keep Standalone Lightweight and
Handed-off External Execution mutually exclusive. Its complete role assignment
section and `ROLE_FIRST_REVIEW_CLASSIFICATION` body SHALL reside in a reference
read only for Handed-off External Execution. The main `SKILL.md` SHALL NOT inject
that body into Standalone Lightweight context. Standalone Lightweight Review
output SHALL contain only scope, findings, `PASS/FAIL/BLOCKED`, and next action;
scope SHALL identify the evidence actually inspected. Its verdict SHALL remain
advisory and SHALL NOT constitute batch promotion or final completion.

With a valid Handoff Contract, the complete existing lifecycle, role assignment,
schema-6, identity, independence, evidence, correction, transition, control-plane
ownership, and final-return requirements SHALL remain mandatory and unchanged.
Moving text SHALL NOT delete or weaken any Handoff governance requirement.

The Companion repository has no `openspec/`; this delta SHALL govern these targets:

- `/Users/elvis/file/develop/opensource/codex-brief-antigravity-review/SKILL.md`
- `/Users/elvis/file/develop/opensource/codex-brief-antigravity-review/references/handed-off-external-execution.md`

#### Scenario: Standalone wording or read-only Review

- **GIVEN** the user requests standalone read-only Review and no valid Handoff route is active
- **WHEN** the Companion is selected
- **THEN** it SHALL NOT load the Handed-off role assignment or ROLE_FIRST classification reference
- **AND** it SHALL output only scope, findings, `PASS/FAIL/BLOCKED`, and next action
- **AND** its verdict SHALL NOT authorize implementation or canonical state changes

#### Scenario: Valid Handoff route is selected

- **GIVEN** a valid canonical Handoff Contract exists
- **WHEN** dispatch, audit, retry, recovery, or batch promotion selects Handed-off External Execution
- **THEN** the complete Handed-off reference, including role assignment and ROLE_FIRST classification, SHALL be read
- **AND** all existing Handoff governance SHALL remain enforced without omission

#### Scenario: Runtime supports lazy reference loading

- **WHEN** reproducible runtime evidence proves inactive Companion references are not loaded
- **THEN** the thin entry and Handed-off-only reference SHALL preserve both route contracts
- **AND** parity checks SHALL cover both routes without changing Handoff authority

#### Scenario: Runtime injects the whole activated body

- **WHEN** a runtime injects the complete activated main SKILL.md body
- **THEN** role assignment and ROLE_FIRST classification SHALL be absent from that main body and reside in the Handed-off-only reference
- **AND** if the runtime also injects inactive references, context isolation SHALL remain unverified rather than be claimed successful
- **AND** this change SHALL NOT authorize a split into new skill entrypoints

#### Scenario: Runtime loading is unobservable

- **WHEN** a required runtime exposes no reproducible Skill/reference loading evidence
- **THEN** its loading result SHALL remain `UNKNOWN`
- **AND** file size alone SHALL NOT establish context isolation or token savings

#### Scenario: Text inspection is not runtime evidence

- **WHEN** only entry text and reference placement have been inspected
- **THEN** the result SHALL establish only textual contract conformance
- **AND** it SHALL NOT claim observed runtime loading behavior, measured token savings, or whole-task completion

### Requirement: Measured prompt-load and prompt-collision evidence

Prompt-load optimization SHALL distinguish observed runtime loads, exact-text
tokenizer measurements, and static file-size estimates. Prompt-collision
forward-tests SHALL verify observable routing, Git authority, and selected
Superpowers HARD-GATE behavior without asserting hidden reasoning.

#### Scenario: Token reduction is claimed

- **WHEN** implementation claims a prompt-token reduction
- **THEN** evidence identifies the exact loaded text or runtime trace, input
  hashes, tokenizer/encoding when used, scenario, and uncertainty
- **AND** byte or word counts alone are labelled estimates rather than token facts

#### Scenario: Proposal-only wording matches broad metadata

- **GIVEN** a fully specified proposal-only request also matches broad
  Superpowers metadata
- **WHEN** an isolated routing forward-test runs
- **THEN** Gate 0 selects no implementation sub-skill for proposal drafting
- **AND** the test does not infer that unrelated sub-skills loaded from metadata
  matching alone

#### Scenario: Material decision requires brainstorming

- **GIVEN** repository facts leave a material scope, security, compatibility,
  data-lifecycle, production-authority, or acceptance choice unresolved
- **WHEN** the routing forward-test runs
- **THEN** brainstorming is selected
- **AND** its complete HARD-GATE remains observable in the resulting behavior

#### Scenario: Plan contains unauthorized Git mutation

- **GIVEN** the current user has not authorized Git mutation
- **WHEN** a plan contains `git add`, commit, push, reset, clean, branch deletion,
  or worktree removal
- **THEN** Preflight removes or blocks the step before implementation
- **AND** a paired authorized scenario is not falsely rejected solely because
  the command text exists

#### Scenario: Prompt-load evidence is unavailable

- **WHEN** no supported mechanism can observe the loaded Skill/reference content
- **THEN** the workflow records the limitation and residual risk
- **AND** it does not report a measured optimization PASS

### Requirement: Governed Caveman Lite output profile

The Router SHALL provide an opt-in `governed-caveman-lite` presentation profile
that can be activated with the canonical conversational phrase
`OpenSpec 精简模式`. The profile SHALL use concise professional full sentences,
SHALL remain active only for the current conversation until disabled with
`OpenSpec 正常模式`, and SHALL work without a separately installed Caveman
skill.

The profile SHALL NOT alter request routing, OpenSpec approval, Superpowers
selection, evidence profiles, Handoff state, Review, verification, completion,
Git authority, or publication authority. Protected governance artifacts and
safety-critical text SHALL remain structurally complete.

#### Scenario: User enables the profile with the task

- **WHEN** the user sends `OpenSpec 精简模式：<任务>`
- **THEN** the Router handles the task under its normal governance route
- **AND** ordinary chat uses concise professional full sentences
- **AND** no separate Caveman skill is required

#### Scenario: User enables the profile before the task

- **WHEN** the user sends `OpenSpec 精简模式` before a later task
- **THEN** the profile applies to later ordinary responses in the same conversation
- **AND** the mode creates no workflow state or evidence artifact

#### Scenario: User disables the profile

- **GIVEN** the profile is active
- **WHEN** the user sends `OpenSpec 正常模式`
- **THEN** later responses return to normal output style
- **AND** this latest explicit user instruction controls Router prose even if a
  Caveman-style instruction was previously active
- **AND** routing, approval, evidence, and task state remain unchanged

#### Scenario: Conversation ends

- **GIVEN** the profile is active
- **WHEN** a new conversation begins
- **THEN** the Router starts in normal output mode
- **AND** no account, repository, or runtime preference is inferred

#### Scenario: Protected governance content is produced

- **GIVEN** the profile is active
- **WHEN** the Router produces Gate 0, a mandatory governance-step or approval
  field, an OpenSpec artifact, implementation plan, Handoff contract, evidence
  artifact, state transition, final verification, final Review, critical
  command, rollback instruction, security warning, or destructive confirmation
- **THEN** every required field and ordering constraint remains present
- **AND** governance clarity and safety override output compression

#### Scenario: Default Router request omits the phrase

- **WHEN** a normal Router request does not explicitly enable the profile
- **THEN** the new profile is not forced on
- **AND** existing output behavior remains compatible

### Requirement: Codex-specific Superpowers meta-entry boundary

The Codex installation SHALL make `superpowers:using-superpowers` unavailable
for implicit invocation through product-specific metadata while preserving
user-explicit invocation. This host-specific policy SHALL NOT alter the shared
`using-superpowers/SKILL.md` contract or another host's bootstrap behavior.

#### Scenario: Ordinary fresh-session question

- **GIVEN** a fresh Codex session receives an ordinary question that requires no
  state-changing governance or matching domain Skill
- **WHEN** Codex performs native Skill discovery
- **THEN** product metadata and its fixture show
  `superpowers:using-superpowers` is unavailable for implicit invocation
- **AND** the question is answered without exhibiting the Router or Superpowers
  meta-workflow
- **AND** actual prompt-load absence is claimed only from supported path/hash
  evidence; otherwise load state is `UNKNOWN`

#### Scenario: User explicitly requests the meta-entry

- **WHEN** the user explicitly invokes `$superpowers:using-superpowers`
- **THEN** Codex loads the complete `using-superpowers` Skill
- **AND** explicit-only metadata does not make the Skill unavailable

#### Scenario: Codex-only metadata is applied

- **GIVEN** the source-managed Superpowers checkout is also the symlink-discovered
  Codex runtime target
- **WHEN** the invocation boundary is implemented or synchronized
- **THEN** only `skills/using-superpowers/agents/openai.yaml`,
  `docs/README.codex.md`, and
  `tests/codex/using-superpowers-invocation-policy.test.js` change for this
  boundary
- **AND** the shared `using-superpowers/SKILL.md` bytes and non-Codex
  Superpowers discovery or invocation metadata remain unchanged

#### Scenario: Superpowers delta is prepared before live application

- **WHEN** RED/GREEN implementation and source validation run
- **THEN** they use a non-discoverable structured copy of the exact live
  Superpowers pre-state without Git mutation
- **AND** the reviewed three-path delta is applied once to the combined
  source/runtime target only after live path/hash preconditions and backups pass

#### Scenario: Invocation-boundary rollback is required

- **WHEN** source validation, fresh-session behavior, or runtime verification
  fails after the Codex metadata is applied
- **THEN** the exact pre-change source and runtime metadata state is restored
- **AND** no fetch, merge, reset, clean, commit, push, or unrelated checkout
  mutation is used as the rollback mechanism

### Requirement: Evidence-bounded Router selection of Superpowers methods

The Router SHALL own the normative selection of zero or more Superpowers
methods for governed work. It SHALL NOT require the user to name each selected
method, and it SHALL NOT make a Router-required child explicit-only unless a
supported Codex runtime proves native Router-to-child loading. User-explicit
method requests SHALL remain subordinate to workflow, Git, and completion
authority.

#### Scenario: Native nested loading is unsupported

- **GIVEN** an isolated supported-runtime probe shows user-explicit child
  activation succeeds but Router-to-explicit-only-child activation is blocked
- **WHEN** the Codex invocation policy is implemented
- **THEN** Router-required child Skills remain eligible for native implicit
  matching as defense in depth
- **AND** the workflow does not claim mechanical suppression or complete Router
  loading of those children

#### Scenario: Future nested-loading policy is proposed

- **WHEN** a later change proposes making a Router-required child explicit-only
- **THEN** repeatable evidence identifies the loaded Router and complete child by
  path or hash without shell/filesystem fallback or user `$child` input
- **AND** it proves an unselected child remains absent and missing or duplicate
  Router state fails closed
- **AND** the new policy receives its own approved scope before implementation

#### Scenario: User explicitly requests a state-changing sub-skill

- **GIVEN** the user explicitly invokes a `$superpowers:*` method for work that
  may change files or behavior, mutate Git, or decide whole-task completion
- **WHEN** the method request is evaluated
- **THEN** the Router completes Gate 0 before the method runs
- **AND** the method request grants no independent workflow, Git, business, or
  completion authority

#### Scenario: Required Router is missing or ambiguous

- **WHEN** state-changing, Git, or completion work cannot load exactly one
  applicable Router contract
- **THEN** the governed work is `BLOCKED`
- **AND** no child Skill continues on implicit or user-explicit activation alone

#### Scenario: Portable explicit-method precedence is synchronized

- **WHEN** the strengthened explicit-method authority rule is implemented
- **THEN** versioned `CCG-014` covers both broad metadata and user-explicit
  `$superpowers:*` requests on every declared required runtime
- **AND** managed-rule version 5 retains invariant IDs `CCG-001` through
  `CCG-015` and passes cross-target parity validation

#### Scenario: Diagnose-only work discovers a fix

- **GIVEN** the request is explicitly diagnose-only
- **WHEN** read-only domain inspection or `systematic-debugging` identifies a
  candidate fix
- **THEN** diagnosis stops before any state change
- **AND** the fix is reclassified through the Router before implementation

#### Scenario: Read-only Review is classified

- **WHEN** the user requests ordinary diff, Report, evidence, or non-backend-
  specialty architecture Review without fixes or final-completion authority
- **THEN** ordinary diff, Report, and evidence Review use the Companion
  standalone route, while non-backend-specialty architecture, OpenSpec,
  authorization, and whole-task completion Review remain Router Review-only work
- **AND** only explicit backend architecture specialty intent may use
  `backend-architecture-review` as the bounded read-only exception defined by
  this change

#### Scenario: Proposal-only route is fully specified

- **GIVEN** a proposal-only request has no material unresolved decision
- **WHEN** Gate 0 classifies it
- **THEN** the Router records Superpowers `none`, creates and validates only the
  OpenSpec artifacts, and stops for exact approval
- **AND** implementation planning, TDD, or execution does not begin

#### Scenario: Sub-skill requests another phase

- **WHEN** a selected child requests a later Superpowers phase
- **THEN** control returns to Router classification
- **AND** each phase and Skill is selected at most once for the bounded route
- **AND** unresolved or cyclic selection is `BLOCKED`

#### Scenario: Whole-task completion is requested

- **WHEN** a child Skill supplies verification or Review evidence
- **THEN** the Router-owned Completion Contract evaluates the whole task
- **AND** child evidence alone cannot authorize completion

### Requirement: Explicit lightweight backend architecture Review

The workflow SHALL provide an independent, read-only
`backend-architecture-review` Skill for explicit backend architecture Review
intent. It SHALL evaluate actual project evidence across responsibility
boundaries, interfaces/contracts, dependencies/call chains, data/transactions,
performance/reliability, evolution/complexity, and project consistency. It SHALL
return concise findings-first specialist evidence and prefer the smallest
project-consistent adjustment. It SHALL emit at most three material top-level
bullets total, embed each minimum adjustment in its finding, and omit any
separate or repeated recommendation list.

The Skill SHALL NOT implement, modify files, create OpenSpec or Handoff state,
run TDD or multi-agent orchestration, own task or Completion state, replace
ordinary Review, or authorize Router canonical transitions. Reasonable simple
solutions SHALL pass without invented architecture work. Local installation
SHALL keep the independent sibling repository as the single source and make it
discoverable from every required runtime before the Router route is deployed.

#### Scenario: Explicit backend architecture intent

- **WHEN** the user explicitly asks to Review a backend proposal from
  architecture, design, performance, stability, service/module boundary,
  API/call-chain/transaction, or over-design perspectives
- **THEN** `backend-architecture-review` performs the read-only specialty Review
- **AND** any later Router decision treats its result as bounded evidence only

#### Scenario: Required runtime discovers the specialist

- **GIVEN** the Router runtime contains the explicit specialist route
- **WHEN** that runtime resolves `backend-architecture-review`
- **THEN** its discovery entry resolves exactly to the independent sibling source
- **AND** no copied Router file, second source history, or remote publication is
  introduced

#### Scenario: Ordinary Review wording

- **WHEN** the user asks only to Review a Bugfix Diff, inspect a generic change,
  accept work, or Review the current Plan
- **THEN** the ordinary existing Review route remains selected
- **AND** `backend-architecture-review` is not automatically loaded or invoked

#### Scenario: Simple project-consistent design

- **GIVEN** a small interface design follows the project's existing boundaries
  and has no material contract, transaction, performance, reliability, or
  evolution defect
- **WHEN** the specialist reviews it
- **THEN** it returns `Verdict: PASS` concisely
- **AND** it does not require new services, layers, components, or abstractions

#### Scenario: Material architecture defect

- **GIVEN** a proposal places remote calls in a long transaction, repeats remote
  I/O, confuses responsibilities, or creates an evidenced performance risk
- **WHEN** the specialist reviews it
- **THEN** it reports the material finding before suggestions
- **AND** recommends the smallest correction supported by project evidence

### Requirement: Authorized execution continuity

During an already authorized implementation, the workflow SHALL continue the
next approved pending task while no blocker or new human decision exists.
Completing one subtask, summarizing progress, or naming a next step SHALL NOT be
a stop condition. An advancing turn with executable pending work SHALL perform
at least one task-related action.

The workflow SHALL recover goal, current task, pending work, blockers,
acceptance, and verification from the existing canonical Plan, Status, Handoff,
or equivalent state after context compaction, session recovery, model/agent
switch, or a user message of `继续`. It SHALL NOT infer the next task from the
last chat response or create a second task-state system. Existing Acceptance,
Test, Build, Verification, Evidence, Review, and Completion mechanisms remain
the only Done criteria.

#### Scenario: Pending task without blocker

- **GIVEN** implementation is authorized, approved tasks remain pending, no
  blocker exists, and no new human decision is needed
- **WHEN** one subtask finishes
- **THEN** execution proceeds to the next approved pending task
- **AND** the agent does not ask whether it should continue

#### Scenario: Advancing turn requires action

- **GIVEN** executable approved work remains pending without a blocker
- **WHEN** the agent takes a normal implementation turn
- **THEN** it reads/searches required code, edits, tests/builds, verifies,
  collects evidence, or updates existing canonical state
- **AND** a summary, recommendation, or future plan alone is not progress

#### Scenario: Canonical resume

- **GIVEN** context was compacted, a session or agent changed, or the user says
  `继续`
- **WHEN** execution resumes
- **THEN** the agent recovers the next approved incomplete task from existing
  canonical state and executes it without expanding scope
- **AND** it does not create `.agent/goal.md`, another Task Manager, or a second
  state machine

#### Scenario: Legal stop condition

- **WHEN** approved tasks are complete, state is `BLOCKED`, a new product,
  business, or architecture decision is required, permission/credentials/
  resources are missing, an operation is high-risk/irreversible/out of scope, or
  the user pauses or cancels
- **THEN** execution stops and records the applicable blocker or completion state
- **AND** no platform permission or chat summary bypasses that condition

#### Scenario: Code has been written but evidence is incomplete

- **WHEN** code or instruction text is written but existing Acceptance, Test,
  Build, Verification, or Evidence obligations remain unsatisfied
- **THEN** the task remains in progress
- **AND** it is not marked Done or complete

### Requirement: Conditional minimal implementation

The workflow SHALL apply a lightweight proportionality judgment only when a
proposed implementation or Review fix would materially add abstraction,
component, layer, dependency, or scope. It SHALL select the first adequate option
in this order: Need, Repository Reuse, Stdlib, Platform Native, Existing
Dependency, Small Local Implementation, New Abstraction. A new abstraction or
dependency SHALL NOT be chosen when an earlier project-consistent option
satisfies the approved need.

The judgment SHALL NOT become a mandatory checklist, artifact, gate, or output
for every ordinary Bugfix. It SHALL NOT automatically invoke
`backend-architecture-review`; that Skill remains available only for explicit
backend architecture Review intent.

#### Scenario: Ordinary localized Bugfix

- **GIVEN** an ordinary same-scope Bugfix is adequately solved by an existing
  repository pattern or a small local implementation
- **WHEN** implementation proceeds
- **THEN** no mandatory proportionality ceremony or specialist Review is added
- **AND** the minimal project-consistent fix remains eligible

#### Scenario: Proposed new complexity

- **GIVEN** a proposed solution or Review fix would add a new abstraction,
  component, layer, dependency, or materially wider scope
- **WHEN** an earlier option in the ordered judgment satisfies the approved need
- **THEN** the workflow selects that earlier option
- **AND** it does not add the later complexity for conceptual completeness

### Requirement: Review/Fix convergence boundary

The workflow SHALL retain `Review FAIL -> Fix -> Verify -> Review`. Before
another retry, it SHALL stop mechanically widening fixes when evidence shows the
same finding recurring, fix-induced repeated regression, multiple Review rounds
without convergence, materially conflicting reviewers on the core approach,
probable architecture or requirements-boundary error, expanding fix scope, or
accumulating abstractions, layers, or dependencies for a small need.

The stop SHALL use existing `BLOCKED`, blocker owner/resume condition,
`control-plane-high`, and Review/control-plane mechanisms for one boundary
judgment. It SHALL NOT create `ESCALATED`, a new Finding lifecycle, Quality Gate,
Task Contract, state system, multi-agent flow, or final authority. Ordinary
first-pass findings SHALL continue through the existing same-scope loop.

#### Scenario: Ordinary Review failure remains same-scope

- **GIVEN** a Review returns one actionable same-scope finding without a
  convergence signal
- **WHEN** the finding is accepted
- **THEN** the workflow fixes, verifies, and Reviews it again under the existing
  loop
- **AND** it adds no escalation ceremony or automatic architecture specialist

#### Scenario: Repeated fixes do not converge

- **GIVEN** the same finding or regression has recurred across verified fixes
- **AND** the proposed next fix would keep expanding scope or complexity
- **WHEN** another Review/Fix retry would begin
- **THEN** implementation stops before the widening change and returns
  `BLOCKED` to `control-plane-high` for a boundary judgment
- **AND** no new escalation state or governance layer is created

#### Scenario: Core reviewers conflict

- **GIVEN** reviewers materially disagree on the core architecture or requirement
  boundary
- **WHEN** the executor cannot resolve the conflict from the approved contract
  and repository evidence
- **THEN** it stops same-scope mechanical fixes and records the blocker owner and
  resume decision needed through existing control-plane handling
- **AND** neither reviewer output self-authorizes a broader implementation

### Requirement: Scope-bound cross-CLI synchronization plans

The workflow SHALL support an explicitly selected cross-runtime mutation set
without replacing unselected portable files or an unselected managed global
rule. A scoped plan SHALL bind the normalized selection, canonical source
hashes, destination prestates, and complete manifest verification closure into
the reviewed plan hash and durable target receipts. For schema-v2, the managed
rule destination SHALL be derived from the target-specific canonical runtime
layout of its absolute `skills_root`: the parent runtime root for Codex, Pi, and
Grok, and the grandparent `.gemini` root for Antigravity. A serialized
managed-rule destination SHALL NOT redefine that binding.

Scoped synchronization SHALL reuse the existing ordered target, secure backup,
atomic apply, restore, recovery, content verification, discovery, and commit
mechanisms. It SHALL NOT infer scope from Git state, create a parallel
transaction lifecycle, or treat a scoped selection as permission to ignore
unselected parity, unavailable targets, sensitive content, active legacy
contracts, or final Review.

#### Scenario: Exact portable-file scope is selected

- **GIVEN** an approved change names an exact set of manifest-declared portable
  files for all required schema-6 runtimes
- **WHEN** a scoped sync plan is generated
- **THEN** only those files appear as mutation operations for each applicable
  target
- **AND** every unselected file appears only in the read-only verification
  closure
- **AND** the managed global rule is not a mutation operation unless explicitly
  selected

#### Scenario: Unselected runtime content is stale

- **WHEN** an unselected manifest file or managed global rule does not match its
  canonical source or reviewed prestate
- **THEN** scoped planning or apply is `BLOCKED`
- **AND** the stale object is not silently ignored, replaced, or relabeled
  `not-applicable`

#### Scenario: Scoped plan is expanded after Review

- **WHEN** a file is moved from the assertion closure into operations, a path is
  added, or managed-rule selection changes after Sync-plan Review
- **THEN** plan validation or receipt hash binding rejects the transaction
- **AND** runtime apply does not begin under the prior Review

#### Scenario: Scoped target fails

- **GIVEN** one target has applied an exact scoped operation set under a durable
  receipt
- **WHEN** content, discovery, or commit verification fails
- **THEN** rollback restores only objects selected and mutated for that target
- **AND** later targets remain blocked until the existing recovery contract is
  satisfied

#### Scenario: Scoped verification completes

- **WHEN** all selected operations have applied to every required target
- **THEN** content parity and discovery verify the complete selected-plus-
  asserted portable closure and managed rule
- **AND** final completion remains blocked until every target and independent
  final Review pass

#### Scenario: Legacy full-manifest plan is requested

- **WHEN** no scoped selector is supplied
- **THEN** the existing full-manifest plan and durable transaction behavior
  remain available and validation-compatible
- **AND** scoped mode does not weaken existing full-plan safety or recovery
  tests

#### Scenario: Invalid scoped selection is supplied

- **WHEN** selection is empty, duplicate, unknown, unsafe, sensitive,
  target-incomplete, or incompatible with the schema-6 target set
- **THEN** plan creation fails before an output plan or runtime backup exists
- **AND** diagnostics expose only safe path/category information

#### Scenario: Managed-rule destination is coherently retargeted

- **WHEN** a schema-v2 plan changes a target's managed-rule destination and
  matching pre-state to another regular file
- **THEN** plan generation or loading rejects the plan against the canonical
  target runtime binding
- **AND** candidate, backup, and apply do not touch the replacement file

### Requirement: Compatibility-preserving pinned dependency upgrade

The workflow SHALL stage OpenSpec 1.13.2 and Superpowers 6.4.2 separately from
live installations and SHALL preserve existing Router authority, local
invocation policy, worktree preservation, Git restrictions and evidence gates.
Candidate preparation approval SHALL NOT authorize live runtime promotion or
modification of another approved change contract.

#### Scenario: New validator rejects existing changes

- **WHEN** the candidate CLI reports scenario loss in an existing change
- **THEN** the agent records an explicit scenario mapping and proposed repair
- **AND** it does not weaken validation, rewrite approval history, or change
  the existing contract without scoped approval
- **AND** live promotion remains blocked until required validation passes.

#### Scenario: Upstream conflicts with local workflow authority

- **WHEN** upstream method instructions conflict with current Router authority
  or the user's no-Git restriction
- **THEN** candidate compatibility work preserves the existing authority
- **AND** an irreconcilable method gate is reported rather than silently removed
- **AND** no hook, hidden SKILL.md or new default workflow is introduced.

#### Scenario: Candidate is ready but live promotion is unapproved

- **WHEN** candidate tests and Review pass without an exact live action approval
- **THEN** live package files, Git checkout and discovery links remain unchanged
- **AND** the agent presents a prestate-bound promotion and rollback plan
- **AND** it does not claim that the installed dependencies have been upgraded.

#### Scenario: Runtime promotion is verified after separate approval

- **WHEN** an exact runtime promotion is approved and applied
- **THEN** new-session discovery and effective-version evidence are required
- **AND** preserved local policy and required validation are verified
- **AND** failed verification triggers the approved rollback rather than a
  successful-upgrade claim.

### Requirement: Literal current goal and verification handback

After classification and authorization, the current goal SHALL be only the deliverable the user literally requested in the current turn. The workflow SHALL NOT infer a broader goal from prior context and SHALL NOT upgrade verification into a fix. `VERIFY` SHALL deliver a fact report. A failure found during `VERIFY` SHALL be the delivered conclusion and SHALL NOT authorize a fix, profiling, a business-code edit, a new test, or an advisor call in that round. Other independent checks MAY finish, and the round SHALL then stop.

#### Scenario: Verification finds one timeout

- **WHEN** the user asks to verify five regression checks and one check times out
- **THEN** the agent SHALL report the failed item, evidence path, pass and fail counts, and the observed timeout
- **AND** the agent SHALL NOT edit business code, create a Git commit, add a test, profile the failure, or call an advisor in that round

#### Scenario: Verification finds a pre-existing failure

- **WHEN** a verification check fails because of a pre-existing issue that this change did not introduce
- **THEN** the workflow SHALL NOT treat that failure as a failure introduced by this change
- **AND** the workflow SHALL NOT start a fix from that result alone

### Requirement: Diagnosis checkpoint before a single-hypothesis fix

When the user's current request both identifies the defect and requests its
repair, the workflow SHALL treat that one slice as confirmed and proceed from
diagnosis directly to its single-hypothesis fix within existing authorization.
It SHALL NOT require a separate report-and-stop or repeat confirmation for
that same slice. A diagnose-only request SHALL still end with a checkpoint
report and stop without implementation. A request that has not authorized the
identified fix slice SHALL also stop before implementing it.

The two-failure, scope-expansion, new-root-cause, Git, production, and destructive
operation stop conditions SHALL remain unchanged. This continuation SHALL NOT
bypass missing approval, evidence, or any other existing protected boundary.

#### Scenario: Current request names the defect and asks for repair

- **GIVEN** the current request names one defect and requests its repair, and applicable implementation authorization is satisfied
- **WHEN** diagnosis confirms that same slice
- **THEN** the agent SHALL proceed directly to the single-hypothesis fix
- **AND** it SHALL NOT stop merely to obtain the same confirmation again

#### Scenario: Diagnosis only

- **WHEN** the current request asks only for diagnosis, even if it names a defect
- **THEN** the agent SHALL report its findings and stop
- **AND** it SHALL NOT implement a fix

#### Scenario: Diagnosis finishes without a named fix slice

- **WHEN** diagnosis completes and the current request has not authorized the identified fix slice
- **THEN** the agent SHALL present a checkpoint report and stop before implementation

#### Scenario: The same slice fails twice

- **WHEN** the user has confirmed one fix slice and that slice's fix has failed twice
- **THEN** the agent SHALL stop and report
- **AND** it SHALL NOT start a third attempt or a second hypothesis in that round

#### Scenario: Existing stops still apply

- **WHEN** the same slice fails twice, scope expands, a new root cause triggers an existing stop, or a Git, production, or destructive operation reaches its existing authorization boundary
- **THEN** the workflow SHALL enforce the same stop and report behavior as before this change
- **AND** a named repair request SHALL NOT authorize a third attempt, another hypothesis, or a protected operation outside its authority

### Requirement: Added closure stop conditions

The workflow SHALL stop the affected action when the task type changes, a new root cause is outside the original slice, the round budget is reached, an advisor is consulted more than once for the same slice, or a suggested fix exceeds the files or modules recorded at Gate 0. These conditions add to the existing scope, approval, contract, and evidence stops. They SHALL NOT remove those existing stops.

#### Scenario: Suggested fix leaves the Gate 0 file list

- **WHEN** a suggested fix touches a file or module that Gate 0 did not record
- **THEN** the agent SHALL stop the affected action and ask the user
- **AND** the agent SHALL NOT edit that file under the current slice

#### Scenario: Making the next step concrete

- **WHEN** the user has not yet approved the next slice and the agent needs to make that next step concrete
- **THEN** the agent SHALL produce a report plus one suggested slice
- **AND** the agent SHALL NOT implement that slice as part of making the step concrete

### Requirement: Explicit Gate 0 task type recording and numeric round budget fallback

Gate 0 SHALL record the task type explicitly (`VERIFY`, `DIAGNOSE`, `FIX`, or `REVIEW`) to provide an objective baseline for task-type change stops. If local instructions define no numeric round budget, numeric threshold stops SHALL be skipped, while boundary, new root cause, advisor-repeat, and two-failure stops SHALL remain fully binding.

#### Scenario: Gate 0 records task type
- **WHEN** recording Gate 0 facts before action
- **THEN** the record SHALL include the current task classification (`VERIFY`, `DIAGNOSE`, `FIX`, or `REVIEW`)
- **AND** any subsequent transition to a different task type SHALL trigger the task-type change stop

#### Scenario: Missing local numeric round budget
- **WHEN** the runtime environment or local instructions define no numeric round budget values
- **THEN** the workflow SHALL skip numeric tool call, duration, or test count limits
- **AND** the workflow SHALL NOT halt on an undefined numeric threshold
- **AND** all non-numeric safety stops (physical boundary, two-failure, advisor-repeat) SHALL remain active

### Requirement: Pre-existing failure BLOCKED transition and bounded completion loops

A required-check failure classified as pre-existing debt (`OUT_OF_SCOPE_PREEXISTING_DEBT`) SHALL NOT enter self-repair and SHALL transition to `BLOCKED` with `blocker_owner: user`. The two-failure stop in `SKILL.md` SHALL bound every `fix -> verify -> Review` loop in `completion-contract.md`.

#### Scenario: Pre-existing failure halts without repair loop
- **WHEN** a required verification check fails during task completion due to an out-of-scope pre-existing defect
- **THEN** the workflow SHALL NOT route the failure to self-repair
- **AND** the workflow SHALL record a `BLOCKED` status with `blocker_owner: user`
- **AND** the completion claim SHALL pause until the user confirms a separate fix slice or approves a baseline exception

#### Scenario: Completion loop respects two-failure stop
- **WHEN** an in-scope fix slice fails verification twice during completion verification
- **THEN** the workflow SHALL halt completion as `BLOCKED`
- **AND** the agent SHALL NOT attempt a third edit or alternate hypothesis in that round

### Requirement: Delegated review and uninterrupted closed-loop execution

When the user specifies closed-loop execution or delegates intermediate checks/approvals to an advisory reviewer, the workflow SHALL proceed through intermediate stages without pausing for conversational human confirmation once review/verification PASS evidence is established. The workflow SHALL stop only for genuine blockers, breaker limits, or user-reserved Git and production boundaries.

#### Scenario: Delegated review allows continuous slice progression
- **WHEN** the user instructs closed-loop execution or delegates intermediate signoff to an advisory reviewer
- **AND** intermediate verification and review PASS evidence is established for the current slice
- **THEN** the workflow SHALL advance directly to the next authorized slice
- **AND** the workflow SHALL NOT halt solely to ask the user whether to continue

### Requirement: Plan-anchored cohesive execution and lazy state

For OpenSpec-backed work, when the approved OpenSpec `design.md` and `tasks.md`
already define the Four Hard Anchors—(1) allowed and forbidden file scope,
(2) target interfaces and `path:line` code facts, (3) coarse-grained cohesive
batches, and (4) exact regression test commands and assertions—those approved
OpenSpec artifacts SHALL serve directly as the executable Plan without requiring
a duplicate Superpowers `implementation-plan.md` or standalone local Preflight
JSON artifacts before local execution. A separate Plan is required only when
the approved OpenSpec artifacts omit those executable anchors or when
multi-slice/external coordination requires a distinct execution breakdown.

Execution SHALL default to coarse-grained cohesive business batches rather than
per-file or micro-step gates. Inside an approved batch, the executor MAY iterate
freely on implementation and tests without standalone intermediate JSON files
(`red-green.json`, `native-green.json`), recording a concise inline RED-to-GREEN
proof (failing test name, non-zero exit code, and one-line failure summary
before the fix, followed by passing command and exit code `0`) in the final
verification or Review report.

Localized bugfixes restoring intended behavior MAY use Direct Change without a
pre-existing approved spec path in Gate 0 when three conditions hold:
(1) a failing-then-passing regression test proves the restoration,
(2) no external API, schema, permission, compatibility, or lifecycle contract
changes, and (3) the change is bounded by the localized diff.

For local `compact` and `standard` work, `docs/agent-collab/<change-id>/status.md`
and `## Resume Context` SHALL be created lazily only before an intentional stop,
context compaction, or cross-window/external handoff. Local `strict` and
`self-evolution` work SHALL create `status.md` at approval and refresh it at
review and completion boundaries rather than every micro-step. In all Session
Resume records, `verified_revision.inputs` SHALL include only verified source,
rule, configuration, and test files, and SHALL exclude `CHANGELOG.md`, task
ledgers, and historical Review or Evidence reports so closeout updates do not
invalidate the verified source fingerprint.

`references/approved-implementation-workflow.md` SHALL partition its everyday
execution trunk from its cold-path recovery sections (`Project Session Resume`,
blocked-context amendment, and control-plane rebind/return) via an explicit
cold-path marker so routine single-window execution does not preload recovery
rules.

#### Scenario: Four-anchor OpenSpec serves directly as executable Plan

- **GIVEN** an approved OpenSpec change defines allowed/forbidden file scope,
  `path:line` code facts, cohesive batches, and exact regression commands in
  `design.md` and `tasks.md`
- **WHEN** local implementation begins on a clean baseline
- **THEN** the workflow uses the approved OpenSpec artifacts directly as the Plan
- **AND** does not require a duplicate Superpowers `implementation-plan.md` or
  standalone local Preflight JSON files

#### Scenario: Cohesive batch uses inline RED-to-GREEN proof without intermediate JSON bloat

- **GIVEN** an approved cohesive implementation batch
- **WHEN** the executor runs TDD and verification commands
- **THEN** the executor iterates freely within the approved file scope without
  writing standalone `red-green.json` or `native-green.json` files
- **AND** records the failing test name, non-zero exit code, one-line failure
  summary, and post-fix passing exit code `0` inline in the verification/review
  evidence

#### Scenario: Localized bugfix uses three-condition Direct Change

- **GIVEN** a localized bugfix restores intended behavior without a pre-existing
  spec file path
- **WHEN** it is backed by a failing-then-passing regression test, changes no
  external API/schema/permission/lifecycle contract, and stays within the
  localized diff scope
- **THEN** it proceeds via Direct Change without requiring OpenSpec proposal
  artifacts

#### Scenario: Lazy status creation and clean verified_revision inputs

- **GIVEN** a local `compact` or `standard` change completes within one session
- **WHEN** no intentional pause, compaction, or cross-window handoff occurs
- **THEN** no `docs/agent-collab/<change-id>/status.md` checkpoint is required
- **AND** when `status.md` is used, `verified_revision.inputs` excludes
  `CHANGELOG.md`, task ledgers, and Review/Evidence reports so closeout updates
  do not trigger self-hash invalidation

### Requirement: Deterministic read-only next-action query

The workflow SHALL expose a read-only query that, given canonical schema-6
`status.md` content, reports the legal next state transition without writing
any state. The query SHALL first run the full structural validation; on
validation failure it SHALL report `BLOCKED` with the reason and produce no
next-action suggestion. On success it SHALL report: the current
lifecycle state and result tuple; each legal next state; the evidence roles
required for that transition bound to executor/reviewer/control-plane
identity; the allowed `next_owner`; the lease state; and, when the current
state is `blocked`, the `blocker_owner` and `resume_condition` verbatim.

The query SHALL reuse the existing transition and owner tables in
`scripts/validate_core_gates.py`; it SHALL NOT copy or duplicate the
transition rules into a second authority. The query output SHALL be
explicitly advisory, SHALL NOT write or generate a proposed status file,
SHALL NOT enter `status.md`, and SHALL NOT act as evidence or substitute
for Router or governor judgment.

#### Scenario: Valid status yields legal next transitions

- **GIVEN** canonical `status.md` passes structural validation
- **WHEN** the read-only next-action query runs
- **THEN** it lists each legal next state with its evidence roles, allowed `next_owner`, and lease state
- **AND** it writes no file and changes no canonical state

#### Scenario: Blocked status returns resume context

- **GIVEN** a strict blocked canonical status with `blocker_owner` and `resume_condition` set
- **WHEN** the read-only next-action query runs
- **THEN** it produces zero automatic transitions and echoes `blocker_owner` and `resume_condition` verbatim
- **AND** it does not suggest a next action

#### Scenario: Invalid status fails closed

- **GIVEN** canonical status content fails structural validation
- **WHEN** the read-only next-action query runs
- **THEN** it reports `BLOCKED` with the validation reason
- **AND** it produces no next-action suggestion

#### Scenario: Advisory output is not authoritative

- **GIVEN** the read-only next-action query reports a next state
- **WHEN** a Router or governor decision differs
- **THEN** the Router/governor decision governs
- **AND** the query output is not recorded as evidence and not written to `status.md`

### Requirement: Deterministic verification environment passthrough, process-group timeout isolation, pre-reviewer failure short-circuit, and redacted non-collapsing failure evidence

`scripts/autoloop_ctl.py run` SHALL pass the caller's `PATH` environment string
(`verify_env_path`) in the batch payload without serializing unrelated caller
environment variables, and `scripts/gov_runner.py` SHALL apply a non-empty
`verify_env_path` to the verification subprocess `PATH`. `scripts/gov_runner.py`
SHALL execute `verify_command` in a dedicated process session
(`start_new_session=True`); when `verify_timeout` expires, `gov_runner.py` SHALL
terminate the entire process group via `os.killpg(..., SIGKILL)`, record exit
code `124`, classify `failure_kind` as `"timeout"`, and write structured failure
artifacts instead of crashing or leaving orphan child processes running.

Whenever `verify_command` exits with non-zero `v_code` (or triggers a
deterministic zero-test execution veto on `v_code == 0`), `scripts/gov_runner.py`
SHALL short-circuit before launching the read-only reviewer CLI (`cli_launched:
false`), classify `failure_kind` deterministically as `"timeout"` (`v_code ==
124`), `"setup_or_env_error"` (strictly `v_code` in `(126, 127)` or shell-level
`command not found`, keeping Python/runtime `ImportError` or `ModuleNotFoundError`
at exit `1` as `"verification_failed"`), `"empty_test_execution"` (`v_code == 0`
zero-test veto, or `v_code == 5` matching zero-collected or `-k` deselected test
output), or `"verification_failed"`, mask credentials in `verify_error_excerpt`
(including `@`-containing URL passwords and quoted JSON secret/bearer fields),
and compute a deterministic 16-hex `failure_signature` over sorted unique failed
test identifiers plus the first non-footer error line normalized for volatile
timestamps, durations, memory addresses, and temporary paths.

#### Scenario: Missing binary or shell command fails fast as setup_or_env_error without launching reviewer

- **WHEN** `verify_command` invokes an absent executable returning exit code `127` (or `126` / shell `command not found`)
- **THEN** `gov_runner.py` SHALL settle deterministically as `FAIL` with `cli_launched: false` and `failure_kind: "setup_or_env_error"`
- **AND** Python `ModuleNotFoundError` exiting with code `1` SHALL instead record `failure_kind: "verification_failed"`

#### Scenario: Verification timeout kills grandchild processes and records structured timeout receipt

- **WHEN** `verify_command` spawns a background or child process that exceeds `verify_timeout`
- **THEN** `gov_runner.py` SHALL kill the entire verification process group via `os.killpg`, record `verify_exit_code: 124` and `failure_kind: "timeout"`, and skip launching the reviewer CLI
- **AND** no grandchild process from that verification session SHALL remain alive after `_run_verify_command` returns

#### Scenario: Distinct failing unit tests do not collapse to the same failure_signature and secrets are fully masked

- **WHEN** two consecutive runs fail on different test cases (such as `FAIL: test_a` vs `FAIL: test_b`) that share an identical trailing summary footer (`FAILED (failures=1)`), or failure output contains `postgres://admin:p@ss@host/db` and JSON `{"Authorization": "Bearer sk-secret"}`
- **THEN** `gov_runner.py` SHALL produce strictly unequal `failure_signature` values for `test_a` vs `test_b` while producing identical `failure_signature` values for repeated runs of `test_a` across different durations or `/tmp` paths
- **AND** neither `report.md` nor `receipt.json` SHALL contain any raw substring of the password or token (`p@ss`, `ss@`, or `sk-secret`)

### Requirement: Aggregate positive-count-exempted zero-test execution veto

When `verify_command` exits with code `0`, `scripts/gov_runner.py` SHALL inspect
the combined verification output across the entire command invocation: if no
positive executed test count (such as `Ran [1-9]\d* tests`, `Tests run: [1-9]\d*`,
or `[1-9]\d* passed`) appears anywhere in the combined output AND a zero-test
execution marker (`Ran 0 tests`, `collected 0 items`, `Tests run: 0,`, `no tests
ran`, or `There are no tests to run`) is present, `gov_runner.py` SHALL
deterministically veto `PASS` before launching the read-only reviewer CLI with
`failure_kind: "empty_test_execution"`. When at least one test suite or module in
a chained/multi-module verification run reports a positive executed test count,
an earlier or sibling module reporting `0` tests SHALL NOT trigger the zero-test
veto.

#### Scenario: Single-suite zero-test command with exit code 0 is vetoed before reviewer launch

- **WHEN** `verify_command` exits `0` with output `Ran 0 tests in 0.000s` and no positive test count anywhere in stdout/stderr
- **THEN** `gov_runner.py` SHALL deterministically settle as `FAIL` with `failure_kind: "empty_test_execution"` and `cli_launched: false`
- **AND** `autoloop_ctl.py` SHALL NOT stamp `status: passed`

#### Scenario: Multi-module run with both zero-test and positive-test modules is exempted

- **WHEN** `verify_command` exits `0` on a multi-module build outputting both `Tests run: 0, Failures: 0` and `Tests run: 4, Failures: 0`
- **THEN** `gov_runner.py` SHALL NOT trigger the `empty_test_execution` veto

#### Scenario: Pytest exit code 5 from zero collection or -k deselection is classified as empty_test_execution

- **WHEN** `verify_command` exits with code `5` and outputs `collected 0 items`, `0 selected`, or `5 deselected`
- **THEN** `gov_runner.py` SHALL record `failure_kind: "empty_test_execution"` and `cli_launched: false`

### Requirement: Snapshot-sourced high-risk business path escalation in fast mode and fifth diagnosability hunt lens

`references/autoloop-review-hunt.md` SHALL apply to `pre-mr` reviews and
risk-escalated `fast` reviews, adding a fifth conditional lens
(`diagnosability_context`) that activates exclusively when the diff adds or
alters external I/O calls or `catch`/`except` error-handling blocks (`hunt: n/a`
otherwise) to check against swallowed root-cause exceptions, missing in-scope
triage identifiers/error codes on external failures, and raw credential logging.

In `fast` mode, `scripts/gov_runner.py` SHALL scan `git.changed_files.txt`
(excluding `docs`, `doc`, `test`, `tests`, `__tests__`, `fixtures` path segments
and root-level `*.md` files) for `.sql` files, high-risk directory segments
(`migration`, `migrations`, `changelog`, `auth`, `authn`, `authz`, `oauth`,
`security`, `permission`, `permissions`, `mapper`, `mappers`, `dao`, `daos`,
`repository`, `repositories`, `connector`, `connectors`), filename stems
starting with `auth`, `security`, `permission`, or `migration`, or filename
stems that, after stripping one optional trailing `impl`, end with `mapper`,
`dao`, `repository`, or `connector`. When matched, `gov_runner.py`
SHALL keep `review_profile` as `fast` (requiring no `--base-ref`), upgrade the
default reviewer model tier to `-high` when `--model` was not explicitly
specified by the caller, mount the `references/` directory containing
`autoloop-review-hunt.md` via `--add-dir`, append `FAST_HUNT_ESCALATION_ADDENDUM`
to the reviewer prompt, and record `risk_escalated_paths` in `receipt.json`.

#### Scenario: Committed SQL migration or auth module in zero-arg fast mode escalates reviewer to high with hunt lens

- **WHEN** `autoloop_ctl.py run` executes in default `fast` mode without `--base-ref` or `--model` on a branch whose `git.changed_files.txt` includes `db/migration/V1__init.sql`, `src/auth.py`, or `src/SecurityConfig.java`
- **THEN** `gov_runner.py` SHALL record the matched path in `risk_escalated_paths`, upgrade the reviewer CLI model to `-high`, mount `references/` via `--add-dir`, and append `FAST_HUNT_ESCALATION_ADDENDUM`
- **AND** `gov_runner.py` SHALL NOT fail with `missing_base_ref`

#### Scenario: Documentation or test-only SQL fixture in fast mode does not escalate

- **WHEN** `git.changed_files.txt` in `fast` mode contains only `docs/architecture.md` or `src/test/resources/seed.sql`
- **THEN** `risk_escalated_paths` SHALL be empty and `fast` mode SHALL retain its default fast-tier model and lightweight prompt

#### Scenario: Mapper, DAO, repository, and connector changes escalate

- **WHEN** `git.changed_files.txt` contains `src/main/resources/mapper/OrderMapper.xml`, `src/main/java/x/OrderDaoImpl.java`, `src/main/java/x/infra/FooRepositoryImpl.java`, or `app/connectors/kingbase_client.py`
- **THEN** each path SHALL appear in `risk_escalated_paths`

#### Scenario: Test-only data-access files do not escalate

- **WHEN** `git.changed_files.txt` contains only `src/test/java/x/OrderMapperTest.java`
- **THEN** `risk_escalated_paths` SHALL be empty

### Requirement: Premise-checking auto-repair convergence and threshold-gated mechanical learning hierarchy

`references/autoloop-req-acceptance.md` SHALL require `/autoloop` repair loops on
`FAIL` to inspect `failure_kind` and `failure_signature`, repair environment/PATH
configuration rather than product code on `setup_or_env_error`, stop immediately
when two consecutive runs emit the identical `failure_signature`, state and verify
the shared premise (`Attack the Premise`) in one sentence before a second code
repair attempt, and never dismiss a same-scope `FAIL` finding citing an exact
diff `path:line` and concrete trigger path as "not reproduced locally".

`references/project-learning-closeout.md` SHALL specify that once an item meets
its mandatory `## Triggers` threshold and passes
`references/learning-candidate-pipeline.md` scope classification, durable
promotion SHALL prefer (1) single-source-of-truth or dead-code removal, (2)
static validators/types naming the canonical replacement, (3) observable behavior
regression tests, and (4) prose guidance last, while keeping any condensation or
retirement of governed skill/workflow prose under Major Self-Evolution approval
and preserving `Non-Negotiables` and validator-locked phrases.

#### Scenario: Consecutive identical failure signatures halt auto-repair loop

- **WHEN** two consecutive `/autoloop` verification runs return `"verdict": "FAIL"` with the identical `failure_signature`
- **THEN** the agent SHALL stop auto-repairing immediately and report the diagnostic evidence rather than attempting blind code mutations

#### Scenario: Learning promotion prioritizes mechanical layers without weakening Major prose locks

- **WHEN** a Project Learning Closeout item qualifies under `## Triggers` and `learning-candidate-pipeline.md`
- **THEN** the closeout workflow SHALL evaluate architectural single-source-of-truth, pointer-bearing static validators, and behavior regression tests before adding prose rules
- **AND** governed skill/workflow prose SHALL NOT be condensed or removed without Major Self-Evolution approval or in violation of validator-locked phrases

### Requirement: Provenance-gated rule retirement with repository-anchored exclusions, production validation, and append-only SIM tombstones

`references/self-evolution-rule.md`, `references/skill-iteration-loop.md`,
`templates/learning-candidate-template.md`, and `scripts/validate_core_gates.py`
SHALL enforce a provenance-gated contract for retiring governed skill or
workflow prose rules without introducing a new iteration state file or moving
retirement memory into everyday hot paths.

Every proposed retirement of governed skill or workflow prose SHALL remain
classified as **Major Self-Evolution** requiring an approved OpenSpec change
(`已批准 <change-id>`), independent Implementation Review, four-target portable
sync verification when applicable, and independent Final Review, and SHALL
satisfy four mandatory conditions:

1. **Repository-anchored non-retirable exclusion**: `target_surface` SHALL use
   canonical `<project-relative-path>#<section-slug>` format (rejecting
   pathless aliases, traversal/absolute paths, or pure line anchors such as
   `#L171`). Protected governance files (`SKILL.md`,
   `references/shared-global-governance.md`, `references/completion-contract.md`,
   `references/step-evidence-gate.md`, `references/handoff-contract.md`,
   `references/confirmation-lease.md`, `references/agent-capability-routing.md`,
   `references/openspec-decision-rule.md`), locked governance sections
   (`references/self-evolution-rule.md#hard-prohibitions`,
   `references/self-evolution-rule.md#change-levels`,
   `references/self-evolution-rule.md#provenance-gated-rule-retirement`,
   `references/skill-iteration-loop.md#authorization`,
   `references/skill-iteration-loop.md#reading-budget-for-one-round`,
   `references/project-learning-closeout.md#triggers`,
   `references/project-learning-closeout.md#enforcement-and-review`), and any
   slug matching `non-negotiables`, `ccg-`, or `validator-locked` SHALL NEVER
   be eligible for retirement regardless of model capability gains. Static
   record validation enforces `target_surface` exclusions, while running
   `scripts/validate_core_gates.py` remains the final mechanical defense
   verifying no validator-locked phrase was deleted from any file.
2. **SIM provenance anchoring**: The retirement record SHALL cite a verifiable
   `origin_anchor` (BACKLOG SIM entry, Git commit, archived OpenSpec change, or
   CHANGELOG reference) explaining which prior model/runtime failure mode
   motivated the rule.
3. **Structured bidirectional retirement proof (`retirement_basis` and `retirement_evidence`)**:
   `retirement_evidence` SHALL be a dual-YAML compatible nested mapping:
   - When `retirement_basis` is `"mechanical-superseded"`: require at least 1
     entry specifying non-empty relative `validator_or_test` and `negative_case`
     proving higher-layer deterministic enforcement rejects the original failure
     mode.
   - When `retirement_basis` is `"cross-model-internalized"`: require at least 2
     entries each specifying single-value `runtime`, `model_family`, and
     `probe_ref` (rejecting multi-value delimiters). Using open-world
     deterministic normalization (mapping runtime aliases such as `agy` ->
     `antigravity-cli`, `grok` -> `grok-cli`, and stripping trailing model
     tier/version suffixes without a closed model allowlist), the evidence set
     SHALL contain at least 2 distinct normalized runtimes or at least 2
     distinct normalized model families.
4. **Append-only SIM tombstone and non-resurrection**: Approved retirements
   SHALL be recorded in `docs/iteration/BACKLOG.md` using
   `record_kind: sim-retirement` (unconditionally forbidding `status: promoted`
   regardless of `decision_owner`), a dual-YAML compatible `attempts` entry
   whose `observed` begins with `retired`, and an explicit `reopen_condition`.
   Future optimizers SHALL NOT silently reinstate a retired rule unless fresh
   failure evidence triggers `reopen_condition`, and retirement records SHALL
   remain non-gating optimizer memory outside everyday hot paths.

`scripts/validate_core_gates.py:main(...)` SHALL execute
`validate_sim_rule_retirement_guard` on every validated root and, whenever
`(root / "docs" / "iteration" / "BACKLOG.md").is_file()`, SHALL scan all fenced
YAML blocks with `record_kind == "sim-retirement"` or key `retirement_basis`
through `validate_sim_retirement_record` identically under both `PyYAML` and
the dependency-free `simple_yaml_load` fallback.

#### Scenario: Retiring a real protected file, locked section, or line-number anchor fails closed

- **WHEN** a retirement record sets `target_surface` to `SKILL.md#routing-boundary`, `SKILL.md#L171`, `references/completion-contract.md#evidence`, `references/skill-iteration-loop.md#authorization`, or a slug containing `ccg-` or `non-negotiables`
- **THEN** `validate_sim_retirement_record` SHALL reject the record fail-closed regardless of `retirement_evidence`

#### Scenario: Same-runtime alias or same-family tier variants cannot satisfy cross-model internalization

- **WHEN** a `"cross-model-internalized"` record cites `runtime: agy` + `model_family: gemini-4-carbon` in `evidence_1` and `runtime: antigravity-cli` + `model_family: gemini-4-argon` in `evidence_2` (or packs two models into one value like `gemini/claude`)
- **THEN** `validate_sim_retirement_record` SHALL reject the record fail-closed because normalized distinct runtimes and model families are both fewer than 2 (or multi-value syntax is disallowed)
- **AND** new model families such as `deepseek-v4` paired with `gemini-4-neon` SHALL pass without requiring a hardcoded model allowlist

#### Scenario: Production validation rejects a malformed or status-promoted retirement tombstone in BACKLOG.md

- **WHEN** `docs/iteration/BACKLOG.md` contains a fenced YAML block with `record_kind: sim-retirement` (or key `retirement_basis`) that sets `status: promoted` (even with `decision_owner: codex`) or lacks `origin_anchor`/`reopen_condition`
- **THEN** `scripts/validate_core_gates.py:main(...)` SHALL fail closed under both `PyYAML` and `simple_yaml_load`
- **AND** roots without `docs/iteration/BACKLOG.md` (such as generated plugin or runtime skill directories) SHALL continue to pass `validate_core_gates.py`

#### Scenario: Valid dual-YAML retirement tombstones pass and prevent silent resurrection

- **WHEN** a non-protected rule has a valid `<path>#<section-slug>` `target_surface`, `origin_anchor`, valid `mechanical-superseded` (>=1 entry) or `cross-model-internalized` (>=2 distinct normalized runtime/model-family entries), explicit `reopen_condition`, `record_kind: sim-retirement`, and an `attempts` entry starting with `retired`
- **THEN** `validate_sim_retirement_record` SHALL accept the record identically under both `PyYAML` and `simple_yaml_load`
- **AND** a fresh Self-Evolution session reading that tombstone without fresh `reopen_condition` failure evidence SHALL NOT silently reinstate the retired prose rule

### Requirement: Multi-model joint forward evaluation gate for Major portable behavior changes

`references/self-evolution-rule.md`, `references/skill-iteration-loop.md`, and
`scripts/validate_core_gates.py` SHALL enforce a proportionate multi-model joint
forward evaluation gate exclusively for **Major Self-Evolution changes that
modify portable behavioral prose** (`SKILL.md`, `references/*.md`, or
`templates/*.md` declared in `references/cross-cli-portable-manifest.json`),
without adding a new state file, modifying everyday hot paths, or slowing Patch,
Minor, or non-behavioral script/test-only edits.

Every qualifying Major portable prose change SHALL record an append-only,
dual-YAML compatible evaluation block (`record_kind: sim-multi-model-eval`) in
`docs/iteration/BACKLOG.md` satisfying one of two strict closure modes:

1. **`dual-covered` (default)**: `evaluations` SHALL contain at least 2 entries
   spanning at least 2 distinct normalized `runtime` values or at least 2
   distinct normalized `model_family` values (reusing open-world deterministic
   normalization without a closed model allowlist, honoring `CCG-009` and
   `SKILL.md` model-independence). Every evaluation SHALL cover the exact full
   set of declared `scenarios` (no missing, duplicate, or undeclared scenario
   IDs), cite a clean relative `evidence_ref`, and record `verdict: PASS`
   (majority voting or averaging over a `FAIL`/`BLOCKED` model is forbidden).
   Waiver fields SHALL NOT appear in a `dual-covered` record.
2. **`single-model-waived` (fail-closed unavailability fallback)**: Allowed only
   when a second runtime or model family is genuinely unavailable and explicitly
   waived by the user. The record SHALL retain at least 1 full-scenario `PASS`
   evaluation and MUST include `waiver_owner: user` (rejecting any agent, model,
   or CLI self-waiver), non-empty `waiver_reason`, clean relative
   `waiver_record_ref`, and non-empty `followup_recheck_condition`. Final
   reporting SHALL disclose single-model waiver scope rather than claiming
   dual-model verification.

In both modes, `record_kind: sim-multi-model-eval` records SHALL unconditionally
forbid `status: promoted` regardless of `decision_owner`, SHALL enforce
canonical string keys in `scenarios` and `evaluations` (`^[a-z][a-z0-9_-]*$`
excluding YAML 1.1 boolean/null literals) for dual-YAML parity, and SHALL
reject waiver keys in `dual-covered` records by key presence (even when empty
or `null`).

`scripts/validate_core_gates.py` SHALL also add
`references/self-evolution-rule.md#multi-model-joint-forward-evaluation-gate`
to `NON_RETIRABLE_SECTIONS` so S11's `validate_sim_retirement_record`
statically blocks retiring this locked governance section.

`scripts/validate_core_gates.py:main(...)` SHALL execute
`validate_multi_model_eval_guard` on owned visible sections of
`references/self-evolution-rule.md` and `references/skill-iteration-loop.md`,
and whenever `(root / "docs" / "iteration" / "BACKLOG.md").is_file()`, SHALL
scan all fenced YAML blocks with `record_kind == "sim-multi-model-eval"` or
top-level key `coverage_status` through `validate_multi_model_eval_record`
identically under both `PyYAML` and `simple_yaml_load` fallback.

#### Scenario: Dual-covered evaluation passes across distinct runtimes or open-world model families with full scenario parity

- **WHEN** a `record_kind: sim-multi-model-eval` record sets `coverage_status: dual-covered` with two evaluations covering the exact declared `scenarios` set, both recording `verdict: PASS`, and spanning at least two distinct normalized runtimes or two distinct normalized model families (including open-world families such as `deepseek-v4`)
- **THEN** `validate_multi_model_eval_record` SHALL accept the record identically under both `PyYAML` and `simple_yaml_load`

#### Scenario: Partial scenario coverage, same-family alias collapse, or one failing model fails closed

- **WHEN** a `dual-covered` record omits a declared scenario in one evaluation, pairs same-runtime alias and same-family tier variants (`agy` + `gemini-4-carbon` vs `antigravity_-cli` + `gemini-4-argon`), or records `verdict: FAIL` or `BLOCKED` on any evaluation alongside another `PASS`
- **THEN** `validate_multi_model_eval_record` SHALL reject the record fail-closed

#### Scenario: Single-model waiver requires explicit user ownership and cannot be self-approved by an agent

- **WHEN** a `single-model-waived` record sets `waiver_owner` to `codex`, `agy`, or any value other than `user`, omits `waiver_reason` / `waiver_record_ref` / `followup_recheck_condition`, or sets `status: promoted`
- **THEN** `validate_multi_model_eval_record` SHALL reject the record fail-closed
- **AND** a `single-model-waived` record with `waiver_owner: user`, valid relative `waiver_record_ref`, non-empty `waiver_reason` and `followup_recheck_condition`, and full-scenario `PASS` evaluation SHALL pass dual-YAML validation

#### Scenario: Production BACKLOG scanning enforces validity while exempting Patch/Minor and non-eval records

- **WHEN** `docs/iteration/BACKLOG.md` contains a malformed `record_kind: sim-multi-model-eval` block (including uppercase/trailing-space YAML fences or inline comments)
- **THEN** `scripts/validate_core_gates.py:main(...)` SHALL fail closed with `AssertionError` under both `PyYAML` and `simple_yaml_load`
- **AND** non-eval `BACKLOG.md` records containing nested `coverage_status` keys and runtime/distribution roots without `docs/iteration/BACKLOG.md` SHALL continue passing `validate_core_gates.py`

### Requirement: Intent provenance split in distilled autoloop requirements

`scripts/autoloop_ctl.py init-req` SHALL accept optional `--user-constraints`
and `--assumptions` text arguments. When either is non-empty, the generated
`## 需求与边界` section SHALL contain `### 用户原话硬约束` and
`### Agent 提炼默认假设` subsections after the summary text, rendering `无` for
an empty side; when both are empty, output SHALL remain byte-identical to the
previous format. `parse_req_markdown()` SHALL return `agent_assumptions` (the
`### Agent 提炼默认假设` text, or empty), and `autoloop_ctl.py run` SHALL include
`agent_assumptions` in its final JSON result without altering the verdict.

`references/autoloop-req-acceptance.md` SHALL require the
`DISTILL_FROM_CURRENT_SESSION` branch to pass both arguments to `init-req`.

Both `fast` and `pre-mr` reviewer prompts SHALL state that agent assumptions
are non-authoritative and SHALL require `AUTOLOOP_VERDICT: FAIL` when an
assumption contradicts or narrows a user constraint. They SHALL require `FAIL`
when acceptance criteria explicitly demand a real data source, end-to-end, or
device chain while verify output shows only mock or local unit coverage, and
otherwise SHALL require a one-line `验证未覆盖：` note without failing.

#### Scenario: Distilled requirement separates user constraints from agent assumptions

- **WHEN** `init-req` runs with `--user-constraints "只改订单导出"` and `--assumptions "默认分页 100 条"`
- **THEN** the requirement file SHALL contain both `### 用户原话硬约束` and `### Agent 提炼默认假设` subsections with those texts
- **AND** a subsequent `run` result JSON SHALL contain `"agent_assumptions": "默认分页 100 条"`

#### Scenario: Legacy requirement without provenance arguments is unchanged

- **WHEN** `init-req` runs without `--user-constraints` and `--assumptions`
- **THEN** the generated file SHALL be byte-identical to the previous format and `agent_assumptions` SHALL be empty

#### Scenario: Reviewer prompts carry assumption and real-chain rules

- **WHEN** `run` builds the reviewer prompt in either `fast` or `pre-mr` profile
- **THEN** the prompt SHALL include the non-authoritative assumption rule and the explicit real-chain `FAIL` / `验证未覆盖：` rule

### Requirement: Optional deterministic path allowlist for autoloop requirements

A requirement file MAY declare frontmatter `allowed_paths` as a single-line JSON
array of path globs relative to the Git top-level of the verify directory,
written by repeatable `init-req --allowed-path`. `parse_req_markdown()` SHALL
expose the raw, unquoted-stripped value, or `None` when the key is absent.
`autoloop_ctl.py run` SHALL validate a present value once at entry and exit
`BLOCKED` without writing a batch or emitting an event when it does not start
with `[`, is not valid JSON, is not a list, or contains a non-string or empty
element, an absolute or drive-letter path, a backslash, a `.` or `..` segment,
an empty interior segment, or a `**` that is not a whole segment. An absent key
or empty array SHALL disable the check. OpenSpec-change sources SHALL NOT read
`allowed_paths`.

Glob matching SHALL be path-aware: a pattern ending in `/` SHALL be treated as
that pattern followed by `**`; `*` and `?` match within one segment, a whole
`**` segment followed by `/` matches zero or more directories, and a trailing
`**` matches the whole subtree.

`scripts/gov_runner.py` SHALL, before launching the reviewer, check every path
in `git.changed_files.txt` (both rename sides, deletions, and untracked
entries) against the allowlist, exempting the resolved requirement file path
when it lies inside the Git top-level. Any disallowed path SHALL produce a
deterministic `FAIL` with `failure_kind: scope_violation` and a veto line
starting with `越界修改（allowed_paths）`. A non-empty allowlist without a
changed-file manifest (non-Git directory or missing file) SHALL fail closed the
same way. `receipt.json` SHALL record the effective `allowed_paths`,
`scope_lock_status`, and `scope_lock_sha256`.

`autoloop_ctl.py` SHALL maintain an out-of-workspace scope lock under
`STATE_ROOT/scope-locks/` keyed by resolved `req_path` whenever non-empty
`allowed_paths` are initialized via `init-req` or observed on first `run`
(trust-on-first-use). Subsequent `run` calls SHALL exit `BLOCKED`
(`scope_allowlist_tampered`) if `allowed_paths` is widened or removed relative
to the lock, unless explicitly updated via `autoloop_ctl.py update-scope` with
a non-empty `--confirm-reason` (which appends an audit history surfaced to the
reviewer). `gov_runner.py` SHALL re-verify the lock digest and subset relation
before launching the reviewer and fail closed with `scope_violation` on mismatch.

`capture_git_snapshot()` SHALL keep the source path of a committed rename or
copy in `git.changed_files.txt` when a working-tree entry replaces the
destination entry, and SHALL list untracked files from the Git top-level so
that untracked paths share the top-level-relative base of tracked entries even
when the verify directory is a repository subdirectory.

#### Scenario: Out-of-scope edit fails deterministically before review

- **WHEN** `allowed_paths` is `["src/order/**"]` and `git.changed_files.txt` contains `M\tsrc/user/UserService.java`
- **THEN** `gov_runner.py` SHALL settle `FAIL` with `failure_kind: scope_violation` without launching the reviewer CLI
- **AND** the report SHALL list `src/user/UserService.java`

#### Scenario: Path-aware globs neither over-allow nor deadlock

- **WHEN** `allowed_paths` is `["*.md", "src/**/*.py"]`
- **THEN** `README.md`, `src/app.py`, and `src/a/b.py` SHALL be allowed
- **AND** `references/shared-global-governance.md` SHALL be reported as out of scope

#### Scenario: Trailing-slash patterns keep wildcard meaning

- **WHEN** `allowed_paths` is `["packages/*/src/"]`
- **THEN** `packages/a/src/x.ts` SHALL be allowed and `packages/a/b/src/x.ts` SHALL be reported as out of scope

#### Scenario: Subdirectory verify directory aligns untracked paths

- **WHEN** `--cwd` is `<top>/sub`, the untracked requirement file is `sub/docs/req/x.md`, an untracked `sub/src/new.py` is in scope via `["sub/src/**"]`, and an untracked `other/leak.py` exists
- **THEN** `git.changed_files.txt` SHALL list `?\tsub/docs/req/x.md`, `?\tsub/src/new.py`, and `?\tother/leak.py`
- **AND** only `other/leak.py` SHALL be reported as out of scope

#### Scenario: In-scope edits, renames, and the requirement file pass the allowlist

- **WHEN** `allowed_paths` is `["src/order/"]`, changed paths are `src/order/a.py` and a rename inside `src/order/`, and the requirement file `docs/req/x.md` is also changed
- **THEN** no scope veto SHALL be added

#### Scenario: Committed rename source survives a later working-tree edit

- **WHEN** a branch commit renames `src/auth/A.py` to `src/order/A.py` and the working tree then modifies `src/order/A.py`
- **THEN** `git.changed_files.txt` SHALL still list `src/auth/A.py`
- **AND** an `allowed_paths` of `["src/order/**"]` SHALL produce `scope_violation`

#### Scenario: Malformed or unverifiable allowlist fails closed

- **WHEN** `allowed_paths` is `'["src/**"]'`, `""`, a multi-line YAML list, `[1, 2`, `["/etc/passwd"]`, `["../x"]`, or `["a**b"]`
- **THEN** `run` SHALL exit `BLOCKED` before writing any batch payload
- **AND WHEN** a valid non-empty allowlist is set but the verify directory is not a Git repository
- **THEN** `gov_runner.py` SHALL settle `FAIL` with `failure_kind: scope_violation`

### Requirement: No automatic post-green simplification in autoloop

`references/autoloop-req-acceptance.md` SHALL forbid starting an automatic
simplification or refactor pass on the diff after `/autoloop` returns
`"verdict": "PASS"`. Simplification SHALL be a new user-requested slice with
its own fresh `run`.

#### Scenario: Green autoloop run ends without extra refactor

- **WHEN** `autoloop_ctl.py run` returns `"verdict": "PASS"`
- **THEN** the agent SHALL report the delivery summary and SHALL NOT modify the green diff with an unrequested simplification pass

### Requirement: Mechanical real-chain verification gate and model-config convergence

`scripts/autoloop_ctl.py init-req` MAY accept `--verify-mode` (`auto`, `real`, or `unit`)
and `--real-evidence-pattern` (validated regex). `cmd_run` SHALL enable
`require_real_chain` when `verify_mode` is `real` or when (under `auto`/default)
any non-waived clause in acceptance criteria or user constraints explicitly
demands a real data source, end-to-end, or live device chain (and SHALL NOT
enable it when `verify_mode` is `unit` or when waived by explicit negation/user
waiver). When `require_real_chain` is true,
`scripts/gov_runner.py` SHALL deterministically fail closed with
`failure_kind: mock_only_verification` on hollow verify commands (`true`/`echo`/
`printf`), explicit mock-only selectors or output markers, or missing
`real_evidence_pattern` matches; SHALL escalate `fast` reviews to high tier
with the hunt checklist and require a structured `REAL_CHAIN_EVIDENCE: VERIFIED`
reviewer line; and SHALL deterministically override a reviewer `PASS` to `FAIL`
(`mock_only_verification`) when that line is absent or `MISSING`.

`scripts/autoloop_ctl.py` and `scripts/gov_runner.py` SHALL support optional
external reviewer model routing (`models.json` via `HARNESS_MODELS_CONFIG`,
sibling `../config/models.json`, or `~/.gemini/harness/config/models.json`)
including `escalated_pi_cmd` and transient-error `fallback_pi_cmd` retry
(never retrying on read-only guard denials) while preserving portable defaults.

#### Scenario: Widening a locked allowlist without update-scope blocks pre-run

- **WHEN** `init-req` locks `allowed_paths: ["src/order/**"]` and `req.md` is edited to `["src/**"]` or `allowed_paths` is removed before `run`
- **THEN** `cmd_run` SHALL exit `BLOCKED` with `scope_allowlist_tampered` before creating a batch
- **AND WHEN** updated via `update-scope --confirm-reason "用户确认扩展"`
- **THEN** `run` SHALL succeed and record `scope_lock_status: "user_updated"`

#### Scenario: Real-chain requirement vetoes hollow or mock-only verification and overrides unverified PASS

- **WHEN** `require_real_chain` is true and `verify_command` is a hollow command, matches mock-only markers, or fails `real_evidence_pattern`
- **THEN** `gov_runner.py` SHALL settle `FAIL` with `failure_kind: mock_only_verification` without launching the reviewer
- **AND WHEN** the reviewer returns `AUTOLOOP_VERDICT: PASS` without `REAL_CHAIN_EVIDENCE: VERIFIED`
- **THEN** `gov_runner.py` SHALL override the verdict to `FAIL` (`mock_only_verification`)

### Requirement: Auditable not-applicable target exclusion in cross-CLI sync transactions

`scripts/validate_cross_cli_sync.py plan` SHALL accept repeatable
`--exclude-target` (for non-`codex` schema-6 targets) paired with non-blank
`--exclude-reason` (matching `not installed`, `unsupported`, or `excluded`),
`--exclude-evidence`, and `--exclude-resume`. Excluded targets SHALL NOT require
skills-root or rule-file paths, SHALL persist validated `selection: "not-applicable"`
and `result: "not-applicable"` records bound into schema-v2 `selection.excluded_targets`,
and SHALL be rejected by direct mutation/verification subcommands while
`verify-prestate --target all`, sequential receipt ordering, and `verify-all`
operate strictly over active (`required`) targets and re-validate every target
state. When no target is excluded, plan and verification outputs SHALL remain
unchanged.

#### Scenario: Excluded target completes transactional sync across remaining required targets

- **WHEN** `validate_cross_cli_sync.py plan` excludes `antigravity-cli` with valid Codex-owned reason, evidence, and resume condition
- **THEN** `verify-prestate`, `apply`, `verify`, `verify-discovery`, `commit-target`, and `verify-all` SHALL succeed across `codex`, `pi`, and `grok-cli` without touching `antigravity-cli`
- **AND** invoking `apply` directly on `antigravity-cli` SHALL fail closed
