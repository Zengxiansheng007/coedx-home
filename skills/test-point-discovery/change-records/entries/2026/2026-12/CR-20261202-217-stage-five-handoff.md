# CR-20261202-217 · 阶段 5 确定交接范围与用途

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / safety-and-governance / downstream-and-handoff |
| Source | #211 v0.4 AC-038；#217 |
| Baseline | `5f488418cdd97bff91564617ee64855867a5bda2` |
| Author | Codex |
| Related Records | CR-20261202-216 |

## Summary

在阶段 4 实际保存的准确稿上核对可交分支、适用范围、依赖和用途，记录用户的实际选择，并回读同一准确稿和原问答。

## Context And Problem

基线的阶段 5 入口引用旧阶段 8 的操作规则，局部回流也使用旧编号。用途缺失只在特定情形触发提问，未明确确认建议与明确选择的停点。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| `SKILL.md` | 操作 12、验证 | 连到阶段 5 决定与回读，并增加针对性分轮请求 |
| `references/stage-entry.md` | 阶段 5 | 从阶段 4 实际保存回读的材料承接，明确本次选择 |
| `references/single-file-handoff.md` | 核对、选择、保存与回读 | 绑定准确路径、版本、必要上下文、选定范围、用途、依赖、限制、保留项及下游边界 |

## Decision And Alternatives

复用原单文件交接格式、阶段 4 的具体评审和唯一问答记录。在同文说明保存交接范围和用途。

## Detailed Change

推荐阶段或收到对建议的单独确认时等待。用户选择暂留时记录停点，选择子集时按已明确的版本、分支和用途更新说明，再实际回读两份原路径文件与来源。新业务事实回到受影响范围的阶段 3、4，保留其他有效评审。

## Impact Analysis

测试点正文沿用实际已审版本。引用其他分支只提供必要上下文。用例编写建议指向现有 `test-case-authoring` 入口，另等用户启动。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| 基线红点 | 按阶段 5 行为验收回读 | 活跃旧阶段 8 停点、旧局部回流、用途缺失处理不足 | 基线 `references/single-file-handoff.md` |
| 现有工具回归 | `python -B -X utf8 -m unittest discover -s tests/test-point-discovery` | 53 项通过 | 大纲、评审文件、发布、原生 XMind 读取 |
| Skill 结构及变更记录 | `validate_create_skill.py skills/test-point-discovery --require-change-records` | P0=0、P1=0、P2=1 | 既有中文描述触发词提示 |
| 补丁与凭据模式 | `git diff --check` 及扫描新增内容 | 通过，未匹配凭据模式 | 只使用模拟场景 |
| 分轮行为 | 阶段 4 原问答和准确稿的隔离模拟副本 | 待独立观察 | `tests/test-point-discovery/stage-217-request.md`、`stage-217-rubric.md` |

## Safety And Privacy

试验只涉及隔离的模拟库存告警材料。交接仍是文档使用决定，下游启动沿用原有条件。

## Risks And Follow-up

独立接收者需核对实际交接版本和可读永久依据。真实业务、原生客户端及安装状态未验证。

Refs: #211, #217

## 集成后的本机验收

实测先暂留、明确范围及用途而后交接，并独立从同一准确稿与其引用恢复所交分支和保留项。 证据登记见仓库中的 `tests/test-point-discovery/stage-211-local-results.md`。上面的待验记录保留为提交当时的状态。结论限于本机模拟和工具检查。
