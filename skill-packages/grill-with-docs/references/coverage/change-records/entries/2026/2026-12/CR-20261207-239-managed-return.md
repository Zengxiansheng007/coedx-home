# CR-20261207-239 升级后保留受管访谈回传

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | grill-with-docs 包外覆盖扩展 |
| Change Type | changed / validation |
| Scope | references-and-assets / scripts-and-validation / downstream-and-handoff |
| Source | [#239](https://github.com/Zengxiansheng007/coedx-home/issues/239) |
| Baseline | record.md SHA-256 4e813186088806c6ed2fc55c1be4ecef482237a923ca7249d88c2ebf068a9067 |
| Author | Codex |

## Summary

让升级后的原入口在受管访谈结束时交出接收方需要的专业声明。独立调用仍独立结束。

## Context And Problem

指定官方版本的新会话恢复了旧答复并产生同版双稿。初次回传只有通用结果，缺少受管访谈的专属交付字段。原调用方正确拒绝。

## Sections Changed

- record.md 在完成时说明如何绑定具体成稿的确认和专业判断。
- managed_return.py 合并同一帧提供的声明，检查同版附册与实际人工稿。
- test_managed_return.py 从 CLI 验证无声明、未确认、未完成辅助、异帧、错版和重复写入会被拒绝。

## Decision And Alternatives

复用原调用协议，接收器不变。生成文件和用户答复的真实性仍由执行者分别核实。没有给通用 completed 状态补默认布尔值。

## Detailed Change

包外工具只生成新的本地回传文件。确认来源、版本、清单和辅助完成状态均须由实际执行方提供。无附册的普通产品不用本工具。

## Impact Analysis

沿用入口已加载的 record.md。升级程序会按其中的引用检查工具可达。无需增加另一个上游引用、安装依赖或变更已运行的访谈。

## Validation Evidence

CLI 隔离反例与真实双稿核验通过。原调用方先拒收缺少声明的通用回执，再实际接收执行者补全的回执。[公开验收摘录](../../../../../../evidence/spec-232/grill-upgrade-live.json)仅保留本次明细中的可披露部分。新工具离线重放相同专业声明，未用它重报一个新的业务事件。

## Safety And Privacy

源码中只有合成测试答复和脱敏观察。真实访谈、绝对路径、确认原文、完整回执不作为公开内容。

## Risks And Follow-up

静态状态和程序校验不能证明授权或受限材料的真实性。只核实指定官方版本。项目内已有扩展沿用其自有版本，已有安装副本和全局设置未被改写。
