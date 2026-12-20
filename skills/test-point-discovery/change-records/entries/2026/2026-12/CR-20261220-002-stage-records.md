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

由宿主提供共享问答脚本，不再按仓库相对层级重新选择。复核与接续按模块原范围处理，前提变更时保留旧答复并复核直接依赖。

## Impact Analysis

正式测试点格式和交接职责保持。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| 首轮分阶段回归 | 隔离合成公告与故障注入 | 36 项阶段测试和 7 项引导测试通过 | 8a3ed3f，tests/test_stage_interviews.py、tests/test_stage_records.py、tests/test_guided.py |
| 首轮程序回归 | python -B tools/checks.py 及根目录 unittest | 公共检查 12 项及根目录 74 项通过 | 8a3ed3f，仍有独立评审发现的问题，见详细变更 |
| 评审后回归 | 三入口独立装载、授权与手填反例 | 465d9f6 阶段 40 项、引导 7 项、用例包 295 项、根目录 78 项及公共检查 12 项通过 | tests/test-grill-stage/ 及用例包内 test_p0_evidence.py |
| 结构与记录 | validate_create_skill.py --require-change-records | 首轮三包均无发现 | 8a3ed3f，最终提交的复验结果单列在隔离验收记录 |

复查后限制扩写启动表述，并在上游答复生效后才向对话和文件追加下级追问。聚焦回归中，授权 6 项及答复合并 14 项通过。最终集成结果与独立复审单列。

## Safety And Privacy

仅使用模拟输入。首轮对新增行执行敏感模式与本机路径扫描，未命中。未迁移用户历史，未安装或发布。

## Risks And Follow-up

模拟答复不能用作业务确认。未做受控宿主推广或现场业务执行。

Refs: #283, #284–#293
