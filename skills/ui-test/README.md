# UI-Test 用例编写与发布依赖

此目录提供 TCA 依赖的 Source Case v2 编译、构建校验、发布与产品目录聚合入口。公开测试使用合成用例和隔离临时目录。

```text
Source Case + 分支 Test Data
  → compile_case_v2
  → prepare_sync_plan / verify_release
  → render_product_aggregate_v2
```

运行环境依赖见 `requirements.lock`。在此目录运行 `python -B -m pytest -q tests` 核对编译、发布恢复和聚合。

## 正式 Human View 与 XMind 用例图

TCA 生成正式 Human View 后，编译器根据用例、分支、数据和构建标识校验交接产物。发布通过后，`export_product_case_maps` 读取已激活分支，生成总图 Markdown 和模块分图 Markdown。总图提供模块分图及单例 Human View 的文件入口。使用 XMind 时，由评审者手动导入 Markdown。

刷新索引独立保存，按总图摘要查找。更新前校验已生成的分图，内容未变的模块沿用原文件。

## 功能用例执行适配层（#251）

将本目录保留在独立 checkout 内。现有完整 UI-Test 是宿主，保留原启动器、能力清单、子技能、项目配置、发布器和任务账本。不要将本目录整体复制到用户级技能目录，也不要覆盖同名的 `scripts/ui_test_suite.py`。只在本次需要接入的任务中显式调用这里的入口。撤回时改回原入口，保留已产生的任务账本和证据。

| 范围 | 文件或职责 |
| --- | --- |
| 入口和契约 | 本目录的 SKILL.md、references 下的 case-session、field-readback、evidence-query、p1-return 文档 |
| 执行适配 | scripts/ui_test_suite.py、scripts/field_readback.cjs、scripts/ui_test_core 下的 case_intake.py、case_session.py、result_checks.py、task_journal.py |
| 复用 | 该 checkout 的完整 scripts/ui_test_core 包及其现有依赖，包括 evidence_query.py 和 p1_probe.py。单独拷贝四个 Python 模块不能满足包初始化依赖 |
| 所选宿主 | 用 --suite 指向可信的完整 UI-Test 根目录。原有命令交由该套件处理。使用单用例读取器时，另用 --authoring 指向配套编写包 |

在本目录执行以下命令。第一条只读取完整套件的能力清单。第二条读取同版材料并核对所选执行器。第三条以离线观察逐项比对。参数示例中的文件和路径由调用方提供。

```text
python -B scripts/ui_test_suite.py --suite <完整套件目录> catalog
python -B scripts/ui_test_suite.py --suite <完整套件目录> case-plan request.json
python -B scripts/ui_test_suite.py case-verify observations-input.json
```

case-plan 指定套件时取输出中的 plan 对象交给 Session 或 case-verify。缺材料返回 gaps 和退出码 2。case-verify 正常输出中也可能有 mismatch 或 not-run，须检查逐项判定。计划和观察核对均不会自行启动浏览器。宿主在动作前调用 Session，负责真实授权、执行、取证和阶段发布，单独转发旧命令不会自动接管原宿主的操作。case-history 查询原件，case-index 交回已发布阶段，case-probe 复用已证事实，补探仍需可信宿主和相应授权。

### 离线复现

运行 `python -B -m pytest -q -p no:cacheprovider tests/test_catalogue_flow.py` 核对合成书目的提交、关联复核、返回、上架和历史检索。六个接续尝试只构成一次任务。稳定性另用两份独立读回样本验证。上述数据均为演练输入。

双路浏览器夹具需要显式设置 EX02_PLAYWRIGHT（Playwright 包）、EX02_OBSERVER（完整套件的 step_observation.cjs）、EX02_CHROME（含 chrome_page.cjs、chrome_step.cjs 和 publish.py 的目录），可选 EX02_OUT 指向已建好的输出目录。运行 tests/test_field_readback.py 时用离线 Chromium 和内存表单。未配置时该条跳过。该演练不验证真实模型、MCP 操作、业务结果或接收端送达。
