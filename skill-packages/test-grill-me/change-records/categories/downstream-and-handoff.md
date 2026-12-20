# downstream-and-handoff Change Ledger

## Purpose

记录父 Skill 接续的可追溯变更。

## Outline

| Date | Change ID | Section | Change Type | Summary | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-02 | CR-20261202-002 | 父入口专业成果确认与手动汇总 | fixed | 共用契约归一与父阶段一次确认 | validated |
| 2026-12-02 | CR-20261202-001 | 父 Skill 接续 | changed | 复用共用提问候选并接入目标版 | validated |

## Detailed Records

### CR-20261202-002 - 父入口专业成果确认与手动汇总

- Section changed 为父入口专业成果确认与手动汇总。
- Before 为入口规则在多个位置重复解释确认与继续，父调用后的共用汇总和父阶段专业成果可能分别触发确认。
- After 为将共用确认规则收在父契约。父调用回流覆盖依据，父 Skill 展示唯一需要确认的本阶段专业成果；无父帧的手动调用继续展示自己的汇总。
- Why 为 #211 最终评审指出现行入口与已确认规格存在分歧。
- Impact 为仅改共用对话与父回流契约；用例端包及原有专业确认条件保持原状。
- Validation 见[详细记录](../entries/2026/2026-12/CR-20261202-002-final-review-repair.md)。

### CR-20261202-001 - 共用提问手动接续

- Section changed：父 Skill 接续
- Before：已有父上下文和返回契约。
- After：明确目标阶段前提和单独继续的语义。
- Why：落实 #212 的目标版入口及问答行为。
- Impact：专业前提与交付仍由父 Skill 负责。
- Validation：见详细记录。
- Detail record：[CR-20261202-001](../entries/2026/2026-12/CR-20261202-001-manual-entry.md)

## Outline · 2026-12-20

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-12-20 | CR-20261220-001 | downstream-and-handoff | changed | 阶段问答与接续 | applied |

## Detailed Records

### CR-20261220-001 - 阶段问答与接续

- Section changed: downstream-and-handoff
- Before: 问题跟着任务文件连续编号，手填答复和后续改口难以对应。
- After: 按实际阶段分档，按范围分节。核对展示版本、完整建议、独立复核、手填与聊天例外、旧号和恢复位置。
- Why: 按实际阶段恢复并核对答复来源。
- Impact: 两端共用问答，阶段归属不改变权限。
- Validation: 见详情中的隔离验收与回归。
- Detail record: [CR-20261220-001](../entries/2026/2026-12/CR-20261220-001-stage-records.md)
