# S14c Proposal Review R1 (`gemini-4-carbon-medium`)

- Reviewer: `gemini-4-carbon-medium` via `agy-readonly-review` (read-only sandbox)
- Pre-review workspace SHA-256: `831c78c64baf12a16d95a4b1cd15077501862a520749cc33c714a78ce3bfc05b`
- Post-review workspace SHA-256: `831c78c64baf12a16d95a4b1cd15077501862a520749cc33c714a78ce3bfc05b` (`mutated=False`)

---

PROPOSAL_REVIEW_VERDICT: FAIL

| 审计维度 | 判定 | 核心证据与结论 |
|---|---|---|
| 1. `CCG v7` 契约精度与 `SKILL.md` / `INVARIANT_ANCHORS` / `v6` 兼容 | **FAIL (`P1`)** | 方向与 12 项 `INVARIANT_ANCHORS` 无冲突（`CCG-007` 改为 `independent Final Review` 亦消除了与 `CCG-002/016` 四端平等评审权的旧矛盾），但 [design.md:57-68](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md#L57-L68) 仅给出摘要表，未在获批前冻结将写入 4 个宿主机全局规则文件及 `V7_*_BODIES` 的 `CCG-001/004/007/014` 逐字定稿。 |
| 2. `validate_cross_cli_sync.py` `v6→v7` 与清单兼容 | **PASS (`P2` 加固)** | `L47/60-118/214/443/6086/6409` 硬编码识别完整；需补充 `version >= 8` fail-closed 分支，并区分「合成 `v6` 夹具测试原样保留」与「读取仓库实时 manifest/SSOT 的断言升至 `v7`」。 |
| 3. `L21–1600` 迁入 `legacy_handoff_validator.py` 与 `1,200` 行上限 | **FAIL (`P1`)** | 算术与符号绑定存在实锤缺口：`2,780 - 1,580 = 1,200` 行（零余量），叠加 `templates/*.md` 扫描后将直接突破 `CORE_GATES_MAX_LINES = 1200`；且 [legacy_handoff_validator.py:12-18](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/legacy_handoff_validator.py#L12-L18) 缺少 `yaml` 等 `L1–20` 依赖导入，迁入后 `yaml_load` 会触发 `NameError`。 |
| 4. 退役 `direct-change-rule.md`、模板修复与 `templates/*.md` 断链扫描 | **PASS (含清理项)** | `references/direct-change-rule.md#file` 满足 `NON_RETIRABLE_*` 与 `validate_legacy_archive_provenance` 全部约束；[validate_core_gates.py:2225-2241](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2225-L2241) `_ACTIVE_LINK_RE` 原生支持 `../references/`，且 `learning-candidate-template.md` 保留了 `## Rules` 必检 token。 |
| 5. 仓外推广与回滚原子性（3 端同步 / 隔离 / `codex-account-a` / `sync_user_global.py`） | **FAIL (`P1`)** | 编排顺序有阻塞隐患：先 `apply` 新 `validate_core_gates.py`（限制 `<= 8` 文件且禁 `direct-change-rule.md`）再隔离旧文件，会使 3 端运行时处于违规态（若 `apply` 内含目标校验则直接失败回滚）；且 Anchor 4 漏写 `validate_cross_cli_sync.py verify-all` 命令与 `--select-file` 完整文件集。 |
| 6. S12 `dual-covered` 前向评测与 OpenSpec `RENAMED`/`MODIFIED` 规范卫生 | **PASS (`P2` 加固)** | `openspec validate --strict` 已通过，`gemini-4-neon-xhigh` 与 `claude-opus-5-5-high` 经 `_normalize_model_family` 归一化为 `gemini`/`claude`（2 家族合规）；但 Anchor 1 留有文件分支歧义，且同日（`2026-12-09`）运行 `run_v2_frontier_forward_tests.py` 需防覆盖 `S14b` 评测证据文件。 |

---

### Findings

#### `P0`
- 无。

#### `P1`（阻塞批准，需在 `draft-v2` 收口）

1. **[P1-1] 未冻结 `CCG v7` 四条变更条款（`CCG-001/004/007/014`）的逐字定稿文本**
   - **位置**：[design.md:57-68](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md#L57-L68)、[references/shared-global-governance.md:1-70](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/shared-global-governance.md#L1-L70)
   - **触发机制与影响**：`references/shared-global-governance.md` 属于永久不可退役全局真源（`NON_RETIRABLE_FILES`），实施时将逐字注入 `~/.codex/AGENTS.md`、`~/.pi/agent/APPEND_SYSTEM.md`、`~/.grok/AGENTS.md`、`~/.codex-account-a/AGENTS.md` 并硬化进 `V7_MANAGED_RULE_BODIES` / `V7_NATIVE_CONSUMPTION_BODIES`。当前 `design.md` §2.1 仅用表格概述语义，未冻结逐字英文段落；批准 `draft-v1` 等同于在未锁定跨端宪法正文的情况下授权写 4 个宿主全局提示词文件，且易在实现时与 [validate_core_gates.py:2127](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2127)（`completion-and-evidence.md` 必含 `"cannot self-authorize"`, `"CCG-001"`）产生措辞漂移。
   - **最小修复**：在 `design.md` §2.1 冻结 `CCG-001`、`CCG-004`、`CCG-007`、`CCG-014` 四段完整逐字正文，明确其余 12 条（`CCG-002/003/005/006/008/009/010/011/012/013/015/016`）与 `CCG v6` 逐字一致。

2. **[P1-2] `CORE_GATES_MAX_LINES = 1200` 行数算术矛盾 + `legacy_handoff_validator.py` 缺失 `yaml` 等前置导入与精确切片边界契约**
   - **位置**：[design.md:74-86](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md#L74-L86)、[scripts/validate_core_gates.py:2058](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2058)、[scripts/validate_core_gates.py:2230-2241](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2230-L2241)、[scripts/legacy_handoff_validator.py:12-19](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/legacy_handoff_validator.py#L12-L19)
   - **触发机制与影响**：
     1. **行数算术越界**：`validate_core_gates.py` 现共 `2,780` 行（`L1–20` 头部 `20` 行 + `L21–1600` 共享核 `1,580` 行 + `L1601–2780` 活跃逻辑 `1,180` 行）。仅移走 `L21–1600` 后剩余 `20 + 1,180 = 1,200` 行（零余量，并非 `design.md:84` 所称 `~1,150` 行）；再加入 `validate_reference_links` 的 `templates/*.md` 扫描（约 +5 行）与 `"direct-change-rule.md"` 清单（+1 行），减去 `validate_ccg_v6_bridge` 中 `direct_stub` 的 6 行后仍卡在 `~1,200` 行临界点或直接超限报错。
     2. **`NameError` 与字节切片边界**：`L21–1600` 必须与兄弟仓 `validate_templates.py` 保持 `75,245` B 逐字节一致（`text.split("START =", 1)[1].split("def validate_frontmatter", 1)[0]`），内部不可改写一字节；但 [legacy_handoff_validator.py:12-17](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/legacy_handoff_validator.py#L12-L17) 未导入 `yaml`（及 `L1–20` 中被 `L21–1600` 引用的标准库符号），直接迁入会导致 `yaml_load` 报 `NameError: name 'yaml' is not defined`。同时 `yaml_load` 迁入后绑定的是 `legacy_handoff_validator.yaml` 而非 `validate_core_gates.yaml`。
   - **最小修复**：
     1. 在 `design.md` §2.2 明确将 `validate_core_gates.py:2719-2770` 的 52 行冷路径 CLI 分支（`--legacy-inventory-root` / `--resume-status` / `--status`）一并委托给 `legacy_handoff_validator.py`（使 `validate_core_gates.py` 稳定降至 `~1,150` 行、`<= 1,200` 行留有 ~50 行安全余量）；
     2. 明确 `legacy_handoff_validator.py` 在 `START =` 之前补齐 `L1–20` 所需全部导入（含 `try: import yaml ...`），且 `# END_SHARED_HANDOFF_CORE` 前的尾部换行须令 `split("START =", 1)[1].split("# END_SHARED_HANDOFF_CORE", 1)[0]` 精确等于 `75,245` B；并在 `L6-9` docstring 注明 `yaml_load` 解析自 `legacy_handoff_validator.yaml`（而 `_load_governed_frontmatter` 仍留在 `validate_core_gates.py` 响应 `test_workflow_rules.py:1223` 的 `validator.yaml = None` 补丁）。

3. **[P1-3] 仓外 3 端同步与隔离顺序隐患 + Anchor 4 缺失 `verify-all` 与 `codex-account-a` 校验命令**
   - **位置**：[design.md:113](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md#L113)、[design.md:154-173](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md#L154-L173)、[tasks.md:21](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/tasks.md#L21)、[specs/skill-workflow-governance-v2/spec.md:154-157](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/specs/skill-workflow-governance-v2/spec.md#L154-L157)
   - **触发机制与影响**：
     1. 提案把「隔离 3 端运行时残留 `references/direct-change-rule.md`」排在 `validate_cross_cli_sync.py` `apply` **之后**。一旦 `apply` 将新 `validate_core_gates.py`（`PORTABLE_REFS_MAX_FILES = 8` 且禁止 `LEGACY_V1_REFERENCES` 中的 `direct-change-rule.md`）写入运行时，在隔离执行前 3 端均处于 `refs=9` 违规状态；若 `apply` 内联触发目标校验将直接失败回滚。
     2. [design.md:113](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md#L113) 与 [spec.md:173](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/specs/skill-workflow-governance-v2/spec.md#L173) 要求通过 `validate_cross_cli_sync.py verify-all` 并保证 `~/.codex-account-a/AGENTS.md` `0o644` 权限与块外零字节改动，但 Anchor 4 命令块（`L154-173`）漏掉了 `validate_cross_cli_sync.py verify-all` 命令与 `codex-account-a` 断言，也未显式列出 `--select-file` 需覆盖的全部变更便携文件（含 2 个修改的 `templates/*.md` 与便携 `scripts/*.py`）。
   - **最小修复**：将「把 3 端 `references/direct-change-rule.md` 移入 `/tmp/osc-s14c-backup-<ts>/quarantined-runtime-stale/<target>/references/`」调整到备份完成后、`validate_cross_cli_sync.py` `apply` **之前**（回滚时从该目录逆向移回）；并在 Anchor 4 Command 6 中补齐完整的 `validate_cross_cli_sync.py` `verify-all` 命令、精确 `--select-file` 清单以及 `~/.codex-account-a/AGENTS.md` `0o644` + 块外字节 SHA-256 不变断言。

---

#### `P2`（建议在 `draft-v2` 一并收紧）

4. **[P2-1] Anchor 1 文件范围存在“二选一”分叉 + 同日运行 `run_v2_frontier_forward_tests.py` 覆盖 `S14b` 证据风险**
   - **位置**：[design.md:34](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md#L34)、[design.md:110](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md#L110)、[design.md:152](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md#L152)
   - **机制与最小修复**：`design.md:34` 写了 `extend tests/run_v2_frontier_forward_tests.py ... or add tests/run_s14c_ccg_v7_forward_tests.py`，使 Anchor 1 允许文件列表不确定；且当前日期仍为 `2026-12-09`（与 `S14b` 同日），若 `Anchor 4 Command 5` 未传入 `--slice S14c`（或独立输出前缀），可能覆盖 `S14b` `BACKLOG.md` 引用的 `docs/review/2026-12-09-S14b-eval-*` 证据文件。建议在 `design.md` 唯一锁定复用 `tests/run_v2_frontier_forward_tests.py`（增加 `--slice S14c` 或新场景集开关，保留原 8 个场景不变，并冻结新增 4 个 `CCG v7` 场景 ID 与 `fast-path`/`strict-safety`/`adversarial` `kind`）。

5. **[P2-2] `validate_managed_rule_semantics` 未来版本上限 fail-closed 与 `test_cross_cli_sync.py` 实时 vs 夹具测试区分**
   - **位置**：[design.md:29](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md#L29)、[design.md:69](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md#L69)
   - **机制与最小修复**：`scripts/validate_cross_cli_sync.py:443` 原为 `if version != 6: return True`（仅为兼容历史 `v1..v5`）。升至 `v7` 时应改为 `if version < 6: return True`，对 `6` 与 `7` 显式校验，对 `version >= 8` 抛 `ValueError` fail-closed；同时在 `design.md:69` 注明 `tests/test_cross_cli_sync.py` 中基于合成 `v6` 夹具的测试保持不变，而直接读取仓库实时 `manifest`/`shared-global-governance.md` 的断言同步升至 `v7`（并保留独立 `v6` 夹具覆盖）。

---

#### `Observation`

6. **[Observation-1] 清理同处死常量与 Spec 场景标题笔误**
   - **位置**：[scripts/validate_core_gates.py:2058](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2058)、[scripts/validate_core_gates.py:2094-2096](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2094-L2096)、[specs/skill-workflow-governance-v2/spec.md:164](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/specs/skill-workflow-governance-v2/spec.md#L164)
   - **说明**：`validate_ccg_v6_bridge` 升级为 `validate_ccg_v7_governance` 后应同步删除死常量 `DIRECT_CHANGE_STUB_MAX_LINES = 25`；`HISTORICAL_PORTABLE_V1_PATHS` 已由 `LEGACY_V1_REFERENCES - NON_PORTABLE_LEGACY_V1_REFERENCES` 自动推导，无需手工重复枚举；`spec.md:164` 场景标题 `clean 9-file parity` 建议改为 `clean 8-reference parity` 以与正文 `8 references + 5 templates` 对齐。

---

**Verification Scope & Residual Risks**:
- **核验范围**：只读核验 `upgrade-ccg-v7-and-complete-v2-slimming` 全部 5 个 OpenSpec 工件、`references/shared-global-governance.md`、`SKILL.md`，以及靶向核对 `scripts/validate_core_gates.py:1981-2704` 与 `scripts/legacy_handoff_validator.py:1-120`。
- **残余风险**：未全量读取其余 3 个保留模板（`design-template.md` / `proposal-template.md` / `req-template.md`）与 `validate_cross_cli_sync.py` 主体实现；实施阶段开启 `templates/*.md` 断链扫描及执行预隔离后，将由双解析器 `validate_core_gates.py` 与 `verify-all` 确定性兜底。
