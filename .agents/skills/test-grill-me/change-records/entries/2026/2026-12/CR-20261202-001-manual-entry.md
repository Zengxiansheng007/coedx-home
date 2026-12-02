# CR-20261202-001 - 共用提问手动接续

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | test-grill-me |
| Change Type | added / changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / downstream-and-handoff |
| Source | [#212](https://github.com/Zengxiansheng007/coedx-home/issues/212)、[#122](https://github.com/Zengxiansheng007/coedx-home/issues/122) |
| Baseline | 目标 `acc2287eeaae464a5b7b2a4b5d3c5f75f7185dd8`。复用源 `6a56e310f04d28f32e471ed3520c34cb74eee584` |
| Author | Codex |
| Related Records | [来源与适配](../../../../references/provenance.md) |

## Summary

从现有任务按名称调用共用提问，继续使用原问答 MD。

## Context And Problem

目标基线有父调用约定，缺少独立包。#122 候选保留了来源、覆盖与回流规则，手动分支和复合意图需适配本期规格。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| SKILL.md | 入口、分轮和回流 | 已知可进入阶段直接接续，部分答复留原题，明确转产品时记录未决影响 |
| references/ | 父契约、记录、来源 | 分开确认与继续，回用原问答，记录移植基线 |
| tools/checks.py | 仓库 Skill 集合 | 将源包和项目发现副本纳入已有格式和副本一致性检查 |

## Decision And Alternatives

复用原包的步骤和覆盖参考。沿用同仓库双路径约定，由副本校验约束内容一致。

## Detailed Change

先核对实际任务、当前阶段及可进入的范围。独立问题同轮提出，有依赖的题等待。汇总确认绑定实际对象、版本和范围。专业前提齐备且收到继续意图才交回对应父 Skill。

## Impact Analysis

测试点和用例端可按同名加载。父入口接入和联验由后续工单完成。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| 缺包复现 | `python -B tools/checks.py --stage copies` | 登记新包后、导入前失败 | 缺少项目发现入口 |
| 仓库副本与格式 | `python -X utf8 -B tools/checks.py --stage copies` 及 `--stage format` | 通过 | 两处入口通过格式检查，12 个文件逐字节一致 |
| 包校验 | `validate_create_skill.py --require-change-records` | 通过 | 包结构及变更记录 |
| 敏感数据扫描 | 凭据与私密链接模式扫描 | 未匹配 | 包仅引用公开工单和上游文件哈希 |
| 实际入口 | 使用隔离版按名称接续已有任务，逐轮提供假设业务答复，回读原问答 | 待独立演练 | 证明依据为真实对话、原问答和返回位置 |

## Safety And Privacy

演练采用假设业务。保留上游许可证和脱敏规则。该包为候选工作流指引。

## Risks And Follow-up

父 Skill 和手动入口的联验将在 #218 完成。

## 集成后的本机验收

真实手动话轮验证部分答复、未知、明确产品暂留、确认后等待和继续回父入口；最终候选重验按名入口及现行阶段。 证据登记见仓库中的 `tests/test-point-discovery/stage-211-local-results.md`。上面的待验记录保留为提交当时的状态。结论限于本机模拟和工具检查。
