# CR-20261212-246 - 用例独立分遍评审、分级与执行回流

| Field | Value |
|---|---|
| Status | applied |
| Target Skill | test-case-authoring |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / safety-and-governance / downstream-and-handoff |
| Source | #231、#242 至 #250 与执行侧联调 |
| Baseline | 82c982a |
| Author | Codex |
| Related Records | CR-20261212-242 / CR-20261212-246 / CR-20261212-249 |

## Summary

用例独立分遍评审、分级与执行回流。

## Context And Problem

先看评审答案会掩盖用例本身的执行信息缺口。

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| SKILL.md | 入口和授权 | 用例独立分遍评审、分级与执行回流 |
| scripts/executor_review.py、references/evidence-intake.md、references/p1-return.md、references/review-transfer.md | 契约与验证 | 先封存执行者读稿，再交业务材料。分别标明业务覆盖、可执行性和实跑。按四种请求、原件与完整大纲管理修订和启动 |

## Decision And Alternatives

复用旧版原件和既有入口，增补缺失的核验逻辑。避免从评审答案反填执行步骤。

## Detailed Change

先封存执行者读稿，再交业务材料。分别标明业务覆盖、可执行性和实跑。按四种请求、原件与完整大纲管理修订和启动。

## Impact Analysis

历史只读查询和既有流程继续使用原版本。缺少版本或对象证据时交回缺口。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| 本地候选 | 隔离回归与交接 | 独立首遍及第二遍回报已匹配，实跑与稳定性不继承书面结论 | 隔离验收记录和仓库回归测试 |

## Safety And Privacy

内部材料仅在本机。正式写回、实际执行、模型外发分别授权。

## Risks And Follow-up

隔离替身不能证明现场结果。跨版本复用前须重新核定范围。

Refs: #231、#242 至 #250。
