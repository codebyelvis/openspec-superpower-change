# openspec-superpower-change

[English](README.md) | [简体中文](README_cn.md)

`openspec-superpower-change` v2.0 是一个面向前沿推理模型、跨 **Codex**、**Pi**、**Antigravity CLI** 与 **Grok CLI** 共享真源的显式工程变更准入闸门。它以**三轨路由（Three-Track Routing）**、确定性 `/autoloop` 验证与只读审查、四硬锚点 OpenSpec 合同及双向机械不变量校验替代面向弱模型的冗长文字仪式。

普通问答、独立只读 Review 与常规无受保护边界的小改动不会自动加载本路由。当任务显式进入本闸门，或涉及新能力、公开契约、API/Schema、安全权限、持久化、迁移、运行时控制流或工作流治理时，本闸门以极简入口严格守住审批、真实链路证据、独立审查与用户授权红线。

## 核心工作流（三轨路由 · v2.0）

| 轨道 | 适用范围 | 必需路径 |
|---|---|---|
| **Track 1 · 只读** | 技术问答、只读诊断、独立只读 Review（含显式只读 `backend-architecture-review`） | 严格只读；零文件修改、零流程仪式、禁止静默落盘独立建议文件 |
| **Track 2 · 直接变更** | 局部内部恢复型 Bug 修复、低影响非受保护配置、拼写/注释/格式、非契约文档、既有行为测试（原生对齐 `CCG-004` v7） | 直接根因修复 + 回归测试 + `/autoloop`（`references/autoloop-req-acceptance.md` 含非 AGY 环境的 `可复制 Review Prompt` 回退与 `references/autoloop-review-hunt.md`）；无需独立 Plan、Preflight JSON 或 12 段式表单 |
| **Track 3 · Major 门禁** | `references/openspec-decision-rule.md` 覆盖的全部范围（新功能、用户/运维可见行为、API/Schema/数据生命周期、安全权限、跨模块重构、运行时控制流/路由/工具暴露、Skill 工作流治理） | 单页**四硬锚点（Four Hard Anchors）** OpenSpec 提案（`references/proposal-workflow.md`；提案审查 = `CCG-004` Track 3 门禁）→ 显式用户批准 → `Single Cohesive Batch` 执行 → 新鲜终验、独立只读 Final Review `PASS`、学习收尾与 OpenSpec 归档（`references/completion-and-evidence.md`） |

## 亮点

- **前沿极简入口与防膨胀预算门禁**：`SKILL.md`（`<= 120` 行 / `<= 6,500` B）、`8` 份便携 `references/*.md`（`7` 份 v2 核心 + `1` 份 `CCG v7` 全局真源，总计 `<= 1,000` 行）与 `scripts/validate_core_gates.py`（`<= 1,200` 行）在源仓、生成插件与已同步运行时根目录均由静态校验器机械强制。
- **双向不变量防御（`INVARIANT_ANCHORS` + `LEGACY_V1_INVENTORY`）**：`scripts/validate_core_gates.py` 对全部 **12 项 `NON_RETIRABLE_INVARIANTS`** 在所属 Markdown 章节做正向可见 token 精确校验（拒绝 HTML 注释或代码块伪装），覆盖 `SKILL.md`、`references/*.md` 与 `templates/*.md` 活跃相对链接校验，并在源仓无条件校验 `docs/legacy-v1/` 归档清册（`20` 份参考 + `3` 份模板）与 `BACKLOG.md` 追加式 `sim-retirement` 留痕。
- **内置 `/autoloop` 与双路盲审 `pre-mr` 确定性门禁**：支持零参数匹配需求（`match` 内置 `--stale-days`/`--include-stale` 过期与失效工作目录 `skipped_stale` 机械过滤）或会话提炼（`init-req`）、工作区外 `allowed_paths` 防篡改路径锁、真实链路防假绿门禁（`verify_mode: auto|real|unit`）、宿主机进程组隔离与 `killpg` 清理、确定性前置否决、凭证/PEM 脱敏、防塌缩 `failure_signature`、高风险路径与 SQL 变更自动升档（`mapper/dao/repository/connector/gateway/executor`）、8 项条件猎杀透镜（5 项核心 + 3 项扩展 Pre-MR 不变量透镜 + 后修复反事实闭包）、双路独立盲审 + 中立对抗 Arbiter 裁决引擎（`scripts/pre_mr_review.py`、`--pre-mr-mode auto|dual|single`、全仓调用方符号预索引 `consumer_refs_manifest.json`、仓库事实源自动发现、`confidence >= 80` 阻塞门禁、`govpi` 自动部署与引擎缺失 Fail-Closed、60m 守护超时、单/双路 `exit 0` JSON 限流 Fallback 与补证模型粘性），以及指纹防篡改的独立只读 `agy-readonly-review`（非 AGY 环境自动回退为可复制 Review Prompt）。
- **原生 `CCG v7` 对齐与四端事务同步**：`CCG v7`（`CCG-001..CCG-016`）原生对齐三轨路由（`CCG-004`/`CCG-014`），明确区分跨端外部 Handoff 的 Codex `control-plane` 归属与单会话本地受控执行（`CCG-001`），将 `CCG-007` 对齐至审计化 `not-applicable` 排除与独立 Final Review，并经白名单化的 `scripts/validate_cross_cli_sync.py` 事务同步。
- **冷路径 Schema-6 Handoff 与断点续跑兼容**：历史外部协作与懒创建 `status.md` 续跑校验由 `scripts/legacy_handoff_validator.py` 与 `scripts/next_action.py` 机械保留，历史 v1 文字规范归档于 `docs/legacy-v1/`。

## 内置 `/autoloop` 全自动闭环与 Pre-MR 预审门禁

```bash
# 1. 自动匹配待办 docs/req/*.md 或活跃 OpenSpec 变更（默认跳过超期 >7d 或工作目录失效的旧单至 skipped_stale，可用 --stale-days / --include-stale 覆盖）
python3 scripts/autoloop_ctl.py match --cwd "$PWD"

# 2. 若未匹配到，则从当前会话上下文提炼需求与验收标准并持久化
python3 scripts/autoloop_ctl.py init-req \
  --cwd "$PWD" --slug "<slug>" --title "<需求标题>" \
  --summary "<范围与非目标>" --cmd "<验证命令>" --accept "<验收标准>"

# 3. 执行默认 fast 闭环（触及 .sql/auth/security/migration/mapper/dao/repository/connector/gateway/executor 或 SQL 变更模式自动升 -high + 条件猎杀透镜）
python3 scripts/autoloop_ctl.py run --cwd "$PWD"

# 4. 执行严格 pre-mr 预审（双路独立盲审 + 中立对抗 Arbiter + 8 项条件猎杀透镜；支持 --pre-mr-mode auto|dual|single）
python3 scripts/autoloop_ctl.py run \
  --cwd "$PWD" --base-ref "origin/<target_branch>" \
  --commit-msg-file /private/tmp/commit_msg.txt --review-profile pre-mr --pre-mr-mode auto
```

## 体系定位

| 能力 | 职责 | 归属 |
|---|---|---|
| 本地项目规则 | 仓库约束、Review 落盘、提交规范 | 项目 `AGENTS.md` / 本地文档 |
| OpenSpec | 唯一权威变更合同、场景、审批状态与四硬锚点 | `openspec/`、`references/openspec-decision-rule.md`、`references/proposal-workflow.md` |
| 日常 `/autoloop` 与 `pre-mr` 闭环 | 需求匹配/过期过滤/提炼、路径白名单锁、宿主机验证、真实链路诚实门禁、单/双路盲审与对抗裁决只读审查 | `scripts/autoloop_ctl.py`、`scripts/gov_runner.py`、`scripts/pre_mr_review.py`、`scripts/check_commit_text.py`、`references/autoloop-req-acceptance.md`、`references/autoloop-review-hunt.md` |
| 完成、证据与学习收尾 | 新鲜终验、反 Mock 真实链路诚实、Review 收口、`Confirmation Lease`、`Learning Candidate Pipeline`、`Project Learning Closeout`（`#learning-enforcement`） | `references/completion-and-evidence.md` |
| 自我演进与四端同步 | Patch/Minor/Major 分级、`#iteration-authorization`、SIM 退役溯源、S12 多模型前向评估、四端同步与 `CCG v7` | `references/self-evolution-rule.md`、`references/cross-cli-sync.md`、`references/shared-global-governance.md` |
| 冷路径 Handoff 与续跑 | Schema-6 Handoff、schema-2 evidence manifest、懒创建 `status.md` 续跑、只读下一动作查询 | `scripts/legacy_handoff_validator.py`、`scripts/next_action.py`、`docs/legacy-v1/` |
| 伴生与专项审查 | 独立 Prompt/Diff Review 与外部批次审查；显式后端架构只读评审 | `codex-brief-antigravity-review`；`backend-architecture-review` |
| openspec-superpower-change | 显式准入闸门、三轨路由、锁定 Non-Negotiables | `SKILL.md` |

## 仓库结构

```text
.
├── SKILL.md                                  # v2.0 准入闸门（<= 120 行 / <= 6,500 B）
├── references/                               # 8 份便携参考（总计 <= 1,000 行）
│   ├── openspec-decision-rule.md             # Track 3 OpenSpec 判定边界
│   ├── proposal-workflow.md                  # 四硬锚点单页提案协议（Anchor-at-Ends、状态反例前置、消费者对称性清单）
│   ├── autoloop-req-acceptance.md            # /autoloop 闭环契约（Bias-to-Execute）+ 非 AGY 回退
│   ├── autoloop-review-hunt.md               # 5 项核心 + 3 项扩展 Pre-MR 条件只读猎杀透镜
│   ├── completion-and-evidence.md            # 证据、真实链路诚实、收口与 #learning-enforcement
│   ├── self-evolution-rule.md                # 分级、#iteration-authorization、SIM 与 S12 门禁
│   ├── cross-cli-sync.md                     # 四端同步与发现清册
│   ├── shared-global-governance.md           # CCG v7 托管治理块（CCG-001..CCG-016）
│   └── cross-cli-portable-manifest.json      # 便携白名单清册（version=7）
├── scripts/
│   ├── autoloop_ctl.py                       # match（过期过滤）/ init-req / run / status / ensure / update-scope
│   ├── gov_runner.py                         # 宿主机进程隔离验证与单/双路只读审查执行器
│   ├── pre_mr_review.py                      # 双路独立盲审 + 中立对抗 Arbiter Pre-MR 裁决引擎
│   ├── check_commit_text.py                  # 便携提交文案与新增 Diff 卫生门禁
│   ├── next_action.py                        # 只读建议性状态迁移查询
│   ├── validate_core_gates.py                # v2 不变量锚点、防膨胀预算与 SIM/S12 校验器
│   ├── legacy_handoff_validator.py           # 冷路径 schema-6/续跑/重绑校验模块
│   ├── validate_cross_cli_sync.py            # 四端事务 plan/apply/verify-all
│   ├── build_codex_plugin.py                 # Codex 插件分发包生成器
│   ├── build_skillsmp_adapter.py             # SkillsMP 兼容适配器生成器
│   └── validate_distribution.py              # npm 包、插件与适配器一致性校验器
├── distribution/codex-plugin/                # 生成的 Codex 插件分发产物
├── skills/openspec-superpower-change/        # 生成的 SkillsMP 目录兼容适配器
├── templates/                                # 5 份活跃模板（OpenSpec、req、学习候选）
├── tests/                                    # 标准库单测、同步、分发、运行器与前向评估测试
└── docs/
    ├── legacy-v1/                            # 归档 v1 参考（20 份）与模板（3 份）
    ├── diagrams/                             # terminal-flow-diagram 蓝图
    ├── iteration/                            # BACKLOG.md、CURRENT.md、LOG.md、上游对照笔记
    ├── distribution.md
    ├── architecture.md
    └── workflow.md
```

## 安装与分发

仓库根目录是唯一的 Agent Skill 真源。复制或链接到运行时 skills 目录：

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
cp -R openspec-superpower-change "${CODEX_HOME:-$HOME/.codex}/skills/openspec-superpower-change"
```

关于 Agent Skills/GitHub、skills.sh、SkillsMP、Pi/npm 与 Codex 插件分发路径详见[分发与安装说明](docs/distribution.md)。根真源变更后使用 `python3 scripts/build_codex_plugin.py .` 与 `python3 scripts/build_skillsmp_adapter.py .` 刷新生成物。第三方搜索刷新为异步过程，生成、安装或 npm 发布成功不保证立即可搜索。

## 验证

修改 Skill 后运行静态校验、分发检查与双解析器测试：

```bash
/usr/bin/python3 -m py_compile scripts/*.py
"${PYTHON_BIN:-python3}" "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py" .
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py .
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_distribution.py .
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

当前受治理状态使用 schema 6，并包含不可变 Reviewer Assignment（冷路径校验由 `scripts/legacy_handoff_validator.py` 承载）。使用以下命令验证其 schema-2 evidence manifest、只读下一动作查询或项目会话断点：

```bash
# 完整外部 Handoff 状态校验（complete 强制传 --previous-status）
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py . \
  --status /project/docs/agent-collab/<change-id>/status.md \
  --artifact-root /project

# 只读建议性下一动作查询
PYTHONDONTWRITEBYTECODE=1 python3 scripts/next_action.py \
  --status /project/docs/agent-collab/<change-id>/status.md

# 本地/外部项目会话断点校验
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py . \
  --resume-status /project/docs/agent-collab/<change-id>/status.md \
  --artifact-root /project
```

冻结的 schema-4/schema-5 记录只能作为 legacy audit/drain 输入。必须单独盘点，不得交给当前 `--status` 校验，也不得迁移成 schema 6：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py . \
  --legacy-inventory-root /project \
  --legacy-inventory-output /private/tmp/legacy-drain.json
```

`quick_validate.py` 需要 PyYAML；请通过 `PYTHON_BIN` 选择可用解释器。项目校验器与测试套件同时覆盖 PyYAML 与无 PyYAML fallback。便携核心文件变动时，须通过 `scripts/validate_cross_cli_sync.py` 在全部必需运行时完成事务同步（含已审计 `not-applicable` 排除）。

## 维护说明

- 每次发布用户可见变更时同步更新 `README.md` 与 `README_cn.md`。
- 不得削弱 12 项 `NON_RETIRABLE_INVARIANTS`、审批门禁、真实链路反 Mock 证据、独立只读审查或 Git/生产红线。
- 退役受治理正文必须走 Major OpenSpec 审批、SIM `origin_anchor` 溯源并在 `docs/iteration/BACKLOG.md` 追加 `sim-retirement` 墓碑（`references/self-evolution-rule.md`）。
- 不得用目录级覆盖同步运行时与开源副本，必须走 `references/cross-cli-sync.md` 与 `scripts/validate_cross_cli_sync.py`。

## License

MIT. See [LICENSE](LICENSE).
