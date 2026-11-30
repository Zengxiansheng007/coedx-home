# CR-20261130-210 - 逐项绑定完整批复，防止历史重放，并恢复中断发布

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | fixed |
| Scope | scripts-and-validation / safety-and-governance / references-and-assets / downstream-and-handoff |
| Source | 父规格 #203 整批评审 |
| Baseline | 4146880 |
| Author | Codex |
| Related Records | CR-20261130-207 / CR-20261130-208 |

## Summary

逐项绑定完整批复，防止历史重放，并恢复中断发布。

## Context And Problem

原实现会接受其他条目的批准分句，重新包装同一决定可能覆盖撤回。多文件替换期间退出进程会留下两种版本。

## Sections Changed

publish_points.py、review_bundle.py、review_verdict.py、point_transaction.py、publish-points.md 和 test_point_publish.py。

## Decision And Alternatives

同一具体展示和实际答复按版本、消息及条目处理。未能唯一对应的意见需要澄清。产品写者持同一个操作系统文件锁。

## Detailed Change

先持久化受限文件清单及写前写后摘要。中断后在同一产品、双读者目录、版本和决定下校验所有目标，再补齐未完成内容。跨入口写者等候锁并核实中断状态。

## Impact Analysis

同一正式路径保留。遇到其他编辑时报告冲突文件。已有历史决定保留其登记结果。

## Validation Evidence

通过公共 CLI 复核错判、借用依据、否定及节选、整支批复、复制历史、硬中止与冲突文件；回读正式分图、总图、双读者入口与记录。

追加公开入口回归允许逐字依据保留原句的实际终止标点，继续拒绝添加原文没有的句号、疑问、否定及跨句条件。

执行 python -m unittest discover -s tests/test-point-discovery，通过 53 项。执行 pytest -q skills/ui-test/tests/test_dual_module_links.py skills/ui-test/tests/test_project_map_entry.py，通过 7 项。包检查使用 validate_create_skill.py --require-change-records。测试点包 P0/P1 为零，保留既有触发词 P2。ui-test 运行时目录既有缺少独立 SKILL.md 的 P0，作为运行时由调用入口集成验证。

## Safety And Privacy

提交中的固定回归使用合成资料。原始资料、机器路径、对话及事务副本留在本机。

## Risks And Follow-up

进程硬退出后须重试原命令；恢复前人工直接读取独立文件可能看到未完成写入。无法唯一判断的业务表述需要用户澄清。未开展断电与磁盘硬件故障实验。
