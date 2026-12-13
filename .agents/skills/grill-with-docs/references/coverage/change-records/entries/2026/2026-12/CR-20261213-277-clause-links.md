# CR-20261213-277 保留条款原文与同版引用

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | grill-with-docs-coverage |
| Baseline | 8ba784c |
| Source | [#277](https://github.com/Zengxiansheng007/coedx-home/issues/277) |

## Summary

在场景末尾给读者看编号和依据。附册 1.0 继续沿独立锚点引用同一份人工稿。

## Context And Problem

只有隐形锚点时，普通阅读器无法就地显示关联。已有读取器也可能让同一锚点承担不同职责。

## Sections Changed

skill-prd.md 说明技能特有的请求、等待与产物判定。validate_appendix.py 核对状态、需求和验收引用。运行副本用原同步工具更新。

## Decision And Alternatives

沿用显式锚点和原有字段。重复引用同一要求可以共用锚点，状态、需求、验收之间不能混用。

## Impact Analysis

同版附册保留多对多引用。正文、版本或状态发生变化时重新核对引用并按最终字节更新摘要，产品专属条款不进入附册。

## Validation Evidence

在源码仓库执行 `python -B -m unittest discover -s tests/grill-with-docs-coverage`，覆盖旧版样例、重排和无效引用。执行 `python -B tools/checks.py --stage copies` 检查两个运行副本。

## Safety And Privacy

校验只读本地附册与目标人工稿。未将真实访谈或用户级安装位置写入规则。

## Risks And Follow-up

结构通过仍需核对条款含义和实际答复。缺少成稿确认时保留待审状态。
