# CR-20261202-215 · 当前模块查漏与可写范围

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / safety-and-governance |
| Source | #211 v0.4 AC-037 阶段 3、#215 |
| Baseline | `42a6c0771ba252f2227f8ef968ce5c893bf1c7a6`（核心）；`bdcb7d38cfa81545412807b6a5bf9d70f05916f3`（入口集成） |
| Author | Codex |

## Summary

从已确认规划的当前模块进入阶段 3。查漏补问后展示逐操作业务终点、暂留影响和本轮可写范围。记录对实际汇总的确认和继续意图，核齐阶段 4 前提后出稿。

## Context And Problem

基线的模块参考仍用旧 4 至 7 阶段循环，覆盖复核满足后自动集中出稿，和五阶段入口要求的范围确认及继续语义冲突。已关闭的问题也无法说明旧记录是否覆盖每项原始操作。演练资料提供一个已有答复的保存问题，以及历史从未登记的停用与队列主题。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| `SKILL.md` | 模块操作 6–8 与验证 | 沿用规划与大纲，公开入口指向实际汇总并等待明确继续 |
| `references/module-clarification.md` | 阶段 3、可写范围、回流 | 按名调用共用提问，复核原始来源、答复和直接依赖，展示准确范围和按实际意图等待或继续 |
| `tests/test-point-discovery/stage-215-*.md` | 阶段 3 分轮演练 | 独立请求和观察项，包含漏问、部分答复、转产品及两种确认停点 |

## Decision And Alternatives

沿用共用提问契约、原问答和既有大纲程序。使用同一问答的永久章节承载范围汇总及版本。以原始条目和直接依赖重算覆盖，按实际结果确定每个分支能否编写。

## Detailed Change

按操作回查起点、对象、条件、规则、业务结果和可观察终点。仅暂停依赖未知的分支，独立明确内容继续整理。范围汇总展示依据、暂留分支及影响。裸确认后推荐阶段 4 并等待；复合答复分别记录确认与继续，再核对来源覆盖、所确认的范围和有效大纲。

## Impact Analysis

阶段 3 交付可写范围决定。阶段 4 继续沿用现有大纲校验和具体稿评审。待评稿是否保存为准确稿、产品发布和总图仍由各自专业入口决定。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| 开发前红点 | 对照演练观察项回读基线 | 参考明确要求覆盖复核后自动出稿，无法满足裸确认等待 | 基线模块澄清参考的旧阶段 5 以及当前模块生成条件 |
| 现有工具检查 | `python -B -X utf8 -m unittest discover -s tests/test-point-discovery` | 53 项通过 | 核心变更；入口集成无脚本变更 |
| Skill 结构及变更记录 | `validate_create_skill.py skills/test-point-discovery --require-change-records` | P0=0、P1=0，P2=1 | 候选通过；沿用中文触发词的既有提示 |
| 凭据模式 | 常见密钥、令牌和认证字符串扫描 | 无匹配 | 当前业务资料为演练合成 |
| 阶段 3 对话 | 从真实测试点父入口注入独立实际模拟答复并回读原问答及成果 | 待独立观察 | stage-215-request.md、stage-215-rubric.md |

## Safety And Privacy

演练输入是虚构规则。答复标注模拟来源。现有业务、发布与宿主权限条件适用。

## Risks And Follow-up

静态检查只验证资源及既有工具。部分答复、显式处置和两条确认分支还须结合实际对话和持久记录观察。AC-037 阶段 4 的受影响范围修订和重审由 #216 验证。

Refs: #211, #215

## 集成后的本机验收

在原来源发现漏项，部分答复和产品暂留分别保留；相同范围汇总的单独确认与复合答复分别停留和出稿。 证据登记见仓库中的 `tests/test-point-discovery/stage-211-local-results.md`。上面的待验记录保留为提交当时的状态。结论限于本机模拟和工具检查。
