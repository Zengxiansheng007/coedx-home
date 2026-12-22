# P1 写前的定向补探

使用选定的 UI-Test `scripts` 中 `ui_test_core.p1_probe.collect_facts(request)`。已有完整稿时继续选定执行器的整稿比对和 `p1_handoff`，该函数拒绝完整稿。正常写前从用例侧 `request_review` 进入。只查询传 request，不注入执行器。

- request 固定 project、module、environment、已评测试点 version、strategy（explore 或 explore-chrome）。sources 是 `index_stage` 交回的同模块 P0 已发布索引，按[历史查询](evidence-query.md)复核所有文件摘要、原图、尝试和实际观察。按真实等级和原始归属登记，不以人工答复替代报告。
- items 每项含拟写 case_id、已评 branch_id、按序选择的独立结果序号 result_ids（从 1 起），以及所有直接事实 id 的 requires。facts 每项指定 id、直接 P0 的 case_id 与 version、step_id、kind（entry、option、data、operation、read、wait）、需核对的完整读值 criterion。用 run_id、attempt_id、source_branch_id 消除历史歧义。可用 action、object_ref、page 进一步核对动作、对象和页面归属。能读到而与既定判据相反的事实进入 differences，交回业务裁决。共享一个事实编号即共享同一事实，不共享上游预期。
- 对缺少的新事实用 arrival 依序列出必要到达步骤。先读 stops、items、probe_plan。无直接 P0 报告时等待相应用例。全部命中时无动作。Midscene 另需明确 model_scope 及模型外发批准。无权限、缺回读、缺图或读值不符时保留停点，不能用补探开关绕过。
- 仅由宿主核定现行执行许可和选择执行器后注入 executor(job)，每次只交获准的到达步骤和一个缺证事实。宿主负责核验人工原答与权限、执行现有步骤许可和防重、同页核实、标准阶段发布。approval 是获准本地 JSON 的 path 和 sha256，原件需含 action=probe、scope 等于完整 probe_plan、有据可查的 reply。审批范围变化须重新核对。
- executor 只交回本次新阶段的 `index_stage` 结果。逐步核对相同尝试、身份、顺序、原图和读值，禁止由当前步骤倒推出前一步已经执行。actions_taken 表示收到的实际步骤数，回执丢失时不代表可以重试。保留 stops，不自动发起业务操作。captures 可用于随后只读重验。
