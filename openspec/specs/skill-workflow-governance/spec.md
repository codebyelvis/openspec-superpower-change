# skill-workflow-governance Specification

## Purpose
Define deterministic ownership, approval, evidence, review, correction, and
completion rules for the `openspec-superpower-change` and
`codex-brief-antigravity-review` skill pair.

## Requirements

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

### Requirement: Delegated review and uninterrupted closed-loop execution

When the user specifies closed-loop execution or delegates intermediate checks/approvals to an advisory reviewer, the workflow SHALL proceed through intermediate stages without pausing for conversational human confirmation once review/verification PASS evidence is established. The workflow SHALL stop only for genuine blockers, breaker limits, or user-reserved Git and production boundaries.

#### Scenario: Delegated review allows continuous slice progression
- **WHEN** the user instructs closed-loop execution or delegates intermediate signoff to an advisory reviewer
- **AND** intermediate verification and review PASS evidence is established for the current slice
- **THEN** the workflow SHALL advance directly to the next authorized slice
- **AND** the workflow SHALL NOT halt solely to ask the user whether to continue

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
v2 `NON_RETIRABLE_SECTIONS`, permanent protection of
`references/shared-global-governance.md` (`CCG v7` SSOT), exact-token positive
`INVARIANT_ANCHORS` presence checks, and unconditional repository-root
`LEGACY_V1_INVENTORY` reverse archive provenance checks (`20` legacy references
including `direct-change-rule.md` + `3` legacy templates) defined in
`skill-workflow-governance-v2`.

Retiring governed workflow prose SHALL remain **Major Self-Evolution** requiring
an approved OpenSpec change, structured provenance (`origin_anchor`), structured
proof (`mechanical-superseded` with `>= 1` deterministic validator/test entry,
`cross-model-internalized` with `>= 2` distinct normalized runtimes or model
families citing exact scenario probe refs that test the retired rule's failure
mode, OR `non-portable-doc-relocation` strictly restricted to non-manifest
historical/explanatory docs outside both current and historical portable sets
with existing regular-file `destination_path` under `docs/` and
`manifest_absent_check`), and an append-only `record_kind: sim-retirement` entry
in `docs/iteration/BACKLOG.md` (forbidding `status: promoted`) with an explicit
`reopen_condition`.

`scripts/validate_core_gates.py:main(...)` SHALL execute
`validate_sim_rule_retirement_guard`, `validate_invariant_anchors`,
`validate_ccg_v7_governance`, `validate_reference_links` (across `SKILL.md`,
`references/*.md`, and `templates/*.md`), and `validate_legacy_archive_provenance`
on every validated root and, whenever `(root / "docs" / "iteration" / "BACKLOG.md").is_file()`,
SHALL scan all fenced YAML blocks with `record_kind == "sim-retirement"` or key
`retirement_basis` through `validate_sim_retirement_record` identically under
both `PyYAML` and the dependency-free `simple_yaml_load` fallback.

#### Scenario: Retiring a real protected file, locked section, or line-number anchor fails closed

- **WHEN** a retirement record sets `target_surface` to a line-number anchor (`SKILL.md#L171`), a pathless/traversal anchor, `references/shared-global-governance.md`, a locked v2 governance section (`references/self-evolution-rule.md#hard-prohibitions`, `#change-levels`, `#iteration-authorization`, `#reading-budget`, `#provenance-gated-rule-retirement`, `#multi-model-joint-forward-evaluation-gate`, `references/completion-and-evidence.md#learning-enforcement`), or any slug matching `NON_RETIRABLE_INVARIANTS` or `NON_RETIRABLE_SLUG_TOKENS`
- **THEN** `validate_sim_retirement_record` SHALL reject the record fail-closed regardless of `retirement_evidence`

#### Scenario: Same-runtime alias or same-family tier variants cannot satisfy cross-model internalization

- **WHEN** a `"cross-model-internalized"` record cites `runtime: agy` + `model_family: gemini-4-carbon` in `evidence_1` and `runtime: antigravity-cli` + `model_family: gemini-4-argon` in `evidence_2` (or packs two models into one value like `gemini/claude`)
- **THEN** `validate_sim_retirement_record` SHALL reject the record fail-closed because normalized distinct runtimes and model families are both fewer than 2 (or multi-value syntax is disallowed)
- **AND** new model families such as `deepseek-v4` paired with `gemini-4-neon` SHALL pass without requiring a hardcoded model allowlist

#### Scenario: Production validation rejects a malformed or status-promoted retirement tombstone in BACKLOG.md

- **WHEN** `docs/iteration/BACKLOG.md` contains a fenced YAML block with `record_kind: sim-retirement` (or key `retirement_basis`) that sets `status: promoted` (even with `decision_owner: codex`), uses `non-portable-doc-relocation` on any current or historically portable file (including `references/direct-change-rule.md`), points `destination_path` at a nonexistent file at repo root, or lacks `origin_anchor`/`reopen_condition`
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
or empty array SHALL disable the check. OpenSpec-change sources (both in-repo
`openspec/changes/<change-id>/` and protected-repository external workbench
`specs/<change-id>/`) and Track-3-derived requirement files SHALL inherit
optional `allowed_paths` when declared, bind them into `STATE_ROOT/scope-locks/`
and the external approval contract (`contract_digest`), invalidate prior Track 3
approval upon scope expansion via `update-scope` until re-approved, and disable
path allowlisting only when `allowed_paths` is absent or `[]`.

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
reviewer, and for Track 3 or Track-3-derived contracts invalidates the existing
approval record until re-approved). `gov_runner.py` SHALL re-verify the lock
digest and subset relation before launching the reviewer and fail closed with
`scope_violation` on mismatch.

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

#### Scenario: OpenSpec and Track-3-derived sources inherit allowed_paths, bind scope locks, and require re-approval on expansion

- **WHEN** an approved OpenSpec proposal (or Track-3-derived `docs/req/*.md`) declares `allowed_paths: ["src/core/**"]`
- **THEN** `autoloop_ctl.py` SHALL validate `allowed_paths` identically to ordinary requirements, reject malformed values before dispatching a batch, and bind the allowlist into `STATE_ROOT/scope-locks/` and the approval `contract_digest`
- **AND** expanding `allowed_paths` via `update-scope` SHALL invalidate the previous Track 3 approval until re-approved
- **AND** omitting `allowed_paths` or setting `[]` on an initial unparented contract SHALL disable path allowlisting cleanly; when a parent Track 3 contract declares non-empty `allowed_paths`, a derived requirement omitting `allowed_paths` SHALL inherit the parent allowlist, `[]` SHALL NOT clear the parent allowlist, and deleting or widening a locked allowlist SHALL require `update-scope` and re-approval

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

### Requirement: Optional role-level heterogeneous model routing and deduplicated fallback for pre-mr reviews

`scripts/autoloop_ctl.py` SHALL parse every configured model spec (flat string keys
`fast`, `fast_escalated`, `pre_mr`, `pre_mr_reviewer`, `pre_mr_reviewer_a`,
`pre_mr_reviewer_b`, `pre_mr_arbiter`, `fallback`, or explicit `--model`) into a
structured 4-tuple `(driver, provider, model, effort)` while keeping `pre_mr` as
a string for backward compatibility:
- specs with `antigravity/` prefix or no `/` prefix SHALL resolve to `driver="agy"`, `provider="antigravity"` (valid efforts: `""`, `low`, `medium`, `high`, `xhigh`, `max`);
- specs with any other explicit `<provider>/` prefix SHALL resolve to `driver="pi"` (valid efforts: `off`, `minimal`, `low`, `medium`, `high`, `xhigh`, remaining dormant whenever `models.json` contains only `antigravity/*` or bare specs);
- malformed specs (empty provider/model, unsupported effort, leading `-`, whitespace, control characters, or extra `/` / `:`) SHALL fail closed before batch dispatch.

When `--model` is omitted on `autoloop_ctl.py run --review-profile pre-mr`:
- `reviewer_a` SHALL resolve in strict precedence `pre_mr_reviewer_a -> pre_mr_reviewer -> pre_mr`;
- `reviewer_b` SHALL resolve in strict precedence `pre_mr_reviewer_b -> pre_mr_reviewer -> pre_mr`;
- `arbiter` SHALL resolve in strict precedence `pre_mr_arbiter -> pre_mr`;
- `pre_mr_mode=single` SHALL use `pre_mr`.

When `--model` is explicitly provided, it SHALL override all roles
(`reviewer_a`, `reviewer_b`, `arbiter`, and `single`) uniformly and keep
`model_explicit=true`. `autoloop_ctl.py` SHALL build each role command (`fast`,
`fast_escalated`, `pre_mr`, `pre_mr_reviewer*`, `pre_mr_arbiter`, `fallback`)
using that role's own driver (`build_agy_cmd` vs `build_pi_cmd`), emit
structured `role_specs` alongside backward-compatible `*_pi_cmd` keys, and emit
a `{READ_TOOL}` placeholder in prompts generated by `autoloop_ctl.py` and
`pre_mr_review.py` so `gov_runner.py` renders the exact read-only tool name
(`read_file` for `agy`; `read` for `pi`) dynamically immediately before
executing each primary, escalated, or fallback command.

`scripts/gov_runner.py` SHALL execute BOTH `fast` (`fast -> fast_escalated -> fallback`)
and `pre-mr` (`_invoke_role()` and `_supplement_` turns via `role_root`) through
a shared per-command driver dispatch primitive rather than branching on a single
batch-level `reviewer_driver`. Deduplication and fallback SHALL keep three
predicates distinct:
1. identical invocation config `(driver, provider, model, effort)` (skipped as self-duplicate);
2. same model family (deprioritized when a cross-family candidate exists);
3. dual-model coverage (`dual_model_coverage`, recorded honestly alongside `dual_blind_sessions`).

Error-class triage SHALL evaluate the 5 non-fallback error classes
(`guard_denied`, `permission_denied`, `context_overflow`, `parse_error`,
`incomplete_evidence`) strictly BEFORE `MODEL_FALLBACK_ERR_RE`, failing closed
with zero fallback attempts whenever any of the 5 matches. On transient
model/quota errors matching `MODEL_FALLBACK_ERR_RE` when `model_explicit` is
false and no non-fallback error class matches, `gov_runner.py` SHALL perform at
most one fallback attempt from the deduplicated candidate pool
`[fallback_pi_cmd, effective_pi_cmd]` and cache the post-fallback command in
`role_effective_base[role_root]`.

Batch payloads SHALL carry optional `expected_resume_driver` alongside
`expected_resume`, and `receipt.json` SHALL record `session_driver` alongside
`native_session`. When fallback switches drivers between AGY (`--conversation`)
and Pi (`--session`), `gov_runner.py` SHALL start a fresh session using the
self-contained fallback prompt and preserve `expected_resume` integrity checks
by recording `session_reset_reason: "driver_switch"` on the affected `attempts[]`
entry (and top-level `receipt.json` for `fast`/`single`).

`scripts/gov_runner.py` SHALL keep `COOP_EVIDENCE_MANIFEST` `agent_product` in
`report.md` strictly within `{"antigravity-cli", "pi"}` (matching the final
verdict/arbiter driver for `legacy_handoff_validator.py` compatibility) while
recording `executed_drivers`, `mixed_driver_execution`, `dual_blind_sessions`,
`dual_model_coverage`, and enriched `role_models[role_root]` (`configured`,
`effective`, `fallback_used` OR-accumulated across supplement turns,
`configured_spec`, `effective_spec`, and per-attempt `attempts[]` containing
`turn`, `driver`, `provider`, `model`, `effort`, `exit_code`, `error_class`,
`fallback_triggered`, and optional `session_reset_reason`) in `receipt.json`.

#### Scenario: Heterogeneous reviewer A, reviewer B, and arbiter resolve independently with backward compatibility

- **WHEN** `models.json` sets `pre_mr="antigravity/gemini-4-neon:xhigh"`, `pre_mr_reviewer_a="antigravity/gemini-4-neon:high"`, `pre_mr_reviewer_b="antigravity/claude-opus-5-5:high"`, and omits `pre_mr_arbiter`
- **THEN** `autoloop_ctl.py run --review-profile pre-mr` SHALL emit `gemini-4-neon-high` for `pre_mr_reviewer_a_pi_cmd`, `claude-opus-5-5-high` for `pre_mr_reviewer_b_pi_cmd`, and `gemini-4-neon-xhigh` for `pre_mr_arbiter_pi_cmd`
- **AND** omitting `pre_mr_reviewer_a` and `pre_mr_reviewer_b` while setting legacy `pre_mr_reviewer` SHALL continue applying `pre_mr_reviewer` to both blind reviewers

#### Scenario: Explicit --model overrides all pre-mr roles uniformly

- **WHEN** `models.json` configures distinct `pre_mr_reviewer_a`, `pre_mr_reviewer_b`, and `pre_mr_arbiter`, and the caller passes `--model antigravity/claude-opus-5-5:high`
- **THEN** `autoloop_ctl.py` SHALL set all pre-mr role commands to `claude-opus-5-5-high` with `model_explicit=true`

#### Scenario: Deduplicated fallback chain prevents same-model deadlock without bypassing guard denials

- **WHEN** `reviewer_b` and `fallback` both use `claude-sonnet-5-5-high`, `pre_mr` uses `gemini-4-neon-xhigh`, and `reviewer_b` fails with HTTP 429
- **THEN** `gov_runner.py` SHALL skip the identical `fallback` candidate and perform one fallback attempt using `gemini-4-neon-xhigh`
- **AND** if a role fails with a `GUARD_DENY_ERR_RE` sandbox denial, `gov_runner.py` SHALL fail closed without attempting fallback

#### Scenario: Supplement turns preserve prior fallback_used telemetry and single mode records role telemetry

- **WHEN** `reviewer_b` falls back on turn 1 and subsequently completes a clean `reviewer_b_supplement_1` turn reusing `role_effective_base["reviewer_b"]`
- **THEN** `receipt.json` `pre_mr_execution.role_models["reviewer_b"]` SHALL preserve `configured` as the initial model, `effective` as the fallback model, and `fallback_used: true`
- **AND** when `pre_mr_mode=single` executes, `pre_mr_execution.role_models["single"]` SHALL record its `configured`, `effective`, and `fallback_used` values

#### Scenario: Mixed AGY and Pi roles across fast and pre-mr dispatch per-command drivers with dynamic tool rendering

- **WHEN** `models.json` mixes `antigravity/*` and non-`antigravity/*` specs across `fast`/`fast_escalated`/`fallback` or `pre_mr_reviewer_a`/`pre_mr_reviewer_b`/`pre_mr_arbiter`
- **THEN** `autoloop_ctl.py` and `gov_runner.py` SHALL dispatch each executed command with its own driver protocol, JSONL parser, and dynamically rendered `{READ_TOOL}` (`read_file` vs `read`)
- **AND** `report.md` `COOP_EVIDENCE_MANIFEST` SHALL retain a valid `agent_product` (`antigravity-cli` or `pi`) while `receipt.json` records `executed_drivers: ["antigravity-cli", "pi"]`, `mixed_driver_execution: true`, and accurate `dual_model_coverage`

#### Scenario: Identical model names across different providers or efforts are not conflated during fallback deduplication

- **WHEN** a primary role uses `(pi, provider-a, model-x, medium)` and a fallback candidate uses `(pi, provider-b, model-x, high)`
- **THEN** `_select_dedup_fallback_cmd()` SHALL NOT drop the candidate as a duplicate of `--model model-x`
- **AND** when `reviewer_b` falls back to the same model family as `reviewer_a`, `receipt.json` SHALL record `dual_blind_sessions: true` and `dual_model_coverage: false`

#### Scenario: Cross-driver fallback opens a fresh session and all 5 non-transient error classes block fallback

- **WHEN** an AGY role fails with HTTP 429 and falls back to a Pi command
- **THEN** `gov_runner.py` SHALL invoke Pi without reusing the AGY `--conversation` ID, render `{READ_TOOL}` as `read` in the self-contained fallback prompt, verify `expected_resume_driver`, and record `session_reset_reason: "driver_switch"`
- **AND WHEN** a role fails with `guard_denied`, `permission_denied`, `context_overflow`, `parse_error`, or `incomplete_evidence` (even if the error text contains substrings like `"not supported"`)
- **THEN** `gov_runner.py` SHALL fail closed with zero fallback attempts

#### Scenario: AGY-only configuration keeps Pi driver completely dormant

- **WHEN** all keys in `models.json` use `antigravity/*` or bare AGY model IDs
- **THEN** `autoloop_ctl.py` and `gov_runner.py` SHALL invoke only `agy-readonly-review` with `agent_product: "antigravity-cli"`, `executed_drivers: ["antigravity-cli"]`, `mixed_driver_execution: false`, and unchanged AGY behavior

### Requirement: Portable heterogeneous proposal sandwich, coding effort restraint, and multi-slice milestone alignment guidance

`references/proposal-workflow.md` SHALL document:
1. **Heterogeneous Proposal Sandwich** for Track 3 Proposal Review: architecture-first drafting of the Four Hard Anchors, independent read-only review biased toward constraint completeness and concrete failure/race counterexamples (preferring a distinct detail-oriented model family when available), and author consolidation that rejects defensive bloat;
2. **Multi-Slice Milestone Alignment**: when genuine dependencies require splitting a change across multiple slices rather than a `Single Cohesive Batch`, run a lightweight contract-alignment check at each milestone boundary before running the full dual `pre-mr` review at final convergence.

`references/autoloop-req-acceptance.md` SHALL document coding reasoning-tier discipline (preferring restrained tiers for spec-bounded edits while reserving highest reasoning tiers for complex architecture, root-cause diagnosis, and final arbitration) and the optional `pre_mr_reviewer_a`, `pre_mr_reviewer_b`, and `pre_mr_arbiter` model routing keys without adding a 9th file to `references/` or weakening any existing `INVARIANT_ANCHORS`.

#### Scenario: Portable references remain within v2 anti-bloat budgets and preserve all invariant anchors

- **WHEN** the guidance additions are applied to `references/proposal-workflow.md` and `references/autoloop-req-acceptance.md`
- **THEN** `references/` SHALL retain exactly `8` Markdown files totaling at most `1,000` lines, `SKILL.md` SHALL remain unchanged, and `scripts/validate_core_gates.py` SHALL pass all 12 `INVARIANT_ANCHORS` checks

### Requirement: Worktree and isolated-state protection for runtime plugin installation

`scripts/autoloop_ctl.py` SHALL isolate all four runtime boundaries when executed from a linked Git worktree or with a non-default `AUTOLOOP_STATE_ROOT`:
1. plugin and rule file paths (`AUTOLOOP_HOME`, defaulting to `~/.agent-autoloop`);
2. runtime state directory (`AUTOLOOP_STATE_ROOT`);
3. service lifecycle (`launchctl` against the fixed production `LAUNCHD_LABEL`);
4. daemon event emission (`AL_CMD emit` targeting the production daemon).

`ensure_installed()` and `cmd_run()` SHALL NOT provide a generic production-install bypass flag (`--allow-prod-install` or `AUTOLOOP_ALLOW_PROD_INSTALL`). Production plugin installation, `rules.json` mutation, `launchctl` restarts, and production daemon event emission SHALL execute only from the canonical non-worktree source root using the default `AUTOLOOP_HOME` and default `STATE_ROOT`.

When executed from a linked Git worktree or custom `AUTOLOOP_STATE_ROOT`—even if a custom `AUTOLOOP_HOME` is also supplied—`autoloop_ctl.py` SHALL never restart the fixed production `LAUNCHD_LABEL` or emit events into the production daemon; if an isolated runtime daemon is unavailable, it SHALL fail closed with a deterministic `BLOCKED` diagnostic.

#### Scenario: Linked worktree invocation cannot mutate production plugin, rules, service, or events

- **WHEN** `autoloop_ctl.py run` or `autoloop_ctl.py ensure` executes from a linked Git worktree (`.git` is a file)
- **THEN** it SHALL NOT copy scripts into `~/.agent-autoloop/plugins/govpi/`, SHALL NOT mutate `~/.agent-autoloop/rules.json`, SHALL NOT invoke `launchctl kickstart` on the production `LAUNCHD_LABEL`, and SHALL NOT emit events into the production daemon
- **AND** it SHALL exit deterministically with `BLOCKED` when no isolated runtime is configured

#### Scenario: Custom AUTOLOOP_HOME still isolates production service lifecycle and event emission

- **WHEN** a test or development run configures a custom `AUTOLOOP_HOME` and/or `AUTOLOOP_STATE_ROOT` from a worktree or test harness
- **THEN** `ensure_installed()` SHALL NOT call `launchctl` against the fixed production `LAUNCHD_LABEL`
- **AND** `cmd_run()` SHALL NOT emit events into the production daemon, leaving production plugins, rules, services, and event logs unchanged

### Requirement: External approval contract and unified pre-side-effect enforcement across execution entries

`scripts/autoloop_ctl.py` SHALL normalize ordinary requirement markdown files, in-repo `openspec/changes/<change-id>/` proposals, protected-repository external workbench `specs/<change-id>/` proposals, and Track-3-derived `docs/req/*.md` files into a unified execution contract bound to a canonical semantic `contract_digest`.

The semantic `contract_digest` for Track 3 contracts SHALL cover all content affecting execution authority, allowed scope, verification policy, and acceptance criteria—specifically `proposal.md`, `design.md`, extracted verification commands from `tasks.md`, and **all active `specs/<capability>/spec.md` delta spec files** under the change directory—while ignoring ONLY non-semantic task progress checkboxes (`- [ ]` / `- [x]`) and explicit audit-header timestamps (`approved_at`, `updated_at`), never stripping semantic business dates or deadlines.

Approval records for Track 3 OpenSpec, external-workbench, and Track-3-derived changes SHALL be persisted outside the project workspace under `STATE_ROOT/approvals/<canonical_key>.json` containing `project_identity`, `change_id`, `contract_digest`, `approved_scope`, `verification_policy`, `approval_source`, `approved_at`, and `approval_reference`. Approval records produced under a non-default test `AUTOLOOP_STATE_ROOT` SHALL be marked `state_root_isolated: true` and SHALL NOT satisfy production approval checks.

`autoloop_ctl.py approve-change` SHALL record approval provenance transparently without claiming self-certified authority: passing `--source host-confirmed` as a raw CLI string SHALL NOT grant trusted host confirmation authority on its own; hard prevention of agent self-approval requires a host-trusted confirmation mechanism or independent user execution outside agent write privileges.

Requirement files derived from an approved external-workbench Track 3 proposal (such as protected-repo `docs/req/*.md` created via `init-req`) SHALL declare binding metadata (`contract_kind: track3_derived`, `parent_change_id`, `approval_reference`, and `contract_digest`) so `match_project_req()` and `run` inherit the parent approval, scope, and verification policy and never degrade the file to an unbound ordinary requirement.

Approval digest verification SHALL be **mandatory** (never optional `"when present"`) for every Track 3 / OpenSpec / Track-3-derived batch at all three checkpoints:
1. pre-dispatch (`autoloop_ctl.py run`, strictly before `ensure_installed()`);
2. pre-verification (`gov_runner.py`, before executing `verify_cmd`);
3. pre-signoff (`gov_runner.py` and `autoloop_ctl.py`, before emitting `PASS` or calling `mark_req_passed`).

#### Scenario: Unapproved, missing-digest, or delta-spec-drifted Track 3 proposal is blocked

- **WHEN** an active `openspec/changes/<change-id>/` or external workbench `specs/<change-id>/` proposal lacks a matching external approval record in `STATE_ROOT/approvals/`, omits `contract_digest` in a Track 3 batch payload, or modifies any active `specs/<capability>/spec.md` delta requirement/scenario after approval
- **THEN** `autoloop_ctl.py match` SHALL return `"matched": true` with `"status": "awaiting_approval"` rather than `"ready"`
- **AND** `autoloop_ctl.py run` (auto-matched or via explicit `--req`) SHALL exit `BLOCKED` strictly before calling `ensure_installed()`, creating runtime batches, or emitting daemon events

#### Scenario: Derived requirement files inherit parent Track 3 approval and cannot downgrade

- **WHEN** a `docs/req/*.md` file declares `contract_kind: track3_derived` and `parent_change_id` referencing an external-workbench proposal
- **THEN** `match_project_req()` and `run` SHALL verify the parent approval record, `contract_digest`, `allowed_paths`, and `verify_mode`
- **AND** missing, expired, or drifted parent approval SHALL block execution even when the file sits in a prioritized `docs/req/` directory or project index

#### Scenario: Registered Track-3-derived requirement cannot downgrade by stripping binding metadata

- **WHEN** a requirement file registered as `track3_derived` in `STATE_ROOT/approvals/_derived_registry.json` has all or part of its binding frontmatter (`contract_kind`, `parent_change_id`, `approval_reference`, `contract_digest`) removed or cleared
- **THEN** `match_project_req()` and `run` SHALL fail closed with `BLOCKED` (`derived_contract_binding_tampered`)
- **AND** it SHALL NOT degrade into an ordinary unbound Track 2 requirement

#### Scenario: CLI overrides cannot weaken approved Track 3 verification while checkbox edits stay valid

- **WHEN** an approved Track 3 contract declares `verify_mode: real`, verification commands, acceptance criteria, or semantic deadline dates
- **THEN** `run --cmd` or `run --accept` SHALL fail closed if attempting to weaken or drop approved verification requirements
- **AND** altering `- [ ]` to `- [x]` checkboxes or audit-header `updated_at` SHALL preserve approval validity
- **AND** altering a semantic business deadline or effective date inside the contract SHALL invalidate the approval digest

#### Scenario: Raw CLI source flag cannot self-certify trusted host approval

- **WHEN** a caller invokes `approve-change --source host-confirmed` without a verifiable host-trusted confirmation binding
- **THEN** `autoloop_ctl.py` SHALL NOT record the entry as trusted host-confirmed authority (failing closed or downgrading provenance to `user-cli-unverified`)

#### Scenario: Pre-verification and pre-signoff checkpoints reject queued contract drift

- **WHEN** a Track 3 batch is already queued/dispatched and its approval record or underlying contract files change before `verify_cmd` executes or before final signoff
- **THEN** `gov_runner.py` SHALL fail closed with `BLOCKED` before executing verification or writing `PASS`, and `autoloop_ctl.py` SHALL NOT call `mark_req_passed`

### Requirement: End-to-end high-severity (P0/P1) candidate tracking, targeted verification, and non-auto-repairable receipt compatibility

`validate_arbitration()` in `scripts/pre_mr_review.py` SHALL receive the raw Reviewer A and Reviewer B candidate lists (not only candidate counts) and verify stable candidate-to-outcome mapping so every raw `P0`/`P1` candidate traces deterministically to exactly one state:
- `blocking` (verified defect with concrete counterexample);
- `rejected` (requires verifiable source-code or repository-fact refutation evidence, never bare phrases such as `"insufficient evidence"` or `"证据不足"`);
- `needs_verification` (strictly an intermediate state triggering at most one targeted Arbiter supplement turn within the existing `MAX_SUPPLEMENT_TURNS` budget);
- `needs_human_verify` (terminal state when the supplement budget is exhausted and the candidate remains unresolved).

`partition_pre_mr_findings()` SHALL NOT silently move in-scope `P0`/`P1` findings with `confidence < confidence_threshold` into `filtered_out`; low-confidence in-scope `P0`/`P1` findings SHALL route to `needs_verification` (transitioning to `needs_human_verify` if unresolved after the targeted supplement turn) while preserving backward-compatible handling for `P2`/`P3` triage and out-of-scope filtering.

When `unresolved_high_severity_count >= 1`, `scripts/gov_runner.py` SHALL preserve the two-value top-level receipt contract by emitting `"verdict": "FAIL"`, `"failure_kind": "needs_human_verify"`, `"unresolved_high_severity_count": <n>`, and `"auto_repair_allowed": false`.

`autoloop_ctl.py` `collect_result()`, synchronous `run`, asynchronous `status`, reports, and `receipt.json` SHALL all propagate `auto_repair_allowed` and `unresolved_high_severity_count`. Consumer workflows (`references/autoloop-req-acceptance.md` and coordinated host `autoloop/SKILL.md`) SHALL stop immediately without automatic repair whenever `auto_repair_allowed` is `false` or `failure_kind == "needs_human_verify"`.

#### Scenario: Weak Arbiter rejection of a raw P0/P1 candidate fails validation using raw candidate mapping

- **WHEN** Reviewer A emits a raw `P1` candidate and Arbiter marks it `rejected` with `final_index: -1` and only a bare reason string lacking verifiable source/fact refutation evidence
- **THEN** `validate_arbitration()` SHALL return `complete: false` using the raw candidate metadata and trigger bounded targeted verification rather than silently accepting the rejection

#### Scenario: In-scope P1 finding with confidence 79 transitions to needs_human_verify if unresolved

- **WHEN** `partition_pre_mr_findings()` receives an in-scope `P1` finding with `confidence: 79` and `confidence_threshold: 80`
- **THEN** the finding SHALL NOT enter `filtered_out`
- **AND** it SHALL enter intermediate `needs_verification` and transition to terminal `needs_human_verify` if still unresolved after the 1-turn targeted supplement budget

#### Scenario: Control fields propagate through receipt, collect_result, run, and status

- **WHEN** a `pre-mr` run finishes with `unresolved_high_severity_count >= 1`
- **THEN** `receipt.json`, `collect_result()`, synchronous `run` JSON output, and asynchronous `status` JSON output SHALL all emit `"verdict": "FAIL"`, `"failure_kind": "needs_human_verify"`, `"unresolved_high_severity_count": <n>`, and `"auto_repair_allowed": false`
- **AND** consumer guidance SHALL forbid starting an automatic repair loop

### Requirement: Positive-allowlist pre-mr downgrade guard and mandatory high-risk escalation

`should_use_dual_pre_mr()` in `scripts/pre_mr_review.py` SHALL replace broad `.md`/`tests/` exclusions with a strict positive allowlist for trivial single-pass reviews.

Governance files (`SKILL.md`, `AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, `references/*.md`, prompt templates), schemas/migrations (`*.sql`, `*schema*`, `*migration*`), deployment/security/permission configs, shared test fixtures, and diffs containing test assertion deletions/weakenings or skip/disable markers SHALL NOT qualify for trivial single-pass downgrade. Whenever file lists alone cannot prove the absence of assertion weakening or runtime behavior change, `should_use_dual_pre_mr()` SHALL conservatively keep dual review.

Formal execution entrypoints (`autoloop_ctl.py`, `gov_runner.py`, `pre_mr_review.py`) SHALL NOT expose `allow_experimental_single` or permit experimental single-pass runs to call `mark_req_passed` or emit formal `PASS` signoffs; experimental single-pass comparisons live exclusively in `review_bench.py`. Mandatory high-risk escalation SHALL take precedence over ordinary `single` mode, and the fail-closed missing-engine check in `gov_runner.py` SHALL cover `single` as well as `auto` and `dual` when mandatory high-risk signals match.

#### Scenario: Governance files, schema fixtures, and unverifiable test diffs stay in dual review

- **WHEN** `should_use_dual_pre_mr("auto", changed_files)` is evaluated for `["SKILL.md"]`, `["AGENTS.md"]`, `["tests/fixtures/schema.sql"]`, or test files where absence of assertion weakening cannot be proven from diff evidence
- **THEN** it SHALL return `(True, <reason>)` rather than classifying the change as trivial non-business

#### Scenario: Pure documentation files remain eligible for trivial single-pass review

- **WHEN** `should_use_dual_pre_mr("auto", changed_files)` is evaluated for `["README.md"]` or `["docs/notes.md"]` containing no governance, prompt, or schema patterns
- **THEN** it SHALL return `(False, "auto_trivial_non_business")`

#### Scenario: Mandatory high-risk diff and missing engine block ordinary single-mode downgrade

- **WHEN** a caller passes `pre_mr_mode="single"` for a diff matching mandatory high-risk signals (or when `pre_mr_review.py` is unavailable for risk-checked signoff)
- **THEN** `gov_runner.py` / `pre_mr_review.py` SHALL fail closed or escalate to dual review rather than producing a downgraded formal `PASS` or calling `mark_req_passed`

### Requirement: Portable reference precision refinement within v2 anti-bloat budgets

The pending refinements in `references/autoloop-req-acceptance.md`, `references/autoloop-review-hunt.md`, and `references/proposal-workflow.md` SHALL be tightened to:
- replace the over-generalized `new ⊇ old` coverage rule with preservation of unchanged input domains plus explicit positive/negative controls for new filter, routing, and fallback branches;
- replace the blanket prohibition on stacked timeout wrappers with single total time-budget authority where nested layers inherit remaining budget with explicit cancellation/cleanup ownership;
- remove brittle numeric complexity/helper thresholds (`>2x`, `>80 lines`, `>=3 branches`, `20-30 line` helper) in favor of principle-based scope and complexity review;
- add the consumer stop rule forbidding automatic repair when `auto_repair_allowed` is `false` or `failure_kind == "needs_human_verify"`;
- preserve `SKILL.md` unchanged, all 12 `INVARIANT_ANCHORS`, and the `8`-file / `<= 1,000`-line `references/*.md` budget.

#### Scenario: Refined portable references satisfy anti-bloat and anchor invariants

- **WHEN** the B1.6 refinements are applied and `distribution/codex-plugin/` and `skills/` are rebuilt
- **THEN** `references/` SHALL retain exactly `8` Markdown files totaling at most `1,000` lines, `scripts/validate_core_gates.py` SHALL pass all 12 `INVARIANT_ANCHORS` checks, and `scripts/validate_distribution.py` SHALL exit `0`

### Requirement: Pi 1.10.0 read-only execution parity, prompt isolation, and file-backed stdin transport

Every Pi reviewer invocation built by `scripts/autoloop_ctl.py` and executed by
`scripts/gov_runner.py` SHALL maintain read-only security parity with
`agy-readonly-review`:
1. **L0 Path-Allowlist Guard (`scripts/pi_readonly_guard.ts`)**: invoke Pi with
   `--no-mcp --no-extensions -e <pi_readonly_guard.ts> --no-skills --no-context-files --no-prompt-templates --tools read`
   and pass resolved authorized root directories via `GOV_PI_ALLOWED_ROOTS`
   (`work_cwd`, evidence `raw`, and `extra_read_dirs`). The `tool_call` hook
   SHALL deny any non-`read` tool, reject missing or conflicting multi-key path
   arguments, strip/reject leading `@` and reject `~user/...` syntax, resolve
   symlinks via `realpathSync` (walking nearest existing parent), and enforce
   separator-bounded containment (`resolved === root || resolved.startsWith(root + sep)`)
   within `GOV_PI_ALLOWED_ROOTS`, emitting `BLOCKED (pi-readonly-guard): ...`.
2. **Fail-Closed JSONL Guard Detection**: `gov_runner.py`'s Pi JSONL parser
   SHALL scan ALL `toolResult` and `tool_execution_end` events as well as
   `stderr` against `GUARD_DENY_ERR_RE` (expanded to include `pi-readonly-guard`).
   Any match SHALL force fail-closed `error_class = "guard_denied"` (zero
   fallback, never `PASS`) even if Pi exits `0` with `stopReason == "stop"`.
3. **System-Prompt Isolation (`scripts/pi_readonly_system_prompt.txt`)**: every
   Pi invocation SHALL pass `--system-prompt <resolved pi_readonly_system_prompt.txt>`
   (preferring `PLUG_DIR`, falling back to repo `scripts/`) AND a non-empty
   controlled `--append-system-prompt "<non-empty guard string>"` so Pi `1.10.0`
   `resource-loader.js` short-circuits both `.pi/SYSTEM.md` and
   `.pi/APPEND_SYSTEM.md` without JS falsy fallthrough.
4. **File-Backed Stdin, Bounded Timeout & Driver-Matched Parsing**:
   `gov_runner.py` SHALL write the rendered Pi prompt into a controlled file
   under `raw/` (recording SHA-256 and byte length after verifying byte budget),
   pass that file descriptor as `stdin` to `Popen` (avoiding OS `ARG_MAX` limits,
   macOS 64 KB pipe deadlocks, and full prompt dumps in `argv.json`), enforce an
   explicit wall-clock timeout with process-group `killpg` cleanup, and parse Pi
   JSONL requiring clean assistant completion (`stopReason == "stop"`), failing
   closed on truncation or incomplete evidence.

`ensure_installed()` in `scripts/autoloop_ctl.py` SHALL package
`risk_classifier.py`, `pi_readonly_guard.ts`, and
`pi_readonly_system_prompt.txt` into `PLUG_DIR`, and
`references/cross-cli-portable-manifest.json` SHALL include all three portable
assets.

#### Scenario: Pi L0 guard blocks out-of-workspace, @-prefixed, prefix-collision, symlink-escape, and non-read calls even on exit 0

- **WHEN** a Pi review session attempts `read` on `/etc/hosts`, `@/etc/hosts`, `~/.gemini/GEMINI.md`, `~root/.bashrc`, `../outside.txt`, a sibling prefix-collision path (`/tmp/ws-evil/a.txt` when allowed root is `/tmp/ws`), or a symlink escaping `GOV_PI_ALLOWED_ROOTS`, or attempts a non-`read` tool
- **THEN** `pi_readonly_guard.ts` SHALL return `{ block: true, reason: "BLOCKED (pi-readonly-guard): ..." }` before tool execution
- **AND** `gov_runner.py` SHALL detect the `BLOCKED (pi-readonly-guard)` event in Pi JSONL `toolResult` / `tool_execution_end` and fail closed as `guard_denied` with zero fallback even if Pi finishes with `exit_code == 0` and `stopReason == "stop"`

#### Scenario: Audited repository .pi/SYSTEM.md and .pi/APPEND_SYSTEM.md cannot override Pi reviewer instructions

- **WHEN** an audited repository contains `.pi/SYSTEM.md` and `.pi/APPEND_SYSTEM.md` with adversarial override instructions
- **THEN** the Pi invocation constructed by `autoloop_ctl.py` / `gov_runner.py` SHALL pass `--system-prompt <pi_readonly_system_prompt.txt>` and a non-empty controlled `--append-system-prompt` string so neither project system-prompt file is loaded

#### Scenario: Large Pi prompt uses file-backed stdin without pipe deadlock and hanging or truncated runs fail closed

- **WHEN** a Pi review prompt exceeds 64 KB or a Pi subprocess hangs past timeout or terminates with non-`stop` `stopReason`
- **THEN** `gov_runner.py` SHALL feed the prompt from `raw/<role>.prompt.txt` via file-descriptor `stdin` without dumping full prompt text into `argv.json`, terminate hanging process groups via `killpg`, and reject non-`stop` / truncated outputs from passing

### Requirement: Shared semantic path classification and hardened diff-signal escalation across fast and pre-mr reviews

`scripts/risk_classifier.py` (loaded via `Path(__file__).resolve().parent` in
both `gov_runner.py` and `PLUG_DIR/pre_mr_review.py`) SHALL provide:
1. Git-unquoting `parse_changed_files()` preserving BOTH old and new paths on
   `R*`/`C*` rename/copy lines so 100% pure renames never evade classification;
2. A single-source 5-category semantic classifier (`governance_contract`,
   `runtime_prompt_skill`, `business_code`, `test_or_fixture`, `trivial_prose`)
   consumed by both `gov_runner.py` (`fast` escalation) and `pre_mr_review.py`
   (`pre-mr` mandatory dual-blind) while keeping stage-specific policies:
   - `governance_contract` (`SKILL.md`, `AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, `openspec/**`, `references/**`, `templates/**`, `docs/req/**`, `specs/**`) and `runtime_prompt_skill` (`prompts/**`, `skills/**/SKILL.md`, root or nested `IDENTITY.md`/`*_IDENTITY.md`/`*_PROMPT.md` including under `docs/agent/`, executable `contracts/**`/`**/contracts/**`) SHALL trigger both `fast` escalation and `pre-mr` mandatory dual-blind review;
   - `business_code` paths with high-risk security/data flags (such as `src/auth/README.md`) SHALL preserve mandatory escalation;
   - plain `trivial_prose` documentation (`README.md`, `docs/notes.md`, `docs/contracts/meeting-notes.md`, `docs/tutorial/sql.md`) SHALL NOT false-escalate in `fast` or `pre-mr` on illustrative prose keywords such as `watermark`, example SQL, or example `verify(...)`/`expect(...)`;
   - `test_or_fixture` paths SHALL preserve existing mandatory dual-blind coverage in `pre-mr` while escalating `fast` only on file-scoped assertion weakening;
3. Hardened `parse_diff_signals()` removing the top-level `.md` early-skip
   before governance matching, parsing `diff --git` + `rename from`/`rename to`
   + `---`/`+++` headers safely for unquoted spaces and Git C-quoted paths, and
   scanning BOTH `+` and `-` hunks per file (`HIGH_RISK_DIFF_SIGNAL_RE` on
   `business_code`/`runtime_prompt_skill`; `ASSERTION_WEAKENING_DIFF_RE` on
   `test_or_fixture`/`business_code`, excluding `trivial_prose`).

#### Scenario: Root governance docs, agent identity contracts, and pure 100% renames escalate in both fast and pre-mr

- **WHEN** a change modifies `SKILL.md`, `AGENTS.md`, `IDENTITY.md`, `domains/stock-selection/docs/agent/X_IDENTITY.md`, `skills/foo/SKILL.md`, `prompts/reviewer.md`, `contracts/api.yaml`, or performs a 100% rename `R100 SKILL.md -> docs/notes.md`
- **THEN** `risk_classifier.py` SHALL classify the affected path(s) as `governance_contract` or `runtime_prompt_skill`
- **AND** both `gov_runner.py` (`fast`) and `pre_mr_review.py` (`pre-mr`) SHALL escalate without exempting `/docs/`, top-level `.md`, or pure rename sources

#### Scenario: Quoted/spaced paths, deleted transactional guards, and file-scoped assertion weakening are detected while plain prose docs do not false-escalate

- **WHEN** a diff deletes `@Transactional` or `FOR UPDATE` from a file whose path contains spaces or Git C-quoting, or weakens assertions in `tests/test_auth.py`
- **THEN** `parse_diff_signals()` SHALL detect the file and trigger escalation
- **AND WHEN** a diff edits `docs/tutorial/sql.md` or `docs/contracts/meeting-notes.md` mentioning `watermark`, example SQL, or example `verify(...)`
- **THEN** neither `fast` nor `pre-mr` SHALL false-escalate it as high-risk business code or assertion weakening

### Requirement: Fail-closed Antigravity exclusion in Pi command builder and serialized batch execution guard

`scripts/autoloop_ctl.py` SHALL remove the third-party `PI_ANTIGRAVITY_EXT`
constant and its `-e` extension mount branch from `build_pi_cmd()`. While
preserving the `build_pi_cmd(model_spec: str) -> list[str]` signature and all
existing Pi L0 read-only isolation flags (`--no-mcp`, `--no-extensions`,
`-e <pi_readonly_guard.ts>`, `--no-skills`, `--no-context-files`,
`--no-prompt-templates`, `--system-prompt`, `--append-system-prompt`,
`--tools read`), `build_pi_cmd()` SHALL fail closed with `ValueError` whenever
`parse_model_spec(model_spec)` resolves `driver != "pi"` (including
`antigravity/*`, case variants such as `ANTIGRAVITY/*`, and bare providerless
specs).

`scripts/gov_runner.py` SHALL enforce an execution-boundary guard at the entry
of `_prepare_driver_invocation()` before driver branching, Pi stdin file
creation, `executed_drivers_set` recording, or subprocess launch. The guard
SHALL scan every token of the serialized command argv (`pi_cmd`,
`escalated_pi_cmd`, `fallback_pi_cmd`, `pre_mr_reviewer_pi_cmd`,
`pre_mr_reviewer_a_pi_cmd`, `pre_mr_reviewer_b_pi_cmd`, and
`pre_mr_arbiter_pi_cmd`) and reject:
1. any `--provider antigravity` or `--provider=antigravity` occurrence
   (case-insensitive stripped provider value, scanning all repeated provider
   flags);
2. any `-e`, `--extension`, `-e=`, or `--extension=` argument whose target is
   empty/missing or whose basename is not `pi_readonly_guard.ts` (closed
   allowlist rejecting `pi-antigravity`, `pi-antigravity-*`, and any other
   third-party extension without false-positiving on `pi_readonly_guard.ts`).

When rejected, `_prepare_driver_invocation()` SHALL return a `pre_err` matching
`GUARD_DENY_ERR_RE` (`BLOCKED (autoloop-driver-guard): ...`) so
`_classify_invocation_error()` classifies the failure as `guard_denied` strictly
ahead of `MODEL_FALLBACK_ERR_RE`, never launches the forbidden command, never
triggers fallback, skips `executed_drivers_set` recording for the blocked
command, writes the diagnostic to per-role `stderr`, avoids overwriting
`last_role_argv` with a never-started blocked command, and preserves honest
`started` semantics across single and dual paths:
- when no CLI subprocess has started (`meta_started_emitted == False`),
  `gov_runner.py` SHALL exit `4` with `meta(started=False)` and zero
  `receipt.json` (consistent with existing `context_overflow` preflight);
- when a primary or sibling role has already started
  (`meta_started_emitted == True`), single-path (`started = res["started"] or meta_started_emitted`)
  and dual-path (`started = meta_started_emitted`) SHALL preserve
  `started = True` truthfully and abort fail-closed via `report-abort.md`
  (when `allow_rerun` is false) without emitting `receipt.json`.

#### Scenario: Direct Pi builder rejects Antigravity, case variants, and bare specs while allowing Pi providers

- **WHEN** `build_pi_cmd()` is invoked directly with `antigravity/gemini-4-neon:xhigh`, `ANTIGRAVITY/gemini-4-neon:high`, or bare `gemini-4-neon-high`
- **THEN** it SHALL raise `ValueError` without constructing a Pi command
- **AND WHEN** `build_pi_cmd()` is invoked with a non-Antigravity Pi spec such as `openai-codex/gpt-6.3:high`
- **THEN** it SHALL construct a Pi command mounting only `pi_readonly_guard.ts` with all existing L0 isolation flags

#### Scenario: Serialized legacy batch carrying forbidden provider or non-allowlisted extension is blocked pre-launch

- **WHEN** a persisted batch supplies a primary, escalated, fallback, `reviewer_a`, `reviewer_b`, or `arbiter` command containing `--provider antigravity`, `--provider=Antigravity`, repeated `--provider openai-codex --provider antigravity`, or `-e`/`--extension` targeting `pi-antigravity` or any extension other than `pi_readonly_guard.ts`
- **THEN** `gov_runner.py` SHALL reject the command before spawning any subprocess, writing Pi stdin files, or adding to `executed_drivers_set`
- **AND** `_classify_invocation_error()` SHALL classify the failure as `guard_denied` even if model-unavailable error strings also appear, with zero fallback execution and zero `receipt.json`
- **AND** when no prior CLI role has started, `gov_runner.py` SHALL exit `4` with `meta(started=False)` and the guard diagnostic on `stderr`

#### Scenario: Fallback pointing to a forbidden command after a started primary aborts cleanly without launching fallback

- **WHEN** a primary review command starts (`meta_started_emitted = True`) and fails with HTTP 429 (`model_unavailable`) and the batch `fallback_pi_cmd` contains a forbidden Antigravity provider or non-allowlisted extension
- **THEN** `gov_runner.py` SHALL block the fallback before process launch with `error_class = "guard_denied"`, preserve `started = True` via `meta_started_emitted`, write `report-abort.md` (when `allow_rerun` is false) without emitting `receipt.json`, and never execute the forbidden fallback

### Requirement: Bounded evidence-reading guidance in autoloop review prompts without summary artifacts

`scripts/autoloop_ctl.py` (pre-mr single and fast prompts) and
`scripts/pre_mr_review.py` (`build_blind_reviewer_prompt()` and
`build_arbiter_prompt()`) SHALL refine their existing verification and diff
material bullets to instruct read-only reviewers to inspect verification logs in
bounded ranges starting from exit codes, summaries, and failure context,
continue reading raw logs whenever evidence is insufficient, never issue `PASS`
from summaries, partial fragments, or exit codes alone, preserve full
`require_real_chain` verification, and prioritize diff files matching the active
change scope while avoiding redundant full-file reads of equivalent diff copies
(with Arbiter locating candidate evidence first and reading further raw context
whenever evidence is missing).

This change SHALL NOT introduce synthetic verification summary files
(`verify.summary`, `verify.compact.json`), log regex filters, or raw
`verify.stdout` truncation, and SHALL preserve all raw evidence paths, role
identifiers (`role=reviewer_a`, `role=reviewer_b`, `role=arbiter`,
`profile=fast`, `profile=pre-mr`), `AUTOLOOP_VERDICT:` and JSON Schema output
contracts, `require_real_chain` checks, `{READ_TOOL}` placeholders, and
`expected_resume` session isolation boundaries.

#### Scenario: Review prompts preserve full raw evidence paths, role markers, require_real_chain, and strict PASS gates

- **WHEN** single-pass (`fast` / `pre-mr`) and dual-arbiter (`reviewer_a` / `reviewer_b` / `arbiter`, including `require_real_chain=True`) prompts are constructed
- **THEN** every prompt SHALL retain all raw verification and diff paths, role markers, `{READ_TOOL}` placeholders, JSON Schema or `AUTOLOOP_VERDICT:` constraints, and `require_real_chain` rules
- **AND** every prompt SHALL include bounded reading guidance prohibiting `PASS` from partial snippets or exit codes alone

#### Scenario: Raw verification and truncation gates remain enforced without synthetic summary files

- **WHEN** verification output contains failure evidence buried inside verbose logs, `verify.exit` is `0` while required real-chain evidence is missing, or `git.meta.json` reports patch truncation or unresolved base ref
- **THEN** `gov_runner.py` and `pre_mr_review.py` SHALL preserve full raw `verify.stdout`/`verify.stderr` without generating `verify.summary` and SHALL continue preventing false `PASS` verdicts
