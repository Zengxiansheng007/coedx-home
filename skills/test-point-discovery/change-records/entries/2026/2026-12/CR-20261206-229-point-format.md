# CR-20261206-229 · 测试点人工稿 v0.2

新首稿与本轮修订的完整分支采用 v0.2。每个具名选项独立成支，每个独立结果单列，连续范围按业务边界成支。大纲路径继续标识原选区，正文可以只显示共同条件和一次完整动作。

同版选区命令分别返回测试点数、独立预期数、来源、正文节点和实际回报。历史标量稿仍按原送审版本和旧规则回读。具体评审展示和按已批准条目生成的产品分图均保留同级预期。

本机从普通需求启动，经范围澄清和继续确认，由独立编写者及两位只读评审员核对同版三段。首稿重复大纲动作，经修订后的六支七项实审通过。仓库回归包含两个同级结果、单支选择、缺少结果回报、归档后来源发生变化和越区校验。

参见 [#229](https://github.com/Zengxiansheng007/coedx-home/issues/229)。业务原件与具名验收材料由本地开发项目保存。

## 对 24d9870 的复审修订

新建入口要求 v0.2。人工稿、具体展示及选区共用正文父节点；历史稿从原版读取。单支归档仅依赖所选来源，回查对照对象摘要及清单路径。需求轴可以分别登记漏掉的结果和整个具名分支，各自有来源、应落位置及原回报。增支和移除大纲时按逻辑行比对展示，继续按原始字节验证引文摘要。

---

以下补录于 2026-12-13，见 [CR-20261213-001](CR-20261213-001-point-trace-format.md)。以上为原记录，状态沿用原索引，未重新评定历史业务结果。

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation |
| Source | #229 |
| Baseline | 原记录对应提交 0560429，复审修订见 55d4289 |
| Author | 见上述两次提交的作者记录 |
| Related Records | CR-20261213-001 |

## Summary

v0.2 将具名选项和可独立判断的结果分开表达，可按原选区核对来源、正文和评审意见。

## Context And Problem

同一动作可能产生多个互不依赖的结果。只按分支计数时，漏掉其中一个结果仍可能被当成整支覆盖。

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| SKILL.md、references/writing-review.md | 人工稿 | 定义分支与独立结果的层级 |
| scripts/review_bundle.py、scripts/review_scope.py | 选区与展示 | 同版回读分支、预期数和来源 |
| scripts/review_record.py、scripts/publish_points.py | 评审与归档 | 保留逐项回报和所选来源 |

## Decision And Alternatives

按结果单列保留独立判断。大纲路径继续标识选区，正文可省去重复的大纲动作。

## Detailed Change

新建稿按 v0.2 生成。旧稿沿用原版，核对选区时分别定位遗漏的结果或分支。展示按逻辑行核对，原始引文仍按字节校验。

## Impact Analysis

影响具体稿、局部评审、评审展示和分图。旧标量稿不作批量转换。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| 原评审样本 | 同版独立双轴评审 | 修订后六支七项通过 | 本文件原记录第三段及原索引 |
| 复审修订 | 查看提交 55d4289 和上述复审段落 | 补充按选区归档及来源回查的回归场景 | tests/test-point-discovery/test_point_review_evidence.py |

## Safety And Privacy

业务原件和具名资料留在原本地项目，补录未收录其内容。

## Risks And Follow-up

仅按既有记录还原当时结论。后续版本仍须按其实际选区、来源和独立结果核验。
