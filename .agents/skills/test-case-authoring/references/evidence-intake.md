# 先查本模块原件，再裁决来源

选定 UI-Test 套件的 `scripts` 需在 Python 导入路径中。由当前编写入口加载
`scripts/evidence_intake.py`，给 `task_scope.open_task` 的 `query` 传入
`history_reader(sources, filters=None, links=(), bindings=())` 的返回值。
全量、仅变更、只评审和增量维护都使用该顺序。仅评审不写稿、不进现场。
同一模块先查所有历史版本。旧版执行不改挂新版。使用 filters 时保留原始条件，
不得借用其他模块的报告。实际条件由 scope、sources 和 requested_scope 共同说明。

sources 传真实项目目录、阶段目录、原件或已封存索引。阶段无模块字段时，
传入包含 path、module、context_ref 的归属记录。沿调用、数据、页面跳转或共同流程
查询时，给 links 的每条边写明 from、to 两端的运行及步骤、kind 和 basis，
按 UI-Test 的 `references/evidence-query.md` 解释逐项命中、校验和缺口。
无命中只能说明所查范围。不能归纳为从未执行。

对每个预期调用 `resolve_rule(rule, observations, decisions)`。
原规则保留 id、version、trigger、expected 和 locator。原文有表、图及相邻说明时，
locator 分别定位条款、表行、图、相邻说明。observations 只放相关的原始命中。
按原件生效顺序传 decisions，并保留来源引用。coverage 仅改变范围。
生效变更用 kind=change、effective=True。明确改规用 kind=human、explicit=True
及实际 answer。二者都应有适用 version、trigger、自身 id、replaces 指向当前有效规则、
source_ref 和新 expected。冲突或替代关系不明时，带原规则及 disputes 原文交用户裁决，
暂留该项，独立项继续。历史所见只进入 history，当前预期只取有效依据。
本模块不赋予写稿、执行、批准或发布授权。

沿用录制和完整手写 P0 两种入口。完成原入口来源核实后调用
`p0_basis(history, source, answers=())`。source 含 kind（recording 或 handwritten）、
source_ref、case_id、version 和 steps。各步保留 step_id、action、data、expected。
无输入时明确写明无需数据。仅 PRD 或不完整手写稿仍需补原件。
核实已命中的操作后，仅对 questions 中仍缺的步骤和字段发问。人工答复保留问题所指的
case_id、version、step_id 和 field，补 value、source_ref。candidate 的 sources
与 agent_material.answers 同步标人工来源。只把 ready_steps 作为已有依据的范围，
按原编写及评审入口核对共用前提和依赖，不能据此宣称已执行或已批准。

录制片段有 run_id 与 attempt_id 时，按同一版本、用例、步骤、运行及尝试联查。
仅复用唯一匹配且通过、有已核原图及观察摘要、没有缺口的操作，保留原件与指针。
操作实际反馈不能代替预期。缺少操作或同一项对应多个观察时仍需定向核实。
