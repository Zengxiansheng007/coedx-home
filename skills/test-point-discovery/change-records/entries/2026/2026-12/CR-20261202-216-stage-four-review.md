# CR-20261202-216 · 阶段 4 具体评审、部分合入与模块收尾

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / safety-and-governance / downstream-and-handoff |
| Source | #211 v0.4 AC-037、AC-038；#216 |
| Baseline | `bef60254a491b18923efe84b40a6bd96ea6da6a4` |
| Author | Codex |

## Summary

获准进入阶段 4 后集中编写并直接提交有版本的具体稿。混合意见按分支处置。保存并回读独立获准部分及永久依据后，才清理相应临时项。

## Context And Problem

基线的有效参考把编写与评审拆到旧阶段 6、7，要求收尾后直接进入下一模块，和五阶段入口及裸确认的停点冲突。阶段 4 改变业务检查终点的场景需要同一原问答承接。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| `SKILL.md` | 步骤 8、9 与验证 | 直接评具体版、有界部分合入、收尾后推荐等待 |
| `references/writing-review.md`、`review-bundle.md`、`outline-gate.md` | 出稿前提与显示 | 阶段 3 覆盖、范围和继续决定与大纲齐备后，生成并实际展示同版稿 |
| `references/review-and-progress.md`、`module-clarification.md` | 具体评审、局部回流、模块收尾 | 原问答承接检查终点变化，准确范围与永久依据回读后清理；模块完成推荐下一模块并等待 |
| `references/feedback-review.md`、`xmind-feedback.md`、`async-exchange.md` | 共同反馈与专业结果 | 接回同一阶段 4，保留各反馈来源和受影响终点 |
| `tests/test-point-discovery/stage-216-*.md` | 分轮演练 | 对实际稿件和同一问答观察混合评审、分支重审及下一模块停点 |

## Decision And Alternatives

沿用现有双读者出稿、大纲、产品发布与 XMind 读取程序。自然语言的真实范围、业务含义与依赖由父 Skill 对照实际展示及答复判断。

## Detailed Change

固定待评路径、版号和反馈来源。部分认可时只更新可独立成立且获准的分支。新终点涉及的分支回原问答重新澄清并复核可写范围，确定后集中展示修订稿，等待具体重审。未完分支、原稿、其他模块和历史决定保持可回读。

## Impact Analysis

用户可完成当前模块后停在下一模块阶段 3 推荐，或选择交接。阶段 5 的详细范围与用途流程留给 #217，旧任务入口适配留给 #219。保留产品合入程序、模块正式稿路径和双总图引用关系。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| 基线红点 | 按观察项回读冻结基线 | 旧阶段 6 要求转阶段 7 评审，旧推进参考要求自动推进 | 基线 `writing-review.md`、`review-and-progress.md` |
| 现有工具回归 | `python -B -X utf8 -m unittest discover -s tests/test-point-discovery` | 53 项通过 | 大纲、双读者、产品合入、原生 XMind 读取 |
| Skill 及变更记录 | `validate_create_skill.py skills/test-point-discovery --require-change-records` | P0=0、P1=0、P2=1 | 候选通过，既有中文描述触发词提示 |
| 凭据模式 | 扫描变更新增行与新增文件 | 无匹配 | 新增场景和素材均为模拟 |
| 阶段 4 对话 | 父入口接续 #215 的同一原问答并实际分轮反馈 | 待独立观察 | stage-216-request.md、stage-216-rubric.md |

## Safety And Privacy

演练模拟库存预警规则和实际分轮答复，使用本机隔离目录。准确稿写入沿用已授权目标及现有产品位置校验。

## Risks And Follow-up

语义路径需回读实际稿件、答复和准确版本。原生 XMind 客户端往返和真实业务使用不在本票的隔离演练范围内。

Refs: #211, #216

## 集成后的本机验收

实测部分批准、保留旧稿、局部回流、准确稿保存回读、限定清理和后续模块接续。 证据登记见仓库中的 `tests/test-point-discovery/stage-211-local-results.md`。上面的待验记录保留为提交当时的状态。结论限于本机模拟和工具检查。
