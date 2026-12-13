# CR-20261213-273 按业务主题读写和审阅需求

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | grill-with-docs |
| Change Type | changed / governance / validation |
| Scope | core-skill-md / references-and-assets / safety-and-governance / scripts-and-validation |
| Author | Codex |
| Related Records | CR-20261213-277 |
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

## Detailed Change

`SKILL.md` 在汇总确认后才进入写稿。`requirements-delivery.md` 给出章、节与目录示例，链接场景写法、实例与图表、条款来源和交付前审阅四份参考。短文可合并相近内容。源码仓库的 `tests/grill-with-docs-coverage/` 增加文稿阅读、导航与引用回归。

## Impact Analysis

普通产品只交人工稿。混合主题的附册只覆盖技能和实际依赖。原有项目格式、汇总确认、具体成稿审阅和交接边界继续适用。

## Validation Evidence

在源码仓库运行 `python -B -m unittest discover -s tests/grill-with-docs-coverage`，集成复核 31 项通过。`python -B tools/checks.py --stage copies` 核对项目入口与分发包 28 个文件，字节一致。入口演练与 #193 九题对读见 `evidence/prd-reading-273/`，两份交付稿均保留原有 13 处关联。

## Safety And Privacy

对比 `8ba784c`，用仓库 `validate_create_skill.py` 的 `SECRET_RE` 扫描本次变更文件，另查常见个人绝对路径、GitHub 令牌及私钥标记。均未命中。

历史原件和私人问答保留在原项目。交付的演练稿不改变原项目的确认记录。

## Risks And Follow-up

Markdown 阅读器对 HTML 锚点的支持有差异。交付时在目标阅读器点验。这里的阅读核查未测量真人用时。
