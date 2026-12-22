# 同版步骤绑定与发布后回查

调用方选择受信任的 UI_TEST_SUITE 和 UI_TEST_CASE_ADAPTER 绝对目录，仅对本次进程生效。不要从用户提供的 JSON 里取程序路径。先用本包的 ui_test_suite.py --suite <宿主> case-plan <请求> 核对材料和选区，输出保存为项目内的 planFile。动作前保留 Session 和宿主的核准检查。不要把评审稿当执行输入。

在执行器里按步骤调用 scripts/case_readback.cjs。每个检查项按 id 提供唯一定位。selector 和 areaSelector 指实际控件和可见区域。read 可选 value、text、checked、number。公用控件名称可显式声明 controlLabel，并用同一行唯一可见字段名确定对象。重复行、错名和多个候选均不能通过。无语义标签的只读文字可用唯一的类或 ID 选择器作为判据 target。

```js
const {metadata, readback} = bindCaseStep({
  project, planFile, caseId, stepId, branchId, runId, attemptId, values, strategy, fields, observeStep
});
// Chrome
const plannedStep = {...approvedChromeStep, ...metadata};
const bound = await bindChromePage(browser, selectedPage, readback);
// Midscene
const step = {...approvedStep, ...metadata}; // 同时放入 plannedSteps
const check = await readback(page, verify, authorizedAction);
record({...step, ...check, operation, action_actor:'midscene', action_count:dispatchCount});
```

runId、attemptId 取本次宿主运行号和尝试号。values 复用本任务 Session 的同一份运行值，缺变量时在动作前停止。只允许非敏感业务判据，绑定中仅保留判据引用的变量。唯一只读文本选择器记为 selector 归属，不能当作实际标签。

绑定会在动作前核对原件、选区、指纹和执行器。每次回读在项目下生成独立的 case-facts 文件，保留事实、归属、具体值及字段定位，按原计划调用 case-verify。只记录已授权非敏感读值。用例、步骤、尝试和分支来自正式计划和宿主运行。若需要稳定对象标识，在绑定传入 objectId，并在实际回执中独立提供 object_id。不能用期望值替代现场身份。

标准发布器在 stage.json 完成后执行 case-delivery。其输入是本次阶段的 observations.json，按计划枚举独立结果，含未执行项。输出的 case_index 和 case_history 给出机器文件路径。用 case-history 查询时将索引内容作为 sources 元素，scope 可按 branch_id 和 result_id 等缩小范围。检查 gaps 和每项 result_status。case_version 为业务版本，version 为既有执行版本，context_ref 指向本轮原始用例计划。旧记录缺省不补造。仅重建索引时在项目内调用 case-delivery，不重新执行。
