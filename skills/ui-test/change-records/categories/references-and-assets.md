# references-and-assets Change Ledger

## Purpose

记录 references-and-assets 的变更。

## Outline

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-12-22 | [CR-20261222-251](../entries/2026/2026-12/CR-20261222-251-evidence-query.md) | EA-08 原件查询 | fixed | 核验项目报告及执行计划 | applied |
| 2026-12-12 | CR-20261212-249 | references/case-session.md、scripts/ui_test_suite.py、scripts/ui_test_core | changed | 功能用例接收、恢复和执行证据 | applied |

## Detailed Records

### CR-20261212-249 - 功能用例接收、恢复和执行证据

- Section changed: references/case-session.md、scripts/ui_test_suite.py、scripts/ui_test_core
- Before: 仓库中只有部分运行时，旧 Packet 无法直接读取功能用例。
- After: 隔离计划和执行许可，按每个独立结果核实归属、值和来源。跨尝试保留任务级操作与封存回执，复用已有发布器。
- Why: 让当前范围及实际结果可核对。
- Impact: 既有证据按来源版本解释。
- Validation: tests/test_execution_bridge.py 和 tests/test_case_session.py 通过，真实只读稳定性单列。
- Detail record: [CR-20261212-249](../entries/2026/2026-12/CR-20261212-249-case-execution.md)
