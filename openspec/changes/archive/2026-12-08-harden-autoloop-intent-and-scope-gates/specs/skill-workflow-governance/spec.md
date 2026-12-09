## ADDED Requirements

### Requirement: Intent provenance split in distilled autoloop requirements

`scripts/autoloop_ctl.py init-req` SHALL accept optional `--user-constraints`
and `--assumptions` text arguments. When either is non-empty, the generated
`## 需求与边界` section SHALL contain `### 用户原话硬约束` and
`### Agent 提炼默认假设` subsections after the summary text, rendering `无` for
an empty side; when both are empty, output SHALL remain byte-identical to the
previous format. `parse_req_markdown()` SHALL return `agent_assumptions` (the
`### Agent 提炼默认假设` text, or empty), and `autoloop_ctl.py run` SHALL include
`agent_assumptions` in its final JSON result without altering the verdict.

`references/autoloop-req-acceptance.md` SHALL require the
`DISTILL_FROM_CURRENT_SESSION` branch to pass both arguments to `init-req`.

Both `fast` and `pre-mr` reviewer prompts SHALL state that agent assumptions
are non-authoritative and SHALL require `AUTOLOOP_VERDICT: FAIL` when an
assumption contradicts or narrows a user constraint. They SHALL require `FAIL`
when acceptance criteria explicitly demand a real data source, end-to-end, or
device chain while verify output shows only mock or local unit coverage, and
otherwise SHALL require a one-line `验证未覆盖：` note without failing.

#### Scenario: Distilled requirement separates user constraints from agent assumptions

- **WHEN** `init-req` runs with `--user-constraints "只改订单导出"` and `--assumptions "默认分页 100 条"`
- **THEN** the requirement file SHALL contain both `### 用户原话硬约束` and `### Agent 提炼默认假设` subsections with those texts
- **AND** a subsequent `run` result JSON SHALL contain `"agent_assumptions": "默认分页 100 条"`

#### Scenario: Legacy requirement without provenance arguments is unchanged

- **WHEN** `init-req` runs without `--user-constraints` and `--assumptions`
- **THEN** the generated file SHALL be byte-identical to the previous format and `agent_assumptions` SHALL be empty

#### Scenario: Reviewer prompts carry assumption and real-chain rules

- **WHEN** `run` builds the reviewer prompt in either `fast` or `pre-mr` profile
- **THEN** the prompt SHALL include the non-authoritative assumption rule and the explicit real-chain `FAIL` / `验证未覆盖：` rule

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
or empty array SHALL disable the check. OpenSpec-change sources SHALL NOT read
`allowed_paths`.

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
reviewer). `gov_runner.py` SHALL re-verify the lock digest and subset relation
before launching the reviewer and fail closed with `scope_violation` on mismatch.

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

### Requirement: No automatic post-green simplification in autoloop

`references/autoloop-req-acceptance.md` SHALL forbid starting an automatic
simplification or refactor pass on the diff after `/autoloop` returns
`"verdict": "PASS"`. Simplification SHALL be a new user-requested slice with
its own fresh `run`.

#### Scenario: Green autoloop run ends without extra refactor

- **WHEN** `autoloop_ctl.py run` returns `"verdict": "PASS"`
- **THEN** the agent SHALL report the delivery summary and SHALL NOT modify the green diff with an unrequested simplification pass

### Requirement: Mechanical real-chain verification gate and model-config convergence

`scripts/autoloop_ctl.py init-req` MAY accept `--verify-mode` (`auto`, `real`, or `unit`)
and `--real-evidence-pattern` (validated regex). `cmd_run` SHALL enable
`require_real_chain` when `verify_mode` is `real` or when (under `auto`/default)
any non-waived clause in acceptance criteria or user constraints explicitly
demands a real data source, end-to-end, or live device chain (and SHALL NOT
enable it when `verify_mode` is `unit` or when waived by explicit negation/user
waiver). When `require_real_chain` is true,
`scripts/gov_runner.py` SHALL deterministically fail closed with
`failure_kind: mock_only_verification` on hollow verify commands (`true`/`echo`/
`printf`), explicit mock-only selectors or output markers, or missing
`real_evidence_pattern` matches; SHALL escalate `fast` reviews to high tier
with the hunt checklist and require a structured `REAL_CHAIN_EVIDENCE: VERIFIED`
reviewer line; and SHALL deterministically override a reviewer `PASS` to `FAIL`
(`mock_only_verification`) when that line is absent or `MISSING`.

`scripts/autoloop_ctl.py` and `scripts/gov_runner.py` SHALL support optional
external reviewer model routing (`models.json` via `HARNESS_MODELS_CONFIG`,
sibling `../config/models.json`, or `~/.gemini/harness/config/models.json`)
including `escalated_pi_cmd` and transient-error `fallback_pi_cmd` retry
(never retrying on read-only guard denials) while preserving portable defaults.

#### Scenario: Widening a locked allowlist without update-scope blocks pre-run

- **WHEN** `init-req` locks `allowed_paths: ["src/order/**"]` and `req.md` is edited to `["src/**"]` or `allowed_paths` is removed before `run`
- **THEN** `cmd_run` SHALL exit `BLOCKED` with `scope_allowlist_tampered` before creating a batch
- **AND WHEN** updated via `update-scope --confirm-reason "用户确认扩展"`
- **THEN** `run` SHALL succeed and record `scope_lock_status: "user_updated"`

#### Scenario: Real-chain requirement vetoes hollow or mock-only verification and overrides unverified PASS

- **WHEN** `require_real_chain` is true and `verify_command` is a hollow command, matches mock-only markers, or fails `real_evidence_pattern`
- **THEN** `gov_runner.py` SHALL settle `FAIL` with `failure_kind: mock_only_verification` without launching the reviewer
- **AND WHEN** the reviewer returns `AUTOLOOP_VERDICT: PASS` without `REAL_CHAIN_EVIDENCE: VERIFIED`
- **THEN** `gov_runner.py` SHALL override the verdict to `FAIL` (`mock_only_verification`)

### Requirement: Auditable not-applicable target exclusion in cross-CLI sync transactions

`scripts/validate_cross_cli_sync.py plan` SHALL accept repeatable
`--exclude-target` (for non-`codex` schema-6 targets) paired with non-blank
`--exclude-reason` (matching `not installed`, `unsupported`, or `excluded`),
`--exclude-evidence`, and `--exclude-resume`. Excluded targets SHALL NOT require
skills-root or rule-file paths, SHALL persist validated `selection: "not-applicable"`
and `result: "not-applicable"` records bound into schema-v2 `selection.excluded_targets`,
and SHALL be rejected by direct mutation/verification subcommands while
`verify-prestate --target all`, sequential receipt ordering, and `verify-all`
operate strictly over active (`required`) targets and re-validate every target
state. When no target is excluded, plan and verification outputs SHALL remain
unchanged.

#### Scenario: Excluded target completes transactional sync across remaining required targets

- **WHEN** `validate_cross_cli_sync.py plan` excludes `antigravity-cli` with valid Codex-owned reason, evidence, and resume condition
- **THEN** `verify-prestate`, `apply`, `verify`, `verify-discovery`, `commit-target`, and `verify-all` SHALL succeed across `codex`, `pi`, and `grok-cli` without touching `antigravity-cli`
- **AND** invoking `apply` directly on `antigravity-cli` SHALL fail closed

## MODIFIED Requirements

### Requirement: Snapshot-sourced high-risk business path escalation in fast mode and fifth diagnosability hunt lens

`references/autoloop-review-hunt.md` SHALL apply to `pre-mr` reviews and
risk-escalated `fast` reviews, adding a fifth conditional lens
(`diagnosability_context`) that activates exclusively when the diff adds or
alters external I/O calls or `catch`/`except` error-handling blocks (`hunt: n/a`
otherwise) to check against swallowed root-cause exceptions, missing in-scope
triage identifiers/error codes on external failures, and raw credential logging.

In `fast` mode, `scripts/gov_runner.py` SHALL scan `git.changed_files.txt`
(excluding `docs`, `doc`, `test`, `tests`, `__tests__`, `fixtures` path segments
and root-level `*.md` files) for `.sql` files, high-risk directory segments
(`migration`, `migrations`, `changelog`, `auth`, `authn`, `authz`, `oauth`,
`security`, `permission`, `permissions`, `mapper`, `mappers`, `dao`, `daos`,
`repository`, `repositories`, `connector`, `connectors`), filename stems
starting with `auth`, `security`, `permission`, or `migration`, or filename
stems that, after stripping one optional trailing `impl`, end with `mapper`,
`dao`, `repository`, or `connector`. When matched, `gov_runner.py`
SHALL keep `review_profile` as `fast` (requiring no `--base-ref`), upgrade the
default reviewer model tier to `-high` when `--model` was not explicitly
specified by the caller, mount the `references/` directory containing
`autoloop-review-hunt.md` via `--add-dir`, append `FAST_HUNT_ESCALATION_ADDENDUM`
to the reviewer prompt, and record `risk_escalated_paths` in `receipt.json`.

#### Scenario: Committed SQL migration or auth module in zero-arg fast mode escalates reviewer to high with hunt lens

- **WHEN** `autoloop_ctl.py run` executes in default `fast` mode without `--base-ref` or `--model` on a branch whose `git.changed_files.txt` includes `db/migration/V1__init.sql`, `src/auth.py`, or `src/SecurityConfig.java`
- **THEN** `gov_runner.py` SHALL record the matched path in `risk_escalated_paths`, upgrade the reviewer CLI model to `-high`, mount `references/` via `--add-dir`, and append `FAST_HUNT_ESCALATION_ADDENDUM`
- **AND** `gov_runner.py` SHALL NOT fail with `missing_base_ref`

#### Scenario: Documentation or test-only SQL fixture in fast mode does not escalate

- **WHEN** `git.changed_files.txt` in `fast` mode contains only `docs/architecture.md` or `src/test/resources/seed.sql`
- **THEN** `risk_escalated_paths` SHALL be empty and `fast` mode SHALL retain its default fast-tier model and lightweight prompt

#### Scenario: Mapper, DAO, repository, and connector changes escalate

- **WHEN** `git.changed_files.txt` contains `src/main/resources/mapper/OrderMapper.xml`, `src/main/java/x/OrderDaoImpl.java`, `src/main/java/x/infra/FooRepositoryImpl.java`, or `app/connectors/kingbase_client.py`
- **THEN** each path SHALL appear in `risk_escalated_paths`

#### Scenario: Test-only data-access files do not escalate

- **WHEN** `git.changed_files.txt` contains only `src/test/java/x/OrderMapperTest.java`
- **THEN** `risk_escalated_paths` SHALL be empty
