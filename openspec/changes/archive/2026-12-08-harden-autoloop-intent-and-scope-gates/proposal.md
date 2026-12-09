# Change: Harden Autoloop Intent Provenance, Optional Path Allowlist, and Data-Access Escalation

Author: elvis. Revision: draft-v4 (user-approved scope extension: AGY Harness 2.0 decoupling, models.json single-source convergence, mechanical scope-lock & real-chain gates). Status: approved (`已批准 harden-autoloop-intent-and-scope-gates`, extended 2026-12-08).

## Why

An advisory research review (Addy Osmani, "Critical thinking when agents do the
work", plus the linked agent-skills harness talk) was cross-checked by an
independent read-only reviewer (`agy-readonly-review --effort high`, verdict
`FAIL` on the first research draft) against the actual runtime sources. Four
concrete false-PASS / blind-spot paths in the daily `/autoloop` loop were
confirmed on `origin/main` `ee311c2`:

1. **Self-written exam, self-graded (`scripts/autoloop_ctl.py:240-269`, `:608-635`)**:
   on `DISTILL_FROM_CURRENT_SESSION`, the same executing agent writes
   `## 需求与边界`, `verify_cmd`, and `## 验收标准` through `init-req`. The
   independent reviewer prompt then treats that document as items 1–2 of the
   authoritative acceptance basis. Agent-filled defaults are indistinguishable
   from the user's literal constraints, and a `verify_cmd` that runs at least
   one mock-only unit test passes the zero-test veto
   (`scripts/gov_runner.py:602-603`). The reviewer can therefore PASS a
   narrowed requirement and `run` stamps `status: passed` (`autoloop_ctl.py:707-708`).
2. **No file-scope boundary in the highest-frequency loop**: Briefs and
   `HANDOFF.md` carry allowed/forbidden file lists, but `templates/req-template.md`
   and `evaluate_deterministic_vetoes()` (`gov_runner.py:579-670`) have no
   allowlist. `/autoloop` is exempt from the 40-action pause and runs up to two
   auto-repair rounds, so collateral edits outside the intended slice are never
   deterministically rejected.
3. **Data-access code misses fast-mode escalation (`gov_runner.py:83-88`, `:169-191`)**:
   only `.sql` files and `migration/changelog/auth/security/permission` paths
   escalate `fast` reviews to `-high` with the hunt checklist. MyBatis
   `*Mapper.xml`, DAO/Repository classes, and data connectors — where pagination,
   `LIMIT`, joins, and identity merging actually live — stay on the lightweight
   prompt.
4. **Post-green auto-simplification is an unstated risk**: the referenced harness
   ends with an automatic simplify/refactor pass. Adopting it after a green
   `/autoloop` would enlarge the diff after evidence was captured and break
   multi-window file ownership; the current workflow does not forbid it.

The research draft's other proposals (new delivery slots, prose
anti-rationalization tables in `autoloop-review-hunt.md`, new trigger phrases,
weekly no-agent drills) were rejected by the same Review as duplicative or
zero-effect; this change keeps only mechanically enforceable fixes.

## What Changes

- **Intent provenance split**: `autoloop_ctl.py init-req` gains optional
  `--user-constraints` and `--assumptions`. When supplied, `## 需求与边界` renders
  `### 用户原话硬约束` and `### Agent 提炼默认假设` subsections.
  `parse_req_markdown()` returns `agent_assumptions`; `run` echoes it in its JSON
  result so the PASS summary surfaces agent-made decisions. The distill branch in
  `references/autoloop-req-acceptance.md` requires both arguments.
- **Reviewer prompt hardening (both `fast` and `pre-mr`)**: agent assumptions are
  non-authoritative; an assumption contradicting a user constraint is `FAIL`;
  acceptance that explicitly requires a real data source / end-to-end / device
  chain while the verify evidence shows only mock or local unit coverage is
  `FAIL`; otherwise a one-line `验证未覆盖：` note is recorded without failing.
- **Optional `allowed_paths` deterministic veto**: requirement frontmatter may
  declare `allowed_paths` as a single-line JSON array of repository-relative
  path globs (`init-req --allowed-path`, repeatable). Glob semantics are
  path-aware (`*`/`?` stay inside one segment, `**` spans zero or more
  segments, trailing `/` means `/**`), implemented with stdlib `re` rather than
  `fnmatch`. `run` validates the raw frontmatter value once at entry (any
  present-but-invalid value, including multi-line YAML lists or quoted strings,
  → `BLOCKED`, no dispatch) and forwards it in the batch payload.
  `gov_runner.py` rejects any changed path outside the allowlist before
  launching the reviewer, with `failure_kind: scope_violation`, and fails closed
  when an allowlist is set but no changed-file manifest exists. Absent key or
  empty array keeps current behavior.
- **Rename-source preservation and untracked base alignment**: `capture_git_snapshot()` keeps the source path
  of committed renames/copies in `git.changed_files.txt` when a later
  working-tree entry overwrites the destination key, and lists untracked files
  from the Git top-level so subdirectory `--cwd` runs neither drop sibling
  untracked files nor mis-base paths, closing manifest gaps that affect both the
  allowlist and existing escalation.
- **Data-access escalation**: the existing fast-mode escalation Requirement is
  modified to additionally match path segments `mapper(s)`, `dao(s)`,
  `repository`/`repositories`, `connector(s)`, and filename stems ending in
  `mapper`, `dao`, `repository`, `connector` (after stripping an optional `impl`
  suffix, covering `*Mapper.xml`, `*DaoImpl.java`, `*RepositoryImpl.java`),
  preserving existing test/doc exclusions.
- **Post-green rule**: `references/autoloop-req-acceptance.md` forbids an automatic
  simplification/refactor pass after `PASS`; simplification is a new
  user-requested slice with a fresh `run`.
- **Mechanical `allowed_paths` tamper lock (closes residual risk 1)**:
  `autoloop_ctl.py` persists an out-of-workspace scope lock under
  `STATE_ROOT/scope-locks/<hash>.json` on `init-req` (and trust-on-first-use on
  first `run` for hand-written requirements). Any widening or deletion of
  `allowed_paths` in `req.md` before `run` fails closed (`BLOCKED:
  scope_allowlist_tampered`) unless explicitly updated via
  `autoloop_ctl.py update-scope --req <path> --allowed-path ... --confirm-reason "<reason>"`,
  which records an audit entry and surfaces it to the reviewer. `gov_runner.py`
  re-verifies the lock SHA-256 and subset relation before launching the reviewer
  and records `scope_lock_status` / `scope_lock_sha256` in `receipt.json`.
- **Mechanical real-chain verification gate (closes residual risk 2)**:
  `autoloop_ctl.py` adds optional `--verify-mode auto|real|unit` and
  `--real-evidence-pattern <regex>` (and auto-detects explicit real-chain
  demands in acceptance / user constraints when not explicitly waived). When
  `require_real_chain` is active, `gov_runner.py` deterministically vetoes
  hollow commands (`true`/`echo`/`printf`), explicit mock-only selectors/markers,
  or missing `real_evidence_pattern` matches (`failure_kind: mock_only_verification`),
  auto-escalates fast reviews, and post-verifies a mandatory
  `REAL_CHAIN_EVIDENCE: VERIFIED` reviewer line (overriding bare `PASS` to
  `FAIL` if missing or `MISSING`).
- **AGY Harness 2.0 decoupling & single-source convergence**:
  - `scripts/validate_cross_cli_sync.py` adds `--exclude-target` /
    `--exclude-reason` / `--exclude-evidence` / `--exclude-resume` to honor
    `cross-cli-sync.md`'s existing `not-applicable` target contract (with Codex
    owner and reviewed plan binding) while keeping 100% compatibility when all
    four targets are required.
  - `scripts/autoloop_ctl.py` and `scripts/gov_runner.py` absorb Harness 2.0's
    `models.json` routing (`load_models_config()`, `escalated_pi_cmd`,
    `fallback_pi_cmd`, and automatic fallback retry on transient model errors)
    so `~/.gemini/harness/autoloop/{autoloop_ctl.py,gov_runner.py}` can symlink
    directly to this repository as a single source of truth.

## Scope and Non-Goals

- **In scope (`openspec-superpower-change`)**:
  - `scripts/autoloop_ctl.py`
  - `scripts/gov_runner.py`
  - `scripts/validate_cross_cli_sync.py`
  - `references/autoloop-req-acceptance.md`
  - `references/cross-cli-sync.md`
  - `templates/req-template.md`
  - `tests/test_autoloop_intent_scope_gates.py` (new)
  - `docs/iteration/BACKLOG.md` (S13 row, SIM records, `sim-multi-model-eval`)
  - Generated `distribution/codex-plugin/**` via `scripts/build_codex_plugin.py .`
  - Companion local runtimes outside this repository:
    - `~/.codex/skills/autoloop/SKILL.md` (Codex/Pi/CC/Grok skill alignment + `sync_user_global.py`)
    - `~/.gemini/harness/autoloop/{autoloop_ctl.py,gov_runner.py}` symlinked to repo scripts, `~/.gemini/harness/hooks/harness-guard.py` L0 lock protection, `~/.gemini/harness/skills/autoloop/SKILL.md`, and `~/.gemini/harness/tests/test_harness_v2.py` (verified via `check_harness.py`).
- **Non-goals**:
  - Do not modify `SKILL.md` triggers, the `CROSS_CLI_GOVERNANCE` version=6 block,
    `ELVIS_USER_GLOBAL_SYNC`, `references/autoloop-review-hunt.md`, or `#delivery`.
  - Do not read `allowed_paths` from OpenSpec-change sources (`matched_source == "openspec_change"`);
    OpenSpec work keeps its existing task/design anchors.
  - Do not auto-expand `allowed_paths` during repair; do not add a new skill,
    trigger phrase, or merge-quiz gate.
  - Do not modify `handoff-new-window` (Mode 3 first-hand anchor is a separate,
    low-priority candidate in its own repository).
  - Human-side practices accepted in the research Review (DIAGNOSE-first
    alignment for vague ideas, physical worktree WIP count, real-trace review
    before merging data changes) are user practice, not implemented here.

## Impact

- **Affected specs**: `skill-workflow-governance`
- **Affected code**: `scripts/{autoloop_ctl.py,gov_runner.py}`,
  `references/autoloop-req-acceptance.md`, `templates/req-template.md`,
  `tests/test_autoloop_intent_scope_gates.py`, `distribution/codex-plugin/**`
- **Risks**:
  - Over-broad stem matching (e.g. a stem ending in `dao`) escalates extra
    reviews; accepted as safe extra compute with zero false-PASS risk, same
    trade-off as the existing prefix rule.
  - Out-of-workspace scope locks under `STATE_ROOT/scope-locks/` and L0
    `harness-guard.py` protection close pre-run allowlist tampering on AGY; on
    non-AGY CLIs without L0 hooks, direct shell tampering of `STATE_ROOT` remains
    audited by `scope_lock_sha256` and `update_history` in `receipt.json`.
  - Real-chain auto-detection uses explicit demand tokens minus explicit waiver
    phrases; projects with custom terminology should set `verify_mode: real`
    and optionally `real_evidence_pattern` in frontmatter.

## Approval Status

- Change-id presented to user: `harden-autoloop-intent-and-scope-gates`
- Strict validation result: draft-v1 passed; draft-v2 re-validated (`openspec validate harden-autoloop-intent-and-scope-gates --strict`)
- Independent proposal review: R1 `FAIL` (3×P1, 2×P2, 1×P3) → draft-v2; R2 `FAIL` (1 partial + 1×P1, 1×P2) → draft-v3; R3 focused recheck `PASS` (0 new P1/P2). Reports: `docs/review/2026-12-08-S13-proposal-review-r{1,2,3}.md`
- [x] Proposal drafted with Major Self-Evolution review contract
- [x] This specific scoped change-id approved for implementation (`已批准 harden-autoloop-intent-and-scope-gates`, 2026-12-08; scope extension for AGY Harness 2.0 decoupling & mechanical residual-risk fixes approved 2026-12-08)
