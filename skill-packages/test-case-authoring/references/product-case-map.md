# 更新产品总功能测试用例

向用户取得一个已存在的绝对项目根，以及正式生效用例 scope 中的项目组和产品标识。请求包含目标路径时传入 `--target` 原值。资料、仓库所在位置和当前工作目录不能代选项目根。两个位置参数各为单层目录名。

先从正式发布清单取得该产品当前完整的生效分支集合，不能从当前评审批次推算。缺少完整集合、页面归属或正式校验器时，报告缺少的资料。空集合仅用于已核实该产品没有生效用例的刷新。以下为脱敏的选择文件格式，分支路径可相对选择文件。导航按真实发布资料给出从系统到独立页面的完整归属，沿途标明 menu、redirect 或 page。显示名取产品资料，已有业务分组和依赖说明可沿用发布接口的 business_groups、dependency_details。

```json
{
  "active_branches": ["published/CASE-001/primary"],
  "navigation": [
    {"path": ["demo", "sample", "web", "records"], "kind": "page"}
  ],
  "display_registry": {"modules": {"records": "记录管理"}}
}
```

用装有 ui-test 锁定依赖的 Python，在本 Skill 根目录运行下列命令。指定本次交付的 ui-test Skill 目录，即使两个包分别安装也须选用支持产品范围校验的版本。

```text
python scripts/product_case_map.py --project-root "<绝对项目根>" --group demo --product sample --ui-test "<ui-test Skill目录>" --input "<选择文件>"
```

仅校验拟用位置时可运行 `python scripts/product_target.py --kind cases --project-root "<绝对项目根>" --group demo --product sample`。生成命令会再次核实位置、生效指针、发布内容和单例视图。成功后回读标准输出指明的 `record`、`target`，核对产品、实际路径和本轮生效版本。总图位于 `demo/sample/test-case/总功能测试用例.md`，用例标题指向含完整操作和预期的正式 Human View，原功能用例模块分图继续可读。候选、测试点评审与位置记录均不改变功能用例的生效状态。

已发布测试点和已生效用例都有对应内容时，从两份总图的同一模块节点分别打开文件，核对都落在本产品的 `test-points/模块/<模块名>.md`。再从用例标题打开原有单例详情。先写用例时，首次批准会补上模块链接；先批准测试点时，下次生成用例总图会建立链接。用例的系统、上级分类路径、独立页面分别用 scope 标识与显示表中的名称核对，嵌套上级分类用 `/` 顺序连接。模块重名且完整归属不一致时，向用户列出双方归属并等待澄清。旧版用例总图缺少节点归属索引时先从用例入口用实际生效清单刷新。
