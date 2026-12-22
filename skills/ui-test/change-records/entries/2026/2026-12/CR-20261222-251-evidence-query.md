# CR-20261222-251 - 核对项目报告和冻结执行计划

| Field | Value |
|---|---|
| Status | applied |
| Target Skill | ui-test |
| Change Type | fixed |
| Scope | scripts-and-validation / references-and-assets |
| Source | #251 EA-08 |
| Baseline | 790bc851 |
| Author | Codex |
| Related Records | CR-20261212-249 |

## Summary

兼容项目报告的相对位置和 Chrome 执行计划标识。

## Context And Problem

阶段目录不一定包含 HTML。Chrome 原件可以有执行计划摘要但没有业务版本字段。

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| scripts/ui_test_core/evidence_query.py | 原件解析 | 核对路径、摘要、运行及计划身份 |
| tests/test_evidence_query.py | 回归 | 项目与旧版报告、错配、缺失和计划身份 |
| references/evidence-query.md | 只读约定 | 限定执行版本含义 |

## Decision And Alternatives

沿用逻辑键和原始摘要。禁止按文件名搜索或读取项目工作副本补缺。

## Detailed Change

项目 HTML 限定于原项目报告目录，核验归档摘要和运行标识。仅从同阶段已核对的 Chrome 计划字节提取执行版本。保持独立结果的原始状态。

## Impact Analysis

仅影响只读索引及查询。旧版阶段内报告仍可读。已有索引的错误或空摘要不会自动覆盖，需从原件另建索引。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| 历史查询 | python -B -m pytest -q tests/test_evidence_query.py | 通过 | 仓库合成用例 |
| 双路对照 | 重新索引后只读查询 | 两份报告可核对，独立结果仍待证 | 本地隔离记录 |

## Safety And Privacy

不改写原件，不上传现场文件，不触发业务动作。

## Risks And Follow-up

执行版本仅标识归档执行计划。业务版本及未记录的独立结果需要另有证据。
