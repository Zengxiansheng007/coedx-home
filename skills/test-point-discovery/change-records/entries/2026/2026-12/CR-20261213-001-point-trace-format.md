# CR-20261213-001 - 补齐人工稿 v0.2 的历史依据与入口说明

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | fixed |
| Scope | core-skill-md / scripts-and-validation |
| Source | 本地严格校验复核 |
| Baseline | 2b302d48588a4aad532f64733c8bee80ce78c5ed |
| Author | Codex |
| Related Records | CR-20261206-229 |

## Summary

在入口给出明确的使用场景。沿用原索引的历史状态，在原文之后补充可追溯的结构化说明。

## Context And Problem

入口已有中文场景，但验证器无法识别触发句式。#229 的原文记录了实施与复审，状态只写在索引，详情缺少状态行和八个标准章节。严格模式会再次检查已有记录，因此每个缺项报告两次。

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| SKILL.md | description | 明确从 PRD 或测试思路设计、评审模块测试点的适用条件 |
| change-records/entries/2026/2026-12/CR-20261206-229-point-format.md | 历史记录补录 | 在原文件末尾补充状态、背景、影响、验证依据和后续风险 |

[变更索引](../../../index.md) · [core-skill-md](../../../categories/core-skill-md.md) · [scripts-and-validation](../../../categories/scripts-and-validation.md)

## Decision And Alternatives

触发条件沿用原任务范围。依据提交 0560429、55d4289 与既有索引还原记录，保留原叙述、复审结论和原始顺序。

## Detailed Change

对照历史提交、原测试和既有索引填写补录。原文件内容作为字节相同的前缀保留，旧读者仍可定位原段落。

## Impact Analysis

只涉及入口描述和历史资料结构。五阶段顺序、评审口径、选区和历史稿的读回规则保持不变。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| 专项回归 | 仓库根目录运行 python -B -m pytest -q tests/test-point-discovery/test_point_review_evidence.py | 5 项及 2 个子测试通过，涉及选区、历史标题和独立结果 | 本地专项回归记录 |
| 兼容性 | 对比旧记录完整前缀摘要和原索引状态，核对入口中文请求示例 | 一致 | 基线 2b302d4 和当前工作树 |
| 目录与记录 | create-skill 的 validate_create_skill.py，分别运行默认模式与 --require-change-records | 通过，零告警 | 本地候选校验结果 |
| 敏感数据 | 保留原校验器，扫描完整候选 | 未发现命中项 | 默认与严格模式报告 |

## Safety And Privacy

补录只引用仓库提交和既有记录，未引入具名业务材料。 未调整校验器、扫描范围或审批规则。

## Risks And Follow-up

本次核验覆盖描述静态检查与历史归档回归，未验证真实会话的宿主自动触发。 记录只说明本地变更验证情况，不授予候选发布或安装权限。
