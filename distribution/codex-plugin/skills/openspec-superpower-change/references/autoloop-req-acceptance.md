# Auto-Generated Requirement Markdown & Zero-Arg `/autoloop` Closed-Loop

Author: elvis

Eliminates manual authoring of `docs/req/*.md` and `验收标准：` while preserving governed verification and independent read-only review. Daily feature/bugfix work may invoke standalone `/autoloop` directly without pre-loading the full `openspec-superpower-change` router, escalating to the OpenSpec proposal gate whenever unapproved Major or protected boundaries are touched.

## 1. Automatic Generation When Requirements Arrive (`init-req`)

Whenever a non-trivial requirement, feature slice, or multi-file change enters `openspec-superpower-change` (or is discussed before implementation) and no pending requirement `.md` / active OpenSpec change exists yet, automatically generate the standardized contract (`templates/req-template.md`) via `scripts/autoloop_ctl.py init-req`:

```bash
SKILL_ROOT="$(cd "$(dirname "<path-to-this-skill>/SKILL.md")" && pwd)"
python3 "$SKILL_ROOT/scripts/autoloop_ctl.py" init-req \
  --cwd "$PWD" \
  --slug "<short-slug>" \
  --title "<requirement title>" \
  --summary "<scope, target files, and explicit non-goals>" \
  --user-constraints "<literal user constraints, or 无>" \
  --assumptions "<agent-distilled defaults/assumptions, or 无>" \
  --allowed-path "<optional repo-relative glob, repeatable>" \
  --cmd "<deterministic test or build command>" \
  --accept "<验收标准：observable business & boundary assertions>"
```

- **Protected Repository & Worktree Placement**: `init-req` automatically writes to `docs/req/YYYY-MM-DD-<slug>.md` in normal repositories, and redirects `ai_app` (including any `ai_app-*` / `/tmp` git worktree linked to `ai_app`) to the local Obsidian workbench (`模型开发工作台/docs/req/`) so protected repositories stay clean. Always pass `--cwd "<active-worktree-or-pwd>"` pointing to the directory where code is actually being edited and verified.
- **OpenSpec Non-Negotiables Preserved**: If the requirement introduces unapproved Major/protected changes, keep the OpenSpec approval stop before mutating production code (`proposal-workflow.md` changes are also auto-matched directly under `openspec/changes/<change-id>/`). Never run `git add/commit/push/reset/clean` without explicit user authorization.

## 2. Explicit `/autoloop` Trigger: Mandatory First-Action Gate & Budget Exemption

When the user triggers `/autoloop` or `/skill:autoloop` (even with **zero arguments** in a multi-slice session):
- **Mandatory First Tool Call**: Do **not** ignore `/autoloop` due to prior-turn slice inertia (`"请回复继续"`). The first tool call MUST run `autoloop_ctl.py match --cwd "<active-worktree-or-pwd>"`.
- **Continuous Execution & Bias-to-Execute**: Within authorized scope, continue across slices without artificial step-count pauses until `autoloop_ctl.py run` reaches `PASS`, the 2-round repair breaker, or one of the 5 hard confirmation redlines (zero context with no valid pending req, external/irreversible side effects, protected client/scope-expansion boundaries, irreversible schema/API break without a recommended path, or static tool-policy `deny` where you stop once with a minimal copyable command block). When a prior turn already presented a recommended option, zero-arg `/autoloop` adopts the primary recommendation (`--assumptions` audited) and silently ignores unrelated or `skipped_stale` legacy reqs.
- **Issue-Driven Entry & Complexity Tiering**: When `/autoloop` receives an issue URL or ID, run `match --cwd "$PWD"` in parallel with read-only issue/comment inspection and baseline checks. If the user asks only for a cross-window dispatch prompt, remain strictly read-only (never invoke `init-req` or `run`). Otherwise create an isolated worktree (`/tmp/<repo>_wt_<iid>`) only when the main workspace is dirty or on a shared integration branch (reuse clean dedicated branches in place); when reusing an existing worktree, re-run `match --cwd "$WT_CWD"` before `init-req`; for non-protected repos in `/tmp` worktrees pass `--out-dir` outside the worktree so `docs/req/*.md` never pollutes `git.changed_files.txt`, and pass explicit `--cwd "$WT_CWD" --req <req_path>` to `run`. Keep iteration runs on `autoloop_ctl.py run` (letting `gov_runner.py` mechanically switch between `fast` and `fast_escalated`) and reserve `--review-profile pre-mr --base-ref origin/<target>` for final signoff:
  - *Fast-Fix*: `≤3` business files, no `gov_runner.py` high-risk path/diff signals, and no filter/routing/fallback/state-machine/multi-step pipeline changes;
  - *Standard-Issue*: `>3` business files or touching risk/filter/routing/fallback/state-machine paths; if a change stacks orthogonal capabilities or spans many modules, pause upfront with a vertical small-MR split proposal; follow `Seam & Baseline Conservation → Parameterized Adversarial Unit Tests → Real-Chain verification`;
  - *Major / Track 3*: escalate to `references/proposal-workflow.md` before writing code.

### Step 1: Auto-Match Pending Contract (`match`)
Run:
```bash
python3 "$SKILL_ROOT/scripts/autoloop_ctl.py" match --cwd "$PWD"
```
1. **If `"matched": true`**: Directly bind the matched `req_path` (`project_index` -> `docs/req/*.md` with `status != passed` -> active `openspec/changes/<change-id>/`), along with its embedded `verify_cmd` and `## 验收标准` (when matching `openspec/changes/<change-id>/`, `match` automatically chains deterministic test/validator commands declared in `proposal.md` frontmatter, `tasks.md`, or `design.md` after `openspec validate <change-id> --strict`).
2. **If `"matched": false` (`"fallback": "DISTILL_FROM_CURRENT_SESSION"`)**: Do **not** stop or ask the user to hand-write a markdown file. Immediately **distill the requirement scope, `verify_cmd`, and `## 验收标准` from the current session's conversation/context**, persist it via `autoloop_ctl.py init-req`, and proceed seamlessly. In this distill branch, `init-req` **MUST** pass both `--user-constraints` (literal constraints stated by the user, or `无`) and `--assumptions` (defaults, scope cuts, conflict interpretations, or verification depth chosen by the agent, or `无`) so the generated `## 需求与边界` cleanly separates `### 用户原话硬约束` from `### Agent 提炼默认假设`; it **MAY** pass repeatable `--allowed-path` entries whenever target files are known. (Ask at most one consolidated question only if the current session has no clear requirement or has a blocking material ambiguity.)

### Optional scope allowlist (`allowed_paths`)

- A requirement markdown frontmatter (including OpenSpec `proposal.md` and `track3_derived` requirements) may declare `allowed_paths` as a **single-line JSON array of POSIX path globs relative to the Git top-level** (written by repeatable `init-req --allowed-path`, e.g. `allowed_paths: ["src/order/**", "tests/**/test_order*.py"]`; omitted or `[]` disables the check on initial unparented contracts, while derived requirements inherit parent scope and cannot clear it with `[]`).
- `autoloop_ctl.py run` validates a present `allowed_paths` value once at entry and exits `BLOCKED` before batch dispatch on any non-array, malformed JSON, quoted string, multi-line YAML list, non-string/empty entry, absolute/drive-letter path, backslash, `.`/`..` segment, empty interior segment, or non-whole-segment `**`.
- Path-aware glob matching treats a trailing `/` as `/**` (so `packages/*/src/` matches `packages/*/src/**`); `*` and `?` stay inside one path segment, `**/` matches zero or more directories, and trailing `**` matches the whole subtree. The resolved requirement file inside the Git top-level is automatically exempt.
- Before launching the reviewer, `gov_runner.py` checks every path in `git.changed_files.txt` (both rename sides, deletions, and top-level-aligned untracked entries). Any out-of-scope path or missing manifest (e.g. non-Git directory with a non-empty allowlist) fails closed deterministically with `failure_kind: "scope_violation"` and veto prefix `越界修改（allowed_paths）`.
- `autoloop_ctl.py` maintains an out-of-workspace scope lock under `STATE_ROOT/scope-locks/` keyed by canonical `req_path` whenever non-empty `allowed_paths` are initialized via `init-req` or observed on first `run` (trust-on-first-use). Widening, deleting `allowed_paths`, or corrupting the lock file fails closed (`BLOCKED: scope_allowlist_tampered`). `gov_runner.py` re-verifies the lock SHA-256 and subset relation before launching the reviewer and records `scope_lock_status`, `scope_lock_origin`, and `scope_lock_sha256` in `receipt.json`.
- On `scope_violation`, revert or relocate out-of-scope edits rather than widening `allowed_paths`; if explicit user confirmation in the current session authorizes expanding scope, run `autoloop_ctl.py update-scope --req <path> --allowed-path <glob>... --confirm-reason "<user-confirmed reason>"` (audited in the lock history and surfaced to the reviewer).

### Mechanical real-chain verification gate (`verify_mode: real`)

- `init-req` accepts optional `--verify-mode auto|real|unit` and `--real-evidence-pattern "<regex>"`. `cmd_run` activates `require_real_chain` when `verify_mode` is `real` or when (under `auto`/default) any non-waived clause in acceptance criteria or user constraints explicitly demands a real data source, end-to-end, or live device chain; `verify_mode: unit` or explicit negation/user waivers disable it.
- When `require_real_chain` is active, `gov_runner.py` deterministically fails closed (`failure_kind: "mock_only_verification"`) on hollow verify commands (`true`/`echo`/`printf`), explicit mock-only command selectors or output markers, or missing `real_evidence_pattern` matches; auto-escalates `fast` reviews to high tier (`models.json` `fast_escalated`, with transient-error `fallback` retry); and post-verifies a mandatory `REAL_CHAIN_EVIDENCE: VERIFIED` line from the reviewer (overriding bare `PASS` to `FAIL` when absent or `MISSING`).

### Step 2: Minimal Local Implementation & Fast Check
- Implement the slice following the Four Anti-Bloat Principles and run `verify_cmd` once locally.
- **Test Reuse & Complexity Review**: Before adding adversarial/regression tests, reuse existing fixtures/parametrization or a concise shared helper rather than copying redundant boilerplate; always invoke wrappers/timeouts/budgets through real outer entrypoints. When implementation materially outgrows the approved scope or requires new cross-module state/fallback branches, pause and review the complexity tradeoff with the user before expanding further.
- **Reasoning-Tier Discipline**: Prefer restrained coding tiers for spec-bounded edits to prevent over-engineering and defensive bloat; reserve the highest reasoning tier for complex architecture, root-cause diagnosis, and final arbitration.

### Step 3: Governed Background Verification & Independent Read-Only Review (`run`)
```bash
# Default fast loop (configured fast-tier model, local three-tier baseline resolution)
python3 "$SKILL_ROOT/scripts/autoloop_ctl.py" run --cwd "$PWD"

# Pre-MR strict signoff (high reasoning, conditional hunt checklist, deterministic commit gate)
python3 "$SKILL_ROOT/scripts/autoloop_ctl.py" run \
  --cwd "$PWD" \
  --base-ref "origin/<target_branch>" \
  --commit-msg-file /tmp/commit_msg.txt \
  --review-profile pre-mr
```
- `run` resolves the matched `docs/req/*.md` (or OpenSpec change), executes `verify_cmd` via `agent-autoloop` (`govpi`), captures local-ref Git metadata (`git.meta.json`, `git.status.txt`, `git.changed_files.txt`, three-dot `git.branch_diff.patch`, `git.working_diff.patch`, compatibility `git.diff.patch`, and full `git.log.txt`) under a `2,000,000`-byte per-patch ceiling (`truncated=true` fails closed), preserves committed rename/copy sources across working-tree overwrites and aligns untracked listings to the Git top-level, enforces deterministic pre-reviewer vetoes (`missing_base_ref` when `pre-mr` omits `--base-ref`, `invalid_base_ref`, empty clean-worktree diffs, optional `allowed_paths` `scope_violation`, and portable `scripts/check_commit_text.py` + optional `--commit-policy` / `--commit-profile`), runs an isolated read-only AGY review via `agy-readonly-review` (`--output-format stream-json`, `--disable-slash-commands`, `--add-dir` scoped to evidence/req dirs; `fast` auto-escalates `-high` + `references/autoloop-review-hunt.md` on `.sql`, security/auth/migration segments/prefixes, and `mapper`/`dao`/`repository`/`connector` segments or stems including `*Impl` variants; both profiles treat `### Agent 提炼默认假设` as non-authoritative and fail when explicit real-chain acceptance is backed only by mocks/unit tests), verifies zero workspace/HEAD mutation during review, echoes `agent_assumptions` in the final JSON result, and marks the requirement `status: passed` upon `"verdict": "PASS"`.
- **Optional Per-Role Pre-MR Routing**: `models.json` MAY declare optional flat keys `pre_mr_reviewer_a`, `pre_mr_reviewer_b`, and `pre_mr_arbiter` (precedence: `pre_mr_reviewer_a/b -> pre_mr_reviewer -> pre_mr`, `pre_mr_arbiter -> pre_mr`; explicit `--model` overrides all roles uniformly). Transient model errors on dual roles evaluate a deduplicated 1-hop fallback chain `[fallback, pre_mr]` (never bypassing sandbox guard denials), and `receipt.json` records cumulative `pre_mr_execution.role_models` across both dual and `single` modes.
- **Non-AGY runtime fallback**: When `agy-readonly-review` is unavailable on a non-AGY runtime, run the local `verify_cmd` and Git diff checks first, then emit a self-contained copyable Review Prompt (citing the exact diff, `verify_cmd` output, and applicable `references/autoloop-review-hunt.md` lenses) for an independent reviewer instead of claiming Review `PASS` silently.
- **No automatic post-green simplification**: Once `autoloop_ctl.py run` returns `"verdict": "PASS"`, output the concise delivery summary (highlighting any non-empty `agent_assumptions`) and **do not** start an automatic simplification or refactor pass on the green diff. Any simplification/refactor must be a new user-requested slice with its own fresh `run`.
- On `"verdict": "FAIL"`, inspect `failure_kind`, `failure_signature`, `auto_repair_allowed`, `unresolved_high_severity_count`, and `report_path`: if `auto_repair_allowed` is `false` or `failure_kind` is `"needs_human_verify"` or `"approval_drift"`, **stop immediately without starting automatic repair** and surface the unresolved items for human verification or re-approval; if `failure_kind == "setup_or_env_error"`, fix the command/PATH environment rather than mutating product code; if `failure_kind == "scope_violation"`, revert or relocate the out-of-scope edits without widening `allowed_paths`; if `failure_kind == "mock_only_verification"`, supply a genuine real-chain verification command and output instead of mocks; stop immediately if two consecutive runs produce the identical `failure_signature`; before a second code-repair attempt, state in one sentence and directly check the shared premise assumed by the first failed fix (`Attack the Premise`). Never dismiss a same-scope `FAIL` finding that cites an exact diff `path:line` and concrete trigger path merely as "not reproduced locally" (at most 2 auto-repair rounds before stopping to report).
