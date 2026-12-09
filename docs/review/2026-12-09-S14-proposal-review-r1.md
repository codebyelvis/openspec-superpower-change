# S14 Independent Proposal Review R1 (`streamline-v2-frontier-change-gate` draft-v1)

- Reviewer: `agy-readonly-review --model claude-opus-5-5-high` (conversation `442c693f-a8d9-427b-9c63-fdcf2f00e583`)
- Date: 2026-12-09

---

PROPOSAL_REVIEW_VERDICT: BLOCKED

## 发现（先列问题）

### P0：按现稿无法执行，或核心安全机制可以被绕过

**P0-1 Milestone 之间互相依赖，M1 和 M2 都没法单独验绿**
- **哪里**：[design.md:107](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L107)、[tasks.md:13](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/tasks.md#L13)、[design.md:112-113](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L112-L113)、[validate_core_gates.py:3658-3801](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L3658-L3801)。
- **M1 的问题**：M1 就把硬预算接进 `main()`，要求 `SKILL.md` 不超过 120 行或 6,500 B、references 不超过 8 个文件。当前 `SKILL.md` 是 212 行，references 有 28 个，所以 Anchor 4 的 `validate_core_gates.py .` 在 M1 一定失败。
- **M2 的问题**：M2 要把 21 份 reference 和 `final-verification-template.md` 移到 `docs/legacy-v1/`。但 `main()` 无条件 `read()` 其中 13 份 reference 和 2 个模板：`request-modes`、`approved-implementation-workflow`、`completion-contract`、`step-evidence-gate`、`handoff-contract`、`superpowers-adapter`、`skill-iteration-loop` 等。
  - `validate_skill_iteration_entry` 在 [:2643-2645](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2643-L2645) 锁死了 `SKILL.md` 的路由行。
  - `validate_native_agent_consumption` 在 [:3776-3779](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L3776-L3779) 读取 `shared-global-governance.md` 和 `sync-checklist.md`。
  - 只要这些文件被移走，validator 立刻报 `FileNotFoundError`。
- **没有排期**：M1 的 2.2–2.3 只做"抽冷模块、换常量、加预算"；M2 的 3.3 只改 `validate_cross_cli_sync.py`。D3 写了"把文字锁换成结构化检查"，但没有任何 task 去改 `main()` 里的读取和文字锁。结果是循环依赖：M1 要等 M2 瘦身才能绿，M2 又要等一个哪里都没排期的 validator 重写。
- **修法**：
  - 新增 M0：只抽 `legacy_handoff_validator.py`，并在 `validate_core_gates` 中原样重新导出，不改任何行为；在现有文字基础上全绿。
  - 把"重写 `SKILL.md` 和 references + 重写 `main()`（删除对退役文件的读取，换成不变量存在性检查）+ 硬预算 + `NON_RETIRABLE_INVARIANTS` + SIM tombstone + 测试更新"合成一个原子批次。
  - 或者让预算门在 M1 先以"当前基线只降不升"的模式运行，到 M2 再收紧到 120/8/1100。

**P0-2 `NON_RETIRABLE_INVARIANTS` 只按名字匹配、而且是选择性触发，形同虚设；还和仍然有效的锁冲突**
- **哪里**：[draft:52-59](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/docs/review/2026-12-09-S14-v2-frontier-change-gate-draft.md#L52-L59)、[delta spec:138-147, 158, 179-182](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/specs/skill-workflow-governance/spec.md#L138-L182)、[validate_core_gates.py:2774-2780](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2774-L2780)、[:2866-2891](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2866-L2891)。
- **(a) 不写记录就完全不被检查**：校验只对 BACKLOG 里已存在的记录生效。直接删掉文字或挪进 `docs/legacy-v1/`、不写 tombstone，validator 完全察觉不到。
- **(b) 换个名字就能绕过**：只比对 `target_surface` 的 slug。把包含"独立审查"的章节命名成 `#review-flow` 就能通过。
- **(c) 与现有锁冲突**：`NON_RETIRABLE_SECTIONS`（[:2681-2690](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2681-L2690)）锁了 `skill-iteration-loop.md#authorization`、`#reading-budget-for-one-round` 和 `project-learning-closeout.md#triggers`、`#enforcement-and-review`，而这些文件正在本提案的退役清单里。提案完全没提 SECTIONS 怎么处理。
  - 另外，[:2692](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2692) 的 `ccg-` 拦截词会让 v6 治理块相关章节的 tombstone 在校验时被拒，M2 的 3.4 会直接失败。
- **(d) 自我引用的悖论**：现行 [self-evolution-rule.md:121, 124, 172-181](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/self-evolution-rule.md#L121-L181) 写明"永不退役受保护文件"、"不得削弱 Non-negotiables"、"不得移除 Step Evidence Gate 签收条件"。本提案退役了 8 个受保护文件中的 6 个，并删除 `SKILL.md` 的 Non-Negotiable 条目，但没有说明这些硬性禁止如何被合法修订。
- **修法**：
  1. 新增 `INVARIANT_ANCHORS`：把每个不变量 ID 映射到 v2 中的 `file#section` 加结构化必含 token，每次运行都做正向存在性检查。
  2. 反向检查：`docs/legacy-v1/references/*` 下每个文件都必须有对应的 sim-retirement 记录（需定义整文件 slug 约定，比如 `#file`）。
  3. 明确 `NON_RETIRABLE_SECTIONS` 和 slug 拦截词的 v2 去向。
  4. 增加一张逐条处置表，覆盖 `SKILL.md` 现有 19 条 Non-Negotiable 和 self-evolution 的全部硬性禁止：保留 / 迁移到哪里 / 退役及理由。

**P0-3 M3 的验收命令注定失败，而且需要改的文件不在授权范围内**
- **哪里**：[design.md:58-59, 150](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L58-L150)、[sync_user_global.py:19-20, 143, 167-169, 189-192](file:///Users/elvis/.codex/scripts/sync_user_global.py#L19-L192)。
- **机制**：`CCG_BEGIN` 被硬编码为 `version=6`。Codex 的 `AGENTS.md`、Pi 的 `APPEND_SYSTEM.md`、Grok 和 codex-account-a 都必须各有一个 v6 块，且 SHA 与 Codex 一致。v7 一落地，`sync_user_global.py --check` 就会抛 `ValueError`。
  - `~/.codex-account-a/AGENTS.md` 不在 `validate_cross_cli_sync` 的 `TARGET_ORDER` 里（[:28](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_cross_cli_sync.py#L28)），没有任何机制把它升到 v7。
  - `sync_user_global.py` 和 codex-account-a 都不在 design 的允许修改清单里。
- **修法**：把 `sync_user_global.py`（marker 版本参数化）和 `~/.codex-account-a/AGENTS.md` 加入允许范围，并写清各目标升级的先后顺序，否则 4.4 无法验绿。

### P1：跨端爆破半径、规范矛盾、安全底线被削弱

**P1-1 `validate_cross_cli_sync.py` 会直接拒绝 v7，或悄悄丢掉 pi**
- **哪里**：[validate_cross_cli_sync.py](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_cross_cli_sync.py#L47) 的 `:47`、`:206-213`、`:214-216`、`:441-444`、`:447-452`。
- **机制**：
  - `MANAGED_RULE_INVARIANT_COUNT` 里没有 7，v7 会报 "not supported"。
  - 不变量 ID 被强制为 `CCG-xxx`，与 design 计划的 `V7-001..006` 冲突。
  - `is_v6 = version == 6` 是等值判断。任何不等于 6 的版本都会回退到 `LEGACY_TARGET_ORDER`，其中没有 pi，导致 pi 目标在 `:266` 被拒。
  - `validate_managed_rule_semantics` 只对 v6 锁正文，v7 正文完全不受约束，可以被悄悄削弱。
  - 该模块还反向 import 了 `validate_core_gates._markdown_visible_content`，拆分时必须把这个函数留在主模块里。
- **修法**：
  - 版本判断改为 `>= 6`。
  - ID 方案统一：要么沿用 `CCG-` 前缀，要么把校验器改成按前缀参数化。
  - 新增 `V7_MANAGED_RULE_BODIES` 做逐字正文锁。
  - 把 `_markdown_visible_content` 列为不可迁出的符号。

**P1-2 AGY 重新统一和现有 harness 硬约束正面冲突**
- **哪里**：[check_harness.py:45, 49-54, 67-73](file:///Users/elvis/.gemini/harness/scripts/check_harness.py#L45-L73)、[validate_cross_cli_sync.py:30-35](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_cross_cli_sync.py#L30-L35)、主 Spec [:1438-1442](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/specs/skill-workflow-governance/spec.md#L1438-L1442) 和 [:2287-2305](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/specs/skill-workflow-governance/spec.md#L2287-L2305)。
- **冲突一：v7 块写进 GEMINI.md 就失败**。antigravity-cli 的规则目标就是 `~/.gemini/GEMINI.md`。只要 AGY 是 required 目标，sync 就会写入 `CROSS_CLI_GOVERNANCE_BEGIN`，命中 `FORBIDDEN_RESIDUE`，check_harness 必然 FAIL；而且再加 1.5 KB 很可能突破 3,500 B 上限。
- **冲突二：排除 AGY 就无法挂载**。现有排除机制只能整目标排除（技能和规则一起），排除后技能也不会同步，AGY 就挂载不上。manifest 没有"同步技能但规则不适用"的模式。提案没回答 v7 进不进 GEMINI.md。
- **冲突三：退役名单**。`RETIRED_SKILLS` 里同时有 `openspec-superpower-change` 和 `codex-brief-antigravity-review`，但 manifest 会把伴随技能一起同步到 AGY。提案没决定伴随技能在 AGY 上的去留。
- **冲突四：机制错位**。`check_harness.py` 只做检查，不做挂载（design:126 写的是"check_harness re-mounts"）；它要求核心技能是指向 harness 的 symlink，而 cross-cli sync 走的是复制加 SHA 校验，两种方式没有对齐。
- **修法**：
  - 推荐方案：manifest 增加按目标的 `managed_rule: not-applicable`，GEMINI.md 只保留 L1 原生精简文字、不放 marker。
  - 明确 AGY 两个技能根的挂载方式（复制加 parity 或 symlink），并让 check_harness 做"openspec 已挂载且 SHA 一致"的正向检查。
  - 决定伴随技能的去留。

**P1-3 退役 spec-lite 会让 AGY 丢掉 Major 变更的自动触发**
- **哪里**：[delta spec:39-47](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/specs/skill-workflow-governance/spec.md#L39-L47)、[SKILL.md:3](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/SKILL.md#L3)。
- **机制**：spec-lite 按内容触发（涉及 API、Schema、权限等就加载）；openspec-superpower-change 的 frontmatter 是"只在用户显式点名时加载"。退役 spec-lite 后，AGY 上的 Major 变更不再自动进入 Track 3，这是安全底线的回退。GEMINI.md 里"重变更 → spec-lite"那一行也成了悬空指针。
- **修法**：二选一。要么保留 spec-lite，只把它改成指向 Track 3 的薄触发器；要么单独审批扩大 v2 的触发范围（这属于 trigger scope 变更，按规则是 Major）。

**P1-4 OpenSpec 边界被收窄，违反"不削弱审批"**
- **哪里**：[delta spec:20-23, 89](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/specs/skill-workflow-governance/spec.md#L20-L89)、[draft:45](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/docs/review/2026-12-09-S14-v2-frontier-change-gate-draft.md#L45)。
- **机制**：Track 3 清单漏掉了"新功能、公共或运维可见行为、runtime 控制流、路由或工具暴露"。Track 2 还允许"有边界的本地 feature"直接实现。这与 [openspec-decision-rule.md:5, 16, 20](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/openspec-decision-rule.md#L5-L20) 和 [SKILL.md:64-69](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/SKILL.md#L64-L69) 冲突。
- **修法**：Track 3 直接引用 `openspec-decision-rule.md` 的完整清单；Track 2 只限"恢复既有行为、内部、本地"的变更。

**P1-5 不变量清单漏掉了真正的底线，完成权归属悬空**
- **哪里**：[draft:52-59](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/docs/review/2026-12-09-S14-v2-frontier-change-gate-draft.md#L52-L59)。
- **清单缺失项**：
  - 平台权限不能替代业务授权（[SKILL.md:192-193](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/SKILL.md#L192-L193)、CCG-011、主 Spec :462-490）。
  - 必需运行时未同步完就不得宣称完成（[SKILL.md:194-195](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/SKILL.md#L194-L195)、CCG-007）。
  - 执行者不能审查自己（CCG-003、主 Spec :318-322）。
  - 敏感数据不得同步（[self-evolution-rule.md:128-129](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/self-evolution-rule.md#L128-L129)）。
  - 用户指令不豁免受保护边界（[SKILL.md:199-205](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/SKILL.md#L199-L205)）。
  - 自我修改前必须备份（self-evolution-rule.md:118）。
- **完成权悬空**：v2 删掉了"只有 Codex control-plane 能做最终决定"（SKILL.md:190-191），但没有写由谁来宣布完成。而 `validate_cross_cli_sync.py` 的 [:494](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_cross_cli_sync.py#L494) 和 [:528](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_cross_cli_sync.py#L528) 仍强制 `decision_owner == "codex"`，文字和代码不一致。
- **修法**：把上述各项补进不变量清单；明确写出 v2 的完成权归属规则。

**P1-6 主 Spec 合并后会自相矛盾（只改 3 条、新增 2 条远远不够）**

合并后仍有效但与 v2 冲突的 Requirement（行号均指 [主 Spec](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/specs/skill-workflow-governance/spec.md)）：

| 主 Spec 行号 | 内容 | 与 v2 的冲突 |
|---|---|---|
| :97-101 | 每条实现路径都要做 Preflight Review | Track 2 不做 Preflight |
| :291-302 | Codex 为唯一 owner，schema-4 | 多 CLI 平等、AGY 也作为主线 |
| :385-395 | 治理块在 Codex、AGY、Grok 上保持一致 | AGY 的 GEMINI.md 禁止该 marker |
| :462-490 | Confirmation Lease | 对应 reference 被退役 |
| :634-679、:1149-1239 | Superpowers 路由 | adapter 被退役，CCG-014 被删 |
| :893-921 | Router 拥有 Completion Contract | 对应文件被替换 |
| :930-944 | Companion 的 schema-6 "SHALL remain unchanged" | 依赖的 handoff 材料被退役 |
| :1037-1049 | Caveman Lite | `response-patterns.md` 被退役 |
| :1709-1713 | 点名要求 `approved-implementation-workflow.md` | 该文件被退役 |
| :1754-1771 | next_action 必须复用 `validate_core_gates.py` 中的表 | 这些表将迁到冷模块 |
| :1930-1937 | 点名要求 `project-learning-closeout.md` | 该文件被退役 |
| :2043-2087 | 多模型评估守卫读取 `skill-iteration-loop.md` | 该文件被合并 |

- **修法**：
  - 推荐：新建独立 capability `skill-workflow-governance-v2`，把旧 capability 整体标为 superseded 或归档。
  - 或者在 delta 里逐条写 REMOVED/MODIFIED，并附一张"旧 Requirement → v2 处置"映射表。

**P1-7 硬编码依赖没有覆盖到**
- [next_action.py:17-29](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/next_action.py#L17-L29) 从 `validate_core_gates` 导入 11 个 legacy 符号（`ALLOWED_TRANSITIONS`、`extract_handoff_contract` 等）。拆分后必须重新导出，否则直接 ImportError。
- 新冷模块的打包问题：
  - 它不在 manifest 里（[manifest:35-36](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/cross-cli-portable-manifest.json#L35-L36) 只发 `validate_core_gates` 和 `next_action`），运行时副本的 `--status` 会断。
  - 它也不在 [package.json:29-40](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/package.json#L29-L40) 里，npm 包同样会断。
  - [validate_distribution.py:22-33, 157](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_distribution.py#L22-L157) 要求文件列表精确匹配，加了也要两边同步改；而 `package.json` 不在允许修改清单里。
- [tests/run_native_agent_governance_forward_tests.py:55-57](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/tests/run_native_agent_governance_forward_tests.py#L55-L57) 硬编码了将退役的两份 reference，这个文件不在允许清单里。
- `managed_rules.source`（[manifest:67](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/cross-cli-portable-manifest.json#L67)）指向将退役的 `shared-global-governance.md`。如果迁到 `docs/` 下，会被 `PORTABLE_TOP_LEVEL` 拒绝（[:38](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_cross_cli_sync.py#L38)、[:205](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_cross_cli_sync.py#L205)）。
- **修法**：把以上文件全部纳入 Anchor 1 允许范围，并为每一项增加对应的 task。

**P1-8 Claude 的统一没有任何机制**
- **机制**：
  - `sync_user_global.py` 的 [:32-36](file:///Users/elvis/.codex/scripts/sync_user_global.py#L32-L36) 把 openspec 排除在 cc 的技能同步之外。
  - [:194](file:///Users/elvis/.codex/scripts/sync_user_global.py#L194) 禁止 `CLAUDE.md` 出现 `CROSS_CLI_GOVERNANCE`。
  - `TARGET_ORDER` 里没有 claude。
  - 提案（proposal:15, 41）和 delta spec:224 却都声称统一了 Claude。
- **修法**：要么删掉 Claude 的统一声明，要么补上同步机制和对应的 task。

**P1-9 迭代口令的 push 授权范围会变成悬空引用**
- **机制**：固定迭代口令的 push 租约锚定在 `references/skill-iteration-loop.md`，见 [self-evolution-rule.md:108-116](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/self-evolution-rule.md#L108-L116)、项目 `AGENTS.md` 和 [SKILL.md:3, 48](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/SKILL.md#L3-L48)。这个文件被合并后，Git 授权范围的锚点就失效了。
- **修法**：明确新锚点位置，并同步修改 `AGENTS.md` 和 `validate_skill_iteration_entry`。

**P1-10 声称每个 milestone 都有独立审查，tasks 里却只在 M3 安排**
- **机制**：[proposal:54](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/proposal.md#L54) 写了"每个 milestone 都做独立审查"，但 [tasks.md:27, 29](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/tasks.md#L27-L29) 只在 M3 安排了审查。M1 改的是退役守卫本身，M2 会在一个未经审查的守卫上继续施工。
- **修法**：每个 milestone 末尾增加一次独立只读审查，并把 PASS 作为进入下一个 milestone 的门槛。

### P2：事实不一致和验收缺口

- **库存数字对不上**：保留 6 份 + 退役 21 份 = 27，与"28"不符；design:77 说 manifest 有 24 份 reference，实际是 23 份。需要一份逐文件的精确清单。
- **预算口径不一致**：spec:197 只统计 manifest 中声明的文件，Anchor 4 却用 `ls references/*.md`，两者结果会不同。另外 manifest 文件本身不在自己的发布清单里，运行时和插件根目录拿不到 manifest，预算门无法评估。
- **缺少验收断言**：spec 要求热核心不超过 1,000 行，Anchor 4 没有对应断言；也没有指定前向评估用哪个 runner、命令是什么。
- **证据顺序问题**：M2 写 tombstone 时，如果用 `cross-model-internalized`，所需证据要到 M3 才产出；需要提前确定每条记录用哪种 basis。
- **回滚覆盖不全**：GEMINI.md、AGY 两个技能根、codex-account-a、`sync_user_global.py` 都不在 sync 回执覆盖范围内，需要逐项列出备份。
- **审批状态自相矛盾**：proposal:60 写"strict 校验已 PASS"，tasks 1.3 却还没勾选。
- **Track 2 的表述问题**：Track 2 依赖 AGY 专有的 `agy-readonly-review`，在其他运行时上缺这个工具时怎么办没有写；`allowed_paths` 在 S13 中是可选项，"必有路径白名单"的说法夸大了。

## 拆分建议

建议拆成 4 个 change-id，并出 draft-v2：

| 切片 | 内容 | 性质 |
|---|---|---|
| S14a | 抽冷模块并重新导出；manifest、package、distribution 加入新模块；不改任何行为 | Minor，可直接验绿 |
| S14b | v2 文字 + `main()` 重写 + 不变量正反向检查 + 硬预算 + tombstone + 独立 v2 capability spec | Major，原子批次 |
| S14c | 治理块 v7（正文锁、`>= 6` 判断、按目标的规则开关）+ `sync_user_global` + codex-account-a + 伴随技能去留 | Major |
| S14d | AGY 统一（spec-lite 去留、check_harness、GEMINI.md、两个技能根） | 需单独审批，改动在仓库外 |

## 结论：BLOCKED
- 3 个 P0：milestone 循环依赖导致无法验绿；退役守卫可被绕过；M3 验收命令注定失败且依赖未授权文件。
- 10 个 P1：分布在跨端同步、AGY 统一、主 Spec 一致性和安全底线四个方面。

## 我实际核对了什么
- **完整读过**：本次变更的 5 份文件。
- **按段读过**：`SKILL.md`、manifest、`self-evolution-rule.md`、`package.json`、`validate_core_gates.py`（2630-3070、3600-3877）、`validate_cross_cli_sync.py`（1-700）、`validate_distribution.py`、`build_codex_plugin.py`（1-200）、`next_action.py`（1-80）、主 Spec 全文、`check_harness.py`、`sync_user_global.py`，以及部分测试和 runner 文件。
- 以上全部是只读的源码审阅，没有执行任何测试或命令。

## 残留风险
- `codex-brief-antigravity-review` 仓库超出了只读工作区，读取被拦截，伴随技能对 openspec reference 的硬依赖没有核实。
- 没读到的部分可能还有其他硬编码依赖：`validate_cross_cli_sync.py` 第 700 行之后约 6,300 行、`build_skillsmp_adapter.py`、`test_harness_v2.py`。
- GEMINI.md 当前的确切字节数没有测量，"超出 3,500 B"属于推断。

