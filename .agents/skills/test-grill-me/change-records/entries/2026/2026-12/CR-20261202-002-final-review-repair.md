# CR-20261202-002 - 父阶段成果与共用确认契约

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | test-grill-me |
| Change Type | fixed |
| Scope | core-skill-md / references-and-assets / downstream-and-handoff / scripts-and-validation |
| Source | #211 最终整批评审 |
| Baseline | `8b339a2918d74232dae4cdeadad6c75cc7638f49` |
| Author | Codex |
| Related Records | CR-20261202-001 |

## Summary

将共用确认规则收在父契约。父调用回流覆盖依据，父 Skill 展示唯一需要确认的本阶段专业成果；无父帧的手动调用继续展示自己的汇总。

## Context And Problem

入口规则在多个位置重复解释确认与继续，父调用后的共用汇总和父阶段专业成果可能分别触发确认。

## Sections Changed

`SKILL.md` 与 `references/parent-contract.md`。

## Decision And Alternatives

在共用契约维护用户意图，专业阶段的内容和准入判断由父 Skill 负责。

## Impact Analysis

仅改共用对话与父回流契约；用例端包及原有专业确认条件保持原状。

## Validation Evidence

- 以冻结基线和本轮工作树作同样的本地静态对照。十三项条件在基线不满足、在本轮满足，覆盖预规划路线、技能卡、共用确认归属、父阶段唯一成果和项目发现说明。
- 共用提问源包与项目副本逐文件比对路径和实际字节，变更文档相对链接解析通过。用例端双包、TPD 脚本及历史测试证据相较基线无差异。
- `validate_create_skill.py --require-change-records` 返回 0，共用提问的两个副本均无发现。凭据常见格式扫描无匹配，`git diff --check` 通过。

## Safety And Privacy

改动限本地技能指引、元数据和追溯文档，沿用原记录的脱敏与授权约束。

## Risks And Follow-up

- 本轮修复仅改文档与元数据。脚本组沿用冻结基线验证；三入口对话和最终独立验收由整批任务记录实际验证结果。静态对照仅判定指引一致性。

Refs: #211

## 集成后的本机验收

最终隔离项目三入口均实测，手动范围确认后等待，继续才按名回父端出稿；用例端在原问答提问且候选无变。 证据登记见仓库中的 `tests/test-point-discovery/stage-211-local-results.md`。上面的待验记录保留为提交当时的状态。结论限于本机模拟和工具检查。
