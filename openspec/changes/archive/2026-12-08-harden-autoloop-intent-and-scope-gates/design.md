# Design: harden-autoloop-intent-and-scope-gates

Author: elvis. Revision: draft-v4 (user-approved scope extension: AGY Harness 2.0 decoupling, models.json convergence, mechanical scope-lock & real-chain gates).

## Context

Classified as **Major Self-Evolution** under `references/self-evolution-rule.md`:
it changes evidence/signoff conditions of `/autoloop` (`status: passed`
stamping, deterministic vetoes, reviewer acceptance basis) and edits portable
behavioral prose declared in `references/cross-cli-portable-manifest.json`
(`references/autoloop-req-acceptance.md`, `templates/req-template.md`), so the
Multi-Model Joint Forward Evaluation Gate also applies.

Verified baseline: primary checkout clean on `main` = `origin/main` = `ee311c2`.
Line anchors below refer to that commit.

Provenance:

- Research Review of the research draft (independent `agy-readonly-review`,
  `gemini-4-carbon-high`): findings P1-1, P1-3, P1-4, P2-3.
- Proposal Review R1 of draft-v1 (independent `agy-readonly-review`): `FAIL`
  with 3×P1 (fnmatch semantics, frontmatter parsing of `allowed_paths`, rename
  manifest gap + missing-manifest fail-open), 2×P2 (exempt path base, sync
  command / rollback / archive validation), 1×P3 (`*Impl` stems, ADDED vs
  MODIFIED). Every cited line was re-checked by the control plane; all are
  addressed below.
- Proposal Review R2 (focused recheck of draft-v2): `FAIL`; R1 items 1–3, 5, 6
  closed, R1-4 partially open due to the untracked scan base (new P1) plus a
  trailing-`/` wildcard deadlock (new P2). draft-v3 adds Decision 3.6 and the
  trailing-`/` normalization in 3.3.

## Goals / Non-Goals

### Goals

- Make agent-made requirement defaults visible and non-authoritative, separate from user constraints.
- Give daily `/autoloop` an opt-in, deterministic, fail-closed file-scope boundary.
- Escalate data-access code to the existing hunt review without new prompts.
- Forbid automatic post-green simplification.

### Non-Goals

- No change to `autoloop-review-hunt.md`, `#delivery`, `SKILL.md` triggers, or managed global blocks.
- No allowlist for OpenSpec-change sources, no new skill or trigger (mechanical `allowed_paths` tamper lock is added in Decision 6).
- No general YAML parser; `allowed_paths` accepts only the single-line JSON array form.

## Decisions

### Decision 1: Intent provenance split (`scripts/autoloop_ctl.py`)

- `init-req` adds two optional string arguments:
  - `--user-constraints <text>`: the user's literal constraints, quoted or closely paraphrased from user messages.
  - `--assumptions <text>`: defaults the agent chose (scope cuts, default values, conflict interpretation, chosen verification depth).
- Rendering: `## 需求与边界` keeps `--summary` text first. When either argument is non-empty, append:

  ```markdown
  ### 用户原话硬约束

  <user-constraints or "无">

  ### Agent 提炼默认假设

  <assumptions or "无">
  ```

  When both are empty, output is byte-identical to the current format.
- `parse_req_markdown()` additionally returns `agent_assumptions`: the text of
  `### Agent 提炼默认假设` up to the next `##`/`###` heading or end of body,
  stripped; `""` when absent. `match_project_req()` results carry the same key.
- `cmd_run()` adds `"agent_assumptions"` to the final printed JSON (`""` when none).
  It never changes the verdict.

### Decision 2: Reviewer prompt rules (`scripts/autoloop_ctl.py` prompts, both profiles)

Insert exactly these two rules into both the `pre-mr` and `fast` prompt
"判定规则" lists, immediately before the last rule of each list:

```text
- 需求文档中 `### Agent 提炼默认假设` 仅为执行端自填默认值，不是用户授权的需求；若某条假设与 `### 用户原话硬约束` 冲突，或代码按假设缩窄了用户硬约束，必须输出 `AUTOLOOP_VERDICT: FAIL` 并给出需求文档对应行。
- 仅当验收标准明确要求真实数据源/端到端/真机链路，而 `verify.stdout`/`verify.stderr` 显示只执行了 Mock 或局部单测时，必须输出 `AUTOLOOP_VERDICT: FAIL` 并指出缺失链路；验收标准未要求时，在验证摘要追加一行 `验证未覆盖：<一句话>`，不得据此判 `FAIL`。
```

No other prompt text changes; the verdict line format and `hunt: n/a` rules stay intact.

### Decision 3: Optional `allowed_paths`

#### 3.1 Format and parsing (`scripts/autoloop_ctl.py`)

- Frontmatter key `allowed_paths` whose value is a **single-line JSON array of
  strings**, e.g. `allowed_paths: ["src/order/**", "tests/**/test_order*.py"]`.
- Patterns are relative to the Git top-level of `--cwd`
  (`git -C <cwd> rev-parse --show-toplevel`), matching the paths Git writes to
  `git.changed_files.txt`; when `--cwd` is not a Git repository, relative to `--cwd`.
- `parse_req_markdown()` returns `allowed_paths_raw`:
  - `None` when the key is absent from frontmatter;
  - otherwise the raw `v.strip()` text **before** the existing quote-stripping
    (lines 178–184 must not apply to this key), so `'["src/**"]'`, `""`, and a
    bare `allowed_paths:` line followed by YAML `- item` lines all surface as
    raw non-JSON-array text.
- One validation function `_validate_allowed_paths(raw: str) -> list[str]` in
  `autoloop_ctl.py`, used by `cmd_run` (when `allowed_paths_raw is not None`) and
  by `cmd_init_req` (on the `--allowed-path` values before writing). It raises
  `SystemExit("BLOCKED: invalid allowed_paths: <reason>")` when:
  - the raw text does not start with `[`, or `json.loads` raises `json.JSONDecodeError`, or the result is not a `list`;
  - any element is not a non-empty `str`;
  - any element starts with `/`, matches `^[A-Za-z]:`, or contains `\`;
  - any `/`-separated segment is `.` or `..`, or an empty segment appears anywhere except a single trailing `/`;
  - any segment contains `**` without being exactly `**`.
  `[]` returns an empty list (= allowlist disabled).
- `cmd_run` validates before writing the batch file or emitting the event.
  When `matched_source == "openspec_change"`, `allowed_paths_raw` is ignored.
- `init-req --allowed-path` (repeatable) writes
  `allowed_paths: <json.dumps(list, ensure_ascii=False)>`; omitted → key not written.

#### 3.2 Batch payload (`cmd_run`)

- `"allowed_paths": [...]` (validated list, possibly empty).
- `"allowed_paths_exempt": [...]`: the requirement file path, computed from
  `req_path.resolve()` (fixing the unresolved explicit `--req` path at
  `autoloop_ctl.py:569-571`) relative to the resolved Git top-level, as POSIX;
  `[]` when the requirement file lies outside that root.

#### 3.3 Path glob semantics (`scripts/gov_runner.py`, stdlib `re`)

A helper `_path_glob_match(path: str, pattern: str) -> bool`:

- Normalize first: a pattern ending with `/` becomes `pattern + "**"` (directory subtree), so
  `src/order/` ≡ `src/order/**` and `packages/*/src/` ≡ `packages/*/src/**`; there is no literal
  `startswith` shortcut, and wildcards before a trailing `/` keep glob meaning.
- Translate to a regex and `re.fullmatch`:
  - segment exactly `**` followed by `/` → `(?:[^/]+/)*` (zero or more directories);
  - segment exactly `**` at the end → `.*` (whole subtree);
  - `*` → `[^/]*`; `?` → `[^/]`; every other character `re.escape`d.

Examples (all must be unit-tested): `src/**/*.py` matches `src/app.py` and
`src/a/b.py`; `*.md` matches `README.md` but not `references/x.md`;
`src/*.py` does not match `src/auth/jwt.py`; `**/OrderMapper.xml` matches
`OrderMapper.xml` and `a/b/OrderMapper.xml`; `src/order/**` matches
`src/order/a/b.java`; `packages/*/src/` matches `packages/a/src/x.ts` but not
`packages/a/b/src/x.ts`; `**/mapper/` matches `mapper/A.xml` and `m/mapper/A.xml`.

#### 3.4 Veto (`evaluate_deterministic_vetoes`, `gov_runner.py:579-670`)

- When `batch.get("allowed_paths")` is non-empty:
  - If `snap_meta is None`, `snap_meta["base_status"] == "not_git_repo"`, or
    `raw / "git.changed_files.txt"` is missing, append
    `越界修改（allowed_paths）：缺少 git.changed_files.txt 变更清单，无法核验范围` (fail closed).
  - Otherwise parse each line like `_detect_escalated_paths_from_changed_file`
    (`parts[1:]` when more than one tab field, else `parts`), normalize `\` to `/`,
    and collect every path that is neither in `allowed_paths_exempt` nor matched by any pattern.
    Rename/copy lines therefore check both sides; deletions and `?` untracked entries are included.
  - Disallowed paths append one error:
    `越界修改（allowed_paths）：<sorted, comma-joined, first 20>[ 等 N 个]`.
- **failure_kind precedence** in the pre-reviewer veto branch (`gov_runner.py:905-910`):
  `empty_test_execution` → `scope_violation` (any error starting with `越界修改（allowed_paths）`) → `deterministic_veto`.
- **Receipt**: `_write_report_and_receipt` records `"allowed_paths": batch.get("allowed_paths") or []`.
- **Repair rule (prose, `autoloop-req-acceptance.md`)**: on `scope_violation`, revert or relocate out-of-scope edits;
  never widen `allowed_paths` without explicit user confirmation in the current session.

#### 3.5 Rename-source preservation (`capture_git_snapshot`, `gov_runner.py:530-535`)

`_parse_name_status_z()` keys `R`/`C` entries by destination only, and
`union_map.update(working_entries)` overwrites a committed
`R100\tsrc/auth/A.py\tsrc/order/A.py` with a working `M\tsrc/order/A.py`, dropping
the source path from the manifest. After both updates, for every branch entry
whose status starts with `R` or `C` **and** whose destination key was replaced
by a working entry, add `union_map.setdefault(<source>, f"D\t<source>")`.
Non-overwritten rename lines are left unchanged (no duplicate source rows).
This also benefits existing escalation detection.

#### 3.6 Untracked scan base alignment (`capture_git_snapshot`, `gov_runner.py:414-424`)

`git diff --name-status` reports paths relative to the Git top-level, but
`git ls-files --others` at `gov_runner.py:424` runs in `work_cwd`, so when
`--cwd` is a subdirectory it scans only that subtree and prints
`work_cwd`-relative paths. After the work-tree check, resolve
`git_top = _git_run(work_cwd, "rev-parse", "--show-toplevel").stdout.strip() or work_cwd`
and run the untracked listing in `git_top`. Untracked paths then share the same
base as tracked entries, `allowed_paths`, and `allowed_paths_exempt`, and
untracked files in sibling directories can no longer escape the manifest
(also closing the same gap for escalation). Other snapshot commands are unchanged.

### Decision 4: Data-access escalation (MODIFIED existing Requirement)

- Extend `HIGH_RISK_SEGMENTS` (`gov_runner.py:83-85`) with `mapper`, `mappers`, `dao`, `daos`,
  `repository`, `repositories`, `connector`, `connectors`.
- Add `HIGH_RISK_STEM_SUFFIXES = ("mapper", "dao", "repository", "connector")`.
  In `_detect_escalated_paths_from_changed_file`, compute `core = stem[:-4] if stem.endswith("impl") else stem`
  and escalate when `core.endswith(HIGH_RISK_STEM_SUFFIXES)`.
  `OrderMapper.xml` (stem `ordermapper`), `OrderDaoImpl.java`, `FooRepositoryImpl.java` all match.
- `NON_BUSINESS_SEGMENTS` exclusion and root-level `*.md` skip are unchanged, so
  `src/test/java/x/OrderMapperTest.java` and `docs/dao.md` never escalate.
- Update the conservative trade-off comment to cover suffix matches.
- The spec delta uses `## MODIFIED Requirements` on the existing
  "Snapshot-sourced high-risk business path escalation in fast mode and fifth diagnosability hunt lens"
  Requirement instead of adding a parallel one.

### Decision 5: Post-green rule and distill arguments (`references/autoloop-req-acceptance.md`, `templates/req-template.md`)

- `autoloop-req-acceptance.md` Step 1 distill bullet: `init-req` MUST pass `--user-constraints` and `--assumptions`
  (`无` allowed when truly none), MAY pass `--allowed-path` when target files are known.
- Add a section **Optional scope allowlist** (single-line JSON array, Git-top-level-relative globs,
  `*`/`?`/`**`/trailing `/` semantics, fail-closed behavior, `scope_violation` repair rule).
- Add to Step 3: after `"verdict": "PASS"`, do not start an automatic simplification/refactor pass on the green diff;
  simplification is a new user-requested slice with its own fresh `run`.
- `templates/req-template.md`: add the two optional subsections under `## 需求与边界`.
  Do not add `allowed_paths` to the template frontmatter (absent = disabled).

### Decision 6: Mechanical `allowed_paths` Tamper Lock (`autoloop_ctl.py` + `gov_runner.py` + L0 `harness-guard.py`)

- `SCOPE_LOCKS_DIR = STATE_ROOT / "scope-locks"`, lock path = `SCOPE_LOCKS_DIR / f"{sha256(str(_canonical_req_path(req_path)))[:24]}.json"` (using macOS `fcntl.F_GETPATH` when available to normalize APFS case variants).
- Lock schema: `{schema_version: 1, req_path, locked_allowed_paths, locked_sha256, origin, updated_at, update_history}` where `locked_sha256 = sha256(json.dumps(locked_allowed_paths, ensure_ascii=False, separators=(",", ":")))`.
- Lock lifecycle:
  - `init-req` with non-empty `--allowed-path`: writes lock (`origin: "init-req"`); if a non-empty lock already exists for the same `req_path` and new patterns are not a non-empty subset, fails closed `BLOCKED: scope_allowlist_tampered`.
  - `cmd_run` (when `matched_source != "openspec_change"`):
    - If lock exists with non-empty `locked_allowed_paths`: requires `allowed_paths` non-empty AND `set(allowed_paths) <= set(locked_allowed_paths)`; otherwise exits `BLOCKED: scope_allowlist_tampered`.
    - If no lock exists and `allowed_paths` is non-empty: trust-on-first-use writes lock (`origin: "first-run-tofu"`).
  - `autoloop_ctl.py update-scope --req <path> [--allowed-path <pat> ...] --confirm-reason "<reason>"`: requires non-empty `--confirm-reason`, validates new patterns via `_validate_allowed_paths`, updates frontmatter `allowed_paths` in `req.md`, updates lock (`origin: "user-confirmed-update"`, appends audit entry to `update_history`), and causes subsequent `run` prompts to surface the scope update history to the independent reviewer.
- `gov_runner.py` double-checks `batch["scope_lock_path"]` + `batch["scope_lock_sha256"]` in `evaluate_deterministic_vetoes()` (fail-closed `越界修改（scope_lock_tampered）：...`, `failure_kind: "scope_violation"`) and records `scope_lock_status`, `scope_lock_origin`, and `scope_lock_sha256` in `receipt.json`.
- In AGY Harness 2.0 `~/.gemini/harness/hooks/harness-guard.py`, L0 PreToolUse denies direct file/shell mutation of `governed-cli-autoloop/runtime/scope-locks/` outside `autoloop_ctl.py`.

### Decision 7: Mechanical Real-Chain Verification Gate (`autoloop_ctl.py` + `gov_runner.py`)

- `init-req` adds `--verify-mode` (`""` | `"auto"` | `"real"` | `"unit"`) and `--real-evidence-pattern` (optional regex validated by `re.compile` at entry; invalid regex or unknown `verify_mode` exits `BLOCKED`).
- `_detect_real_chain_requirement(verify_mode, accept_text, user_constraints) -> bool`:
  - `True` when `verify_mode == "real"`; `False` when `verify_mode == "unit"`;
  - When `verify_mode in ("", "auto")`: evaluates clauses (`\n`, `;`, `；`, `。`) individually so negated/waived clauses (e.g. `无需真实数据库`, `不涉及真实链路`, `no real database`, `仅需单测`) never trigger false positives, while an explicit non-waived real-chain requirement in another clause still activates `require_real_chain` (unless explicitly waived by `user_constraints` with no competing positive demand).
- When `batch["require_real_chain"]` is `True`:
  - Pre-reviewer deterministic veto (`failure_kind: "mock_only_verification"`): rejects hollow verify commands (`true`, `:`, `echo ...`, `printf ...`), explicit mock-only command selectors (`-k mock`, `*Mock*Test`, `--mock`, `mock_only`), mock-only output markers (`MOCK_ONLY`, `using mock datasource`, `skipped real datasource`, `mock fallback`), or missing `real_evidence_pattern` match when configured.
  - Auto-escalation: fast-mode upgrades to high-tier (`escalated_pi_cmd`) + hunt checklist; both profiles append `REAL_CHAIN_REVIEW_ADDENDUM` requiring `REAL_CHAIN_EVIDENCE: VERIFIED (<evidence>)` or `REAL_CHAIN_EVIDENCE: MISSING (<reason>)`.
  - Post-reviewer deterministic override: `passed` requires `_has_verified_real_chain_evidence(text)` (`REAL_CHAIN_EVIDENCE: VERIFIED` present and `MISSING` absent); otherwise overrides `passed = False`, `failure_kind = "mock_only_verification"`, and records `require_real_chain` & `real_chain_evidence_verified` in `receipt.json`.

### Decision 8: AGY Harness 2.0 Convergence & Native `not-applicable` Target Exclusion

- `scripts/autoloop_ctl.py` absorbs Harness 2.0's `load_models_config()` (`HARNESS_MODELS_CONFIG` env → non-resolved `Path(__file__).parent.parent / "config" / "models.json"` → `~/.gemini/harness/config/models.json`, with portable defaults) and passes `escalated_pi_cmd` and `fallback_pi_cmd` in the batch payload; `scripts/gov_runner.py` consumes those batch commands via `_extract_model_arg`, `_upgrade_cmd_model_to_high(pi_cmd, escalated_cmd=None)`, `HUNT_REF` fallback, and `_run_reviewer_once` transient-error fallback retry (never retrying on guard deny). `~/.gemini/harness/autoloop/{autoloop_ctl.py,gov_runner.py}` symlink directly to repo `scripts/`.
- `scripts/validate_cross_cli_sync.py` adds repeatable `--exclude-target` (`pi`, `antigravity-cli`, `grok-cli`), `--exclude-reason` (must satisfy `validate_target_states` keywords `not installed`/`unsupported`/`excluded`), `--exclude-evidence`, and `--exclude-resume` to `plan`:
  - Excluded targets omit `--<prefix>-skills-root` / `--<prefix>-rule-file` and persist validated `selection: "not-applicable"`, `result: "not-applicable"`, `decision_owner: "codex"` records in `plan["targets"]`, bound into schema-v2 `plan["selection"]["excluded_targets"]` (omitted when empty for 100% backward compatibility).
  - `_active_targets(plan)` sequences `verify-prestate`, `apply`, `verify`, `verify-discovery`, `commit-target`, `restore-target`, `recover-pending`, and `verify-all` strictly over active (`required`) targets, rejects mutating/verifying a `not-applicable` target, and re-validates all target states (active + `not-applicable`) during `load_plan` and `verify-all`.
  - `references/cross-cli-sync.md` documents `--exclude-target` under Scope-bound plan mode.

## Validation and Forward-Test Plan

1. RED first: new `tests/test_autoloop_intent_scope_gates.py` (stdlib `unittest`, temp git repos like
   `tests/test_gov_runner_git_capture.py`), at minimum:
   - `test_init_req_renders_intent_split_and_run_surfaces_assumptions` (incl. byte-identical legacy output when both args empty);
   - `test_prompts_contain_assumption_and_real_chain_rules` for both profiles;
   - `test_allowed_paths_raw_parsing_and_entry_validation` (absent → `None`; quoted string, `""`, YAML multi-line list, `[1, 2` broken JSON, non-string, absolute, drive letter, backslash, `.`/`..`, `a**b` → `BLOCKED`; `[]` disabled);
   - `test_path_glob_semantics` (all examples in Decision 3.3);
   - `test_allowed_paths_veto_rename_untracked_exempt_and_fail_closed` (in-scope pass; out-of-scope rename/untracked/deletion fail with `scope_violation`; untracked req file exempt when `--cwd` is a Git subdirectory and via a symlinked `/tmp` path; untracked file in a sibling directory of a subdirectory `--cwd` is listed and vetoed; missing manifest with non-empty allowlist fails closed);
   - `test_committed_rename_source_survives_working_overwrite`;
   - `test_data_access_paths_escalate_including_impl_and_test_paths_do_not`.
2. Required commands (AGENTS.md routing/governance set):

   ```bash
   "${PYTHON_BIN:-python3}" "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py" .
   PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py .
   PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
   python3 scripts/build_codex_plugin.py . && python3 scripts/validate_distribution.py
   openspec validate harden-autoloop-intent-and-scope-gates --strict
   ```

   Also run the suite once in an environment without PyYAML (dual-parse parity, as in S10–S12).
3. Forward-tests (isolated temp repos, one per behavior):
   - fast-path: legacy requirement without new fields → no new veto, no escalation on plain `src/app.py`, unchanged result shape except `agent_assumptions: ""`.
   - strict-safety: distilled requirement with assumptions + `allowed_paths`, an out-of-scope edit → deterministic `scope_violation` FAIL without reviewer launch; `src/main/resources/mapper/OrderMapper.xml` edit → escalation recorded in `risk_escalated_paths`.
4. Multi-model gate: run both scenarios on two distinct normalized model families (e.g. `gemini-4-neon-xhigh` and `claude-opus-5-5-medium`) and record `record_kind: sim-multi-model-eval` (`dual-covered`) in `docs/iteration/BACKLOG.md`; record `record_kind: sim-slice-record` with `predicted`/`observed` per attempt.
5. Independent read-only Implementation Review and Final Review via the controlled
   `agy-readonly-review --effort high` launcher (distinct instance; executor never self-reviews).
6. Cross-CLI sync for the 4 changed portable files (`scripts/autoloop_ctl.py`, `scripts/gov_runner.py`,
   `references/autoloop-req-acceptance.md`, `templates/req-template.md`) per `references/cross-cli-sync.md`
   using the transactional subcommands of `scripts/validate_cross_cli_sync.py`:
   `plan` (scoped with `--select-file` for exactly these 4 files) → `verify-prestate` → `apply` →
   `verify` / `verify-discovery` → `commit-target` → `verify-all`.
   Companion runtime skill `${CODEX_HOME:-$HOME/.codex}/skills/autoloop/SKILL.md` is then updated and
   checked with the user-global sync script per the global rule (`sync_user_global.py --apply --converge-skills`, then `--check`).
7. Closeout: after Final Review PASS, archive the change and run `openspec validate --strict` on the
   merged main spec (Completion Contract, OpenSpec reconciliation).

## Rollback

- Structured backup before edits under a temporary directory outside discovery roots
  (`/tmp/osc-backup-<ts>/`): the in-scope repository files and the companion
  `${CODEX_HOME:-$HOME/.codex}/skills/autoloop/SKILL.md`.
- Repository rollback: restore files from that backup (destructive Git commands only with explicit user authorization).
- Runtime rollback: never hand-copy into installed skill directories; use the sync transaction's
  `restore-target` / `recover-pending` subcommands (`references/skill-iteration-loop.md` runtime-copy rule).
- Feature-level rollback without code revert: requirements without `allowed_paths`/assumptions behave as before.

## Risks / Trade-offs

- Stem suffix escalation may over-escalate unrelated names → extra `-high` compute only, zero false-PASS risk.
- Allowlist self-widening is mechanically blocked by the out-of-workspace `scope-locks/` lock (`autoloop_ctl.py` + `gov_runner.py` + AGY L0 `harness-guard.py`), with `update-scope --confirm-reason` audited to the independent reviewer (accepted residual: `--confirm-reason` cannot cryptographically verify out-of-band human intent).
- Real-chain verification is mechanically gated by `mock_only_verification` pre-checks + post-review `REAL_CHAIN_EVIDENCE: VERIFIED` override (accepted residual: a deliberately forged verify command that prints matching text without hitting a real backend relies on the independent reviewer inspecting diff & output).
- Only the single-line JSON array form is accepted; YAML list users get a clear `BLOCKED` instead of silent disablement.
