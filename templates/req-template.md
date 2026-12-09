---
req_id: YYYY-MM-DD-<slug>
status: ready
verify_cmd: "<deterministic test or build command>"
---

# <Requirement Title>

## 需求与边界

- <Target behavior, scope, and explicit non-goals>

### 用户原话硬约束

- <Literal user constraints, or 无>

### Agent 提炼默认假设

- <Agent-distilled defaults/assumptions, or 无>

## 验收标准

1. 命令验收：`<deterministic test or build command>` 退出码为 `0`。
2. 业务判据：<Observable business/boundary assertions>
