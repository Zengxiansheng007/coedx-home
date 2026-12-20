# Agent Metadata Change Ledger

## Purpose

记录入口提示的变更。

## Outline


| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-12-20 | CR-20261220-001 | agent-metadata | changed | 阶段问答与接续 | applied |

## Detailed Records

### CR-20261220-001 - 阶段问答与接续

- Section changed: agent-metadata
- Before: 问题跟着任务文件连续编号，手填答复和后续改口难以对应。
- After: 默认提示改为按当前阶段查找，按实际阶段分档，按范围分节。核对展示版本、完整建议、独立复核、手填与聊天例外、旧号和恢复位置。
- Why: 按实际阶段恢复并核对答复来源。
- Impact: 两端共用问答，阶段归属不改变权限。
- Validation: 见详情中的隔离验收与回归。
- Detail record: [CR-20261220-001](../entries/2026/2026-12/CR-20261220-001-stage-records.md)
