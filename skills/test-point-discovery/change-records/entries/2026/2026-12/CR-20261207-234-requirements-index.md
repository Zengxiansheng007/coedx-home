# CR-20261207-234 - 从技能入口查回确认版本

| Field | Value |
|---|---|
| Status | applied |
| Target Skill | test-point-discovery |
| Source | [#234](https://github.com/Zengxiansheng007/coedx-home/issues/234) |
| Baseline | 8a3a150 |
| Author | Codex |
| Change Type | added |
| Scope | core-skill-md, references-and-assets, scripts-and-validation, downstream-and-handoff |

## Summary

在 SKILL.md 增加“需求索引”。references/requirements-index.json 保存本技能的确认版及其关联，Markdown 读者页由同一份数据生成。

## Context And Problem

此前读者无法从技能入口查回同一份需求的不同适用条款。文件改动记录无法说明条款的现行状态。

## Sections Changed

调整技能入口、增加来源索引、登记本次文件改动。仓库工具 tools/requirement_index.py 只向源码登记，使用原答复和被审字节核对具体版本。

## Decision And Alternatives

保留已确认版本和固定原稿标识。条款仅在有明确替代关系时改变状态。确认登记不创建新的 CR 或远端对象。

## Detailed Change

受限原稿保留在所属项目。展示资料标识、固定版本、摘要、原稿位置标记及申请查阅的办法。

## Impact Analysis

从本技能和另一受影响技能分别进入时，各自显示适用范围。正式发布、安装和远端证据分开处理。

## Validation Evidence

隔离源码和原件的四项回归通过，覆盖确认、错误输入、条款替代及旧版重放。复验命令为 python -B -m unittest discover -s tests -p test_requirement_index.py。仓库 copies 检查通过。create-skill 全包校验仍报告历史问题；本次 CR 和索引无新增告警。真实历史试点另由 #240 记录。

## Safety And Privacy

公开包不含私有原稿、答复、凭据或机器路径。来源权限由资料所属项目管理。

## Risks And Follow-up

本次入口无法替代资料所有者的访问控制。历史链接状态与安装版交付由 #235 验证。
