# CR-20261129-001 · 预期子节点

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | references-and-assets |
| Source | 用户选择 B |
| Baseline | 48e585babb196802e83740d26f431c4b036662cd |
| Author | Codex |

## Summary

预期写为条件的直接子节点。

## Context And Problem

原规则以同行箭头连接条件和预期。

## Sections Changed

references/writing-review.md 的短节点规则、数量限制说明和排版示例。

## Decision And Alternatives

用户选择独立子节点。

## Detailed Change

用两空格缩进的 Markdown 列表表达条件和对应结果。

## Impact Analysis

适用于聊天和文档中的测试点正文。

## Validation Evidence

Mistune 3.1.2 解析本机样例的 47 对条件与预期，逐对比对层级和内联内容通过。create-skill 校验结果与基线对照。

## Safety And Privacy

样例仅在本机解析，包内示例为虚构。

## Risks And Follow-up

XMind 客户端导入未实测。
