# Design: harden-pi-antigravity-guard-and-evidence-read

## Context

This change implements the two approved `openspec-superpower-change` slices from the independent cache-hit & governance architecture review:
1. Security boundary hardening against third-party `pi-antigravity` OAuth mounts and stray Pi extensions at both command-construction time (`autoloop_ctl.py`) and serialized-batch execution time (`gov_runner.py`).
2. Bounded raw-evidence reading instructions inside the four existing autoloop review prompts (`autoloop_ctl.py`, `pre_mr_review.py`) without introducing synthetic summary files or weakening PASS / `require_real_chain` gates.

---

## Anchor 1: Allowed & Forbidden File Scope

### Allowed Editable Source Files (Post-Approval Only)

| File | Scope |
|---|---|
| `scripts/autoloop_ctl.py` | Delete `PI_ANTIGRAVITY_EXT` (`L179`); fail closed in `build_pi_cmd()` (`L1640-1660`); refine evidence-reading bullets in pre-mr single & fast prompts (`L2024-2052`) |
| `scripts/gov_runner.py` | Expand `GUARD_DENY_ERR_RE` (`L141-145`); recognize `--provider=` in `_infer_cmd_driver()` (`L400-410`); enforce `_check_forbidden_driver_cmd()` at top of `_prepare_driver_invocation()` (`L2149-2162`); tighten `pre_err` accounting & telemetry (`L2238-2270`, `L2542-2550`, `L2583`) and align single-path `started` with `meta_started_emitted` (`L2663`) |
| `scripts/pre_mr_review.py` | Refine evidence-reading bullets in `build_blind_reviewer_prompt()` (`L1313-1320`) and `build_arbiter_prompt()` (`L1468-1470`) only (no control-flow edits) |
| `tests/test_autoloop_driver_routing.py` | Add SEC-01..SEC-09 & GOV-01..GOV-04 regressions (including started-primary -> preflight-blocked fallback and `meta_started_emitted` alignment) |
| `tests/test_pre_mr_review.py` | Add LOG-01..LOG-04 (including `require_real_chain=True`) & GOV-05..GOV-06 regressions |
| `distribution/codex-plugin/**` | Regenerated exclusively via `python3 scripts/build_codex_plugin.py .` (never hand-edited) |
| Closeout ledgers & synced runtimes | Post-PASS only: `CHANGELOG.md`, `docs/iteration/{BACKLOG,CURRENT,LOG}.md`, OpenSpec archive, and scoped runtime copies via `scripts/validate_cross_cli_sync.py` |

### Forbidden Files & Hard Non-Goals

- **Untouched governed surfaces**: `SKILL.md` (47/120 lines, 5,995/6,500 B), all 8 `references/*.md` files (498/1,000 lines), `templates/*.md`, `scripts/legacy_handoff_validator.py`, `scripts/risk_classifier.py`, `scripts/pi_readonly_guard.ts`, `scripts/pi_readonly_system_prompt.txt`, `scripts/validate_core_gates.py`, `Non-Negotiables`, `INVARIANT_ANCHORS`, `CCG v7`, and live `~/.gemini/harness/config/models.json`.
- **Explicitly excluded mechanisms**: `warm_resume_session`, `warm_resume_driver`, cross-batch session indexing, recent FAIL receipt auto-lookup, 210s TTL heuristics, `expected_resume` contract alteration, `agent.ts` resume changes, session-expiry automatic cold-retry, full prompt static prefix reordering, `verify.summary` / `verify.compact.json` / INFO regex filters / raw stdout truncation, third-party OAuth forwarding, and keepalive empty-request pinging.
- **Sibling repo separation**: `/Users/elvis/file/develop/opensource/agy-harness/README.md` (B1) is handled outside this repository's OpenSpec scope and never coupled into this repository's commits or mirrors.

---

## Anchor 2: Target Interfaces, Exact Code Facts & Failure-Path Pre-Mortem

### 2.1 Interface & Behavioral Contracts

1. **`scripts/autoloop_ctl.py:179,1640-1660`**:
   - Delete module constant `PI_ANTIGRAVITY_EXT`.
   - Keep `def build_pi_cmd(model_spec: str) -> list[str]:` unchanged in signature.
   - After `parsed = parse_model_spec(model_spec)`, immediately enforce:
     ```python
     if parsed["driver"] != "pi":
         raise ValueError(f"build_pi_cmd refuses Antigravity model: {model_spec!r}")
     ```
   - Remove the `if provider == "antigravity" and PI_ANTIGRAVITY_EXT.is_file():` mount branch; keep all Pi L0 isolation flags (`--no-mcp`, `--no-extensions`, `-e <guard_ts>`, `--no-skills`, `--no-context-files`, `--no-prompt-templates`, `--system-prompt`, `--append-system-prompt`, `--tools read`) intact.
2. **`scripts/gov_runner.py:141-145,400-410,2149-2270,2542-2550,2583,2663`**:
   - Add pure helper `_check_forbidden_driver_cmd(base_cmd: list[str], *, cmd_driver: str) -> str | None` defending against legacy serialized batches and misconfiguration:
     - Scans **every token** in `base_cmd` (never stopping at first match):
       - Provider check (applied across ALL commands regardless of driver; exact CLI flag names `--provider` / `--provider=`, case-insensitive stripped value): reject `--provider` followed by a value with `.strip().lower() == "antigravity"` or any token starting with `--provider=` whose value has `.strip().lower() == "antigravity"`.
       - Closed extension allowlist (exact CLI flag names `-e`, `--extension`, `-e=`, `--extension=`): for Pi driver commands, every extension argument MUST be non-empty and resolve to exact basename `pi_readonly_guard.ts` (`Path(val.replace("\\", "/")).name == "pi_readonly_guard.ts"`), rejecting dangling `-e`/`--extension` with no value, empty `-e=`/`--extension=`, `pi-antigravity`, `pi-antigravity-*`, and any other third-party extension; for non-Pi commands, also reject any extension argument mentioning `pi-antigravity` while avoiding false-blocking unrelated wrapper flags. (Confirmed via full-repo search: zero production commands or existing tests pass any `-e`/`--extension` other than `pi_readonly_guard.ts` into `gov_runner.py`.)
     - Returns `None` when clean, or `"BLOCKED (autoloop-driver-guard): <specific reason>"`.
   - Expand `GUARD_DENY_ERR_RE` (`L141-145`) with a single clean token `autoloop-driver-guard` (covering `BLOCKED (autoloop-driver-guard): ...` without redundant alternatives).
   - Update `_infer_cmd_driver()` (`L400-410`) so exact-prefix `--provider=` is also recognized as Pi driver for accurate telemetry.
   - Invoke `_check_forbidden_driver_cmd(base_cmd)` at the **top** of `_prepare_driver_invocation()` (`L2149-2162`), strictly BEFORE driver branching, Pi prompt file creation, and subprocess launch; keep `_prepare_driver_invocation()` signature and 6-tuple return `(full_cmd, cmd_driver, stdin_file, extra_env, reset_reason, pre_err)` unchanged.
   - In `_run_one()` (`L2238-2270`):
     - When `pre_err is not None`: write `pre_err + "\n"` to `stderr_file`, classify via `_classify_invocation_error(r_code=4, stderr_text=pre_err, ok_resp=False, resp_err=pre_err)`, record the attempt in `attempts_log`, and return **before** mutating `executed_drivers_set` or calling `_run_cli_cmd()`.
     - Move `executed_drivers_set.add(_driver_to_product(cmd_drv))` strictly after `if pre_err is not None:`. (Confirmed via full-repo search: zero existing tests assert `executed_drivers` on `context_overflow` `pre_err`, and `pre_err` never emits `receipt.json`.)
   - **Honest `started` & Abort Semantics (Single and Dual Unified, No `pre_mr_review.py` Control-Flow Changes)**:
     - Keep existing `gov_runner.py:2610-2618` and `L2688-2698` abort branches intact—do NOT fabricate `started=True` when no CLI subprocess ever started:
       - **Primary (and all prior roles) preflight-blocked (`meta_started_emitted == False`)**: exits `4` with `meta(started=False)`, diagnostic written to `stderr_file` + `sys.stderr`, zero `receipt.json`, zero fallback (100% consistent with existing `context_overflow` `pre_err` at `L2182-2190`).
       - **Primary or sibling role already started (`meta_started_emitted == True`), then fallback or later role is preflight-blocked**: align single-path `started = res["started"] or meta_started_emitted` (`L2663`) with dual-path `started = meta_started_emitted` (`L2588`). Because `meta(started=True)` was already emitted on disk during the started attempt, `L2611`/`L2689` truthfully writes `report-abort.md` containing `BLOCKED (autoloop-driver-guard)` (`meta(started=True, finished=True)`, exit `0`, zero `receipt.json`) when `allow_rerun` is false, and exits `4` when `allow_rerun` is true. Note: this single-path alignment (`res["started"] or meta_started_emitted`) also prevents non-guard fallbacks that fail before `init` from falsely clearing `started=True` after `meta(started=True)` was already persisted, matching dual-path behavior; cover both paths in tests.
   - **Clean Blocked-Command Telemetry (`gov_runner.py:2542-2550,2583`)**:
     - In `_invoke_role`, when `r_code != 0 and res["error_class"] == "guard_denied" and not res["started"]`, do not overwrite `last_role_argv` with the never-executed forbidden command; at `L2583`, when `last_role_argv` is empty and `arbiter_base_cmd` is forbidden, write `[]` (or skip dumping the forbidden argv) rather than surfacing a blocked command as executed in `cli.argv.json`, while keeping the blocked attempt accurately recorded in `role_models[role_root]["attempts"]`.
3. **Bounded Evidence-Reading Prompts (`scripts/autoloop_ctl.py:2024-2052`, `scripts/pre_mr_review.py:1313-1320,1468-1470`)**:
   - Refine the existing verification and diff material bullets in-place (adding compact 1–2 line reading guidance directly to those bullets, no new prompt section/module and no summary files):
     - 验证日志优先分段核查退出码、结果汇总及失败上下文，证据不足时继续读取原文；不得凭摘要、局部片段或退出码单独判定 PASS（且不得削弱 `require_real_chain` 真实链路核验）。
     - 补丁优先读取与当前变更范围对应的文件，避免重复全文读取等价副本；Arbiter 优先按候选定位核查对应原文，证据缺失时继续核查原文。
   - Preserve 100% of raw evidence paths, role identifiers (`role=reviewer_a`, `role=reviewer_b`, `role=arbiter`, `profile=fast`, `profile=pre-mr`), `AUTOLOOP_VERDICT:`, JSON Schema, `require_real_chain` (`pre_mr_review.py:1460-1461`), `hunt_ref`, and `{READ_TOOL}`.

### 2.2 Upstream/Downstream Consumer Symmetry Inventory

| Boundary | Producers / Callers | Consumers / Validators | Symmetry Guarantee |
|---|---|---|---|
| `build_pi_cmd(model_spec)` | `build_role_cmd()` (`autoloop_ctl.py:1683-1688`), direct unit callers | `cmd_run()` (`L1997-2019,2116-2122`), `tests/test_autoloop_driver_routing.py` | Symmetric with `build_agy_cmd()` (`L1666-1667`): both fail closed with `ValueError` on mismatched driver |
| Persisted batch `*_pi_cmd` arrays | Legacy/misconfigured batches, `cmd_run()`, test fixtures | `gov_runner.py` single (`L2646`), escalated (`L1933,1945,2646`), fallback (`L2334,2462,2504,2643,2649`), dual A/B/arbiter (`L2458-2504`) | Every production role path converges on `_execute_with_driver_and_fallback()` -> `_prepare_driver_invocation()` (`L2621` is test `stub` mode only) |
| `GUARD_DENY_ERR_RE` & `NON_FALLBACK_ERROR_CLASSES` | `_prepare_driver_invocation()` `pre_err`, `pi_readonly_guard.ts`, `agy-readonly-review` | `_classify_invocation_error()` (`L558-582`), fallback gate (`L2328-2332`), `report-abort.md` | `guard_denied` evaluated first, never falls back, never produces `receipt.json` |
| `started` / `meta_started_emitted` | `_run_cli_cmd()` (`L2117-2122`) | Dual abort (`L2588,2611`) and single abort (`L2663,2689`) | Both paths use `meta_started_emitted` so `started` reflects actual CLI launch truth without fabricating `started=True` on pure preflight rejections |
| Review prompt contracts | `autoloop_ctl.py:2024-2052`, `pre_mr_review.py:1313-1320,1468-1470` | `gov_runner.py` `{RAW}`/`{CWD}`/`{READ_TOOL}` renderers (`L1932,2160`), `test_pre_mr_review.py` & `test_autoloop_driver_routing.py` simulators | All role markers, file paths, `{READ_TOOL}`, JSON Schema, `require_real_chain`, and `AUTOLOOP_VERDICT:` preserved |
| Distribution & portable runtimes | `scripts/build_codex_plugin.py`, `scripts/validate_cross_cli_sync.py` | `distribution/codex-plugin/skills/openspec-superpower-change/scripts/*`, `codex`/`pi`/`grok-cli` runtime copies | Generated via canonical script and verified byte-identical via `cmp` + `validate_distribution.py` + `verify-all` |

### 2.3 Failure-Path Pre-Mortem (Concrete `path:line` Counterexamples)

```text
[batch *_pi_cmd]
   └─▶ _execute_with_driver_and_fallback() (gov_runner.py:2217)
         └─▶ _run_one() (L2238)
               └─▶ _prepare_driver_invocation() (L2149)
                     ├─ forbidden argv? ──▶ pre_err ("BLOCKED (autoloop-driver-guard): ...")
                     │                       ├─ write stderr_file, skip executed_drivers_set, skip Popen
                     │                       ├─ _classify_invocation_error() => "guard_denied" (NON_FALLBACK)
                     │                       └─ no prior CLI started => exit 4 (meta started=False, no receipt)
                     │                          prior CLI started (meta_started_emitted) => report-abort.md, exit 0
                     └─ clean argv ───────▶ driver dispatch (agy / pi) => _run_cli_cmd()
```

1. **Repeated / equals-form provider smuggling (`gov_runner.py:387-395,400-410`)**: `_extract_flag_arg(cmd, "--provider")` stops at the first occurrence, and `_infer_cmd_driver()` only checks `"--provider" in cmd`. A legacy argv `["/custom/bin", "--provider", "openai-codex", "--provider=Antigravity", "--model", "x"]` would bypass single-value inspection and misclassify the driver. **Mitigation**: `_check_forbidden_driver_cmd()` iterates all argv indices for both `--provider <v>` and `--provider=<v>` (value lowercased) at the top of `_prepare_driver_invocation()` before driver branching, and `_infer_cmd_driver()` recognizes `--provider=`.
2. **Blacklist regex gap & path false positives (`gov_runner.py:2149`)**: A regex blacklist for `pi-antigravity` misses variants like `pi-antigravity-fork`, while substring checks false-positive on `/tmp/test-pi-antigravity/pi_readonly_guard.ts`. **Mitigation**: enforce a closed allowlist on `-e`/`--extension`/`-e=`/`--extension=` accepting ONLY basename `pi_readonly_guard.ts` (zero regex, zero false positives, catches all stray extensions).
3. **Started primary -> blocked fallback losing `started=True` in single path (`gov_runner.py:2359-2361,2663,2689`)**: If primary AGY emits `init` (`meta_started_emitted=True`) and fails with HTTP 429, and legacy `fallback_pi_cmd` is preflight-blocked (`res["started"]=False`), single-path `L2663` currently drops `started=True` even though `meta(started=True)` was already persisted (while dual-path `L2588` already reads `meta_started_emitted`). **Mitigation**: set single-path `started = res["started"] or meta_started_emitted` (`L2663`), unifying both paths honestly without fabricating `started=True` when no CLI ever started.
4. **Preflight `executed_drivers_set` & `cli.argv.json` contamination (`gov_runner.py:2249,2542-2550,2583`)**: Adding `_driver_to_product(cmd_drv)` before checking `pre_err` records a never-launched driver, and overwriting `last_role_argv` or falling back to `arbiter_base_cmd` at `L2583` surfaces a blocked command in `cli.argv.json`. **Mitigation**: move `executed_drivers_set.add(...)` after `if pre_err is not None:` and avoid writing preflight-blocked commands into `last_role_argv` / `cli.argv.json`.

---

## Anchor 3: Cohesive Execution Batch

Execute as a **`Single Cohesive Batch`** after explicit `已批准 harden-pi-antigravity-guard-and-evidence-read` and structured pre-edit backup outside skill discovery roots:
1. Implement A1–A2 (`scripts/autoloop_ctl.py`), A3–A4 (`scripts/gov_runner.py`), and A5–A6 (`scripts/autoloop_ctl.py`, `scripts/pre_mr_review.py`).
2. Add regression tests A7–A8 (`tests/test_autoloop_driver_routing.py`, `tests/test_pre_mr_review.py`) covering SEC-01..SEC-09, GOV-01..GOV-06, and LOG-01..LOG-04 (including `require_real_chain=True` and single/dual `meta_started_emitted` alignment).
3. Rebuild `distribution/codex-plugin` via `python3 scripts/build_codex_plugin.py .`.
4. Run Anchor 4 three-stage verification, independent read-only Implementation Review, scoped cross-CLI runtime sync (`references/cross-cli-sync.md`), independent read-only Final Review, and OpenSpec archive.

---

## Anchor 4: Exact Verification Commands & Three-Stage Assertions

### Stage 1: Seam, Mirror & Budget Conservation

```bash
cd /Users/elvis/file/develop/opensource/openspec-superpower-change
export PYTHONDONTWRITEBYTECODE=1
python3 scripts/build_codex_plugin.py .
"${PYTHON_BIN:-/opt/anaconda3/bin/python3}" "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py" .
python3 scripts/validate_core_gates.py .
python3 -S scripts/validate_core_gates.py .
python3 scripts/validate_distribution.py .
mirror=distribution/codex-plugin/skills/openspec-superpower-change
for script in autoloop_ctl.py gov_runner.py pre_mr_review.py; do cmp "scripts/$script" "$mirror/scripts/$script" || exit 1; done
wc -lc SKILL.md references/*.md
```

Assertions: all validators exit `0`; `SKILL.md` stays `47` lines / `5,995` B; `references/*.md` stays `8` files / `498` lines; all three mirrored scripts match canonical copies byte-for-byte; zero third-party mount statements remain in `scripts/autoloop_ctl.py`.

### Stage 2: Parameterized Adversarial Unit & Integration Tests (Outer Entrypoints)

```bash
cd /Users/elvis/file/develop/opensource/openspec-superpower-change
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_autoloop_driver_routing.py' -v
python3 -m unittest discover -s tests -p 'test_pre_mr_review.py' -v
python3 -m unittest discover -s tests -v
python3 -S -m unittest discover -s tests -v
```

Assertions: every SEC-01..SEC-09, GOV-01..GOV-06, and LOG-01..LOG-04 scenario passes through real `build_pi_cmd()`, `build_role_cmd()`, `gov_runner.py` subprocess CLI invocation, and `pre_mr_review.py` prompt/arbitration entrypoints under both default Python and dependency-free `python3 -S`.

### Stage 3: Cross-CLI Runtime Sync Parity & Independent Review

- Scoped runtime sync (`scripts/validate_cross_cli_sync.py` `plan`/`apply`/`verify-all` for the 3 changed portable scripts across `codex`, `pi`, `grok-cli`, documenting `antigravity-cli` parity status) + dual-parser `validate_core_gates.py` on every synced runtime root.
- Independent read-only Implementation Review & Final Review `PASS` (no synthetic model probing).

### Rollback Path

- Pre-edit structured backup stored under `/tmp/osc-sec-evidence-backup-<ts>/` (outside every skill discovery directory); restore canonical scripts/tests + re-run `scripts/build_codex_plugin.py .` and runtime sync rollback if needed; remove temporary backup only after PASS and rollback decision closeout.
