# CR-20261207-236 规格发布后登记真实议题

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | to-spec |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / downstream-and-handoff / scripts-and-validation / safety-and-governance |
| Source | [实施工单 #236](https://github.com/Zengxiansheng007/coedx-home/issues/236) |
| Baseline | fbf9781bb4daa7ff2150df9069caf82d9932d033 |
| Author | Codex |

## Summary

在 GitHub 规格发布环节使用真实的创建结果或身份回查，将可披露的对象信息补入每个适用技能。

## Context And Problem

原命令交付了议题，但没有区分远端成功和本地各技能的登记结果。本地中断后缺少可供接手的进度。

## Sections Changed

| 文件 | 修改 |
|---|---|
| SKILL.md、references/publication-receipt.md | 从原发布步骤进入回执处理，说明授权、草稿、待核、待补及恢复。 |
| tools/spec_publication.py、tools/delivery_receipt.py | 从实际返回提取最少字段，先保留本地回执，再按源码目标登记。 |
| tools/requirement_index.py、tests/test_delivery_receipt.py | 读者链接保留标题和对象身份，验证恢复及错配场景。 |

## Decision And Alternatives

登记器没有网络客户端。调用方确认发布者、对象实际来源、与该需求的关联和可披露范围。独立私有回执在源码不可写时仍可留存。

## Impact Analysis

同一远端对象可以登记到多个适用技能。已有确认原稿和变更依据保持不变。未登记的普通产品规格继续原流程。

## Validation Evidence

- 运行 `python -m unittest discover -s tests -p test_delivery_receipt.py`，验证中断补记、未知结果、跨仓同号、源码不可用及工作树绑定。
- 2026-12-07 通过 GitHub 连接器只读获取[父规格 #232](https://github.com/Zengxiansheng007/coedx-home/issues/232)，ID 6839583814，状态 open。实际回查结果通过发布命令进入隔离源码，两处各一条链接。临时主题绑定用于验证，不构成真实业务登记。
- 技能结构及记录以 `validate_create_skill.py .agents/skills/to-spec --require-change-records` 检查，扫描本次源码变更中的敏感字段。实际创建、关单、推送和安装均未执行。

## Safety And Privacy

登记截取可披露的对象身份、标题、链接和状态。私有响应正文、绝对原稿位置和身份凭据均不进入分发索引。

## Risks And Follow-up

源码权限、回查和可披露性仍由实际发布者核实。并发冲突可能需要按原回执重试。只读验证覆盖当时的对象状态。
