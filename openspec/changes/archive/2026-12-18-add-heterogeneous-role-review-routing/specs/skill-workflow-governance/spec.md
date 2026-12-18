## ADDED Requirements

### Requirement: Optional role-level heterogeneous model routing and deduplicated fallback for pre-mr reviews

`scripts/autoloop_ctl.py` SHALL load optional flat string keys
`pre_mr_reviewer_a` and `pre_mr_reviewer_b` from `models.json` alongside the
existing `pre_mr`, `pre_mr_reviewer`, and `pre_mr_arbiter` keys while keeping
`pre_mr` as a string for full backward compatibility.

When `--model` is omitted on `autoloop_ctl.py run --review-profile pre-mr`:
- `reviewer_a` SHALL resolve in strict precedence `pre_mr_reviewer_a -> pre_mr_reviewer -> pre_mr`;
- `reviewer_b` SHALL resolve in strict precedence `pre_mr_reviewer_b -> pre_mr_reviewer -> pre_mr`;
- `arbiter` SHALL resolve in strict precedence `pre_mr_arbiter -> pre_mr`;
- `pre_mr_mode=single` SHALL use `pre_mr`.

When `--model` is explicitly provided, it SHALL override all roles
(`reviewer_a`, `reviewer_b`, `arbiter`, and `single`) uniformly and keep
`model_explicit=true`. The emitted batch payload SHALL include
`pre_mr_reviewer_a_pi_cmd` and `pre_mr_reviewer_b_pi_cmd` while retaining
`pre_mr_reviewer_pi_cmd` and `pre_mr_arbiter_pi_cmd`.

`scripts/gov_runner.py` SHALL dispatch `reviewer_a`, `reviewer_b`, and
`arbiter` (and their `_supplement_` turns via `role_root`) using their
respective base commands. On transient model errors matching
`MODEL_FALLBACK_ERR_RE` when `model_explicit` is false and `GUARD_DENY_ERR_RE`
does not match, `_invoke_role()` SHALL evaluate a deduplicated fallback
candidate chain `[fallback_pi_cmd, effective_pi_cmd]` excluding any command
whose `--model` matches the current `base_cmd`, performing at most one fallback
attempt per invocation and caching the post-fallback command in
`role_effective_base[role_root]`.

`scripts/gov_runner.py` SHALL record per-role model telemetry in
`receipt.json` under `pre_mr_execution["role_models"]` containing `configured`,
`effective`, and `fallback_used` for each executed `role_root` in dual mode
(pinning `configured` to the first turn's default base and accumulating
`fallback_used` via logical OR across supplement turns so a clean supplement
turn never resets a prior `true` to `false`), and under `{"single": ...}` when
executing `pre_mr_mode=single`.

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

### Requirement: Portable heterogeneous proposal sandwich, coding effort restraint, and multi-slice milestone alignment guidance

`references/proposal-workflow.md` SHALL document:
1. **Heterogeneous Proposal Sandwich** for Track 3 Proposal Review: architecture-first drafting of the Four Hard Anchors, independent read-only review biased toward constraint completeness and concrete failure/race counterexamples (preferring a distinct detail-oriented model family when available), and author consolidation that rejects defensive bloat;
2. **Multi-Slice Milestone Alignment**: when genuine dependencies require splitting a change across multiple slices rather than a `Single Cohesive Batch`, run a lightweight contract-alignment check at each milestone boundary before running the full dual `pre-mr` review at final convergence.

`references/autoloop-req-acceptance.md` SHALL document coding reasoning-tier discipline (preferring restrained tiers for spec-bounded edits while reserving highest reasoning tiers for complex architecture, root-cause diagnosis, and final arbitration) and the optional `pre_mr_reviewer_a`, `pre_mr_reviewer_b`, and `pre_mr_arbiter` model routing keys without adding a 9th file to `references/` or weakening any existing `INVARIANT_ANCHORS`.

#### Scenario: Portable references remain within v2 anti-bloat budgets and preserve all invariant anchors

- **WHEN** the guidance additions are applied to `references/proposal-workflow.md` and `references/autoloop-req-acceptance.md`
- **THEN** `references/` SHALL retain exactly `8` Markdown files totaling at most `1,000` lines, `SKILL.md` SHALL remain unchanged, and `scripts/validate_core_gates.py` SHALL pass all 12 `INVARIANT_ANCHORS` checks
