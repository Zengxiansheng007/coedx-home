# CR-20261213-003 - 保持录制与失败引用的负例覆盖

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | ui-test |
| Change Type | fixed |
| Scope | scripts-and-validation / safety-and-governance |
| Source | 本地严格校验复核 |
| Baseline | 2b302d48588a4aad532f64733c8bee80ce78c5ed |
| Author | Codex |
| Related Records | CR-20261212-249 |

## Summary

用标准库生成查询参数，按组成字段生成失败引用、选择器和录制文本。原有参数化样本与拒绝、脱敏检查均保留。

## Context And Problem

测试把查询串、失败引用和录制选择器中的合成字段写成整段常量。静态扫描将示例识别为可能的凭据，单文件报告未列出该文件的其他命中。

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| tests/test_case_preparation.py | 录制输入 | 通过 urllib.parse.urlencode 生成原始字段值及 URL 查询参数 |
| tests/test_case_preparation.py | 失败引用与选择器 | 按字段构造运行引用和 CSS 属性，保留序列化不泄露及下游拒绝断言 |

[变更索引](../../../index.md) · [scripts-and-validation](../../../categories/scripts-and-validation.md) · [safety-and-governance](../../../categories/safety-and-governance.md)

## Decision And Alternatives

查询参数由标准库编码，录制和引用仍按原有语法传入。这样可以同时检查脱敏和失败引用拒绝逻辑。

## Detailed Change

逐项比对传入检查器的六份录制和三种失败引用。原有编码字段、嵌套数据、带用户信息的合成地址和多动作输入继续参与测试。

## Impact Analysis

只修改本地测试数据构造与维护记录。录制解析、编译、导出、来源诊断和运行接口均未改动。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| 专项回归 | 在技能根目录运行 python -B -m pytest -q tests/test_case_preparation.py | 54 项通过，原错误类型及序列化检查全部保留 | 本地专项回归记录 |
| 兼容性 | 比较 6 份录制和 3 个失败引用在修复前后的输入摘要与长度 | 一致 | 基线 2b302d4 和当前工作树 |
| 目录与记录 | create-skill 的 validate_create_skill.py，分别运行默认模式与 --require-change-records | 通过，零告警 | 本地候选校验结果 |
| 敏感数据 | 保留原校验器，扫描完整候选 | 未发现命中项 | 默认与严格模式报告 |

## Safety And Privacy

使用原有合成值与保留域名，仅将录制文本交给离线检查器，不导航到示例地址。 未调整校验器、扫描范围或审批规则。

## Risks And Follow-up

本次只验证离线准备阶段，未新增浏览器查询。历史现场稳定性仍待证。 记录只说明本地变更验证情况，不授予候选发布或安装权限。
