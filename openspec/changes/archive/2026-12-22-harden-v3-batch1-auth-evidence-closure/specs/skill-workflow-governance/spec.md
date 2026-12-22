## MODIFIED Requirements

### Requirement: Optional deterministic path allowlist for autoloop requirements

A requirement file MAY declare frontmatter `allowed_paths` as a single-line JSON
array of path globs relative to the Git top-level of the verify directory,
written by repeatable `init-req --allowed-path`. `parse_req_markdown()` SHALL
expose the raw, unquoted-stripped value, or `None` when the key is absent.
`autoloop_ctl.py run` SHALL validate a present value once at entry and exit
`BLOCKED` without writing a batch or emitting an event when it does not start
with `[`, is not valid JSON, is not a list, or contains a non-string or empty
element, an absolute or drive-letter path, a backslash, a `.` or `..` segment,
an empty interior segment, or a `**` that is not a whole segment. An absent key
or empty array SHALL disable the check. OpenSpec-change sources (both in-repo
`openspec/changes/<change-id>/` and protected-repository external workbench
`specs/<change-id>/`) and Track-3-derived requirement files SHALL inherit
optional `allowed_paths` when declared, bind them into `STATE_ROOT/scope-locks/`
and the external approval contract (`contract_digest`), invalidate prior Track 3
approval upon scope expansion via `update-scope` until re-approved, and disable
path allowlisting only when `allowed_paths` is absent or `[]`.

Glob matching SHALL be path-aware: a pattern ending in `/` SHALL be treated as
that pattern followed by `**`; `*` and `?` match within one segment, a whole
`**` segment followed by `/` matches zero or more directories, and a trailing
`**` matches the whole subtree.

`scripts/gov_runner.py` SHALL, before launching the reviewer, check every path
in `git.changed_files.txt` (both rename sides, deletions, and untracked
entries) against the allowlist, exempting the resolved requirement file path
when it lies inside the Git top-level. Any disallowed path SHALL produce a
deterministic `FAIL` with `failure_kind: scope_violation` and a veto line
starting with `越界修改（allowed_paths）`. A non-empty allowlist without a
changed-file manifest (non-Git directory or missing file) SHALL fail closed the
same way. `receipt.json` SHALL record the effective `allowed_paths`,
`scope_lock_status`, and `scope_lock_sha256`.

`autoloop_ctl.py` SHALL maintain an out-of-workspace scope lock under
`STATE_ROOT/scope-locks/` keyed by resolved `req_path` whenever non-empty
`allowed_paths` are initialized via `init-req` or observed on first `run`
(trust-on-first-use). Subsequent `run` calls SHALL exit `BLOCKED`
(`scope_allowlist_tampered`) if `allowed_paths` is widened or removed relative
to the lock, unless explicitly updated via `autoloop_ctl.py update-scope` with
a non-empty `--confirm-reason` (which appends an audit history surfaced to the
reviewer, and for Track 3 or Track-3-derived contracts invalidates the existing
approval record until re-approved). `gov_runner.py` SHALL re-verify the lock
digest and subset relation before launching the reviewer and fail closed with
`scope_violation` on mismatch.

`capture_git_snapshot()` SHALL keep the source path of a committed rename or
copy in `git.changed_files.txt` when a working-tree entry replaces the
destination entry, and SHALL list untracked files from the Git top-level so
that untracked paths share the top-level-relative base of tracked entries even
when the verify directory is a repository subdirectory.

#### Scenario: Out-of-scope edit fails deterministically before review

- **WHEN** `allowed_paths` is `["src/order/**"]` and `git.changed_files.txt` contains `M\tsrc/user/UserService.java`
- **THEN** `gov_runner.py` SHALL settle `FAIL` with `failure_kind: scope_violation` without launching the reviewer CLI
- **AND** the report SHALL list `src/user/UserService.java`

#### Scenario: Path-aware globs neither over-allow nor deadlock

- **WHEN** `allowed_paths` is `["*.md", "src/**/*.py"]`
- **THEN** `README.md`, `src/app.py`, and `src/a/b.py` SHALL be allowed
- **AND** `references/shared-global-governance.md` SHALL be reported as out of scope

#### Scenario: Trailing-slash patterns keep wildcard meaning

- **WHEN** `allowed_paths` is `["packages/*/src/"]`
- **THEN** `packages/a/src/x.ts` SHALL be allowed and `packages/a/b/src/x.ts` SHALL be reported as out of scope

#### Scenario: Subdirectory verify directory aligns untracked paths

- **WHEN** `--cwd` is `<top>/sub`, the untracked requirement file is `sub/docs/req/x.md`, an untracked `sub/src/new.py` is in scope via `["sub/src/**"]`, and an untracked `other/leak.py` exists
- **THEN** `git.changed_files.txt` SHALL list `?\tsub/docs/req/x.md`, `?\tsub/src/new.py`, and `?\tother/leak.py`
- **AND** only `other/leak.py` SHALL be reported as out of scope

#### Scenario: In-scope edits, renames, and the requirement file pass the allowlist

- **WHEN** `allowed_paths` is `["src/order/"]`, changed paths are `src/order/a.py` and a rename inside `src/order/`, and the requirement file `docs/req/x.md` is also changed
- **THEN** no scope veto SHALL be added

#### Scenario: Committed rename source survives a later working-tree edit

- **WHEN** a branch commit renames `src/auth/A.py` to `src/order/A.py` and the working tree then modifies `src/order/A.py`
- **THEN** `git.changed_files.txt` SHALL still list `src/auth/A.py`
- **AND** an `allowed_paths` of `["src/order/**"]` SHALL produce `scope_violation`

#### Scenario: Malformed or unverifiable allowlist fails closed

- **WHEN** `allowed_paths` is `'["src/**"]'`, `""`, a multi-line YAML list, `[1, 2`, `["/etc/passwd"]`, `["../x"]`, or `["a**b"]`
- **THEN** `run` SHALL exit `BLOCKED` before writing any batch payload
- **AND WHEN** a valid non-empty allowlist is set but the verify directory is not a Git repository
- **THEN** `gov_runner.py` SHALL settle `FAIL` with `failure_kind: scope_violation`

#### Scenario: OpenSpec and Track-3-derived sources inherit allowed_paths, bind scope locks, and require re-approval on expansion

- **WHEN** an approved OpenSpec proposal (or Track-3-derived `docs/req/*.md`) declares `allowed_paths: ["src/core/**"]`
- **THEN** `autoloop_ctl.py` SHALL validate `allowed_paths` identically to ordinary requirements, reject malformed values before dispatching a batch, and bind the allowlist into `STATE_ROOT/scope-locks/` and the approval `contract_digest`
- **AND** expanding `allowed_paths` via `update-scope` SHALL invalidate the previous Track 3 approval until re-approved
- **AND** omitting `allowed_paths` or setting `[]` on an initial unparented contract SHALL disable path allowlisting cleanly; when a parent Track 3 contract declares non-empty `allowed_paths`, a derived requirement omitting `allowed_paths` SHALL inherit the parent allowlist, `[]` SHALL NOT clear the parent allowlist, and deleting or widening a locked allowlist SHALL require `update-scope` and re-approval

## ADDED Requirements

### Requirement: Worktree and isolated-state protection for runtime plugin installation

`scripts/autoloop_ctl.py` SHALL isolate all four runtime boundaries when executed from a linked Git worktree or with a non-default `AUTOLOOP_STATE_ROOT`:
1. plugin and rule file paths (`AUTOLOOP_HOME`, defaulting to `~/.agent-autoloop`);
2. runtime state directory (`AUTOLOOP_STATE_ROOT`);
3. service lifecycle (`launchctl` against the fixed production `LAUNCHD_LABEL`);
4. daemon event emission (`AL_CMD emit` targeting the production daemon).

`ensure_installed()` and `cmd_run()` SHALL NOT provide a generic production-install bypass flag (`--allow-prod-install` or `AUTOLOOP_ALLOW_PROD_INSTALL`). Production plugin installation, `rules.json` mutation, `launchctl` restarts, and production daemon event emission SHALL execute only from the canonical non-worktree source root using the default `AUTOLOOP_HOME` and default `STATE_ROOT`.

When executed from a linked Git worktree or custom `AUTOLOOP_STATE_ROOT`—even if a custom `AUTOLOOP_HOME` is also supplied—`autoloop_ctl.py` SHALL never restart the fixed production `LAUNCHD_LABEL` or emit events into the production daemon; if an isolated runtime daemon is unavailable, it SHALL fail closed with a deterministic `BLOCKED` diagnostic.

#### Scenario: Linked worktree invocation cannot mutate production plugin, rules, service, or events

- **WHEN** `autoloop_ctl.py run` or `autoloop_ctl.py ensure` executes from a linked Git worktree (`.git` is a file)
- **THEN** it SHALL NOT copy scripts into `~/.agent-autoloop/plugins/govpi/`, SHALL NOT mutate `~/.agent-autoloop/rules.json`, SHALL NOT invoke `launchctl kickstart` on the production `LAUNCHD_LABEL`, and SHALL NOT emit events into the production daemon
- **AND** it SHALL exit deterministically with `BLOCKED` when no isolated runtime is configured

#### Scenario: Custom AUTOLOOP_HOME still isolates production service lifecycle and event emission

- **WHEN** a test or development run configures a custom `AUTOLOOP_HOME` and/or `AUTOLOOP_STATE_ROOT` from a worktree or test harness
- **THEN** `ensure_installed()` SHALL NOT call `launchctl` against the fixed production `LAUNCHD_LABEL`
- **AND** `cmd_run()` SHALL NOT emit events into the production daemon, leaving production plugins, rules, services, and event logs unchanged

### Requirement: External approval contract and unified pre-side-effect enforcement across execution entries

`scripts/autoloop_ctl.py` SHALL normalize ordinary requirement markdown files, in-repo `openspec/changes/<change-id>/` proposals, protected-repository external workbench `specs/<change-id>/` proposals, and Track-3-derived `docs/req/*.md` files into a unified execution contract bound to a canonical semantic `contract_digest`.

The semantic `contract_digest` for Track 3 contracts SHALL cover all content affecting execution authority, allowed scope, verification policy, and acceptance criteria—specifically `proposal.md`, `design.md`, extracted verification commands from `tasks.md`, and **all active `specs/<capability>/spec.md` delta spec files** under the change directory—while ignoring ONLY non-semantic task progress checkboxes (`- [ ]` / `- [x]`) and explicit audit-header timestamps (`approved_at`, `updated_at`), never stripping semantic business dates or deadlines.

Approval records for Track 3 OpenSpec, external-workbench, and Track-3-derived changes SHALL be persisted outside the project workspace under `STATE_ROOT/approvals/<canonical_key>.json` containing `project_identity`, `change_id`, `contract_digest`, `approved_scope`, `verification_policy`, `approval_source`, `approved_at`, and `approval_reference`. Approval records produced under a non-default test `AUTOLOOP_STATE_ROOT` SHALL be marked `state_root_isolated: true` and SHALL NOT satisfy production approval checks.

`autoloop_ctl.py approve-change` SHALL record approval provenance transparently without claiming self-certified authority: passing `--source host-confirmed` as a raw CLI string SHALL NOT grant trusted host confirmation authority on its own; hard prevention of agent self-approval requires a host-trusted confirmation mechanism or independent user execution outside agent write privileges.

Requirement files derived from an approved external-workbench Track 3 proposal (such as protected-repo `docs/req/*.md` created via `init-req`) SHALL declare binding metadata (`contract_kind: track3_derived`, `parent_change_id`, `approval_reference`, and `contract_digest`) so `match_project_req()` and `run` inherit the parent approval, scope, and verification policy and never degrade the file to an unbound ordinary requirement.

Approval digest verification SHALL be **mandatory** (never optional `"when present"`) for every Track 3 / OpenSpec / Track-3-derived batch at all three checkpoints:
1. pre-dispatch (`autoloop_ctl.py run`, strictly before `ensure_installed()`);
2. pre-verification (`gov_runner.py`, before executing `verify_cmd`);
3. pre-signoff (`gov_runner.py` and `autoloop_ctl.py`, before emitting `PASS` or calling `mark_req_passed`).

#### Scenario: Unapproved, missing-digest, or delta-spec-drifted Track 3 proposal is blocked

- **WHEN** an active `openspec/changes/<change-id>/` or external workbench `specs/<change-id>/` proposal lacks a matching external approval record in `STATE_ROOT/approvals/`, omits `contract_digest` in a Track 3 batch payload, or modifies any active `specs/<capability>/spec.md` delta requirement/scenario after approval
- **THEN** `autoloop_ctl.py match` SHALL return `"matched": true` with `"status": "awaiting_approval"` rather than `"ready"`
- **AND** `autoloop_ctl.py run` (auto-matched or via explicit `--req`) SHALL exit `BLOCKED` strictly before calling `ensure_installed()`, creating runtime batches, or emitting daemon events

#### Scenario: Derived requirement files inherit parent Track 3 approval and cannot downgrade

- **WHEN** a `docs/req/*.md` file declares `contract_kind: track3_derived` and `parent_change_id` referencing an external-workbench proposal
- **THEN** `match_project_req()` and `run` SHALL verify the parent approval record, `contract_digest`, `allowed_paths`, and `verify_mode`
- **AND** missing, expired, or drifted parent approval SHALL block execution even when the file sits in a prioritized `docs/req/` directory or project index

#### Scenario: Registered Track-3-derived requirement cannot downgrade by stripping binding metadata

- **WHEN** a requirement file registered as `track3_derived` in `STATE_ROOT/approvals/_derived_registry.json` has all or part of its binding frontmatter (`contract_kind`, `parent_change_id`, `approval_reference`, `contract_digest`) removed or cleared
- **THEN** `match_project_req()` and `run` SHALL fail closed with `BLOCKED` (`derived_contract_binding_tampered`)
- **AND** it SHALL NOT degrade into an ordinary unbound Track 2 requirement

#### Scenario: CLI overrides cannot weaken approved Track 3 verification while checkbox edits stay valid

- **WHEN** an approved Track 3 contract declares `verify_mode: real`, verification commands, acceptance criteria, or semantic deadline dates
- **THEN** `run --cmd` or `run --accept` SHALL fail closed if attempting to weaken or drop approved verification requirements
- **AND** altering `- [ ]` to `- [x]` checkboxes or audit-header `updated_at` SHALL preserve approval validity
- **AND** altering a semantic business deadline or effective date inside the contract SHALL invalidate the approval digest

#### Scenario: Raw CLI source flag cannot self-certify trusted host approval

- **WHEN** a caller invokes `approve-change --source host-confirmed` without a verifiable host-trusted confirmation binding
- **THEN** `autoloop_ctl.py` SHALL NOT record the entry as trusted host-confirmed authority (failing closed or downgrading provenance to `user-cli-unverified`)

#### Scenario: Pre-verification and pre-signoff checkpoints reject queued contract drift

- **WHEN** a Track 3 batch is already queued/dispatched and its approval record or underlying contract files change before `verify_cmd` executes or before final signoff
- **THEN** `gov_runner.py` SHALL fail closed with `BLOCKED` before executing verification or writing `PASS`, and `autoloop_ctl.py` SHALL NOT call `mark_req_passed`

### Requirement: End-to-end high-severity (P0/P1) candidate tracking, targeted verification, and non-auto-repairable receipt compatibility

`validate_arbitration()` in `scripts/pre_mr_review.py` SHALL receive the raw Reviewer A and Reviewer B candidate lists (not only candidate counts) and verify stable candidate-to-outcome mapping so every raw `P0`/`P1` candidate traces deterministically to exactly one state:
- `blocking` (verified defect with concrete counterexample);
- `rejected` (requires verifiable source-code or repository-fact refutation evidence, never bare phrases such as `"insufficient evidence"` or `"证据不足"`);
- `needs_verification` (strictly an intermediate state triggering at most one targeted Arbiter supplement turn within the existing `MAX_SUPPLEMENT_TURNS` budget);
- `needs_human_verify` (terminal state when the supplement budget is exhausted and the candidate remains unresolved).

`partition_pre_mr_findings()` SHALL NOT silently move in-scope `P0`/`P1` findings with `confidence < confidence_threshold` into `filtered_out`; low-confidence in-scope `P0`/`P1` findings SHALL route to `needs_verification` (transitioning to `needs_human_verify` if unresolved after the targeted supplement turn) while preserving backward-compatible handling for `P2`/`P3` triage and out-of-scope filtering.

When `unresolved_high_severity_count >= 1`, `scripts/gov_runner.py` SHALL preserve the two-value top-level receipt contract by emitting `"verdict": "FAIL"`, `"failure_kind": "needs_human_verify"`, `"unresolved_high_severity_count": <n>`, and `"auto_repair_allowed": false`.

`autoloop_ctl.py` `collect_result()`, synchronous `run`, asynchronous `status`, reports, and `receipt.json` SHALL all propagate `auto_repair_allowed` and `unresolved_high_severity_count`. Consumer workflows (`references/autoloop-req-acceptance.md` and coordinated host `autoloop/SKILL.md`) SHALL stop immediately without automatic repair whenever `auto_repair_allowed` is `false` or `failure_kind == "needs_human_verify"`.

#### Scenario: Weak Arbiter rejection of a raw P0/P1 candidate fails validation using raw candidate mapping

- **WHEN** Reviewer A emits a raw `P1` candidate and Arbiter marks it `rejected` with `final_index: -1` and only a bare reason string lacking verifiable source/fact refutation evidence
- **THEN** `validate_arbitration()` SHALL return `complete: false` using the raw candidate metadata and trigger bounded targeted verification rather than silently accepting the rejection

#### Scenario: In-scope P1 finding with confidence 79 transitions to needs_human_verify if unresolved

- **WHEN** `partition_pre_mr_findings()` receives an in-scope `P1` finding with `confidence: 79` and `confidence_threshold: 80`
- **THEN** the finding SHALL NOT enter `filtered_out`
- **AND** it SHALL enter intermediate `needs_verification` and transition to terminal `needs_human_verify` if still unresolved after the 1-turn targeted supplement budget

#### Scenario: Control fields propagate through receipt, collect_result, run, and status

- **WHEN** a `pre-mr` run finishes with `unresolved_high_severity_count >= 1`
- **THEN** `receipt.json`, `collect_result()`, synchronous `run` JSON output, and asynchronous `status` JSON output SHALL all emit `"verdict": "FAIL"`, `"failure_kind": "needs_human_verify"`, `"unresolved_high_severity_count": <n>`, and `"auto_repair_allowed": false`
- **AND** consumer guidance SHALL forbid starting an automatic repair loop

### Requirement: Positive-allowlist pre-mr downgrade guard and mandatory high-risk escalation

`should_use_dual_pre_mr()` in `scripts/pre_mr_review.py` SHALL replace broad `.md`/`tests/` exclusions with a strict positive allowlist for trivial single-pass reviews.

Governance files (`SKILL.md`, `AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, `references/*.md`, prompt templates), schemas/migrations (`*.sql`, `*schema*`, `*migration*`), deployment/security/permission configs, shared test fixtures, and diffs containing test assertion deletions/weakenings or skip/disable markers SHALL NOT qualify for trivial single-pass downgrade. Whenever file lists alone cannot prove the absence of assertion weakening or runtime behavior change, `should_use_dual_pre_mr()` SHALL conservatively keep dual review.

Formal execution entrypoints (`autoloop_ctl.py`, `gov_runner.py`, `pre_mr_review.py`) SHALL NOT expose `allow_experimental_single` or permit experimental single-pass runs to call `mark_req_passed` or emit formal `PASS` signoffs; experimental single-pass comparisons live exclusively in `review_bench.py`. Mandatory high-risk escalation SHALL take precedence over ordinary `single` mode, and the fail-closed missing-engine check in `gov_runner.py` SHALL cover `single` as well as `auto` and `dual` when mandatory high-risk signals match.

#### Scenario: Governance files, schema fixtures, and unverifiable test diffs stay in dual review

- **WHEN** `should_use_dual_pre_mr("auto", changed_files)` is evaluated for `["SKILL.md"]`, `["AGENTS.md"]`, `["tests/fixtures/schema.sql"]`, or test files where absence of assertion weakening cannot be proven from diff evidence
- **THEN** it SHALL return `(True, <reason>)` rather than classifying the change as trivial non-business

#### Scenario: Pure documentation files remain eligible for trivial single-pass review

- **WHEN** `should_use_dual_pre_mr("auto", changed_files)` is evaluated for `["README.md"]` or `["docs/notes.md"]` containing no governance, prompt, or schema patterns
- **THEN** it SHALL return `(False, "auto_trivial_non_business")`

#### Scenario: Mandatory high-risk diff and missing engine block ordinary single-mode downgrade

- **WHEN** a caller passes `pre_mr_mode="single"` for a diff matching mandatory high-risk signals (or when `pre_mr_review.py` is unavailable for risk-checked signoff)
- **THEN** `gov_runner.py` / `pre_mr_review.py` SHALL fail closed or escalate to dual review rather than producing a downgraded formal `PASS` or calling `mark_req_passed`

### Requirement: Portable reference precision refinement within v2 anti-bloat budgets

The pending refinements in `references/autoloop-req-acceptance.md`, `references/autoloop-review-hunt.md`, and `references/proposal-workflow.md` SHALL be tightened to:
- replace the over-generalized `new ⊇ old` coverage rule with preservation of unchanged input domains plus explicit positive/negative controls for new filter, routing, and fallback branches;
- replace the blanket prohibition on stacked timeout wrappers with single total time-budget authority where nested layers inherit remaining budget with explicit cancellation/cleanup ownership;
- remove brittle numeric complexity/helper thresholds (`>2x`, `>80 lines`, `>=3 branches`, `20-30 line` helper) in favor of principle-based scope and complexity review;
- add the consumer stop rule forbidding automatic repair when `auto_repair_allowed` is `false` or `failure_kind == "needs_human_verify"`;
- preserve `SKILL.md` unchanged, all 12 `INVARIANT_ANCHORS`, and the `8`-file / `<= 1,000`-line `references/*.md` budget.

#### Scenario: Refined portable references satisfy anti-bloat and anchor invariants

- **WHEN** the B1.6 refinements are applied and `distribution/codex-plugin/` and `skills/` are rebuilt
- **THEN** `references/` SHALL retain exactly `8` Markdown files totaling at most `1,000` lines, `scripts/validate_core_gates.py` SHALL pass all 12 `INVARIANT_ANCHORS` checks, and `scripts/validate_distribution.py` SHALL exit `0`
