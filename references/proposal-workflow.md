# Proposal Workflow (Track 3 · Four Hard Anchors)

Use this workflow whenever Track 3 (OpenSpec) is required. Treat artifact drafting as `proposal-only`—never edit governed or production code before explicit user approval.

## Pre-Alignment & Failure-Path Pre-Mortem

1. Inspect existing `openspec/specs/`, active `openspec/changes/`, and affected code/docs first (avoid asking questions already answered in the repository).
2. If scope, domain terminology, security, compatibility, data lifecycle, production authority, or testable acceptance has material ambiguity, align in plain language first (≤3 concrete questions at once, or clarify alternatives and record accepted decisions in `design.md`). Bounded reversible assumptions are allowed only when explicit in `proposal.md`/`design.md` and outside excluded boundaries.
3. Before finalizing `design.md`, run a brief failure-path pre-mortem on affected boundaries (consumer symmetry, retry/idempotency, pagination/query bounds, rollback/compat).

## Single-Page Four-Hard-Anchor Contract

Pick a short verb-led `change-id` under `openspec/changes/<change-id>/` and create:

- `proposal.md`: Why, What Changes, Impact, Approval Status (`change-id`, strict validation status, approval checklist).
- `design.md` containing the **Four Hard Anchors** (serving directly as the executable Plan—no duplicate Superpowers plan or standalone Preflight JSON required):
  1. **Allowed & Forbidden File Scope**: exact editable files and explicit hard non-goals;
  2. **Target Interfaces & Code Facts**: exact `path:line` evidence, contract/invariant anchors, and data/migration rules;
  3. **Cohesive Execution Batch**: default to a `Single Cohesive Batch` (split only for genuine multi-slice dependencies);
  4. **Exact Verification Commands & Pass/Fail Assertions**: exact runnable commands, counts, and rollback path.
- `tasks.md`: ordered checklist covering proposal review, implementation batch, verification, independent review, sync (if portable), and archive.
- `specs/<capability>/spec.md`: strict `ADDED` / `MODIFIED` / `REMOVED` delta requirements.

## Validation, Review & Approval Stop

1. Run `openspec validate <change-id> --strict` (note: `scripts/autoloop_ctl.py match` natively discovers active `openspec/changes/<change-id>/` contracts alongside `docs/req/*.md`).
2. For Major governance, architecture, or high-risk contracts, run an independent read-only Proposal Review (satisfying `CCG-004` Preflight Review) and resolve blocking findings before presenting for approval.
3. Present the concise proposal summary and exact `change-id`, then **stop** until the user explicitly approves that scoped contract (e.g. `已批准 <change-id>`).
