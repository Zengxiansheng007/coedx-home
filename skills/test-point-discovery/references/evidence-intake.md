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

首次全量未命中时，在有效 PRD 和答复已核实后，按分支调用
`point_basis(history, branch_id, resolved)`。rule_only 可按现有编写授权拟稿，
把 pending_p0 列入待 P0 现场复核。review_only 只提交发现。规则未定先回原问答。
