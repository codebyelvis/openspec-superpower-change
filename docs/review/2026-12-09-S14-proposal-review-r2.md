# S14a Implementation & S14b Proposal Review R2 (Independent Read-Only)

- Reviewer: `claude-opus-5-5-high` (via `agy-readonly-review`, read-only sandbox)
- Conversation ID: `442c693f-a8d9-427b-9c63-fdcf2f00e583`
- Post-Review SHA-256 Mutation Check: `0` mutations (`14/14` files identical)

---

S14A_REVIEW_VERDICT: PASS
S14B_PROPOSAL_REVIEW_VERDICT: BLOCKED

S14a 的拆分做得干净，可以直接通过。S14b draft-v2 关掉了 R1 的大部分问题，但新引入 1 个 P0 和 4 个 P1，现在还不能进入你的审批门禁。

---

## 一、S14a 代码实现审查：PASS

**核实结果**
- **冷模块的加载和绑定**：
  - 加载器在 `def validate_frontmatter` 之后（[validate_core_gates.py:1614-1621](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L1614-L1621)）。
  - 绑定在 [:3000-3001](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L3000-L3001)，用 `globals().update(bind_core_globals(globals()))`。
  - [legacy_handoff_validator.py:39-80](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/legacy_handoff_validator.py#L39-L80) 导出 26 个符号；它回调主模块时，统一通过 `_core(name)` 去查主模块的全局变量。
- **前 1,600 行的冻结区**：`validate_transition` 和 `_validate_legacy_transition` 仍在 [:1585-1599](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L1585-L1599)，新增代码都在 1600 行之后。
  - 原文件中 `_normalize_runtime_name` 在 2723 行，现在在 2664 行，净减 59 行，和"删掉约 69 行 `probe_transition_candidate`、加 10 行加载器"对得上。
- **`main()` 无行为变更**：[:3033-3248](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L3033-L3248) 的逻辑和 R1 时一致。`_resume_*`、`validate_resume_record` 等通过重新导出的全局名字调用。
- **`next_action.py` 不受影响**：它导入的 11 个符号全部可以拿到，[test_next_action.py:95-106](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/tests/test_next_action.py#L95-L106) 用 `assertIs` 校验同一对象。
- **Grok 外部换绑测试的 patch 仍然生效**：[test_external_grok_control_plane.py:67-69](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/tests/test_external_grok_control_plane.py#L67-L69) patch 的是主模块的 `_external_rebind_pin_path`；冷模块在 [legacy_handoff_validator.py:500](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/legacy_handoff_validator.py#L500) 通过 `_CORE_NS.get` 去取这个函数，所以 patch 能传进去。
- **打包三处已同步**：
  - [manifest:36](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/cross-cli-portable-manifest.json#L36)
  - [package.json:33](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/package.json#L33)
  - [validate_distribution.py:26](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_distribution.py#L26)
- **插件副本**：`distribution/codex-plugin/.../validate_core_gates.py` 的 3000-3001 行与仓库一致；`legacy_handoff_validator.py` 副本的末尾也一致。证据包给出两边 SHA 相同（`b0f0958…`、`30b74f1…`）。
- **新测试**：[test_workflow_rules.py:6986-6994](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/tests/test_workflow_rules.py#L6986-L6994) 逐个校验导出符号的对象一致性，并校验 `_markdown_visible_content` 仍在主模块。
- **越界检查**：证据包的 diff stat 只有 6 个已跟踪文件，没有 `SKILL.md`、`references/*.md`、`autoloop_ctl` / `gov_runner` / `check_commit_text` / `validate_cross_cli_sync`。

**S14a 的 P2 观察（不阻塞）**
1. **docstring 说过头了**：[legacy_handoff_validator.py:6-8](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/legacy_handoff_validator.py#L6-L8) 声称"测试 monkeypatch 在任何导入方式下都完全一致"，实际上只有 `_external_rebind_pin_path` 走了 `_CORE_NS` 转发。
   - 冷模块内部互相调用时用的是冷模块自己的全局名字，例如 `_external_owner_move` → `_load_external_rebind_pin`（[:599](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/legacy_handoff_validator.py#L599)）、`validate_resume_record` → `_resume_loaded`。
   - 所以 patch 主模块里的这些名字，内部调用不会受影响。现有 524 个测试都不依赖这一点。
   - 修法：把 docstring 改成如实描述。
2. **加载时机与同步风险**：[:3000](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L3000) 在导入时就加载冷模块，不是懒加载，作为零行为变更没问题。但以后做按文件选择的部分同步时，必须把 `validate_core_gates.py` 和 `legacy_handoff_validator.py` 一起选，否则运行时副本一导入就失败。
3. **运行时尚未同步**：S14a 还没有同步到 Codex、Pi、Grok。按 CCG-007，可以说"仓库内本地验证通过"，但不能说"可移植优化已完成"。

---

## 二、R1 发现逐条核销（S14b draft-v2）

| ID | 状态 | 实证依据 |
|---|---|---|
| P0-1 | CLOSED | S14a 已独立落地；S14b 把重写文字、重写 `main()`、预算门放进同一批次（[design.md:159-163](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L159-L163)、[tasks.md:14](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/tasks.md#L14)） |
| P0-2 | PARTIAL | 正向和反向检查、SECTIONS 迁移、处置表都已补上（[design.md:93-146](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L93-L146)）；但锚点的必含 token 没有冻结、反向检查有条件触发，见新 P1-4 |
| P0-3 | CLOSED | v7 和 `sync_user_global.py` 推迟到 S14c，S14b 不动 v6（[proposal.md:11, 42](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/proposal.md#L11-L42)、[design.md:44-49](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L44-L49)） |
| P1-1 | CLOSED | `validate_cross_cli_sync.py` 不改，且保留 `_markdown_visible_content`（[design.md:33, 45](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L33-L45)） |
| P1-2 | CLOSED | AGY 推迟到 S14d；S14b 用 `--exclude-target antigravity-cli`（[design.md:14, 41](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L14-L41)） |
| P1-3 | CLOSED | S14d 把 spec-lite 改成指向 Track 3 的薄触发器（[proposal.md:12](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/proposal.md#L12)） |
| P1-4 | CLOSED | Track 3 引用完整清单，Track 2 限于恢复既有行为（[v2 spec:12-31](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/specs/skill-workflow-governance-v2/spec.md#L12-L31)） |
| P1-5 | PARTIAL | 12 项不变量已补全（[design.md:99-110](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L99-L110)）；但本地完成权（[v2 spec:33-39](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/specs/skill-workflow-governance-v2/spec.md#L33-L39)）和仍然生效的 CCG-001 冲突，见新 P1-1 |
| P1-6 | PARTIAL | 新建了 v2 capability，但 delta 只有 MODIFIED 3 条，没有一条 REMOVED；"标记为 superseded"在 OpenSpec 里没有对应机制，见新 P1-3 |
| P1-7 | PARTIAL | 打包和 `next_action` 已由 S14a 关闭，几个 runner 已列入允许范围（[design.md:35](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L35)）；但新引入了禁改测试读取被迁移文件的问题，见新 P0-1 |
| P1-8 | CLOSED | Claude 的处置推迟到 S14c，S14b 不再声称统一 Claude |
| P1-9 | CLOSED | 推送租约改锚到 `#iteration-authorization`，`AGENTS.md` 纳入范围（[design.md:37, 109, 115](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L37-L115)、[v2 spec:84-87](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/specs/skill-workflow-governance-v2/spec.md#L84-L87)） |
| P1-10 | CLOSED | 单一批次，后接独立 Implementation Review 和 Final Review（[tasks.md:22, 24](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/tasks.md#L22-L24)）；S14a 由本次独立审查 |
| P2-1 | CLOSED | 27 份逐文件清单（[design.md:56-89](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L56-L89)）；manifest 实有 23 份 `.md`；4 份不在 manifest 中的文件已逐一确认存在 |
| P2-2 | CLOSED | 预算直接按 `root/` 统计，不依赖 manifest（[v2 spec:106-113](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/specs/skill-workflow-governance-v2/spec.md#L106-L113)、[design.md:192-195](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L192-L195)） |
| P2-3 | CLOSED | 加了 2,800 行断言，并指定了 runner 路径（[design.md:196, 213](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L196-L213)） |
| P2-4 | PARTIAL | 已改为"先做前向评测、再写 tombstone"（[design.md:164-170](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L164-L170)）；但评测证据的有效性有问题，见新 P1-2 |
| P2-5 | CLOSED | 回滚方案逐项列出（[design.md:218-224](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L218-L224)） |
| P2-6 | CLOSED | tasks 1.3 把 strict 校验和审批合在一项；证据包 :27-28 显示两条 strict 命令都 exit 0 |
| P2-7 | PARTIAL | [design.md:216](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L216) 说"`autoloop-req-acceptance.md` 已支持复制 Review Prompt 兜底"，与事实不符，见新 P2-1 |

合计：CLOSED 13 项，PARTIAL 7 项，OPEN 0 项。

---

## 三、S14b 新发现

### P0

**P0-1 两个禁改测试读取的 `handoff-contract.md` 正是要迁走的文件，验收必然失败**
- **冲突在哪**：
  - [design.md:47](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L47) 要求 `tests/test_next_action.py` 和 `tests/test_external_grok_control_plane.py` 不改动也必须通过。
  - [design.md:74](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L74) 要把 `references/handoff-contract.md` 迁到 `docs/legacy-v1/`。
- **失败机制**：
  - [test_next_action.py:20, 78](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/tests/test_next_action.py#L20-L78) 在 `setUpClass` 里读这个文件，7 个用例会全部 ERROR。
  - [test_external_grok_control_plane.py:64-66](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/tests/test_external_grok_control_plane.py#L64-L66) 在 `setUp` 里读这个文件，所有用例都会 ERROR。
  - [design.md:203](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L203) 的 Anchor 4 第 3 步专门跑这两个文件。
- **修法（二选一）**：
  - 把 schema-6 模板保留在一个可读路径（例如 `tests/fixtures/handoff-contract.md`）。允许这两个测试只改 fixture 路径这一行，并把禁改清单的措辞改成"行为断言不改"。
  - 或者暂不迁移 `handoff-contract.md`，同时说明它在预算中怎么计数。

### P1

**P1-1 仍然生效的 CCG v6 治理块与 v2 内容矛盾，而且包含悬空指针**
- **根因**：S14b 保留 v6 并禁止修改 `validate_cross_cli_sync.py`。v6 的 CCG-004 和 CCG-014 正文被 [validate_cross_cli_sync.py:95-118](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_cross_cli_sync.py#L95-L118) 逐字锁定，S14b 改不了它们，但 S14b 改掉了它们所依赖的内容。
- **矛盾点**：
  - **CCG-004**（[shared-global-governance.md:12-18](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/shared-global-governance.md#L12-L18)）写着"Compact local Direct Change follows `references/direct-change-rule.md`"。这个文件在 [design.md:72](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L72) 被迁走，指针悬空。
  - CCG-004 还要求"Compact Direct Change 以外的实现走 Preflight Review"，而 v2 Track 3 没有 Preflight。
  - **CCG-014**（[:46-53](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/shared-global-governance.md#L46-L53)）要求所有改状态的工作都经过 Router 的 Gate 0。而 [design.md:167](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L167) 的评测场景 2 断言"没有 Gate 0 摩擦"。
  - **CCG-001**（[:1-5](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/shared-global-governance.md#L1-L5)）规定 Codex 是最终完成的唯一 owner，没有限定场景。而 [v2 spec:35-37](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/specs/skill-workflow-governance-v2/spec.md#L35-L37) 允许本地的"executing controller"自行宣布完成。
  - CCG-011（Confirmation Lease）、CCG-012（Learning Candidate Pipeline）、CCG-015（Project Learning Closeout）里的术语，对应的定义文件全部被迁走。
- **影响**：每个 Codex、Pi、Grok 会话的 `AGENTS.md` 里，都会同时有优先级更高的 v6 规则和 v2 skill，二者互相冲突。S12 评测在真实运行时里也无法得到一致的结论。
- **修法**：
  - 在 S14c 之前保留 `direct-change-rule.md`。可以压缩成不超过 20 行的薄文件，并把它和 `shared-global-governance.md` 一起列为"v6 固定、不计入预算"的文件。
  - 在 v2 的 `SKILL.md` 里写明对应关系：Track 2 = CCG-004 的 compact Direct Change；Track 3 的 Four-Anchor 独立提案审查 = CCG-004 的 Preflight Review；保留一行 Gate 0；本地完成权从属于 CCG-001。
  - 在 `completion-and-evidence.md` 里定义 Confirmation Lease、Learning Candidate Pipeline、Project Learning Closeout 这三个术语。
  - 或者把 S14c 调到 S14b 之前。

**P1-2 S12 双模型评测的证据无法区分行为，却被拿来当 tombstone 的退役依据**
- **评测工具决定了结果**：[design.md:165](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L165) 用 `agy-readonly-review` 跑评测，这个工具本身就由只读 hook 强制禁止写入。所以"Track 1 零修改"一定通过，"Track 2 直接修复"根本无法观察到。
- **证据和退役对象对不上**：9 份 `cross-model-internalized` 的 tombstone（[design.md](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L69-L87) 第 9、12、13、16、17、19、20、22、25、27 行）对应的规则，比如 Caveman Lite、Superpowers 路由、request-modes，不在 4 个场景的覆盖范围内。
  - `validate_sim_retirement_record`（[validate_core_gates.py:2690](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_core_gates.py#L2690) 起）只检查证据的结构，不检查它和退役对象是否相关，所以无关的探针也能通过。
- **修法**：
  - 评测改在可写的隔离沙箱里进行，例如临时 git worktree 加普通 `agy` 或 `codex exec`，用文件 diff 判定结果。另一种方式是明确改成"分类输出探针"，参照 `run_native_agent_governance_forward_tests.py` 的枚举做法。
  - 每份 tombstone 的 `probe_ref` 必须指向实际触发了该规则失败模式的场景。
  - 4 份非规则类文档（`fablecodex-caveman-review`、`obsidian-knowledge-base`、`sdd-comparison`、`workflow-overview`）改用独立的归档类别，不要伪装成 `cross-model-internalized`。

**P1-3 主 Spec 合并后仍然自相矛盾（R1 的 P1-6 没有真正关闭）**
- **机制**：delta [spec:1](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/specs/skill-workflow-governance/spec.md#L1) 只有 MODIFIED。[design.md:150](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L150) 所说的"标记为 superseded"，OpenSpec 并不支持。
- **归档后仍然有效、但与 v2 冲突的主 Spec 条目**：
  - [:97-101](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/specs/skill-workflow-governance/spec.md#L97-L101)：每条实现路径都必须做 Preflight
  - [:1037-1049](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/specs/skill-workflow-governance/spec.md#L1037-L1049)：Caveman Lite
  - [:1709-1713](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/specs/skill-workflow-governance/spec.md#L1709-L1713)：点名 `approved-implementation-workflow.md`
  - [:1930-1937](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/specs/skill-workflow-governance/spec.md#L1930-L1937)：点名 `project-learning-closeout.md`
  - [:2043-2087](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/specs/skill-workflow-governance/spec.md#L2043-L2087)：要求读取 `skill-iteration-loop.md`
  - Superpowers 路由（:634-679、:1149-1239）和 Confirmation Lease（:462-490）也一样
- **修法**：在 delta 里为这些条目逐条写 `## REMOVED Requirements`，附 **Reason** 和 **Migration**，或者写 MODIFIED，并附一张"v1 条目 → v2 条目"的映射表。

**P1-4 双向不变量防线的约束力还没有写进契约**
- **锚点只有文件和章节，没有具体文本**：[design.md:97-110](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L97-L110) 只给了 `file#section` 和用途，没有给"必须包含的精确 token"。实现时只检查一个标题就能通过，Implementation Review 也没有依据去核对强度。
- **反向检查有前提条件**：[v2 spec:79](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/specs/skill-workflow-governance-v2/spec.md#L79) 只在 `docs/legacy-v1/references` 目录存在时才检查。这意味着：
  - 直接删除某份 reference（不迁移）不会被发现；
  - 删掉某份已归档文件不会被发现；
  - 删掉整个 legacy 目录也不会被发现。
- **路径约定不明**：`<relpath>#file`（[design.md:95](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L95)）没有说清楚指原路径还是新路径。
- **拦截词的去向没写**：`NON_RETIRABLE_SLUG_TOKENS` 在 v2 中怎么处理没有说明。
- **修法**：
  - 不变量表增加一列"精确必含 token"，匹配时只认可见内容（`_markdown_visible_content`），且必须落在对应章节内（`_markdown_owned_section`）。
  - 冻结 `LEGACY_V1_INVENTORY`（20+3 个文件名）：仓库根目录上要求实际文件集合与清单相等，且每个文件都有 tombstone。
  - 明确 `target_surface` 统一写原路径，例如 `references/<name>.md#file`。

**P1-5 迁走的 23 个文件会作为陈旧文件留在运行时目录里**
- **同步引擎删不了文件**：[validate_cross_cli_sync.py:1155-1166](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/scripts/validate_cross_cli_sync.py#L1155-L1166) 的 `_unlinkat_kernel` 被设计成拒绝删除，而 S14b 又禁止修改这个脚本。所以从 manifest 里拿掉的文件，大概率会留在 Codex、Pi、Grok 的技能目录中。
  - 这一点我没有读完同步引擎全文，属于条件性结论，需要提案方给出证据。
- **后果**：
  - [v2 spec:136](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/specs/skill-workflow-governance-v2/spec.md#L136) 承诺运行时目录里没有任何 legacy 文件，这个承诺就落空了。
  - 运行时根目录的 `references/` 会有约 28 份 `.md`。按 [self-evolution-rule.md:80](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/self-evolution-rule.md#L80) 在运行时根目录跑 `validate_core_gates.py` 时，预算门会失败。
  - v1 的陈旧文字仍然能被模型发现和加载。
- **修法**：
  - 同步之后增加一个"陈旧文件隔离"步骤：把这些文件移到备份目录。这是删除类操作，需要你显式授权。
  - Anchor 4 增加两项检查：每个运行时根目录 `references/*.md` 数量等于 8；每个运行时根目录跑 `validate_core_gates.py` 必须为 0。

### P2
1. **兜底能力描述与事实不符**：[design.md:216](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/streamline-v2-frontier-change-gate/design.md#L216) 说已经支持复制 Review Prompt 兜底，但 [autoloop-req-acceptance.md:71](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/references/autoloop-req-acceptance.md#L71) 只写了 `agy-readonly-review`，没有兜底文字。原本的兜底文字在即将退役的 `approved-implementation-workflow.md` 和 `agent-capability-routing.md` 里。
   - 另外 design 第 62 行把这个文件标为"Keep (intact)"，如果要补兜底文字，就和"保持不变"矛盾。
   - 修法：把兜底文字明确迁入 `autoloop-req-acceptance.md`，并把标注改为"Keep（+兜底一句）"。
2. **`AGENTS.md` 还有其他悬空指针**：design 只更新了 [AGENTS.md:24](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/AGENTS.md#L24) 的推送租约，但还有三处会失效：
   - [:17-18](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/AGENTS.md#L17-L18) 指向 `project-learning-closeout.md`
   - [:21](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/AGENTS.md#L21) 提到 Step Evidence Gate
   - [:46](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/AGENTS.md#L46) 指向 `sync-checklist.md`
   - 修法：把这些都纳入 tasks 2.3。
3. **批次中途会先红后绿**：迁移文件加反向检查（步骤 2）之后，到写完 tombstone（步骤 3.2）之前，`validate_core_gates.py` 一定是红的。建议在 design 里写明这个预期，并规定中途不以 `main()` 结果作为批次门槛。

---

## 四、结论
- **S14a：PASS。** 冷模块拆分行为零漂移，打包、插件、manifest 三处同步；只有 3 条不阻塞的 P2。
- **S14b：BLOCKED。** 新 P0-1 会让 Anchor 4 必然失败；新 P1-1 到 P1-5 涉及治理块冲突、证据有效性、主 Spec 矛盾和运行时陈旧文件。建议按上面的修法出 draft-v3，然后只针对 P0-1 和 P1-1 至 P1-5 做一轮聚焦复审（R3）。通过后才进入你的显式审批门禁。

## 五、我实际核对了什么
- **完整读过**：
  - 证据包、R1 报告、6 份 draft-v2 文档
  - `legacy_handoff_validator.py` 全文
  - `test_next_action.py`、`shared-global-governance.md`、`AGENTS.md`
- **按段读过**：
  - `validate_core_gates.py` 的 1-60、1580-1680、2660-2700、2990-3256 行
  - 插件副本两处关键行段，manifest，`package.json`，`validate_distribution.py`
  - `test_workflow_rules.py`（5170-5210、6900-6998 行）
  - `test_external_grok_control_plane.py`（1-120 行）
  - `validate_cross_cli_sync.py`（700-1250 行）
  - `autoloop-req-acceptance.md`，以及 4 份不在 manifest 中的 reference 的开头
- **没做的事**：全程只读，没有运行测试或 git 命令。测试计数、SHA 和 strict 校验结果都来自证据包，我没有重新运行。

## 六、残留风险
- **伴随仓库无法核对**：`codex-brief-antigravity-review` 在只读工作区之外，读取被拦截。前 1,600 行与伴随仓库逐字节一致、以及伴随技能对被迁移 reference 的依赖，都没有核实。
- **同步引擎没读完**：`validate_cross_cli_sync.py` 1250 行之后没有读，所以 P1-5"不会清理陈旧文件"是条件性结论，需要提案方给出证据，或者按修法加验证步骤。
- **S14a 尚未同步到运行时**：Codex、Pi、Grok 当前仍是旧版、自包含的 `validate_core_gates.py`。
