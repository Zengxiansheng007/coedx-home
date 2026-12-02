# core-skill-md Change Ledger

## Purpose

记录手动接续与分轮澄清的可追溯变更。

## Outline

| Date | Change ID | Section | Change Type | Summary | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-02 | CR-20261202-002 | 汇总流程与返回指针 | fixed | 共用契约归一与父阶段一次确认 | validated |
| 2026-12-02 | CR-20261202-001 | 手动接续与分轮澄清 | changed | 复用共用提问候选并接入目标版 | validated |

## Detailed Records

### CR-20261202-002 - 汇总流程与返回指针

- Section changed 为汇总流程与返回指针。
- Before 为入口规则在多个位置重复解释确认与继续，父调用后的共用汇总和父阶段专业成果可能分别触发确认。
- After 为将共用确认规则收在父契约。父调用回流覆盖依据，父 Skill 展示唯一需要确认的本阶段专业成果；无父帧的手动调用继续展示自己的汇总。
- Why 为 #211 最终评审指出现行入口与已确认规格存在分歧。
- Impact 为仅改共用对话与父回流契约；用例端包及原有专业确认条件保持原状。
- Validation 见[详细记录](../entries/2026/2026-12/CR-20261202-002-final-review-repair.md)。

### CR-20261202-001 - 共用提问手动接续

- Section changed：手动接续与分轮澄清
- Before：手动分支始终展示阶段菜单。
- After：明确且可进入的阶段直接接续。保留部分答复及明确转产品的语义。
- Why：落实 #212 的目标版入口及问答行为。
- Impact：手动调用从现有任务继续。
- Validation：见详细记录。
- Detail record：[CR-20261202-001](../entries/2026/2026-12/CR-20261202-001-manual-entry.md)
