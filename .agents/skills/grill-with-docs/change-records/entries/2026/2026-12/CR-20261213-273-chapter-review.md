# CR-20261213-273 按业务主题读写和审阅需求

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | grill-with-docs |
| Baseline | 8ba784c |
| Source | [#273](https://github.com/Zengxiansheng007/coedx-home/issues/273) |

## Summary

读者从概览进入业务章节，在同一场景核对操作、结果、验收与出处。单场景省略目录，长文的目录只列章。

## Context And Problem

旧模板分列需求、流程和验收。只看到“可以接续”时，很难判断这次会出稿还是先等确认。

## Sections Changed

入口沿用已有交付参考。通用模板、场景、实例与图表、段末编号和审阅清单位于 references。Skill 的附册与锚点规则见包外扩展的 CR-20261213-277。

## Decision And Alternatives

章号可随阅读顺序调整，条款编号保持稳定。共用规则由两类交付沿用，避免新增命令和重复原文。

## Impact Analysis

普通产品只交人工稿。混合主题的附册只覆盖技能和实际依赖。原有项目格式、汇总确认、具体成稿审阅和交接边界继续适用。

## Validation Evidence

运行 `python -B -m unittest discover -s tests/grill-with-docs-coverage`。另见源码仓库 `evidence/prd-reading-273/` 的入口演练与 #193 九题对读。目录、文字与引用分别核对。

## Safety And Privacy

历史原件和私人问答保留在原项目。交付的演练稿不改变原项目的确认记录。

## Risks And Follow-up

Markdown 阅读器对 HTML 锚点的支持有差异。交付时在目标阅读器点验。这里的阅读核查未测量真人用时。
