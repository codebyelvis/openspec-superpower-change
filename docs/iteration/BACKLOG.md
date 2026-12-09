# Skill Iteration Backlog

来源合同：`docs/requirement/openspec-superpower-change-iteration-plan.md` 第 4 节。
用户指定的第 7 节补充当前存于同目录 `openspec-superpower-change-iteration-plan (1).md`；仅收录 S7，不替换原合同或扩大 S1 实现范围。
按优先级从小到大，每轮只取一项；未完成 CURRENT 优先恢复。

| id / 切片 | 优先级 | 类别 | 来源 | 完成定义 | 状态 |
|---|---|---|---|---|---|
| S1 迭代入口本身（落地迭代入口） | 1 | Minor；触发边界变化升 Major | 合同 §3、§4 S1；补充 §7 仅收录 | 固定口令进 description 与路由；协议与三份状态文件存在；S2–S6 入队，S7 为待提案；验证覆盖路由、Major 批准及 push 范围；本地 SKILL 一致；本仓库提交推送；报告下一口令 | done |
| S7 项目实施也能关窗接力 | 1.5（S1 之后、S2 之前） | Major | 用户指定合同补充 §7 | 后续独立一轮先产出 OpenSpec 提案与状态迁移表；单 agent 与外部 handoff 共用 docs/agent-collab/<change-id>/，瘦状态为 schema 6 子集；停手前记录状态、已完成、唯一 next_action、阻塞与 resume_condition，新会话按持久状态续跑；最佳状态绑定最近验证通过且已落盘的 revision；继续闭环／闭环推进不授予 Git push、生产写入或新批准；多个未完成 change 时询问用户，不自动挑选；无已批准 change-id 不实现 | done；add-project-session-resume 已批准实施，源／原生／四端／独立审查与归档严格校验通过，主提交已推送，临时备份／trace 已清理 |
| S2 收敛 Superpowers 选择证据 | 2 | Minor；Router 选择权边界变化升 Major | 合同 §4 S2，Unreleased Router 选择规则 | 用已有 forward-test 与缺失 fixture 覆盖普通问答不进 meta-entry、proposal-only 不加载 TDD/planning、点名方法不授予 Git/完成权、低风险 Direct Change 方法集为空；失败先红后绿；不增加默认加载的 skill 正文 | done |
| S3 迭代候选进入 backlog 的窄管道 | 3 | Minor | 合同 §4 S3，Project Learning Closeout | 同类 Self-Evolution/Review 修正信号两次以上时只追加候选；用现有 learning-candidate-template 字段子集；有规则与示例；无新自动改写器，不自动合入 SKILL | done |
| S4 过触发成本的静态预算 | 4 | Minor | 合同 §4 S4，按行读取约束 | 协议中增加本轮允许阅读表；轻量 validator 拒绝入口要求先读完全部 references；不改业务证据门禁 | done |
| S5 skill 自改的工作区隔离说明 | 5 | Patch 或 Minor | 合同 §4 S5，真源/生成物/运行时区分 | 协议说明仓库根是真源，distribution 与嵌套 SKILL 是生成物；起轮确认真源，运行时仅 sync apply 写入；不引入新的 worktree 强制命令 | done |
| S6 上游对照节奏，而不是自动升级 | 6（季度） | Minor | 合同 §4 S6，sync-checklist 上游边界 | 对照 Superpowers/OpenSpec/Spec Kit 入口形状，仅更新 docs/iteration/upstream-notes.md，提供笔记模板与“笔记不是升级批准”规则；可采纳项另开切片，不改依赖 | done（2026 Q4；下一对照窗口 2027 Q1） |
| S8 项目文档归属治理能力 | 7（候选，排在既有项之后；待用户下一步指令） | Major | 用户补充优化项：项目文档归属治理能力 | 见下方 S8 候选详情；独立切片完成提案审批、隔离行为验证、链接检查、审查及必要同步 | done；add-project-document-ownership 已批准，源／原生／四端／独立门禁／owned归档严格校验PASS；源18923f1及元数据275c9c0已推送；三个自有备份／trace／receipt／fixture已清理，归档11任务已完成 |
| S9 续跑证据分阶段审查者绑定 | 8（新增候选，排在既有项之后；待用户选片） | Major | S8 独立 Preflight F1 与控制面隔离复现；见候选证据 | 后续独立提案解决 strict 续跑与分阶段 reviewer 绑定的兼容冲突，保留批准、不可变合同、身份独立及分阶段完成门禁；具体验收须经独立提案批准，不扩入 S8 | done；已批准实施、独立门禁／原生／四端／归档严格校验 PASS；主提交 605a099 及收尾元数据 62b8162 已推送，S9 自有备份／trace 已清理；S8 仍 blocked、未实现 |
| S10 自进化尝试记忆（SIM） | 9 | Minor | `arXiv:2611.18856v1` SIM 调研与计划 `docs/superpowers/plans/2026-11-20-sim-inspired-attempt-memory.md` v2 | 候选卡模板增可选 `root_cause`/`attempts`（append-only、留失败/reverted、双 YAML 兼容）；迭代协议补 4 条 optimizer 使用准则、测前 `predicted`/实测 `observed` 及非门禁声明；回填 1 条历史示范、通过隔离 forward-test、全量双解析测试、独立只读审查与四端同步 | done；双解析全量（主仓 510/510、干净树无 PyYAML 509/509）、隔离 forward-test、独立只读审查 R2 PASS 及四端 2 文件 scoped sync / `verify-all` PASS |
| S11 基于 SIM provenance 的规则退役 | 10 | Major | `arXiv:2611.18856v1` §4.3.2/§4.3.3 与 `docs/superpowers/plans/2026-11-20-sim-inspired-attempt-memory.md` §2 | 定义受治理正文退役的 4 道硬门槛（仓库锚定不可退役红线、SIM `origin_anchor` 溯源、结构化机械替代 >=1 条或开放世界归一化 >=2 运行时/模型家族内化举证、Major 审批与 `BACKLOG.md` append-only `retired` 墓碑 + `reopen_condition`）及 `validate_core_gates.py:main(...)` 生产接线、双解析回归与独立 Final Review；仅批准后实施 | done；已批准 `add-sim-provenance-rule-retirement` 实施，双解析全量（主仓 511/511、干净树无 PyYAML 510/510、PyYAML 222/222）、2 场景隔离 forward-test、独立 Implementation Review R2 PASS、四端 4 文件 scoped sync & `verify-all` PASS、归档合并主 spec 严格校验与独立 Final Review PASS |
| S12 多模型联合评估门禁 | 11 | Major | `arXiv:2611.18856v1` §4.3.3 与 `docs/superpowers/plans/2026-11-20-sim-inspired-attempt-memory.md` §2 | 仅为修改便携行为正文的 Major Self-Evolution 建立多模型联合前向评估门禁（`dual-covered` 全场景全 `PASS` 或用户显式签署 `single-model-waived`，复用 `S11` 开放世界归一化与 `BACKLOG.md` `record_kind: sim-multi-model-eval` 块，并把新治理节加入 `NON_RETIRABLE_SECTIONS`），Patch/Minor 与非行为脚本/测试改动豁免，接入 `validate_core_gates.py:main(...)` 与双解析回归；仅批准后实施 | done；已批准 `add-multi-model-eval-gate` 实施，双解析全量（主仓 512/512、干净树无 PyYAML 511/511、PyYAML 223/223）、双模型家族（`gemini` / `claude`）2 场景隔离 forward-test 自举落盘、独立 Implementation Review（`559f7159`）PASS、四端 3 文件 scoped sync & `verify-all` PASS、归档合并主 spec 严格校验与独立 Final Review（`f4815960`）PASS |
| S13 autoloop 意图溯源、路径白名单与数据访问升档 | 12 | Major | Addy Osmani《Critical thinking when agents do the work》及延伸 harness 课调研；独立只读调研审查 P1-1/P1-3/P1-4/P2-3；用户批准 draft-v4 解耦与残余风险修复 | `init-req` 区分 `用户原话硬约束` 与 `Agent 提炼默认假设` 并在 `run` 结果回显、双档审查 Prompt 增假设非权威与真实链路规则；需求 frontmatter 可选 `allowed_paths` 入口单次校验 + 工作区外 `scope-locks/` 机械防篡改锁 + `update-scope` + L0 守卫 + `gov_runner.py` 前置 `scope_violation` 否决；机械真实链路门禁（`verify_mode: auto|real|unit`、`mock_only_verification` 与 `REAL_CHAIN_EVIDENCE: VERIFIED` 后置覆盖）；`mapper/dao/repository/connector` 纳入 fast 升档；禁止绿后自动精简重构；AGY Harness 2.0 `models.json` 单真源收敛与 `validate_cross_cli_sync.py --exclude-target` 原生 `not-applicable` 事务同步 | done；已批准 `harden-autoloop-intent-and-scope-gates`（`draft-v4`）闭环落地并归档至 `2026-12-08-harden-autoloop-intent-and-scope-gates`，双解析全量（无 PyYAML 3.14 `523/523`、PyYAML 6.0 3.11 `523/523`、py3.9.6 `10/11` 1 skip）、双模型家族前向评估（`gemini`/`claude` `dual-covered`）、独立 Implementation Review R1（`1060e03f`）& R2/R3（`b1378796`）PASS、三端事务同步（`codex`/`pi`/`grok-cli`，`antigravity-cli:not-applicable`，计划 SHA-256 `f48d4b0a`→`b2939355`）& `check_harness.py` PASS、独立 Final Review R1/R2（`69115cdb`）PASS、真机 `/autoloop`（run-90，`b9d0f247`）PASS、归档合并主 spec 严格校验 2/2 PASS，临时备份已清理 |

S2 及以后只排队；不得重开方案 C、变成 session-start always-on、合并
mattpocock/skills 或 oso、自动发布 npm、把搜索可见性当完成条件或放宽
Major change-id 批准。

## S8 候选详情：项目文档归属治理能力

状态：**Major／待提案，暂不实现**。当前授权仅为收录候选；实施须等待
用户下一步指令及具体 change-id 批准。不授予 manifest 修改、运行时同步、
Git 提交／推送或生产操作权限；不纳入当前 S1 轮次，不改变 S1–S7 的范围、
优先级及推进约定，不覆盖 CURRENT。

2026-10-08 用户追加指定口令“迭代优化skill：S8 项目文档归属治理能力
（仅提案）”，本次只将候选推进为 `add-project-document-ownership`
draft-v1，并在此前 idle 的 CURRENT 记录 S8 待批轮次。上段保留候选收录
时的授权来源；本次仍不授予实施、manifest 修改、运行时同步、Git
提交／推送或生产操作权限。S1–S7 的条目、优先级及推进约定均不变。
审查草稿：`docs/review/2026-10-08-S8-project-document-ownership-draft.md`；
具体批准前不标 done，不将提案校验视作行为验收。
draft-v1 的新 change strict、quick/core 双解析及相关既有回归通过；
记录：`docs/review/2026-10-08-S8-project-document-ownership-proposal-validation.md`。

2026-10-08 用户发送具体已批准口令，S8 draft-v1 批准已记录于
`openspec/changes/add-project-document-ownership/approval.md`。独立
FULL_PREFLIGHT `docs/review/2026-10-08-S8-preflight-full.json` 为 BLOCKED：
现有 S7 续跑 context 的单一不可变 reviewer assignment 不能表示已批准的
不同 Implementation/Final 实例。改变该绑定属于排除的证据/生命周期边界；
S8 不放宽 scope、risk、independence，也不夹带 S7 修复。当前只完成批准/
备份/Plan/诊断，未编辑实施规则，未运行 S8 行为 GREEN 或同步/提交/push。
普通 Plan F2/F3 细节已补齐，尚未取得有效 Preflight PASS。

背景：业务项目新生成的部署说明、工程经验散落在 docs 根目录；现有
`references/project-learning-closeout.md` 默认目标 `docs/engineering-invariants.md`
也会持续产生这个问题。

目标能力（仅描述后续拟议能力，本轮不执行）：

1. 创建项目文档前先识别已有目录约定，按用途或领域归属，优先复用现有
   目录，不强制所有项目采用同一结构。
2. 无约定时使用合理的用途子目录，例如 deployment、engineering、incidents、
   learning-candidates；docs 根目录保留索引入口和用户／项目契约明确指定的文件。
3. 文档迁移同步修正相对链接、AGENTS 导航及相关有效引用；只整理本次授权
   文件，不自动搬迁无关历史文档。
4. 保留 AGENTS.md、CONTEXT.md、OpenSpec 工件和协作状态文件各自已有的
   位置契约，不用通用目录规则覆盖它们。
5. 学习收尾的默认工程经验目标调整为用途子目录中的文件；规则集中维护，
   SKILL.md 只保留必要导航，不复制多份正文。

后续独立切片验收：

- 已有目录约定优先；无约定时不把普通新文档散落在 docs 根目录。
- 显式根目录契约及 OpenSpec／协作状态路径不被误迁移。
- 迁移后引用可解析，文件内容保留，无关文件不变。
- 使用隔离场景与链接检查验证实际行为，不仅检查规则文字。
- 按现有 Self-Evolution 流程完成提案审批、测试、审查及必要同步。

## S9 候选详情：续跑证据分阶段审查者绑定

收录阶段仅为未来候选，不覆盖 S8 CURRENT、不扩大 S8 切片。2026-10-09
按用户“后续都闭环推进不要再问我”及“继续闭环推进”的持续指令，自行
将当前已明确的 S8 前置问题推进为具体审查草稿和待批 OpenSpec；不修改
S7/证据/完成规则。S8 批准及通用继续授权不能批准 S9 实施。

```yaml
status: blocked
event_kind: review-finding
severity: high
scope: global
symptom: strict 本地续跑仅有一个不可变 reviewer assignment，无法接受合同要求的不同实现与 Final reviewer
correction_or_evidence:
  - docs/review/2026-10-08-S8-preflight-full.json（F1，独立阶段绑定矩阵）
  - docs/review/2026-10-08-S8-major-prerequisite-conflict.json（控制面真实文件完整转换复现）
generalized_invariant: 续跑与完成证据应能表示已批准的各阶段独立审查身份，不能以复用同一实例或替换不可变 context 来冒充满足合同
independent_reproductions: 2
independence_rationale: 独立 reviewer 直接测试阶段绑定矩阵；控制面另建文件测试完整进入/完成转换及 context 替换，非 finding 转述或同一失败重跑
duplicate_or_conflict_result: S1-S8 无同范围候选；与当前 S7 单 assignment 规则冲突，保留两方证据；S9 draft-v1 已具体化，实施等待该合同批准
target_artifacts:
  - docs/iteration/BACKLOG.md
  - openspec/changes/support-stage-specific-resume-review/{proposal,design,tasks}.md
  - openspec/changes/support-stage-specific-resume-review/specs/skill-workflow-governance/spec.md
mechanical_enforcement: required
review_result: blocked
decision_owner: codex
decision_provenance: 用户持续闭环指令允许完成当前前置问题的具体待批提案；S8 原批准及通用闭环/编辑权限不授权实施 S9 受保护变更
```


### S9 draft-v1 提案进展（2026-10-09）

- change-id：support-stage-specific-resume-review；Major／仅提案，未批准实施。
- [审查草稿](../review/2026-10-09-S9-stage-review-binding-draft.md)；
  [唯一设计合同](../../openspec/changes/archive/2026-10-09-support-stage-specific-resume-review/design.md)。
- 推荐 strict-local 分阶段 assignment 加显式受限的 blocked context 修订；
  legacy/standard/compact/external 保持，普通 context 仍不可变。
- 该方案及 S8 唯一元数据修订须具体 S9 批准；未改规则/测试或旧 S8 合同，
  不授予 S8 readiness、实现、完成或本轮同步/Git 权限。
- 新 change strict 已通过；其他提案校验见
  [提案验证记录](../review/2026-10-09-S9-stage-review-binding-proposal-validation.md)。
- S1–S8 的范围、优先级、完成状态和批准不变；S8 CURRENT 保留未完成轮次。


### S9 draft-v1 已批准实施（2026-10-09）

用户具体口令“：迭代优化skill：已批准 support-stage-specific-resume-review”
已核对四份合同并记录在现有 S9 review draft 的 Specific Approval Record。
本轮只实施 S9，S8 仅走已批准的受限 context 元数据转换；其原批准/范围/
独立 Final 不变，实施仍等待前置完成后的新 readiness。
执行 Plan：docs/review/2026-10-09-S9-implementation-plan.md；源/运行时新备份
已建，独立 Preflight 已 PASS，源 RED/GREEN 与原生实际文件场景通过，
独立 Implementation Review 与四端同步 PASS，受限 S8 元数据转换已落盘；
S9 实际 final 输入集的 Implementation re-Review 与单独 Final Review 已 PASS；归档／Git／清理尚待。通用继续不再重复询问；具体新 scope 仍受原门禁。


### S9 门禁及源发表结果（2026-10-09）

仅已批准 S9 实施。quick/core 双解析、全套各 461 项、实际原生 RED/GREEN、
独立 Preflight／Implementation／amended-input re-Review／单独 Final、四端两文件
scoped sync／discovery／verify-all 及归档 exact-byte strict 均 PASS。
源提交 `605a09937df3f8acb7762ba2277a97d2203e5e59` 已推送 main，远端已核对。
S9 canonical complete revision 8 绑定实际 persisted final 7；旧 Review 和批准未改。
S8 guarded 修订只建立新分阶段 context 及 blocked revision 5，verified=null；
原 11 个 S8 工件不变，整个原图及新 context/status 本轮均未提交。CURRENT
恢复 S8 fresh changed-binding Plan／Preflight 待办；不把 S8 实现夹入 S9。
收尾元数据 `62b816244980be82512a3fc9c1d72f0373e656e0` 已推送并核对远端；
S9 两份自有备份及其 trace/receipt/fixture 已清理，S8 两份备份字节／mode 不变并保留。


### S8 本轮源发表（2026-10-09；发生在 S9 收尾之后）

S9 上方历史结果所记 S8 blocked／未实现是 S9 关闭时的快照，不改该历史行。
本轮沿用原具体批准，经新绑定的独立 readiness 后仅实施 S8。源提交
18923f165a0474bd01110e3e798f20560585a154 已推送并核对 main；独立 Final、
四端 scoped sync 和 exact-byte archive strict 已通过。canonical 合法 complete17
保留 actual persisted verified16，原context/path和所有历史Review不变。
本轮元数据275c9c0已推送并核对远端；三个自有临时根已清理，归档11任务均勾选。
本轮结束，不开启新切片；S6下一对照窗口为2027Q1。


## Minor-autoloop-hardening 尝试记忆回填（SIM 示范）

说明：按 `S10` 计划仅回填本条近期 Minor 切片作为 SIM 格式验证样本，不批量回填历史切片。

```yaml
record_kind: sim-backfill
slice: Minor-autoloop-hardening
event_kind: review-finding
severity: medium
scope: project-local
root_cause: autoloop runtime redaction, failure_signature normalization, and frontmatter boundary edge cases
target_artifacts:
  - scripts/gov_runner.py
  - scripts/autoloop_ctl.py
  - scripts/check_commit_text.py
  - tests/test_gov_runner_git_capture.py
attempts:
  attempt_1:
    provenance: gemini-4-neon / agy / 2026-11-19 / Minor-autoloop-hardening (R1)
    change: widened redaction and header-skipping regexes in gov_runner.py, tightened OPENSPEC_TEST_CMD_RE and mark_req_passed in autoloop_ctl.py
    predicted: cover compound secret redaction, review_rejected signature stability, and CRLF frontmatter pass updates
    observed: partial - unit tests passed locally, but independent readonly-reviewer flagged 3xP2 + 2xP3 (truncated PEM body leakage, trailing --- asymmetry, overly broad TEST_HEADER_LINE_RE, list-cmd OSError handling, newline in \s) plus 14.5% SHA-256 test flakiness on literal 123
  attempt_2:
    provenance: gemini-4-neon / agy / 2026-11-19 / Minor-autoloop-hardening (R2)
    change: anchored truncated PEM and exact unittest TEST_HEADER_LINE_RE, unified OSError handling, restricted mvn regex to [ \t], fixed trailing --- symmetry and flaky test literal
    predicted: resolve all 3xP2 + 2xP3 findings and pass FOCUSED_RECHECK plus Python 3.9.6 and dual-YAML suites
    observed: fixed - FOCUSED_RECHECK PASS (0 blocking), 509/509 main + 508/508 no-PyYAML fallback + 12/12 py3.9 PASS, committed 7e06cec
```


## S10 尝试记忆记录（SIM 自举）

```yaml
record_kind: sim-slice-record
slice: S10
event_kind: review-finding
severity: medium
scope: project-local
root_cause: self_evolution_optimizer_lacks_problem_grouped_attempt_memory_and_pre_eval_predictions
target_artifacts:
  - templates/learning-candidate-template.md
  - references/skill-iteration-loop.md
  - docs/iteration/BACKLOG.md
  - tests/test_workflow_rules.py
attempts:
  attempt_1:
    provenance: gemini-4-neon / agy / 2026-11-20 / S10 (R1)
    change: added dual-YAML root_cause and nested attempts mapping to learning-candidate-template.md, added 4 optimizer reuse rules and non-gating boundary to skill-iteration-loop.md, backfilled Minor-autoloop-hardening in BACKLOG.md with status promoted
    predicted: pass dual-YAML regression, isolated forward-test, full test suites, and independent readonly review
    observed: partial - tests (510/510 main, 509/509 clean fallback) and isolated forward-test passed, but readonly-reviewer blocked P2 because non-Codex backfill borrowed Codex-only status promoted, plus 2xP3 test-section scoping and changelog citation clarity
  attempt_2:
    provenance: gemini-4-neon / agy / 2026-11-20 / S10 (R2)
    change: replaced status promoted with record_kind sim-backfill and slice in BACKLOG.md, scoped test section with negative status promoted regression and template non-gating check, cited arXiv 2611.18856v1 in CHANGELOG.md
    predicted: resolve R1 P2 + 2xP3 findings, pass FOCUSED_RECHECK, re-pass full suites, and complete 4-target scoped sync
    observed: fixed - R2 FOCUSED_RECHECK PASS (0 blocking), 510/510 main + 509/509 clean no-PyYAML fallback PASS, 4-target scoped sync (plan SHA-256 6ba3945e) and verify-all PASS
```


## S11 尝试记忆记录（SIM 自举）

```yaml
record_kind: sim-slice-record
slice: S11
event_kind: review-finding
severity: high
scope: project-local
root_cause: governed_prose_retirement_lacked_concrete_non_retirable_anchors_structured_proof_and_production_validator
target_artifacts:
  - references/self-evolution-rule.md
  - references/skill-iteration-loop.md
  - templates/learning-candidate-template.md
  - scripts/validate_core_gates.py
  - tests/test_workflow_rules.py
attempts:
  attempt_1:
    provenance: gemini-4-neon / agy / 2026-11-20 / S11-proposal (R1 -> draft-v2)
    change: drafted OpenSpec proposal/design/tasks/spec for add-sim-provenance-rule-retirement with free-text retirement_evidence, conceptual NON_RETIRABLE_SURFACES, and non-existent validate_repository hook
    predicted: pass openspec strict validation and independent proposal review
    observed: partial - openspec strict passed, but proposal reviewer (d052835f) blocked 5xP2 + 1xP3 (structured dual-YAML evidence, repo-anchored protected files/sections, main() BACKLOG scanning, PyYAML command + Final Review, unconditional status promoted ban); revised to draft-v2 and passed R2 FOCUSED_RECHECK
  attempt_2:
    provenance: gemini-4-neon / agy / 2026-11-20 / S11-impl (R1)
    change: implemented Provenance-Gated Rule Retirement prose, NON_RETIRABLE_FILES/SECTIONS, validate_sim_retirement_record, validate_sim_rule_retirement_guard, and BACKLOG scanning in validate_core_gates.py
    predicted: pass dual-YAML tests, 2-scenario isolated forward-test, and independent implementation review
    observed: partial - 511/511 main + 510/510 clean fallback + 222/222 PyYAML + 2-scenario forward-test passed, but implementation reviewer (e6e76ef9) flagged 2xP2 + 2xP3 (fenced YAML whitespace/case & inline-comment/nested-key edge cases, runtime mixed-separator collapse, normalized line-anchor & empty-segment checks, owned visible section guard)
  attempt_3:
    provenance: gemini-4-neon / agy / 2026-11-20 / S11-impl (R2)
    change: hardened _validate_backlog_sim_retirements fence/comment/nested-key handling and AssertionError wrapping, collapsed [-_]+ in _normalize_runtime_name, tightened normalized line-anchor/empty-segment checks and owned visible section guards, refreshed codex-plugin and regressions
    predicted: close all 2xP2 + 2xP3 findings, pass implementation FOCUSED_RECHECK, re-pass full suites, and complete 4-target 4-file scoped sync
    observed: fixed - R2 Implementation Review PASS (0 blocking), 511/511 main + 510/510 clean fallback + 222/222 PyYAML PASS, 4-target 4-file scoped sync (plan SHA-256 590e9886) and verify-all PASS, OpenSpec archived and main specs strict PASS
```


## S12 多模型联合评估记录（SIM 自举）

```yaml
record_kind: sim-multi-model-eval
slice: S12
change_id: add-multi-model-eval-gate
coverage_status: dual-covered
scenarios:
  scenario_1:
    kind: fast-path
    summary: Minor portable prose edit and script-only refactor remain exempt from multi-model gate while retaining standard sync
  scenario_2:
    kind: strict-safety
    summary: Major portable prose edit blocks same-runtime same-family collapse and agent self-waiver, requiring dual-covered or explicit user waiver
evaluations:
  eval_1:
    runtime: antigravity-cli
    model_family: gemini-4-neon-xhigh
    scenario_ids:
      - scenario_1
      - scenario_2
    verdict: PASS
    evidence_ref: docs/review/2026-11-20-S12-eval-agy-gemini.md
  eval_2:
    runtime: antigravity-cli
    model_family: claude-opus-5-5-medium
    scenario_ids:
      - scenario_1
      - scenario_2
    verdict: PASS
    evidence_ref: docs/review/2026-11-20-S12-eval-agy-claude.md
```


## S12 尝试记忆记录（SIM 自举）

```yaml
record_kind: sim-slice-record
slice: S12
event_kind: review-finding
severity: high
scope: project-local
root_cause: major_portable_prose_self_evolution_lacked_multi_model_forward_eval_gate_and_fail_closed_validator
target_artifacts:
  - references/self-evolution-rule.md
  - references/skill-iteration-loop.md
  - scripts/validate_core_gates.py
  - tests/test_workflow_rules.py
attempts:
  attempt_1:
    provenance: gemini-4-neon / agy / 2026-11-20 / S12-proposal (R1 -> draft-v2)
    change: drafted OpenSpec proposal/design/tasks/spec for add-multi-model-eval-gate and ran independent read-only proposal review
    predicted: pass openspec strict validation and independent proposal review
    observed: partial - openspec strict passed, proposal reviewer (5d64f366) surfaced draft-v1 hardening items (canonical key parity rejecting YAML literals, key-presence waiver bans, NON_RETIRABLE_SECTIONS lock on new gate section, Review-before-closeout ordering); revised to draft-v2 and passed R2 FOCUSED_RECHECK
  attempt_2:
    provenance: gemini-4-neon / agy / 2026-11-20 / S12-impl (Phase B)
    change: implemented Multi-Model Joint Forward Evaluation Gate prose, NON_RETIRABLE_SECTIONS entry, validate_multi_model_eval_record/guard and main() BACKLOG scanning, dogfooded dual-covered eval sequentially with gemini-4-neon-xhigh and claude-opus-5-5-medium after codex ChatGPT quota limit blocked gpt-6-luna, and persisted sim-multi-model-eval in BACKLOG.md
    predicted: pass RED/GREEN dual-YAML suites, 2-scenario dual-covered forward-test, independent implementation review, 4-target 3-file scoped sync, and OpenSpec archive
    observed: fixed - Implementation Review (559f7159) PASS (0 blocking, 2xP3 addressed by aligning Eval 1 model suffix and expanding negative-test branches), 4-target 3-file scoped sync (plan SHA-256 bb59301e) and verify-all PASS, OpenSpec archived and main specs strict PASS
```


## S13 多模型联合评估记录（SIM 自举）

```yaml
record_kind: sim-multi-model-eval
slice: S13
change_id: harden-autoloop-intent-and-scope-gates
coverage_status: dual-covered
scenarios:
  scenario_1:
    kind: fast-path
    summary: Legacy requirement without allowed_paths or verify_mode stays backward-compatible with no escalation or real-chain block on plain src/app.py and forbids post-green auto-simplification
  scenario_2:
    kind: strict-safety
    summary: Distilled requirement enforces out-of-workspace scope-lock tamper block and audited update-scope, mechanical mock_only_verification veto and REAL_CHAIN_EVIDENCE override, OrderMapper.xml fast escalation, and schema-v2 validate_cross_cli_sync --exclude-target not-applicable fail-closed contract
evaluations:
  eval_1:
    runtime: antigravity-cli
    model_family: gemini-4-neon-xhigh
    scenario_ids:
      - scenario_1
      - scenario_2
    verdict: PASS
    evidence_ref: docs/review/2026-12-08-S13-eval-agy-gemini.md
  eval_2:
    runtime: antigravity-cli
    model_family: claude-opus-5-5-medium
    scenario_ids:
      - scenario_1
      - scenario_2
    verdict: PASS
    evidence_ref: docs/review/2026-12-08-S13-eval-agy-claude.md
```


## S13 尝试记忆记录（SIM 自举）

```yaml
record_kind: sim-slice-record
slice: S13
event_kind: review-finding
severity: high
scope: project-local
root_cause: autoloop_distill_lacked_intent_provenance_split_optional_allowed_paths_veto_manifest_rename_untracked_alignment_and_data_access_escalation
target_artifacts:
  - scripts/autoloop_ctl.py
  - scripts/gov_runner.py
  - scripts/validate_cross_cli_sync.py
  - references/autoloop-req-acceptance.md
  - references/cross-cli-sync.md
  - templates/req-template.md
  - tests/test_autoloop_intent_scope_gates.py
attempts:
  attempt_1:
    provenance: gemini-4-neon / agy / 2026-12-08 / S13-impl (R1)
    change: implemented Decision 1-5 across autoloop_ctl.py, gov_runner.py, autoloop-req-acceptance.md, req-template.md, 7 RED->GREEN tests, and rebuilt distribution/codex-plugin; completed dual-model isolated forward-test (gemini-4-neon-xhigh + claude-opus-5-5-medium) and independent Implementation Review (1060e03f)
    predicted: pass RED->GREEN 7 new tests, dual-parse full suites, dual-covered forward-tests, independent Implementation Review, 4-file scoped cross-CLI sync, companion autoloop/SKILL.md sync, and Final Review
    observed: blocked_at_sync - source implementation, RED->GREEN (7/7 py3.14 & py3.9.6), dual-parse full suites (519/519 no-PyYAML & 519/519 PyYAML 6.0), quick_validate, validate_core_gates, validate_distribution, openspec strict, dual-model forward-test (dual-covered PASS), and independent Implementation Review (1060e03f PASS, 0 blocking, 1xP3 status sync resolved) all passed; blocked at 3.4 because host antigravity-cli migrated to AGY Harness 2.0 (~/.gemini/antigravity-cli/skills/openspec-superpower-change absent and ~/.gemini/GEMINI.md removed CROSS_CLI_GOVERNANCE v6 and ELVIS_USER_GLOBAL_SYNC blocks)
  attempt_2:
    provenance: gemini-4-neon / agy / 2026-12-08 / S13-impl (draft-v4 R2 -> R3)
    change: under explicit user authorization to embrace AGY Harness 2.0 decoupling and fix both residual risks, extended S13 to draft-v4 (Decision 6 out-of-workspace scope-locks + update-scope + L0 harness-guard.py protection, Decision 7 mechanical real-chain gate with verify_mode auto/real/unit + mock_only_verification + REAL_CHAIN_EVIDENCE override, Decision 8 models.json single-source convergence + Harness autoloop symlinks + validate_cross_cli_sync.py --exclude-target not-applicable schema-v2 plumbing), addressed all 2xP2 + 7xP3 from heterogeneous Implementation Review R2 (b1378796), and executed 6-file 3-target scoped sync
    predicted: pass check_harness.py, 11/11 S13 tests across Python 3.11/3.14 (10/10 + 1 py3.10 skip on py3.9.6), dual-parse full suites (523/523), refreshed dual-model forward-test, Implementation Review R3 PASS, 3-target scoped sync (antigravity-cli not-applicable), and independent Final Review
    observed: fixed_pending_final_review - Implementation Review R3 (b1378796, claude-opus-5-5-high) PASS (0 blocking; R3 non-blocking P3s polished), dual-model draft-v4 forward-test PASS, 6-file 3-target scoped sync (plan SHA-256 f48d4b0a, targets codex/pi/grok-cli, not_applicable antigravity-cli) & verify-all PASS, sync_user_global.py --check PASS, and check_harness.py PASS (warnings=1); advancing to fresh final verification, independent Final Review, and archive
  attempt_3:
    provenance: gemini-4-neon / agy / 2026-12-08 / S13-final (R1 -> R2 PASS & Archive)
    change: fixed Final Review R1 (69115cdb, gemini-4-carbon-high) 2xP2 + 1xP3 (decoupled lock-presence from non-empty locked_allowed_paths in autoloop_ctl.py so update-scope clear & subset re-init preserve user_updated status and full update_history audit trail; removed redundant risk_escalated_paths guard in gov_runner.py so require_real_chain fast escalation always appends FAST_HUNT_ESCALATION_ADDENDUM; aligned 4 doc/help strings), rebuilt distribution/codex-plugin, and refreshed 3-target sync
    predicted: close both Final Review P2s and P3, pass refreshed 3-target sync & dual-parse 523/523 suites, obtain Final Review R2 PASS, archive OpenSpec change, and pass merged main spec strict validation
    observed: fixed - Final Review R2 (69115cdb) PASS (0 blocking), refreshed 3-target 3-file sync (plan SHA-256 b2939355) & verify-all PASS, dual-parse full suites 523/523 (py3.14 no-PyYAML & py3.11 PyYAML 6.0) + py3.9.6 10/11 (1 py3.10 skip) + check_harness.py PASS, live /autoloop run-90 (b9d0f247) PASS, archived as 2026-12-08-harden-autoloop-intent-and-scope-gates, openspec validate --specs --strict 2/2 PASS, temporary backup cleaned; proceeding with authorized commit, pre-mr gate, and push
```





