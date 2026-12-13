# CR-20261213-277 保留条款原文与同版引用

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | grill-with-docs-coverage |
| Change Type | changed / validation |
| Scope | references-and-assets / scripts-and-validation |
| Author | Codex |
| Related Records | CR-20261213-273 |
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

## Detailed Change

保留格式 1.0 的自定义锚点。读取程序拒绝数字章标题前的目录锚点、同一元素承担多种用途及不同元素重复的目标。忽略缩进、围栏和段内代码中的示例标签，保留转义反引号之间的实际锚点。复审覆盖列表及引用内的围栏、跨行代码的缩进续行和章标题前的 HTML 注释。

## Impact Analysis

同版附册保留多对多引用。正文、版本或状态发生变化时重新核对引用并按最终字节更新摘要，产品专属条款不进入附册。

## Validation Evidence

在源码仓库执行 `python -B -m unittest discover -s tests/grill-with-docs-coverage`，集成复核 31 项通过。旧版样例可读。正文重排后旧摘要报错，按最终字节更新后通过。变造引用并更新摘要后，`test_clause_tracing.py` 用 Markdown 渲染器核对代码示例没有实际锚点，另用 `python -S` 运行独立读取程序，核对错误落在对应检查项与字段。`python -B tools/checks.py --stage copies` 通过。`test_reader.py` 核对包外扩展与两个运行副本，字节一致。

## Safety And Privacy

对比 `8ba784c`，用仓库 `validate_create_skill.py` 的 `SECRET_RE` 扫描本次变更文件，另查常见个人绝对路径、GitHub 令牌及私钥标记。均未命中。

校验只读本地附册与目标人工稿。未将真实访谈或用户级安装位置写入规则。

## Risks And Follow-up

读取程序只处理常见 Markdown 写法。互换两个存在的同类条款后，仍需逐项核对业务含义和实际答复。缺少成稿确认时保留待审状态。
