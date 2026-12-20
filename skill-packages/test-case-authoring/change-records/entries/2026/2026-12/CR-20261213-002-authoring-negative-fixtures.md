# CR-20261213-002 - 保留凭据拒绝测试的原始输入语义

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | test-case-authoring |
| Change Type | fixed |
| Scope | scripts-and-validation / safety-and-governance |
| Source | 本地严格校验复核 |
| Baseline | 2b302d48588a4aad532f64733c8bee80ce78c5ed |
| Author | Codex |
| Related Records | CR-20261212-246 |

## Summary

嵌套字段按普通映射构造，标题和澄清答复共用仅供测试的认证格式，手写稿从字段名和值生成原始文本。

## Context And Problem

三个测试模块把拒绝用的示例值连同字段赋值或认证方案直接写在源码中。静态扫描按文件报告，每个文件只报告最先命中的行。

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| scripts/test_authoring.py | 录制和标题 | 直接构造嵌套映射并提供测试用认证格式 |
| scripts/test_clarification.py | 实际答复 | 共用相同测试格式，维持原拒绝条件 |
| scripts/test_handwritten.py | 手写输入 | 以合成字段和值生成带引号及换行的原始输入 |

[变更索引](../../../index.md) · [scripts-and-validation](../../../categories/scripts-and-validation.md) · [safety-and-governance](../../../categories/safety-and-governance.md)

## Decision And Alternatives

拒绝测试仍须让产品收到原来的不合规输入。以合成字段和具体格式构造样本，保留原始调用、异常类型、异常信息和引用正例。

## Detailed Change

测试调用时比较嵌套值、录制片段、标题、澄清答复和手写输入的摘要。仓库分发目录只同步本次修改涉及的文件。

## Impact Analysis

变更仅触及测试及对应维护记录。生产检查、引用渲染、编写流程和接口不变。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| 专项回归 | 在 scripts 目录运行 python -B -m unittest test_authoring test_clarification test_handwritten -v | 17 项通过，拒绝和仅保留引用的断言均保留 | 本地专项回归记录 |
| 兼容性 | 在原测试函数调用处对比 5 组合成负例的序列化摘要与长度 | 一致 | 基线 2b302d4 和当前工作树 |
| 目录与记录 | create-skill 的 validate_create_skill.py，分别运行默认模式与 --require-change-records | 通过，零告警 | 本地候选校验结果 |
| 敏感数据 | 保留原校验器，扫描完整候选 | 未发现命中项 | 默认与严格模式报告 |

## Safety And Privacy

仅用原有合成值，核对文件只保存输入摘要和长度。未读取真实登录信息。 未调整校验器、扫描范围或审批规则。

## Risks And Follow-up

本次只验证本地拒绝行为。新增合成敏感字段时应同时验证传入值及拒绝结果。 记录只说明本地变更验证情况，不授予候选发布或安装权限。
