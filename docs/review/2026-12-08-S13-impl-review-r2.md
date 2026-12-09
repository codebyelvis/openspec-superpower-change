# S13 Independent Implementation Review R2 (`draft-v4`, Decisions 6–8 + AGY Harness 2.0)

- Reviewer: `agy-readonly-review --model claude-opus-5-5-high --disable-slash-commands`
- Conversation ID: `b1378796-c970-4e5b-b2af-78fb091a1f81`
- Date: 2026-12-08
- Workspace Integrity: `git status --porcelain` before/after `diff` exit `0` (zero mutations)
- Verdict: `IMPL_REVIEW_R2_VERDICT: FAIL` (0×P1, 2×P2, 7×P3)

---

模型：Claude Opus 5.5 (High)

# S13 Decisions 6–8 实现审查 R2：FAIL

有 2 个 P2 需修复后复审：L0 守卫可被绕过；真实链路自动识别会把普通功能误判为 FAIL。未发现 P1。

## 发现

### P2-1 L0 守卫拦不住 shell 删除锁文件，而锁丢失后会被静默重新落锁

- **位置**
  - `/Users/elvis/.gemini/harness/hooks/harness-guard.py:232`：只要命令里出现 `autoloop_ctl.py` 这个字符串，就跳过整条检查。
  - `/Users/elvis/.gemini/harness/hooks/harness-guard.py:233-239`：只拦命令里字面出现 `scope-locks` 的情况，可拦的命令清单也有限。
  - 锁丢失后的处理在 `scripts/autoloop_ctl.py:877-904`。
- **复现**（以下命令守卫都放行）
  - `rm -f ~/.local/state/governed-cli-autoloop/runtime/scope-locks/x.json # autoloop_ctl.py`
  - `python3 "$CTL" status x; rm -rf ~/.local/state/governed-cli-autoloop/runtime/scope-locks`
  - `rm -rf ~/.local/state/governed-cli-autoloop/runtime`（不含 `scope-locks` 字样；清理状态时很常见）
  - `find …/scope-locks -delete`、`unlink …`（`find` 和 `unlink` 不在拦截清单里）
- **最小修复**
  1. 去掉对整条命令的 `autoloop_ctl.py` 字符串豁免，改为逐段判断；补全 `find`、`unlink`、`ln`、`install`、`dd`、`rsync`、`xargs` 及父目录 `governed-cli-autoloop` 写拦截。
  2. 在 batch、回执和审查 prompt 里写出锁的 `origin`（如 `first-run-tofu`），让审查者可见。
  3. 在 `~/.gemini/harness/tests/test_harness_v2.py` 补齐 4 条反例。

### P2-2 真实链路自动识别看不懂否定说法，普通功能会被判 FAIL

- **位置**：`scripts/autoloop_ctl.py:112-120`、`scripts/autoloop_ctl.py:266-273`
- **复现**：`_detect_real_chain_requirement("", "2. 仅调整导出列顺序，无需真实数据库", "")` 返回 `True`。
- **影响**：普通需求误升档并被强制判 `mock_only_verification` FAIL；且 `VALID_VERIFY_MODES` 无显式关闭选项。反方向（P3）：任意位置出现豁免词会关闭整份文档门禁。
- **最小修复**
  1. 按行判定正/负语义，扩展否定豁免规则（含中文否定组合与英文 `no real database/e2e/...`）。
  2. 增加显式关闭模式 `verify_mode: unit`，同步至 argparse choices 与规范。
  3. 补对应单测。

### P3（同批修复）

- **P3-1** (`scripts/autoloop_ctl.py:286-294`)：损坏锁文件（非法 JSON / 非 dict）应直接 `BLOCKED: scope_allowlist_tampered`，不可静默重落锁。
- **P3-2** (`scripts/autoloop_ctl.py:497-498,900-901`)：重写锁时继承已有 `update_history`。
- **P3-3** (`scripts/autoloop_ctl.py:281-283`)：macOS APFS 大小写不敏感路径规范化（`fcntl.F_GETPATH`）。
- **P3-4** (`scripts/validate_cross_cli_sync.py:6235-6243,6336-6340`)：非 scoped v1 plan 拒绝 `--exclude-target`。
- **P3-5** (`~/.gemini/harness/hooks/harness-guard.py:233`)：消除只读命令与 `2>&1` 误伤。
- **P3-6** (`scripts/gov_runner.py:127-128`)：放宽证据行前缀 `[-*>`\s]*` 与全角冒号 `[:：]`。
- **P3-7** (`design.md:44,235,292`、`spec.md:228`)：同步清理 `draft-v3` 残留表述。

IMPL_REVIEW_R2_VERDICT: FAIL
