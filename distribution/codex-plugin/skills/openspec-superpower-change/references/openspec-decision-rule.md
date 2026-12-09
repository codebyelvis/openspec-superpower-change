# OpenSpec Decision Rule

Use this reference to decide Track 3 (OpenSpec Major Gate) vs Track 2 (Direct Change).

## OpenSpec Required

Create or update an OpenSpec change (Track 3) whenever the request involves:

- **new functionality**;
- architecture or pattern changes;
- behavior-changing performance work;
- **security** or permission model changes;
- migrations with user-visible or operator-visible impact;
- public behavior changes;
- **API** / **schema** changes;
- data lifecycle changes;
- deployment, recovery, or operator-visible behavior changes;
- broad refactors altering system boundaries or lifecycle;
- **skill workflow** governance changes (triggers, routing, required artifacts, transitions, evidence, or completion rules);
- agent runtime control flow, tool exposure, cache strategy, request routing, skill routing, or workflow lifecycle changes.

"Small", reversible, or low-risk does not waive any protected boundary above.
`CONTEXT.md` or ad-hoc plans never replace OpenSpec artifacts.

## Direct Change Exception (Track 2)

Skip OpenSpec only for:

- localized internal bug fixes restoring intended behavior (with a failing-then-passing regression test, no external API/schema/permission/lifecycle change, and scope bounded by the local diff);
- public/user/operator-visible restoration ONLY when an approved existing spec or project-authoritative contract explicitly covers the behavior, its exact path is recorded in Gate 0, and the fix narrowly restores that contract with zero schema, compatibility, or lifecycle change;
- low-impact config tweaks without user-visible, operator-visible, security, deployment, recovery, or performance-semantics impact;
- comments, formatting, or typo fixes;
- non-contractual docs updates;
- tests for already-defined behavior.

When uncertain and a protected boundary above may be affected, choose Track 3 (OpenSpec).

## Global Personal Skill Self-Evolution

For personal runtime skill edits outside an OpenSpec-managed source repo, short-circuit only unrelated business-project OpenSpec recursion; retain user approval, backup, validation, forward-test, and rollback. When changing a skill source inside its OpenSpec-managed repository (`openspec-superpower-change`), Major changes require OpenSpec approval.
