# 选区跟踪和正式交接

按[本轮范围](task-scope.md)调用 open_task 时在本轮目录立即建立 review.html。用本包 scripts/review_transfer.py 的函数维护，不编辑 HTML。只评现稿也展示带定位的发现，始终保留送审原件和正式资产。

1. 调用 `record(directory, findings)`。每个发现给稳定 id、选区内 item、category（冲突、覆盖、风险、未决项或独立结果）、detail、source（条款位置）、locator（分支或步骤位置）。同一 id 更新处置，暂缺决定时留空 disposition。原问答与独立回报按[逐项评审归档](review-evidence.md)保留。独立结果分别列项，补 coverage、稿件原句 quote、原始依据 original（path、quote）及需要的 evidence 列表（每份 path、sha256、locator）。在 task 的 items 中用 outcomes 列应有结果 ID，按 id 或 outcome 一一对应。
2. 用 `read_delivery(bundle, version, selection)` 核对同版人工稿和 Agent 入口。局部用例读取随稿完整父目录。父目录缺失说明哪些用例缺依据，父目录内容错误要求修正，选区外不扩大。按实际选区使用封存回报。收到未通过项先按回报处理，换版重审。
3. 调用 `bind(directory, draft, locations)`。draft 用该交付的人工稿.md 或 xmind.md，locations 依展示顺序给每项完整业务正文的首尾行号，从 1 起计，含末行。保留实际前提和层级，避免把状态说明写入正文。历史手写 P0 可传原 MD 和 trace=同版追溯 JSON（version、cases、shared），核对每例 id 和各条 steps 的 id、action、data、expected。简单业务稿须逐项有可回读的完整原句，不以它代替需父目录的交付。主持人核对原件与实际展示后保留返回的 receipt。
4. 真实展示给用户，P0 在对话交付同版选例完整四列表文，标准用例按原入口调用 presentation.render_chat，不另存 human-view 文件。按原问答逐字核对，沿用 draft_handoff 的 dialogue 格式。在适用决定补 receipt，确认具体稿的 actions 含 approve_review，approved 按展示顺序列已批准的发现 id，明确写回才登记 write_back。任何未处置项、仅批准汇总、版次或范围不符均不得合入。独立范围可另选，同一轮未结部分保留。
5. 调用 `publish(directory, target, dialogue=dialogue, previous=previous)`，target 取授权的新交付目录，previous 取该产品既有已评总稿及 Agent 材料所在目录，仅首次创建省略。沿用旧选区外条目，按稳定编号合入完整分支或用例。逐项核对真实总目录和现有映射，不得把局部稿当全量基线。人工树配一份 agent.json，entries 按编号索引版次、业务原文、出处、完整条目、风险、覆盖、处置、批准依据和各独立结果。通过 `readback(target, version, selection)` 复核同版同序和原文，合入并成功回读后才标 HTML 已废弃。正式产品在用版的生效仍由原入口 publish_points 或 product_case_map 单独办理，已评稿合入不启动现场操作。
