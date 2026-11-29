# CR-20261130-207 - 按具体版本接续评审与后续模块分支

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | fixed |
| Scope | scripts-and-validation / references-and-assets / safety-and-governance |
| Source | #207，父规格 #203 |
| Baseline | b16caef |
| Author | Codex |
| Related Records | CR-20261130-206 |

## Summary

以规则编号和评审版本接续局部批准，后续新增分支沿用原模块文件。

## Context And Problem

重放原批准曾把已获准的新版预期替换为旧文。原版本内一个无关分支缺少出处也曾阻止独立条目接续。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| scripts/publish_points.py | show、apply | 按评审范围回查，保留实际批准和历史状态 |
| scripts/review_bundle.py | verify | 整包完整性核查，来源可按范围复核 |
| references/publish-points.md | 后续与历史 | 原始范围、替换和退回处理 |
| tests/test-point-discovery/test_point_publish.py | 历史接续 | 回读有效内容、范围与链接 |

## Decision And Alternatives

版本指纹本身没有时间顺序。需要替换同编号的有效版时，显式绑定已核实的前一版本；独立新增规则无需指定。重试已记录决定时从既有状态返回。

## Detailed Change

按版本保存评审状态、决定文本、双读者目录与原答复位置。带缺口的历史依据按编号报告。已获准版本的规则被明确退回时保留原模块文件和入口。另一个版本的退回决定只影响该版范围。

合入成功后，同一 Agent 入口链接产品实际记录和本版快照。新增导航与正式文件在同一写入操作中更新，快照冲突会在写入前阻断。两个包同步识别已发布的空模块，保留原先可以打开的导航。

## Impact Analysis

延续既有项目内的归属、规则锚点与测试点目录。首次交付和完整双读者目录核验继续检查全部规则来源。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| TDD | python -m unittest discover -s tests/test-point-discovery -p test_point_publish.py | 十一项通过 | 修复前实际复现重放覆盖、缺口未标范围、无关资料阻断、同版退回后仍可见 |
| 目录回归 | python -m unittest discover -s tests/test-point-discovery | 48 项通过 | 含跨版本退回保留原有效稿、新分支沿用原路径 |
| 跨包 | pytest -q skills/ui-test/tests/test_dual_module_links.py | 3 项通过 | 两种发布顺序及最后一项撤回后的模块链接 |
| 包检查 | validate_create_skill.py skills/test-point-discovery --require-change-records | 既有中文触发词 P2，P0/P1 为零 | 入口及变更记录检查 |

## Safety And Privacy

差异仅包含合成样例和程序；双读者原件、评审者原话和产品数据留在项目本地。

## Risks And Follow-up

本程序检查资料指纹、版本和范围；回复含义及业务规则独立性由使用者核对。真实业务资料的双入口集成验收归 #209。
