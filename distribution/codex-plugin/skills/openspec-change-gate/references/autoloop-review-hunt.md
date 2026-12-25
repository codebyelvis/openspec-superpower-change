# Conditional Read-Only Hunt Reference (`pre-mr` & Risk-Escalated `fast`)

Author: elvis

Use this reference in `pre-mr` read-only reviews and in `fast` reviews escalated by high-risk business paths. Keep strict Scope Lock, Repository Fact-Source grounding, Post-Fix Counterfactual Closure, and Anti-Bloat discipline:

1. **Changed-Hunk Attribution & Target Counterfactual**: Every blocking finding (`P0`/`P1`/`P2`) MUST anchor to an exact `path:line` modified in `git.branch_diff.patch` or `git.working_diff.patch`, and prove a concrete failure path that did not exist on the target baseline before this change (or was materially widened/reintroduced by it).
2. **Repository Fact-Source Grounding (Anti-Anchoring)**: Treat the requirement summary, commit message, and author fix claims as **untrusted intent context**, never as proof of correctness. Before freezing findings, inspect applicable `AGENTS.md` files and relevant `docs/` invariant, contract, planning, or rule documents discovered for the touched modules.
3. **Conditional Activation (`hunt: n/a`) & Anti-Bloat**: Evaluate each lens below **only** when the diff actually touches that mechanism. Record `hunt: n/a` for untouched lenses. Never fail a change for speculative "missing defensive guards" without a real in-repo caller or reachable runtime trigger, never emit naming/formatting/style nitpicks, and never report untouched pre-existing target-branch bugs.
4. **Post-Fix Counterfactual Closure**: Proving one counterexample is not closure. Before freezing any finding or approving a fix, assume the direct patch is already applied and test adjacent state combinations:
   - durable side effect exists, but ack/checkpoint/response was lost before retry;
   - mixed-version rolling deployment retries in both directions (old->new and new->old), plus follow-up reads consuming reused records;
   - full overwrite vs partial in-place refresh vs exact versioned snapshot available;
   - soft truncation / `LIMIT` boundaries separating multi-record or tie-key groups consumed by downstream steps;
   - sibling operations in the same request/plan projecting the same canonical entity from inconsistent sources.
5. **Practical Likelihood & Cost-Benefit Triage (`risk_triage`)**: Treat review output as a prioritized risk inventory, not an incentive to pile on redundant defensive code until zero findings remain:
   - Classify each confirmed finding by `introduced_by_mr` (`new` | `existing_new_path` | `incomplete_fix`), `likelihood` (`high` | `medium` | `low` | `very_low`), and `recommended_action` (`fix_now` | `confirm_product` | `defer_with_note` | `accept_as_is`);
   - Reserve blocking `FAIL` for `P0`/`P1` defects and `high`/`medium`-likelihood MR-introduced `P2` defects (or product-rule conflicts needing explicit human confirmation);
   - When a `P2` edge case only triggers under extreme multi-fault coincidences, rare concurrency races, or non-standard deployment customizations where patching would add disproportionate complexity or cross unrelated contracts, classify it honestly as `low`/`very_low` + `defer_with_note`/`accept_as_is` so it is documented in the risk inventory without blocking `PASS` or causing endless patch-on-patch loops;
   - **Anti-Over-Refutation on Dual-Path Divergence & Feature-Flagged Contracts**: never dismiss a verified dual-path divergence (for example, a new snapshot/cache/fast-path omitting eligibility checks, metric calculation, or degraded-status reporting still performed by the sibling live path) or a `confirm_product` contract conflict merely because a feature flag currently defaults to `false`, a single current UI consumer does not yet render that field, or a newly added unit test asserts the divergent output; unless an authoritative repository spec explicitly waives parity for that branch, retain it as `incorporated` (`confirm_product` or `fix_now`) instead of `rejected`.

## Five Conditional Hunt Lenses

1. **Consumer Symmetry (`consumer_symmetry`)**
   - **Activate when**: Diff adds, removes, relaxes, or renames an enum value, schema constraint (`minItems`, nullable, field type), status/error code, event payload, shared configuration flag, or canonical entity projection shared across steps.
   - **Check**:
     - Search `{CWD}` (using pre-indexed consumer references when available) for all implementations, producers, serializers, validators, UI/API consumers, and contract tests of that symbol so no sibling path or downstream consumer is left out of sync.
     - When multiple steps in one execution plan project the same canonical entity ID, verify they resolve consistent names, keys, and versions rather than diverging across stale snapshots and live tables;
     - **Single-Source Authority (No Secondary Re-Implementations)**: never introduce a parallel fast-path or simplified secondary parser/scanner/filter in downstream formatting or presentation layers without measured bottleneck evidence—emit structured span/state metadata from the single upstream authority, never infer business state from rounded or truncated display values, and assert exact equivalence across parallel views/sibling protocols in the same test.

2. **Durable Side-Effect & Re-Entry Safety (`durable_safety`)**
   - **Activate when**: Diff performs database writes, external HTTP/RPC calls, file/checkpoint persistence, queue publishing, skip-write/empty-result branches, or state-machine transitions.
   - **Check**:
     - Crash/failure after an external or durable side effect succeeds but before local row, ack, or checkpoint is recorded -> retry/recovery must not duplicate side effects or corrupt state;
     - Failure after durable commit but before response/watermark advancement -> re-entry must converge idempotently (unique key or conditional `WHERE status = ...` CAS guard);
     - First execution vs retry/recovery must not mix temporary and persistent identities;
     - When a branch skips persistence on empty results while non-empty results persist under a per-turn/per-request unique key, verify empty-then-non-empty, non-empty-then-empty, concurrent execution, and retries against previously persisted empty records cannot produce contradictory terminal outcomes or false conflicts;
     - **Lock & Resource Ownership Across Waits**: synchronous DB row locks (`SELECT ... FOR UPDATE`) or exclusive resource handles must never span suspended waits (`await`) or cross-task scheduling between lock acquisition and `commit()`/`rollback()`, and generators/iterators must release underlying handles or decoders before yielding across asynchronous waits.

3. **Pagination, Query & Bounded-Payload Liveness (`liveness_bounds`)**
   - **Activate when**: Diff writes or alters SQL joins, `IN (...)` batches, `LIMIT`/cursor/offset pagination, per-entity soft caps, queue polling, or size-bounded context/snapshot builders.
   - **Check**:
     - Never apply `LIMIT` first and filter `pending` / `deferred` / `invalid` items only in memory when skipped items can starve subsequent eligible records; filter in the query predicate or advance the cursor;
     - Paginated/cursor `ORDER BY` on non-unique columns (timestamp, score, priority) must include a unique tie-breaker key (e.g., `, id ASC`) to prevent skipped or duplicated rows;
     - `LEFT JOIN` predicates must filter the intended alias without turning unmapped optional rows into whole-batch failures, and dynamic `IN` lists with large upper bounds must be chunked;
     - When a per-entity soft cap truncates records before returning, verify downstream steps that depend on completeness, uniqueness, or ambiguity detection inspect pre-truncation evidence;
     - Size-bounded payloads must reserve mandatory base facts before filling optional display fields;
     - **Partial-Failure Sole-Survivor & Downstream Shortcut Audit**: for batch or multi-step pipelines with partial failure or empty-chunk degradation, verify sole-survivor edge cases (only first, only middle, or only last item succeeds); whenever upstream filtering/skipping is added, re-audit downstream `len(x) <= 1` or shortcut early-return branches so a sole surviving non-first item never drops offsets, labels, or state markers.

4. **Target Baseline Counterfactual & Repair Closure (`target_counterfactual`)**
   - **Activate when**: Diff adds conditional branches, fallback paths, or bugfixes.
   - **Check**:
     - **Baseline Four Conservations**: whenever replacing, narrowing, or bypassing a target-baseline traversal, extraction, filter, routing, or fallback path, verify: (1) *scope/visibility does not silently widen* (positive and negative controls); (2) *source cardinality stays exact* (overlapping inputs emit each source item once without dropping legitimate duplicates); (3) *unchanged-domain preservation*—preserve exact observable behavior for every input domain not intentionally altered by the requirement, and construct positive and negative controls for each newly added filter, routing, exclusion, or fallback branch; (4) *fallback/out-of-branch parity*—inputs outside the new branch and degraded/fallback intersections preserve exact target-branch ordering, return values, nullability, and exception behavior (no silent exception swallowing);
     - **Seam Verification & No Stripped-Wrapper False Greens**: before adopting new or altered third-party/low-level API parameters, verify default scope, clipping, and exception contracts via source inspection or a minimal boundary probe; regression tests must cover primary plus adjacent retry/recovery/boundary cases through real outer entrypoints with full context rather than stripping arguments (`request=None`/`deadline=None`) to force false greens.

5. **External & Exception Diagnosability (`diagnosability_context`)**
   - **Activate when**: Diff adds or alters external I/O calls (HTTP/RPC/DB/MQ/CLI), transaction startup wrappers, or `catch`/`except` error-handling blocks.
   - **Check**:
     - Error paths must not silently swallow root-cause exceptions or misclassify permanent configuration/feature-unsupported errors as transient connectivity failures;
     - Log external/state failures with an available in-scope business identifier or error status/code needed for production triage;
     - Logs and error payloads must never output raw credentials, tokens, secrets, or connection passwords.

## Extended Pre-MR Invariant Lenses

6. **Rolling Upgrade Bidirectional Compatibility (`rolling_upgrade_compat`)**
   - **Activate when**: Diff adds, removes, or alters persisted snapshot/payload fields, idempotency hash inputs, pagination lineage fields, or serialized metadata shared across mixed-version instances.
   - **Check**:
     - **Old -> New**: Record persisted by target-branch instance, response lost, retried on HEAD instance -> must idempotently reuse the existing ID AND subsequent turns consuming that reused ID must still resolve all required metadata;
     - **New -> Old**: Record persisted by HEAD instance, response lost, retried on target-branch instance -> new persisted fields must not break the target instance's idempotency comparison and cause spurious conflicts during rolling deployment.

7. **Versioned Snapshot & Partition Lifecycle Isolation (`snapshot_lifecycle_isolation`)**
   - **Activate when**: Diff reads versioned snapshots, watermarked tables, release bundles, or date/batch-partitioned datasets.
   - **Check**:
     - **Generation proof**: When an issued partition/snapshot is overwritten or absent, fallback logic must never import relationships newly established in a later generation into an older issued plan; fail closed when generation proof is unavailable;
     - **Partial refresh / mixed freshness**: Verify per-key behavior when only a subset of keys moves past the issued watermark while sibling keys remain in the exact partition;
     - **Per-record vs aggregate timestamps**: Never substitute an aggregate partition/table max timestamp from unrelated rows as a specific record's verified freshness time; mark freshness incomplete when per-record timestamps are unavailable;
     - **Normalization parity**: Key and label comparisons between published artifacts and live queries must apply identical normalization (such as whitespace trimming).

8. **Resource, Query & Probe Budget Accounting (`resource_budget_accounting`)**
   - **Activate when**: Diff adds database/RPC queries, existence probes, chunked batch loops, or enforces plan-level statement/memory budgets.
   - **Check**:
     - Every physical statement executed—including pre-check/existence probes and chunked data queries—must be accounted for in the plan's budget BEFORE execution begins;
     - Insufficient remaining budget must reject with zero reads, failed probes must not refund consumed budget, and a mid-batch overflow/failure must never publish partial facts;
     - **Single Total Time-Budget Authority**: enforce one total time-budget authority for the business operation; nested transport or resource guards may apply local caps only by inheriting the remaining budget with explicit cancellation and cleanup ownership.
