# 只读查找历史阶段

从当前选定的 UI-Test 套件把 `scripts` 加入 Python 导入路径，调用
`ui_test_core.evidence_query.query_history(sources, scope, links=...)`。
本入口读取运行目录及原件，不重建目录索引，不接触网页、模型或业务对象。
正式发布和登记继续使用实际套件的 execution-report、evidence 和 run-catalog。

```python
from ui_test_core.evidence_query import query_history

result = query_history(
    [{"path": project, "module": "订单", "environment": "模拟环境",
      "level": "P0", "context_ref": "本轮指定的订单选区"}],
    {"page": "创建"},
    links=[{"from": {"run_id": "r1", "step_id": "A"},
            "to": {"run_id": "r2", "step_id": "B"},
            "kind": "call", "basis": "用例一第 A 步调用用例二第 B 步"}],
)
```

- `sources` 逐项传本地项目、运行目录、阶段目录或该阶段原件路径。无现成模块字段时，可用带 `path` 和 `context_ref` 的记录提供目录归属，包括 project、environment、module、page、level。按本次真实选区给出，原记录字段优先。不要把待查版本当作历史版本。
- `scope` 为精确匹配，支持以上五项及 case_id、version、step_id、run_id、attempt_id、branch_id、result_id。since 和 until 比较阶段开始时间，ISO 时间含边界，缺时区按 UTC。空对象查询指定原件的全部记录。未命中只说明本次范围。
- 可用 `links` 沿调用、数据流、页面跳转或共同流程双向追查，kind 分别为 call、data、navigation、flow。必须给两个唯一端点和来源依据。跨页命中列出实际边和理由。切勿按同名推定同一对象。
- 回报 schema_version 1。scope、sources、hits、links、gaps 逐项可读，actions_taken 恒为 0。运行、尝试、用例、分支与步骤共同定位一项观察，pointer 指向 observations.json。原图相对阶段目录解析。version 优先取已核验的冻结计划，原执行版本保留在 execution_version。无版本标为 unknown_version。旧资料缺项保留，不补造事实。
- 每份文件均返回路径、当前 SHA-256 和 verified。只有与已有摘要一致时 verified 为真。旧报告无预存摘要时仍列当前摘要用于后续比对。阶段 HTML 另查运行号，执行摘要、证据索引和步骤图核对身份。检查每项 gaps 后再决定适用性，禁止把受阻当作通过或把查询当成实跑。

## 阶段发布后回流

发布器封存成功后调用 `index_stage(stage_directory, bindings=bindings)`。返回
`ui-test.stage-index.v1`，由调用方另存于获准的回流位置。每个实际阶段一个索引，原件不动。
查询时传 `query_history([first_index, second_index], {"result_id": "R1"})`，
或直接对阶段目录传 `bindings`。索引回查会重读原件并比对封存摘要，不能以缓存中的
items 替代。按实际开始时间查看 stages，每项对应原阶段报告及当时停点。
发布失败只重试原回执，查询和生成索引均不触发运行。

每个映射含 run_id、attempt_id、case_id、source_branch_id（原阶段分支）、step_id、
branch_id（编写侧分支）、result_id、clause_ref（原条款定位）和 expected。
提供已核对的 version、object_id、object_ref 时逐一比对。一个步骤的多个结果分别传入，
每项保留原始读值与状态供逐项复核，不将同一步通过自动当成每个独立预期已验证。
只有实际观察能填 actual。未触达项标为 not-executed。缺动作次数时为 null，
应回到实际流水核对，不从点击文字或截图推断次数。原件缺失、重名标识冲突和摘要变化均保留缺口。

有原文文件时，clause_ref 可传绝对 path、sha256 和 line 或 JSON 指针。提供受控本地
操作流水时，action_ref 含绝对 path、sha256 和 counts 下的 key。只读入本次可访问的文件，
先核摘要与对象，再登记实际次数。多项结果共用一次动作时不要累加同一流水。
按原样将 verify_step 返回的 results 放在 observations.json 的对应实际步骤下，按标准发布器封存。每项使用唯一 result_id、expected、status、reason 和可得的 actual、evidence。回查按编号匹配，result_pointer 精确定位原件。status 始终是步骤原判，result_status 单列各项判定。独立读值可为零或布尔值。

旧记录缺少逐项结果时，result_source 为 legacy_step，result_status 为 pending，保留原观察 observation。单项旧引用仍可读取原步骤值，多项绑定不复制汇总值。重复、错配或缺少记录会定位缺口，不借用相邻结果。尚未执行的步骤保留 not-executed。

## 报告与版本的证据边界

- 阶段内的旧报告仍按 report.html 读取。项目发布的报告用 stage.json 的 report_ref 定位，只接受项目 report 子目录下的相对 HTML 路径，核对 report_owner.sha256 和运行标识。索引继续使用逻辑键 report.html。错误引用不回退到同名文件。旧索引若缺摘要，从原件另建索引，保留旧记录。
- Chrome 阶段未声明版本时，须核对 observations.json 的来源摘要、plan_sha256、阶段内 chrome-plan.json 原始字节，以及对应运行、用例、分支、尝试和有序步骤。核对成功后 execution_version 和缺省 version 使用 sha256 前缀的执行计划标识，仅代表执行版本。不能据此认定业务稿版本。缺失或冲突保留 unknown_version。不会读取工作目录的 plan.json 补缺。
- 单步有多个独立结果且原件无 results 时，逐项保留 pending 和 result_not_recorded。
