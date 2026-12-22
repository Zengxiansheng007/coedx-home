# CR-20261212-249 - 功能用例接收、恢复和执行证据

| Field | Value |
|---|---|
| Status | applied |
| Target Skill | ui-test |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / safety-and-governance / downstream-and-handoff |
| Source | #231、#242 至 #250 与执行侧联调 |
| Baseline | 82c982a |
| Author | Codex |
| Related Records | CR-20261212-242 / CR-20261212-246 / CR-20261212-249 |

## Summary

功能用例接收、恢复和执行证据。

## Context And Problem

仓库中只有部分运行时，旧 Packet 无法直接读取功能用例。

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| SKILL.md | 入口和授权 | 功能用例接收、恢复和执行证据 |
| references/case-session.md、scripts/ui_test_suite.py、scripts/ui_test_core | 契约与验证 | 隔离计划和执行许可，按每个独立结果核实归属、值和来源。跨尝试保留任务级操作与封存回执，复用已有发布器 |

## Decision And Alternatives

复用旧版原件和既有入口，增补缺失的核验逻辑。避免从评审答案反填执行步骤。

## Detailed Change

隔离计划和执行许可，按每个独立结果核实归属、值和来源。跨尝试保留任务级操作与封存回执，复用已有发布器。

## Impact Analysis

历史只读查询和既有流程继续使用原版本。缺少版本或对象证据时交回缺口。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| 本地候选 | 隔离回归与交接 | tests/test_execution_bridge.py 和 tests/test_case_session.py 通过，真实只读稳定性单列 | 隔离验收记录和仓库回归测试 |

## Safety And Privacy

内部材料仅在本机。正式写回、实际执行、模型外发分别授权。

## #251 独立迁移

从原候选按执行侧文件迁入主线。保留主线历史检索、补探和短路径兼容。README.md 说明并置接入与回退方式。tests/test_catalogue_flow.py 使用合成馆藏样本，分别验证跨调用恢复、阶段索引和两次独立复查。离线 DOM 样本使用借阅人、人数及书目字段。宿主观察等待预算适应浏览器冷启动，独立字段等待与负例判据保持原样。现场复跑单列待验。

## Risks And Follow-up

隔离替身不能证明现场结果。跨版本复用前须重新核定范围。

Refs #251，关联 #231、#242 至 #250。
