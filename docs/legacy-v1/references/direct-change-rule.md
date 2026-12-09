# Direct Change Rule (`CCG-004` Compatibility Bridge)

> Temporary `CCG v6` compatibility stub retained through `S14b` (retired in `S14c` upon `CCG v7`). Normative routing lives in `SKILL.md` (Track 2) and `references/openspec-decision-rule.md`.

Compact local Direct Change applies strictly to localized, reversible changes outside every protected boundary in `references/openspec-decision-rule.md` (`## OpenSpec Required`):

- localized internal bug fixes restoring intended behavior (with root-cause evidence, failing-then-passing regression test, and scope bounded by local diff);
- low-impact non-protected config tweaks, typo/comment/formatting edits, non-contractual docs, and tests for already-defined behavior;
- approved public/user/operator-visible restoration only when an existing spec/contract explicitly covers the behavior and its exact path is recorded in Gate 0.

## Execution & Escalation

1. Classify Track 2 in one line (Gate 0), apply the root-cause edit, and run proportional verification + regression tests (or `/autoloop` via `references/autoloop-req-acceptance.md`).
2. Inline readiness, fresh verification, and focused review suffice for compact local changes—no standalone Plan, Preflight JSON, or 12-part form is required.
3. Stop and escalate to Track 3 (OpenSpec) or explicit approval immediately if scope widens, a protected boundary is touched, external multi-agent handoff is requested, or the same slice fails twice.
4. Whole-task completion and fresh-evidence / Review PASS rules remain governed by `references/completion-and-evidence.md`.
