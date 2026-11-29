# CR-20261130-207 - 撤回最后一项后保持既有模块链接

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | ui-test |
| Change Type | fixed |
| Scope | scripts-and-validation / downstream-and-handoff |
| Source | #207，父规格 #203 |
| Baseline | 65f618d |
| Author | Codex |
| Related Records | CR-20261130-208 |

## Summary

已发布模块的最后一项被明确退回后，已有用例链接继续打开该模块文件。

## Context And Problem

链接程序曾只查询非空规则集合，最后一项退回后用例总图丢失分图入口。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| scripts/ui_test_core/point_module_links.py | 绑定、回查文件 | 识别已发布但当前为空的正式分图 |
| tests/test_dual_module_links.py | 两种发布顺序 | 撤回后再次发布用例，解析两份总图链接 |

## Decision And Alternatives

使用既有归属和发布状态识别正式模块。新模块仅有待评或退回决定时仍不绑定。

## Detailed Change

两份可独立安装的链接程序保持一致，沿用已有完整归属校验。

## Impact Analysis

仅变化已拥有正式文件的空模块入口。用例节点仍由各自生效记录生成。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| 跨入口回归 | pytest -q skills/ui-test/tests/test_dual_module_links.py | 3 passed | 两种顺序修复前均丢失链接，修复后逐条解析到原分图 |
| 包检查 | validate_create_skill.py skills/ui-test --require-change-records | P0=1，沿用主线基线 | 此目录是编译与发布运行时，缺少独立 SKILL.md |

## Safety And Privacy

使用合成数据。未提交业务原件及本机项目路径。

## Risks And Follow-up

真实业务的集成验收由 #209 报告。
