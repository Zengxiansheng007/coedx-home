# CR-20261220-001 - 阶段问答与接续

| Field | Value |
|---|---|
| Status | applied |
| Target Skill | test-grill-me |
| Change Type | changed |
| Scope | agent-metadata, core-skill-md, references-and-assets, scripts-and-validation, downstream-and-handoff, safety-and-governance |
| Source | [分阶段问答 #283](https://github.com/Zengxiansheng007/coedx-home/issues/283) |
| Baseline | efba0c277f6df9601e39cc84901d5d548d29aa2b |
| Author | Codex |
| Related Records | CR-20261220-001 / CR-20261220-002 / CR-20261220-003 |

## Summary

按实际阶段分档，按范围分节。核对展示版本、完整建议、独立复核、手填与聊天例外、旧号和恢复位置。

## Context And Problem

问题跟着任务文件连续编号，手填答复和后续改口难以对应。

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| SKILL.md | 工作流 | 阶段问答与接续 |
| references/ | 输入与接续 | 核对阶段、范围、来源和授权 |
| scripts/ | 持久化与验证 | 按实际阶段分档，按范围分节。核对展示版本、完整建议、独立复核、手填与聊天例外、旧号和恢复位置。 |

## Decision And Alternatives

保留旧素材与已确认依据，按需接回。批量重写会破坏原始引用。

## Detailed Change

按实际阶段分档，按范围分节。核对展示版本、完整建议、独立复核、手填与聊天例外、旧号和恢复位置。 原条款与历史变更保留，新增规则覆盖跨阶段共用路径约定。

手动接续只加载宿主解析的父入口。阶段记录分开处理已确认内容和其他批次尚未入账的手填，明确暂留的答复不作正式规则，前提改口后核对直接依赖。

## Impact Analysis

两端共用问答，阶段归属不改变权限。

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
