# Change: Add Heterogeneous Role-Level Pre-MR Review Routing and Cross-Model Workflow Discipline

Author: elvis. Revision: draft-v1 (incorporating independent read-only Plan Review fixes P1-1..P1-4 and targeted rulings 1..5). Status: approved (`已批准 add-heterogeneous-role-review-routing`, 2026-12-18).

## Why

1. **Same-family blind spot & all-or-nothing quota dilemma in dual `pre-mr` review (`scripts/autoloop_ctl.py:1111-1120`, `scripts/gov_runner.py:1431-1432,1476`)**:
   `scripts/pre_mr_review.py` already splits blind review into two orthogonal axes (`reviewer_a` for Spec/Standards/Contracts and `reviewer_b` for Runtime/State/Concurrency/Counterfactuals) plus an adversarial `arbiter`. However, `autoloop_ctl.py` and `gov_runner.py` currently expose only one shared `pre_mr_reviewer` key for both `reviewer_a` and `reviewer_b`. Operators are forced into an all-or-nothing trade-off: either run all 3 roles on one model family (retaining same-family blind spots and high latency) or run all 3 roles on a scarce heterogeneous model (3x quota consumption).
2. **Same-model fallback deadlock and supplement telemetry drift (`scripts/gov_runner.py:1475-1519,1566-1582`)**:
   When a dual role's configured model equals `fallback`, the single-hop check (`raw_fb_base != base_cmd`) skips fallback completely instead of trying the base `pre_mr` model as a secondary cross-family fallback. Additionally, `receipt.json` does not persist per-role `configured`/`effective`/`fallback_used` telemetry across dual roles and `pre_mr_mode=single`, nor accumulate `fallback_used` across supplement turns without clobbering.
3. **Missing portable guidance for heterogeneous Proposal Review sandwich, coding effort restraint, and multi-slice milestone alignment (`references/proposal-workflow.md:19,27`, `references/autoloop-req-acceptance.md:56-71`)**:
   Track 3 requires an independent read-only Proposal Review, and Track 2/3 run `/autoloop`, but neither portable reference codifies role separation during proposal drafting vs adversarial constraint review, coding reasoning-tier restraint, or lightweight per-slice contract alignment before final `pre-mr`.

## What Changes

- **Optional per-role model routing keys (`scripts/autoloop_ctl.py`)**:
  - `load_models_config()` additionally loads optional flat string keys `pre_mr_reviewer_a` and `pre_mr_reviewer_b` alongside existing `pre_mr_reviewer` and `pre_mr_arbiter`, preserving `pre_mr` as a string for full backward compatibility.
  - Precedence when `--model` is omitted: `reviewer_a` resolves `pre_mr_reviewer_a -> pre_mr_reviewer -> pre_mr`; `reviewer_b` resolves `pre_mr_reviewer_b -> pre_mr_reviewer -> pre_mr`; `arbiter` resolves `pre_mr_arbiter -> pre_mr`.
  - When explicit `--model` is passed, it overrides all roles (`reviewer_a`, `reviewer_b`, `arbiter`, and `single`) and keeps `model_explicit=true`.
  - Batch payloads emit `pre_mr_reviewer_a_pi_cmd` and `pre_mr_reviewer_b_pi_cmd` while retaining `pre_mr_reviewer_pi_cmd` and `pre_mr_arbiter_pi_cmd` for mixed-version backward compatibility.
- **Per-role dispatch, deduplicated cross-family fallback chain, and cumulative telemetry (`scripts/gov_runner.py`)**:
  - `_invoke_role()` dispatches `reviewer_a`, `reviewer_b`, and `arbiter` to their respective base commands keyed by `role_root`.
  - Transient model fallback (when `not model_explicit`, matching `MODEL_FALLBACK_ERR_RE`, and never matching `GUARD_DENY_ERR_RE`) evaluates a deduplicated candidate chain `[fallback_pi_cmd, effective_pi_cmd]` filtering out models equal to the current `base_cmd`, performing at most 1 fallback attempt per invocation and caching the effective post-fallback command in `role_effective_base[role_root]` for any subsequent supplement turn.
  - `pre_mr_execution["role_models"]` records `{configured, effective, fallback_used}` per `role_root` in dual mode (with `configured` pinned to the first turn's default base and `fallback_used` accumulated via logical OR across supplement turns) and `{"single": {configured, effective, fallback_used}}` in `pre_mr_mode=single`.
- **Portable workflow refinements (`references/proposal-workflow.md`, `references/autoloop-req-acceptance.md`)**:
  - `references/proposal-workflow.md`: add concise guidance for **Heterogeneous Proposal Sandwich** (architecture-first draft -> heterogeneous detail/constraint critic -> author consolidation without defensive bloat) and **Multi-Slice Milestone Alignment** (lightweight contract check per slice, full dual `pre-mr` at final convergence).
  - `references/autoloop-req-acceptance.md`: add concise guidance on coding reasoning-tier discipline (avoiding unnecessary max-tier over-engineering on spec-bounded edits) and document optional `pre_mr_reviewer_a`/`pre_mr_reviewer_b`/`pre_mr_arbiter` routing and fallback semantics while keeping all `INVARIANT_ANCHORS` intact.
- **Explicit decoupling of live default configuration**:
  - This OpenSpec contract locks capabilities, fallback/telemetry invariants, and portable docs only; changing any operator's live `models.json` default remains strictly gated by offline empirical benchmarks and SIM records outside this spec.

## Impact

- **Affected specs**: `skill-workflow-governance` (`ADDED` requirements only; zero existing requirements weakened or retired).
- **Affected repository files**:
  - `scripts/autoloop_ctl.py`
  - `scripts/gov_runner.py`
  - `references/proposal-workflow.md`
  - `references/autoloop-req-acceptance.md`
  - `tests/test_autoloop_intent_scope_gates.py`, `tests/test_pre_mr_review.py`
  - Generated distributions (`distribution/codex-plugin/**`, `distribution/skillsmp/**`) rebuilt via existing build scripts.
  - Governance closeout logs (`docs/iteration/{BACKLOG,CURRENT,LOG}.md`, `CHANGELOG.md`).
- **Strictly unchanged**: `SKILL.md`, `Non-Negotiables`, trigger scope, Three-Track routing, `references/openspec-decision-rule.md`, `references/completion-and-evidence.md`, `references/shared-global-governance.md`, `references/self-evolution-rule.md`, and the 8-file / 1,000-line `references/*.md` ceiling.
- **Coordinated local host updates (documented in `design.md`, decoupled from open-source repo)**: AGY Harness (`check_harness.py`, `review_bench.py`, `test_harness_v2.py`, `skills/autoloop/SKILL.md`, `docs/rules-reference.md`, `docs/SIM.md`) and `Review Model Router` plugin (`bin/server.py`, `scripts/build-ui.mjs`, `ui/src/app.ts`, `ui/app.html`, `test/test_server.py`), never touching `~/.gemini/GEMINI.md`, `harness-guard.py`, or `agy-readonly-review`.

## Approval Status

- `change-id`: `add-heterogeneous-role-review-routing`
- Validation status: `PASS` (`openspec validate add-heterogeneous-role-review-routing --strict`)
- Approval checklist:
  - [x] External Review findings (`P1-1..P1-4`, rulings `1..5`) confirmed closed
  - [x] Explicit user approval received (`已批准 add-heterogeneous-role-review-routing`)
