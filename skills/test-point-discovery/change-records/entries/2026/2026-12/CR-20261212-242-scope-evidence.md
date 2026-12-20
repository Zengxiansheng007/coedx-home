# CR-20261212-242 - 范围核定、按结果评审和证据回查

| Field | Value |
|---|---|
| Status | applied |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / safety-and-governance / downstream-and-handoff |
| Source | #231、#242 至 #250 与执行侧联调 |
| Baseline | 82c982a |
| Author | Codex |
| Related Records | CR-20261212-242 / CR-20261212-246 / CR-20261212-249 |

## Summary

范围核定、按结果评审和证据回查。

## Context And Problem

范围、历史版本和补探依据容易混用。

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| SKILL.md | 入口和授权 | 范围核定、按结果评审和证据回查 |
| references/task-scope.md、references/evidence-intake.md、references/p1-return.md、references/review-transfer.md | 契约与验证 | 按四种请求核定选区，保留原句和历史缺口。按分支和独立结果核大纲，核对临时评审稿及选定变更 |

## Decision And Alternatives

复用旧版原件和既有入口，增补缺失的核验逻辑。避免从评审答案反填执行步骤。

## Detailed Change

按四种请求核定选区，保留原句和历史缺口。按分支和独立结果核大纲，核对临时评审稿及选定变更。

## Impact Analysis

历史只读查询和既有流程继续使用原版本。缺少版本或对象证据时交回缺口。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| 本地候选 | 隔离回归与交接 | 隔离四模式与大纲回流已验证，业务决定用模拟材料 | 隔离验收记录和仓库回归测试 |

## Safety And Privacy

内部材料仅在本机。正式写回、实际执行、模型外发分别授权。

## Risks And Follow-up

隔离替身不能证明现场结果。跨版本复用前须重新核定范围。

Refs: #231、#242 至 #250。
