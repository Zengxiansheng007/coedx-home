# 从 P0 交回复核到 P1 写稿

本轮选定的三个 Skill 同版配套。把 test-point-discovery、test-case-authoring 和 ui-test 的 scripts 加入 Python 导入路径。确认使用选定目录下的 point_recheck、review_bundle 和 review_record。用例侧由 `p1_return.request_review(request, directory)` 发出请求，实际调用测试点侧，目录必须是全新的本地回流位置。每个模块单独调用。

1. 按 UI-Test 的 `references/p1-return.md` 给出本批 items、直接 facts 和已封存 sources。用例侧先核对拟写选区的所有直接 P0，关联调用也须说明前后步骤。优先使用已核原件，缺直接报告时等待，已知现场差异不能靠再次点击消除。
2. points 给出 directory、version 和 approval（同版人工评审原件的 path、sha256）。从整份已确认模块大纲构建 v0.2 交付和双轴归档。comparisons 按分支、字符串序号（从 "1" 起）指向已知事实 id。只对确实可直接比对的观察使用文字相等判据。独立预期各回自己的来源。
3. 查阅 evidence.json、return.json 及最后返回的 sha256。stops 与 waiting 按受影响项处理。已评范围内缺新数据、选项、等待或读法时按 probe_plan 交宿主，授权后使用全新目录，传入 approval 和 executor。原始回报留在 initial-return.json，补探后重新调用测试点侧，受阻不重试。业务差异回原问答，暂留与本批无关的独立分支。
4. 展示可写范围、暂留、版本、结果和依据后等待用户手动启动。由宿主固定来自原问答的本地决定，含 action=start_p1、module、version、获准有序 P1 用例 scope、return_sha256 和 reply。传 `start_p1(directory, manual_start)`，manual_start 为该原件的 path、sha256。空决定不写，换版、扩大范围、来源或截图漂移须重新核验。
5. 将 directory、manual_start 作为 p1_return 放入原有 extension 的 entry_request。原 P0 审批、用例级 p1_dependencies 和人工启动约束继续有效。进入真实 build_extension 时重新读取同一回报，只有相同模块、全部直接 P0 和准确获准选区可写。模拟夹具仍分开运行。候选用例保持 not_run，写稿不授予业务执行许可。

每个拟写用例的 p1_dependencies 条目必须从本批实际选区提供 point_version（已评测试点版本）、branch_id、result_ids（原顺序的独立结果序号），并同步到原启动记录的 p1_dependencies。写稿入口逐项与获准回报比对。仅有相同的用例编号或 P0 依赖不能沿用旧授权，缺失或变化时须重新核对选区和人工启动。
