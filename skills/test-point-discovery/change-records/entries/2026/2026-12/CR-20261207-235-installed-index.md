# CR-20261207-235 - 单个安装包查回需求

| Field | Value |
|---|---|
| Status | applied |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | references-and-assets、scripts-and-validation、safety-and-governance |
| Source | [#235](https://github.com/Zengxiansheng007/coedx-home/issues/235) |
| Baseline | fbf9781 |
| Author | Codex |
| Related Records | CR-20261207-234 |

## Summary

从技能说明的一处索引入口可核对分发包内容版本，查看公开源码入口、适用需求和独立的交付证据。

## Context And Problem

旧页只写明需求版本，不能验证说明与包内容是否匹配。

## Sections Changed

`references/requirements-index.md` 展示本包摘要和公开源码导航。仓库读者页生成器、可选链接复查、安装回归共同验证该入口。

## Decision And Alternatives

真实发布或安装须各有回执。没有登记时保留证据缺口，草稿 PR 仅证明草稿已存在。旧地址失效仍保留原事实。

## Detailed Change

完整包装入隔离项目时可离线阅读。资料所属项目保管受限原稿；可披露归档标识与访问办法随包交付。显式匿名复查后可显示旧地址未核实。

## Impact Analysis

内容变更后必须随源码重新生成索引，已有安装不被回写。未调用变更的业务流程。

## Validation Evidence

回归入口为 `python -B -m unittest discover -s tests -p test_installed_requirement_index.py`。对每个完整分发目录分别做单包项目安装、内容变更对照和失效链接对照。404 来自在本机隔离 HTTP 服务的实际响应。合成需求与 PR 不代表外部发布。

## Safety And Privacy

只登记可披露的来源和回执。未附原件、确认答复或机器私有路径，默认阅读不联网。

## Risks And Follow-up

摘要表示包内容版本，主分支链接可随远端更新。仓库回归不证明全局安装、外部发布或未经检查的远端可用性。
