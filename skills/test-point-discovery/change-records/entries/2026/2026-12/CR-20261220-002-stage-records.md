# CR-20261220-002 - 逐模块澄清与收尾

| Field | Value |
|---|---|
| Status | applied |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | core-skill-md, references-and-assets, scripts-and-validation, downstream-and-handoff, safety-and-governance |
| Source | [分阶段问答 #283](https://github.com/Zengxiansheng007/coedx-home/issues/283) |
| Baseline | efba0c277f6df9601e39cc84901d5d548d29aa2b |
| Author | Codex |
| Related Records | CR-20261220-001 / CR-20261220-002 / CR-20261220-003 |

## Summary

五阶段分别定位。同阶段跨模块编号，确认与继续分开，按稿件和范围回读收尾，变更按直接影响处理。

## Context And Problem

五阶段沿用一份总问答，难以按模块追查准入和通过范围。

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| SKILL.md | 工作流 | 逐模块澄清与收尾 |
| references/ | 输入与接续 | 核对阶段、范围、来源和授权 |
| scripts/ | 持久化与验证 | 五阶段分别定位。同阶段跨模块编号，确认与继续分开，按稿件和范围回读收尾，变更按直接影响处理。 |

## Decision And Alternatives

保留旧素材与已确认依据，按需接回。批量重写会破坏原始引用。

## Detailed Change

五阶段分别定位。同阶段跨模块编号，确认与继续分开，按稿件和范围回读收尾，变更按直接影响处理。 原条款与历史变更保留，新增规则覆盖跨阶段共用路径约定。

## Impact Analysis

正式测试点格式和交接职责保持。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| 分阶段回归 | 隔离合成任务 | 待核对 | #284–#293 |
| 结构与记录 | validate_create_skill.py --require-change-records | 待核对 | 独立验收目录 |

## Safety And Privacy

仅使用模拟输入。敏感内容扫描待核对。未迁移用户历史，未安装或发布。

## Risks And Follow-up

模拟答复不能用作业务确认。未做受控宿主推广或现场业务执行。

Refs: #283, #284–#293
