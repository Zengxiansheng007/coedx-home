# 先按原话确定本轮范围

主持人从实际对话判定动作与选区。全量清点整个指定范围，变更对比直接影响，增量维护保留稳定 ID，只评审可以与这些范围组合。遇到语义歧义，只问会改变依据、风险或受影响范围的问题。逐项核对实际原件和直接关系，脚本不解释业务语义。只读请求不派写、不执行、不改送审原件或正式资产。

在本包 scripts 路径下导入 task_scope。调用 `open_task(request, current, directory, query=query, baseline=baseline, dialogue=dialogue)`。request 传原话，directory 传新建的本轮过程目录。首次全量可省 baseline。current 和 baseline 分别从原稿、正式目录或独立的已确认业务材料提取。示例为局部变更。

```python
current = dict(object="文档", kind="case", module="编辑", version="2", items=[
    dict(id="A", rule="保存两次", locator="编辑/保存", reason="新增二次保存"),
    dict(id="B", rule="检查历史", locator="编辑/历史", depends_on={"A": "核验保存记录"})])
```

- 测试点用 kind=point，条目取完整分支。用例用 case，条目取完整用例。rule 留存可回读的业务内容，locator 定位原稿，必要时在条目内保留步骤、原文出处和完整上下文。输入仅限获准保留的本地脱敏资料。旧项只剩摘要时保留其编号和定位，省略 rule。现有待定内容填 pending 说明。只以明确决定登记 current.retired，键是已移除的旧编号，值是原因。缺项不自动废弃。reports 列出旧报告的 id 和 path，按旧版次和字节校验，不能迁到新版。
- 四种模式均注入只读查询函数 query(scope)，查本模块执行记录与步骤截图。返回 requested_scope 原样、实际 scope、sources、hits、gaps、links 和 actions_taken=0。无命中保留空列表和实际查过的范围。查询失败另报受影响项。首次测试点及 P0 也须查。
- dialogue 可省，或按[首稿约定](independent-draft.md)给 qa 路径和 decisions。task 取 object，scope 按实际选中顺序。主持人按原意只传仍有效的决定，逐字核对确认和继续，不能把确认汇总解释为继续。缺继续决定时等待。本轮 task.json 保存旧版、差异、直接影响、待评清单、查询与授权。用 `reopen(directory)` 回读。
- 核对返回的 request、mode、read_only、selection、inventory 与用户原意。未命中措辞、范围不符时停下核对，不能扩大。questions 只回原问答补所涉缺口，独立范围另按实选顺序承接。只评时将带原文和稿件落点的发现交回。可写时仍核阶段前提、完整录制或手写输入、角色及分级条件。仅在允许首次派写时调用 `dispatch(directory, batch_directory)`，batch_directory 固定用原批次工作目录，复用已有派写凭据。派写、正式合入、现场执行各自需要适用授权。
