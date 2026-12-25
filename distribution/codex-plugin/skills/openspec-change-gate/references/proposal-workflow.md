# Proposal Workflow (Track 3 · Four Hard Anchors)

Use this workflow whenever Track 3 (OpenSpec) is required (**Anchor-at-Ends, Free-in-Middle**: lock the problem boundary and acceptance oracle upfront, leave internal implementation tactics unscripted). Treat artifact drafting as `proposal-only`—never edit governed or production code before explicit user approval.

## Pre-Alignment & Failure-Path Pre-Mortem

1. Inspect existing `openspec/specs/`, active `openspec/changes/`, and affected code/docs first (avoid asking questions already answered in the repository).
2. Restate the real goal, boundary constraints, and success oracle in plain language first. Ask at most **≤3 concrete questions** only for material ambiguity affecting business semantics, contracts, compatibility, security, data lifecycle, or production authority—always attach a recommended default, and never force A/B/C trivia choices on routine implementation tactics. Bounded reversible assumptions are allowed only when explicit in `proposal.md`/`design.md` and outside excluded boundaries.
3. Before finalizing `design.md`, run a failure-path pre-mortem on affected boundaries (consumer symmetry, retry/idempotency, pagination/query bounds, rollback/compat). When state transitions, concurrency, retries, timeouts, or durable writes are touched, sketch a compact state flow with **2–3 `path:line`-anchored failure/race counterexamples**; when architectural or performance trade-offs cannot be settled on paper, compare runnable isolated prototypes before locking the contract.

## Single-Page Four-Hard-Anchor Contract

Pick a short verb-led `change-id` under `openspec/changes/<change-id>/` (or an external workbench `specs/<change-id>/` directory when the target repository forbids in-repo process docs) and create:

- `proposal.md`: Why, What Changes, Impact, Approval Status (`change-id`, strict validation status, approval checklist).
- `design.md` containing the **Four Hard Anchors** (serving directly as the executable Plan—no duplicate Superpowers plan or standalone Preflight JSON required):
  1. **Allowed & Forbidden File Scope**: exact editable files and explicit hard non-goals;
  2. **Target Interfaces & Code Facts**: exact `path:line` evidence, contract/invariant anchors, **affected upstream/downstream consumer symmetry inventory**, and data/migration rules;
  3. **Cohesive Execution Batch & Vertical Small-MR Split**: default to a `Single Cohesive Batch`; whenever a requirement stacks orthogonal sub-capabilities or spans many modules, propose independently mergeable vertical small-MR slices upfront (e.g., shared contract & entrypoints first, then concurrency/advanced state machines) and confirm the active slice before coding. When multi-slice dependencies require splitting, run lightweight `fast` alignment checks at milestone boundaries and reserve full dual `pre-mr` review for final signoff;
  4. **Exact Verification Commands & Three-Stage Assertions**: exact runnable commands, counts, and rollback path, structured along `Seam & Baseline Conservation check → Parameterized Adversarial Unit Tests (invoked through real outer entrypoints, no stripped-wrapper false greens) → Real-Chain / Dataset Integration` (dataset/live integration validates happy-path realism and does not substitute for boundary adversarial tests).
- `tasks.md`: ordered checklist covering proposal review, implementation batch, verification, independent review, sync (if portable), and archive.
- `specs/<capability>/spec.md`: strict `ADDED` / `MODIFIED` / `REMOVED` delta requirements (when in-repo `openspec/` is active).

## Validation, Review & Approval Stop

1. Run `openspec validate <change-id> --strict` (note: `scripts/autoloop_ctl.py match` natively discovers active `openspec/changes/<change-id>/` contracts alongside `docs/req/*.md`).
2. For Major governance, architecture, or high-risk contracts, run an independent read-only Proposal Review (satisfying `CCG-004` Preflight Review) using a **Heterogeneous Proposal Sandwich**: draft the Four Hard Anchors from an architecture-first perspective, send to an independent detail/constraint-oriented reviewer (preferring a distinct model family when available) to hunt missing constraints and concrete `path:line` failure/race counterexamples, then consolidate back in the drafting session while rejecting defensive bloat—and resolve blocking findings before presenting for approval.
3. Present the concise proposal summary and exact `change-id`, then **stop** until the user explicitly approves that scoped contract (e.g. `已批准 <change-id>`).
