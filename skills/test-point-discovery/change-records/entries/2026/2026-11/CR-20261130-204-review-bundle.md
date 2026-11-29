# CR-20261130-204 - 首次待评双读者交付

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / downstream-and-handoff |
| Source | #204，父规格 #203 AC-018 |
| Baseline | 0c683f8fe88528f8b24f8b0c302b9de065b177b7 |
| Author | Codex |
| Related Records | CR-20261128-198 |

## Summary

从已确认大纲和同一套规则生成待评人工稿及可追溯的 Agent 入口，修订后两者可定位到同版业务内容和范围。

## Context And Problem

原稿将长说明、编号和业务预期放在一起，独立接手者无法用固定程序核对两份材料属于同版。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| SKILL.md、references/writing-review.md | 阶段 6 | 接入双读者交付，标清待评阶段说明区的归属 |
| references/review-bundle.md | 正常入口 | 输入、命令、版本及修订规则 |
| scripts/review_bundle.py | build、verify | 沿用大纲校验，从同版规则生成两份文档，检查原件和展示内容 |
| tests/test-point-discovery/test_review_bundle.py | 命令级回归 | 合成场景和本地临时目录 |

## Decision And Alternatives

两个入口共用同一份规则记录，以完整内容与归属计算版本。输出目录按轮次保留，避免修订覆盖评审者看过的版本。

## Detailed Change

规则保存来源定位和原件指纹、已有编号和实际范围，人工稿只展示树、条件、预期和影响判断的未知。正式合入可复用 review.json 与 verify。

## Impact Analysis

影响首次待评及后续修订。具体稿的批准仍由阶段 7 处理。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| TDD | python -m unittest discover -s tests/test-point-discovery -p test_review_bundle.py | 初次缺入口失败，开发后 4 项通过 | 首稿、带出处的修订、旧版保护、来源缺失或改变、混版及大纲范围 |
| 集成复核 | 同一命令，增加阶段 6 指引与示例检查 | 旧单行指引复现失败；修改后 5 项通过 | 两个示例均以两空格嵌套列表表示条件及其直接预期，数量和超限处理同属一项预期 |
| 全目录回归 | python -m unittest discover -s tests/test-point-discovery | 36 项通过 | 含大纲、修订及双读者公开入口 |
| 结构与记录 | validate_create_skill.py skills/test-point-discovery --require-change-records | P0=0，P1=0，P2=1 | 既有中文 description 的触发措辞提示 |
| 公开材料 | 检查新增脚本、参考、测试中的账号路径及凭据模式 | 未命中 | 仅使用合成输入 |
| 集成业务验收 | 交付版本由 #209 运行 | 本票仅验证合成场景 | 整批单独记录验收范围 |

## Safety And Privacy

业务原件、来源指纹、实际已有编号及绝对路径仅进入本地交付。本票测试使用虚构借阅资料。

## Risks And Follow-up

文件哈希可定位资料版本；规则语义、原文所在章节及评审决定需由接手人按原件核对。此票未执行设备测试。
