# Completion, Evidence & Learning Closeout

Read this reference when evaluating slice/task completion, review signoff, or post-correction learning closeout—not as an implementation entry bundle.

## Authority

- **Git, Production & Destructive Redlines**: Never run `git add`, `git commit`, `git reset`, `git clean`, `git push`, **production** writes/migrations, credential/secret operations, publication, or **destructive** commands without **explicit user authority** (for this repository's fixed iteration phrase, see `references/self-evolution-rule.md#iteration-authorization`).
- **Confirmation Lease (`CCG-011`)**: Tool/platform permission, scope/workflow approval, and business/production authorization are independent layers. Only an unchanged scope-bound **Confirmation Lease** (same approved revision, target, scope, and risk) may be reused without duplicate confirmation; scope expansion, new root cause, or protected-boundary changes invalidate it immediately.
- **Canonical Completion Ownership (`CCG-001`)**: Until `S14c` upgrades `CCG v6 → v7`, canonical cross-CLI governed completion authority belongs strictly to the bound `Codex` `control-plane` owner (`CCG-001`). Single-session local Codex runs are that owner; non-Codex single-session runtimes produce verified local delivery evidence and never self-authorize a Codex-governed cross-CLI canonical completion.

## Evidence and Real-Chain Honesty

- **Fresh Verification Required**: Every completion claim requires **fresh verification** command output (exact command, exit code, pass/fail counts, and boundary scope) run after the final edit. Never advance with `FAIL`, `BLOCKED`, stale evidence, empty critical commands, or evidence-free `PASS`.
- **Inline RED-to-GREEN Proof**: Inside an approved `Single Cohesive Batch` or Track 2 bugfix, do not gate every micro-step or emit standalone `red-green.json` files—record concise inline RED→GREEN evidence (failing test name + non-zero exit + 1-line cause before fix, followed by fresh passing command + counts after fix).
- **Anti-Mock Honesty**: A **mock**, compilation check, single-sample probe, or static code reading **never upgrades** to **real-chain** end-to-end or business acceptance. Clearly distinguish *located / edited / locally verified / committed / deployed / business-accepted*.
- **Failure Classification & Two-Failure Stop**:
  - Out-of-scope pre-existing defects (`OUT_OF_SCOPE_PREEXISTING_DEBT`) never enter self-repair; record `BLOCKED` with `blocker_owner: user` and pause until the user authorizes a separate slice or baseline exception.
  - Every in-scope `fix -> verify -> Review` loop stops immediately as `BLOCKED` after **two failures on the same slice** (no third speculative edit in the same round).

## Review and Closure

- Standard, strict, and Major work requires an **independent read-only Review** **`PASS`** (via `/autoloop` or `agy-readonly-review` / distinct reviewer instance); an executor cannot independently review its own work, and standalone reviewer or external batch outputs **cannot self-authorize** canonical completion (subordinate to **`CCG-001`** until `S14c`).
- For Major OpenSpec changes: confirm all `tasks.md` items complete, fresh verification & independent Final Review `PASS`, required runtime sync complete (when portable files changed), then run `openspec archive <change-id>` and `openspec validate --specs --strict`.
- On completion, report concise factual results: changed files, exact verification commands/counts, Review verdict, sync result (if applicable), residual risks, and explicit Git state (never claiming commit/push unless executed under user authorization).

## Learning Enforcement

- **Learning Candidate Pipeline (`CCG-012`)**: Recurring corrections and discovered invariants enter candidate capture scoped strictly to task-local, project-local, or global. Candidate capture never auto-mutates a global Skill or bypasses OpenSpec, TDD, Review, runtime sync, or publication approval. A global skill candidate requires `>= 2` independent reproductions or `1` high-severity security/integrity/false-PASS event just to propose Self-Evolution.
- **Project Learning Closeout (`CCG-015`)**: When a recurring defect (≥2 occurrences), Review correction, or explicit archive/distill request triggers project-local promotion, block final completion until durable non-sensitive enforcement passes verification and Review.
- **Mechanical-First Promotion Hierarchy**: Always prefer deterministic enforcement over adding prose—in strict order:
  1. Single-source-of-truth unification or dead-code removal;
  2. Static validator, schema, lint, or type constraint naming the canonical replacement;
  3. Observable behavior regression test locking the invariant;
  4. Concise durable prose only when layers 1–3 cannot express the constraint.
- Condensing or retiring governed skill/workflow prose remains **Major Self-Evolution** governed by `references/self-evolution-rule.md` (`NON_RETIRABLE_INVARIANTS` and `CCG-*` remain locked).
