---
name: ui-test
description: Use when 用户需要从功能用例原稿和配套执行资料制定 UI 测试计划，查询历史原件、补探 P1 缺失事实、核对两路观察、恢复关联用例及交回执行证据。已有 Packet、探索或发布请求需配合用户选定的完整 UI-Test 套件。
---

# 功能用例执行入口

用 [ui_test_suite.py](scripts/ui_test_suite.py) 接收请求。此目录包含计划、核验与交接适配层。运行已有命令时用 `--suite` 明确选择另一个完整套件的根目录，沿用其能力清单、workflow、Packet、项目和运行号，参数放在命令名前。未选定或存在歧义时先停下。不要用仓库适配层替换已有完整安装。

1. 仅评稿或查历史时按[查询约定](references/evidence-query.md)执行 `case-history request.json`。核对版本、对象和原图。补探走 [P1 事实交回](references/p1-return.md) 与 `case-probe`。已写成的 P1 沿用既有比对和 p1_handoff。
2. `case-plan request.json` 接收同版 Markdown 与 Agent JSON，引用相对请求文件定位。需单例解析器时加 `--authoring` 指定同版编写包。按[输入检查](scripts/ui_test_core/case_intake.py)核对选区、角色、起点、数据、等级、调用、逐结果来源和停止条件。计划有缺口即停止相关动作。默认 explore，明确要求 Chrome 才选 explore-chrome。
3. 核对批准的计划摘要、环境、任务、角色、操作及数据边界。私有视口和模型范围须单独核准。先在所选套件验证 Packet。只读不点击业务写入口。既有授权不自动转给新任务。运行期间依照[会话约定](references/case-session.md)保存值和回执。跨执行器共用一份任务账本。
4. 按[两路字段回读](references/field-readback.md)逐项取证。Chrome 用官方 MCP 同一标签页独立回读，保留 prepare/publish。用 `case-verify` 复核计划及观察，逐项区分缺测、未就绪、无法读值、不符和符合。
5. 按所选套件原发布器封存各阶段。用 `case-index` 回交标准报告、原图及逐项映射。单列未跑范围、恢复停点及稳定性，管理端提示不能证明接收端送达。

双路执行按[同版步骤绑定与发布后回查](references/case-delivery.md)接入。

## Safety

缺少选区、权限、执行器或必要取证条件时，列明步骤和缺项。结果未知先读原件。不得将未核实的动作当作未触发。不要把账号、口令、Cookie 或无关人员资料放入模型输入和报告。

## Validation

在本目录用 `python -B -m pytest -p no:cacheprovider -q tests` 回归。另用所选完整套件核对 Packet 路由和原件。对照各次起点、实际动作次数、逐结果读值和证据，分开标明隔离回放和真实执行范围。
