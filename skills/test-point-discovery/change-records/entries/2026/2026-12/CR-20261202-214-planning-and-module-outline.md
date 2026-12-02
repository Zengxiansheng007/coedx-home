# CR-20261202-214 · 同版规划表图与所属模块大纲

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / safety-and-governance |
| Source | #211 v0.4 AC-036、#214 |
| Baseline | `42a6c0771ba252f2227f8ef968ce5c893bf1c7a6`（已集成 #213） |
| Author | Codex |

## Summary

阶段 2 同次展示同版规划表、关系 HTML 和 PNG。只确认规划时推荐首模块并等待。阶段 3 实际进入所属模块时展示并核验大纲。

## Context And Problem

原路线已有 archify 和大纲程序，但顺序变更未要求读图对照可见版本，父入口可把已有规划确认直接读成模块澄清。大纲参考的“首次调用”也未限定为进入所属模块。#214 验收要求能追溯每项决定所指的实际成果、版本和范围。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| `SKILL.md` 与 `references/stage-entry.md` | 阶段 2 和阶段 3 | 指向同版表图、等待或进入，并将大纲定位到所属模块 |
| `references/planning-confirmation.md` | 绘图、同版展示、继续 | 同源修订可见版本与顺序，实际生成回读，确认与继续各自保存 |
| `references/outline-gate.md` | 采用、展示与固定校验 | 按任务、模块版本和范围回查原话并展示，变更及跨模块移动分别核对 |
| `tests/test-point-discovery/stage-214-*.md` | 分轮演练 | 真实表图改序、确认与继续、原树及变更树、原记录检查 |

## Decision And Alternatives

用现有 archify 制作图，沿用 check_outline 校验原决定与本次请求。保留顺序和业务关系方向的独立含义，避免改排导致箭头反转。示例、补充和移动在实际进入模块后展示拟用层级和差异。跨模块移动分别保留证据和决定。受影响范围需先回核规划。

## Detailed Change

每版规划保留实际表图路径、可见版本、读图和匹配答复。在唯一原问答中保留继续决定与模块大纲校验版本、分支范围、原话引用。阶段 4 仍独立核对出稿条件，并从实际稿件评审取得稿件批准。

## Impact Analysis

不改固定程序、总图或正式写入接口。其他阶段的专业行为由对应子票完成。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| 开发前入口核对 | 对比 #214 演练观察点、基线父入口和现有大纲回归 | 发现顺序版本可见性与转场、大纲归属不一致 | stage-214-rubric.md、基线 SKILL.md 与阶段参考 |
| 测试点工具回归 | `python -B -X utf8 -m unittest discover -s tests/test-point-discovery` | 53 项通过 | 大纲、具体评审及发布、XMind 读取 |
| 仓库检查 | `python -B -X utf8 tools/checks.py` | 8 组通过 | 依赖、工作流、验证、用例编写、JMeter、结构、注册表、包副本 |
| Skill 结构与变更记录 | `validate_create_skill.py skills/test-point-discovery --require-change-records` | P0=0、P1=0；保留原中文触发词描述的 P2 启发式提示 | 候选验证 |
| 敏感串核对 | 对本票新增说明及模拟输入检查密钥、令牌及认证串模式 | 未发现匹配 | 自动模式扫描与文档差异回读 |
| 专项模拟 | 从实际父入口与独立主持逐轮输入 | 待独立观察 | stage-214-request.md、stage-214-rubric.md |
| 真实业务 | 仅授权虚构业务素材与本地开发 | 本轮未执行 | 不影响本地模拟身份 |

## Safety And Privacy

附带文件给出虚构业务演练入口。在授权目录保存活动材料，禁用非必要的版本联网检查。候选工作流与本地验证不授予宿主安装或正式发布权限。

## Risks And Follow-up

独立接续图像读回和逐轮模拟待主持核对。真实业务不在本票范围。

Refs: #211, #214

## 集成后的本机验收

实际同版表图完成改序，业务箭头保持；原树采用、仅举例、同模块新增及跨模块移动均见独立分轮记录。 证据登记见仓库中的 `tests/test-point-discovery/stage-211-local-results.md`。上面的待验记录保留为提交当时的状态。结论限于本机模拟和工具检查。
