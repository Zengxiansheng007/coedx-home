# CR-20261207-240 - 登记试点确认版并核对历史关系

| Field | Value |
|---|---|
| Status | applied |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | references-and-assets, scripts-and-validation |
| Source | [试点工单 #240](https://github.com/Zengxiansheng007/coedx-home/issues/240) |
| Baseline | fbf9781 |
| Author | Codex |
| Related Records | CR-20261207-234 |

## Summary

从本技能入口可以按主题、版本、条款及摘要向原项目查阅受限资料，并打开回查核实的历史规格。

## Context And Problem

入口已有需求索引，尚未登记该历史版本。试拆稿须保留原版的多对多关系。用户仍须独立审阅试拆稿。

## Sections Changed

同目录的需求索引 JSON 和生成的 Markdown 增加原版记录。仓库的脱敏比对记录和两项入口回归可独立重跑。

## Decision And Alternatives

保留原件，另出待审稿。原件归档摘要与送审时的摘要分别记录。已核实的交付仅登记对应规格。其他实施、合并、发布、安装情况尚未核实。

## Detailed Change

从只读回查取得对象身份并登记到两个受影响的技能。测试验证每一条 AC 与 REQ 的关系，同时检查两个源码入口及随包索引。

## Impact Analysis

未修改技能的业务工作方式。试拆全文、附册和实际访谈答复仍在资料所属项目。

## Validation Evidence

以 python -B -m unittest discover -s tests -p test_skill_prd_pilot.py 核对两次原件摘要、全部 12 条需求、12 项验收、18 条关系，以及读者能打开的真实规格。全包 create-skill 静态检查含既有发现，未据此宣称本次包通过提升或安装验收。

## Safety And Privacy

公开新增材料只含身份、摘要、关系和已披露的链接。此记录不包含私有草稿、确认答复或机器位置。

## Risks And Follow-up

实际读者按原项目权限查阅受限原文。独立 Agent 的阅读结果不改变待审批次的状态，也不代表已执行业务测试。
