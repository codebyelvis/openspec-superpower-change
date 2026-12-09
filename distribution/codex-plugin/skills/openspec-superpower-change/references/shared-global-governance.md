- [CCG-001] For cross-CLI external Handoffs, canonical authority belongs only to
  the bound instance whose product is Codex and whose governing assignment binds
  role `control-plane`, profile `control-plane-high`, instance identity, and
  contract; that instance is the sole owner of routing, approval, canonical state
  transitions, evidence acceptance, final verification, and final completion. In
  single-session local runs, the active runtime enforces Track 1/2/3 approval,
  verification, and independent read-only Review gates locally and never
  self-authorizes cross-CLI Handoff transitions or bypasses protected boundaries;
  no product or model name alone grants authority.
- [CCG-002] Under schema 6, Codex, Pi, Antigravity CLI, and Grok CLI are equally
  eligible for explicitly assigned executor or independent-reviewer roles. Their
  outputs remain bounded evidence under the assigned role, profile, instance, and
  contract and cannot self-authorize a canonical transition or final completion.
- [CCG-003] Standard and strict external work separates the executor from the
  independent reviewer; an agent cannot independently review its own work.
- [CCG-004] Governed work follows Three-Track Routing in `SKILL.md`. Track 2
  (Direct Change) handles localized internal restoration, low-impact
  non-protected config, typo/comment/formatting, non-contractual docs, and
  existing-behavior tests outside `references/openspec-decision-rule.md` via
  direct root-cause fix, proportional regression tests, and `/autoloop` or
  focused read-only review. Track 3 (Major Gate) covers every scope in
  `references/openspec-decision-rule.md` and follows Four-Hard-Anchor Proposal
  Review -> explicit approval -> Implement -> Verify -> independent read-only
  Review, returning every actionable finding to Fix -> Verify -> Review. Track 2
  never waives required behavioral evidence or applies to cross-CLI external
  execution or protected effects.
- [CCG-005] Completion requires fresh evidence and Review PASS; missing, stale,
  failed, blocked, or unresolved evidence cannot be promoted to completion.
- [CCG-006] Git staging, commit, destructive commands, and push remain subject
  to their explicit user authorization boundaries.
- [CCG-007] A portable core-skill or shared-rule optimization is incomplete
  until every declared required runtime (excluding audited `not-applicable`
  targets) passes synchronization, validation, discovery, parity, and
  independent Final Review.
- [CCG-008] Cross-CLI synchronization excludes credentials, auth and token
  files, sessions, history, logs, caches, model settings, hooks, MCP secrets,
  CLI binaries, and every CLI-native configuration outside the managed block.
- [CCG-009] Capability profiles are stable authority ceilings, not concrete
  model names. Low/Medium ambiguity, security, scope, risk, production, or
  approval changes return `BLOCKED` to the control plane.
- [CCG-010] New governed external Handoffs use schema 6 to bind Review purpose,
  product, contract-local instance, role, profile, independence requirement, and
  result authority. Active schema-4 or schema-5 contracts must drain under their
  frozen validators before deployment; older complete contracts/evidence remain
  immutable history and never authorize a schema-6 transition.
- [CCG-011] Tool/platform, scope/workflow, and business/production authorization
  are independent layers. Platform permission never substitutes for a higher
  gate; only an unchanged scope-bound Confirmation Lease is reusable.
- [CCG-012] Corrections enter a Learning Candidate Pipeline. Candidate capture
  cannot automatically modify a global Skill or bypass OpenSpec, TDD, Review,
  runtime synchronization, or publication approval.
- [CCG-013] Standard/strict High Review inspects actual files and the complete
  diff, traces copy/transform/production wiring and claims to mechanisms, reruns
  critical evidence, and adds an independent adversarial or business-chain probe.
- [CCG-014] Governed state-changing, Git-mutating, or whole-task-completion
  work enters `openspec-superpower-change` through explicit entry triggers and
  1-line Three-Track Gate 0 classification (`Track 1` / `Track 2` / `Track 3`)
  before any workflow method proceeds. Generic create/modify wording alone does
  not activate a sub-skill; user-explicit method wording grants no independent
  workflow, business, Git, or completion authority; inability to classify or load
  the required contract is `BLOCKED`. Ordinary questions and standalone read-only
  advisory review remain in Track 1 with zero ceremony and do not silently
  persist advisory files merely because native defaults request planning or saved
  reports; explicitly requested file persistence returns to Router classification
  before writing.
- [CCG-015] Governed work conditionally resolves affected project language
  before material-choice routing. Corrections and Review findings enter Project
  Learning Closeout; mandatory or explicitly requested project-local promotion
  blocks final completion until durable non-sensitive knowledge and mechanically
  enforceable regression evidence pass verification and Review.
- [CCG-016] Every Review request, recommendation, prompt, or governed assignment
  resolves a non-blank Review purpose and one concrete reviewer product, role,
  capability profile, instance-independence requirement, and result authority.
  Codex, Pi, Antigravity CLI, and Grok CLI are equally eligible as assigned
  executors or independent reviewers; product identity never grants control-plane
  authority. A missing or blank purpose, unresolved “other agent” destination,
  product substitution, self-review, or missing required independent instance is
  fail-closed.
