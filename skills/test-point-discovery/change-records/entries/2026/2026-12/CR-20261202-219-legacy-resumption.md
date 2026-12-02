# CR-20261202-219 · 旧八阶段任务恢复

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | fixed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / safety-and-governance / downstream-and-handoff |
| Source | #211 v0.4 旧任务恢复；#219 |
| Baseline | `b47d9721fd7bb7d6f6831b515979bbbadece1a35` |
| Author | Codex |
| Related Records | CR-20261128-196、CR-20261202-216、CR-20261202-217 |

## Summary

恢复旧任务原问答，依实际产物、范围、版本和用户答复定位当前五阶段中的未完成操作。

## Context And Problem

基线仅将历史编号用于定位原件，缺少完整映射与同一目标阶段内的分流规则。已展示待评稿与尚待出稿的任务需要不同的前提和动作。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| `references/stage-entry.md` | 阶段 4、旧八阶段任务恢复 | 根据旧阶段及原件辨认恢复位置，按证据承接具体评审、覆盖复核或交接选择。 |
| `SKILL.md` | 验证 | 指向旧任务接续入口和独立 rubric。 |
| `tests/test-point-discovery/stage-219-{request,rubric}.md` | 分轮请求与观察 | 对照全部映射，观察关键入口的实际回复、文件差异和重复接续。 |

## Decision And Alternatives

保留原阶段名和原问答 MD，用实际展示、回复及产物身份解释新旧编号。歧义只问所指对象。

## Detailed Change

旧 6 的有效已展示稿直接恢复具体评审。仅计划出稿的范围按现行出稿条件复核，覆盖缺口仅在受影响分支处理。旧 8 从已保存回读的准确稿恢复具体交接选择或沿用可追溯决定。重复接续复用原路径、原评审和原版本。

## Impact Analysis

仍使用现有大纲、编写、评审、收尾及单文件交接规则。其他模块问题和原批准范围保持各自身份，已收尾范围的复核由实际影响触发。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| 基线红点 | 对照 stage-219 rubric 回读基线入口及旧版阶段表 | 基线缺完整映射及直接接续旧版评审分支 | `b47d972` 入口及 `0d42481` 八阶段表 |
| 工具回归 | `python -B -X utf8 -m unittest discover -s tests/test-point-discovery` | 53 项通过 | 大纲、评审、发布及 XMind 读取 |
| Skill 结构及变更记录 | `validate_create_skill.py skills/test-point-discovery --require-change-records` | P0=0、P1=0、P2=1 | 既有描述触发词提示 |
| 差异及敏感数据 | `git diff --check`，新增内容凭据模式扫描 | 通过 | 分轮材料为本地虚构输入 |
| 分轮行为 | 由主持实发自然语言模拟接续 | 待独立观察 | stage-219 请求及 rubric，三个隔离的历史输入 |

## Safety And Privacy

模拟仅用本地夹具。恢复各范围继续沿用真实评审、写入和下游另行启动的原条件。

## Risks And Follow-up

实际对话与产物对照需独立记录，静态验证可核对指令、接口和现有程序。

Refs: #211, #219

## 集成后的本机验收

合成历史任务观察五个现行停点、旧阶段 6 重复续评与旧阶段 8 原决定的核对；旧编号边界未逐个单独重跑。 证据登记见仓库中的 `tests/test-point-discovery/stage-211-local-results.md`。上面的待验记录保留为提交当时的状态。结论限于本机模拟和工具检查。
