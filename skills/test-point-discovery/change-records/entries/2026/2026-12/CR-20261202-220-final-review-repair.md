# CR-20261202-220 - 现行入口与阶段成果确认

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | fixed |
| Scope | core-skill-md / agent-metadata / references-and-assets / downstream-and-handoff / scripts-and-validation |
| Source | #211 最终整批评审 |
| Baseline | `8b339a2918d74232dae4cdeadad6c75cc7638f49` |
| Author | Codex |
| Related Records | CR-20261202-213、CR-20261202-214、CR-20261202-215、CR-20261202-219 |

## Summary

按阶段 1/2 路由预规划，阶段 2 的有效规划及继续决定齐备后进入模块。入口提示用五阶段规则，旧八阶段测试指令归档，父入口只提交本阶段的专业成果供确认。

## Context And Problem

部分跨模块资料从阶段 3 开始澄清，技能卡仍提示八阶段，现行入口文档分散维护共用确认语义。

## Sections Changed

`SKILL.md`、`agents/openai.yaml`、类型参考、阶段参考和仓库 `README.md`。

## Decision And Alternatives

各类型引用同一阶段 1/2 主线，避免按类型维护不同准入规则。

## Impact Analysis

活跃参考的阶段路由、元数据、唯一阶段成果和 README 的项目发现说明。

## Validation Evidence

- 以冻结基线和本轮工作树作同样的本地静态对照。十三项条件在基线不满足、在本轮满足，覆盖预规划路线、技能卡、共用确认归属、父阶段唯一成果和项目发现说明。
- 共用提问源包与项目副本逐文件比对路径和实际字节，变更文档相对链接解析通过。用例端双包、TPD 脚本及历史测试证据相较基线无差异。
- `validate_create_skill.py --require-change-records` 返回 0，TPD 的既有中文触发表述产生一条 P2 提示。凭据常见格式扫描无匹配，`git diff --check` 通过。

## Safety And Privacy

改动限本地技能指引、元数据和追溯文档，沿用原记录的脱敏与授权约束。

## Risks And Follow-up

- 本轮修复仅改文档与元数据。脚本组沿用冻结基线验证；三入口对话和最终独立验收由整批任务记录实际验证结果。静态对照仅判定指引一致性。

Refs: #211

## 集成后的本机验收

最终候选五阶段默认提示、跨模块预规划、共享确认单一成果的复核与三入口冒烟演练均有观察记录。 证据登记见仓库中的 `tests/test-point-discovery/stage-211-local-results.md`。上面的待验记录保留为提交当时的状态。结论限于本机模拟和工具检查。
