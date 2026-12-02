# CR-20261202-213 · 阶段 1 资料核对与整体业务澄清

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / safety-and-governance / downstream-and-handoff |
| Source | #211 v0.4 AC-035、#213 |
| Baseline | `3cb1558215650ad75665db62997e6bee146d8f5b`（已集成 #212） |
| Author | Codex |

## Summary

测试点父入口从阶段 1 核对业务资料。在同一原问答中保留资料冲突的答复、整体业务汇总、实际确认和明确继续。有效确认加继续意图进入既有模块规划。

## Context And Problem

旧父入口从资料读取和整体澄清自动推进到规划，且没有同名加载共用提问。开发前从实际父入口和阶段参考读到自动推进指令。对照 AC-035 裸确认的等待要求判定旧路线冲突，保留历史回归证据。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| `SKILL.md` | 使用阶段与入口、操作 3 | 当前五阶段导航，按名调用共用提问 |
| `references/stage-entry.md` | 入口、确认与继续、出稿条件 | 新调用、明确阶段、历史建议、原题承接和等待条件 |
| `references/overall-business-confirmation.md` | 阶段 1 | 核源、逐操作、冲突补问、实际汇总、进入规划 |
| `references/planning-confirmation.md` | 阶段 2 入口 | 从当前业务汇总和继续意图进入既有规划 |
| `references/publish-points.md` | 具体评审发布 | 对齐现阶段 4 编号，保留具体稿评审和正式写入条件 |
| `tests/test-point-discovery/stage-213-*.md` | 入口验证材料 | 提供模拟用户请求和独立观察条件 |

## Decision And Alternatives

父入口只维护测试点的业务判断和专业阶段。复用共用提问的上下文及回流规则。现有 MD 承载记录，现有程序仍负责大纲检查和后续待评交付。

## Detailed Change

冲突在结论前按实际来源询问；原题答复的效力限定在原题。阶段汇总结论以实际展示对象、版本、范围及用户原话为确认依据。进入下一阶段另外核对继续意图。历史材料满足接续条件时先建议，再等决定。

## Impact Analysis

本票完成阶段 1 和共用转场语义。阶段 2 的大纲细化、阶段 3 至 5 的专业行为和历史阶段恢复由后续工单落实。产品正式稿合入及总图仍由现有发布契约约束。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| 开发前红点 | 实际父入口和活动阶段参考 | 发现自动推进和共用调用缺失 | 基线 SKILL.md、stage-entry.md |
| 既有测试点工具回归 | `python -B -X utf8 -m unittest discover -s tests/test-point-discovery` | 53 项通过 | 大纲、评审稿、产品发布、原生反馈读取 |
| 仓库检查 | `python -B -X utf8 tools/checks.py` | 8 组通过 | 依赖、工作流、验证、用例编写、JMeter、结构、注册表、包副本 |
| 变更记录及 Skill 结构 | `validate_create_skill.py skills/test-point-discovery --require-change-records` | P0=0，P1=0，原中文触发词描述触发 P2 启发式提示 | 候选验证，无宿主验收 |
| 凭据模式扫描 | 核对变更文档及模拟输入中的密钥、令牌和认证串模式 | 无匹配 | 业务输入为虚构 |
| 阶段 1 行为 | 独立模拟用户逐轮输入并回读唯一问答 | 待独立观察 | stage-213-request.md、stage-213-rubric.md |

## Safety And Privacy

演练使用虚构资料。实际运行业务、宿主安装与发布需要各自授权。工作流说明为候选，未取得独立宿主验收。

## Risks And Follow-up

阶段 2 及后续的细化和整链联验在对应工单验收。仅凭静态检查不能证明模拟交互通过。

Refs: #211, #213

## 集成后的本机验收

模拟资料冲突的答复只处置原题；独立两条分支实测单独确认等待及复合答复实际进入规划。 证据登记见仓库中的 `tests/test-point-discovery/stage-211-local-results.md`。上面的待验记录保留为提交当时的状态。结论限于本机模拟和工具检查。
