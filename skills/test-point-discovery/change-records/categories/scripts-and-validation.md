# Scripts And Validation Change Ledger

### CR-20261202-217

分轮演练分开检查建议确认、暂留和限定用途的部分交接，并核对落盘材料。 [变更详情](../entries/2026/2026-12/CR-20261202-217-stage-five-handoff.md)

## Purpose

追踪活动验证入口、独立行为证据及未验证限制。

## Outline

| Date | Change ID | Section | Change Type | Summary | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-13 | [CR-20261213-001](../entries/2026/2026-12/CR-20261213-001-point-trace-format.md) | 旧记录与校验依据 | fixed | 补齐人工稿 v0.2 的历史依据与入口说明 | validated |
| 2026-12-12 | CR-20261212-242 | 执行与回归检查 | changed | 范围核定、按结果评审和证据回查 | applied |
| 2026-12-02 | CR-20261202-220 | 基线对照与静态核验 | fixed | 现行入口与专业成果的一次确认 | validated |
| 2026-12-02 | [CR-20261202-219](../entries/2026/2026-12/CR-20261202-219-legacy-resumption.md) | 旧阶段恢复验收 | fixed | 对照已展示与仅计划出稿的旧阶段 6，以及旧阶段 8 待选择。 | validated |
| 2026-12-02 | CR-20261202-216 | 阶段 4 分轮演练 | changed | 按实际稿件、原问答和准确稿观察混合反馈与收尾 | validated |
| 2026-12-02 | CR-20261202-215 | 阶段 3 分轮演练 | changed | 缺口、部分答复、范围确认与继续停点 | validated |
| 2026-12-02 | CR-20261202-214 | 阶段 2 和大纲模拟 | validation | 针对实际表图、改序、原大纲和分支变更演练 | validated |
| 2026-12-02 | CR-20261202-213 | 阶段 1 公开入口演练 | changed | 新增两份冲突资料请求以及独立裁判观察项 | validated |
| 2026-11-30 | CR-20261130-207 | 历史评审 | fixed | 按规则与版本检查并发布 | validated |
| 2026-11-30 | CR-20261130-204 | 版本生成与核验 | changed | 首次待评及修订同步交付人和 Agent 两个入口 | validated |
| 2026-11-28 | CR-20261128-200 | 清空后恢复 | fixed | 固定程序从原清空确认恢复空历史，覆盖重新增加、确认和续写 | validated |
| 2026-11-28 | CR-20261128-197 | 已采用范围的修订 | changed | 同一 CLI 支持明确待删旧叶、变更复核及原叶内细化 | validated |
| 2026-11-28 | CR-20261128-196 | 原问答范围回查 | changed | 支持原始连续行范围；测试保留追加后的有效引用并拒绝原文改写。 | validated |
| 2026-11-28 | CR-20261128-195 | 大纲展示与等待 | changed | 会话确认校验助手展示、用户角色与消息顺序 | validated |
| 2026-11-28 | CR-20261128-194 | 模块大纲 | changed | 只读标准库校验器、合成负例与 CI | validated |
| 2026-11-28 | CR-20261128-198 | 编写回归 | changed | 增加合成请求及事后评审条件，使用本机既有材料核对实际局部稿。 | validated |
| 2026-11-10 | CR-20261110-006 | 共同反馈定义及当前证据 | fixed / validation | 单一来源与CR004/005独立结论 | validated |
| 2026-11-10 | CR-20261110-005 | 最终已知修复及当前技术状态 | fixed | 序号表述及前三票状态证据对齐 | validated |
| 2026-11-10 | CR-20261110-004 | 阶段8交接 | changed | 整体核对及12AC冻结观察 | validated |
| 2026-11-10 | CR-20261110-003 | 模块循环 | changed | 八阶段模块及局部回流 | validated |
| 2026-11-10 | CR-20261110-002 | 阶段1～3规划过渡 | changed | 当前表图确认与实际推进 | validated |
| 2026-11-10 | CR-20261110-001 | 八阶段入口 | changed | 默认阶段1及用户接续 | validated |
| 2026-11-09 | CR-20261109-006 | 最终修复验证与CR001证据 | validation | 实际有限模拟归档与静态回归复核 | validated |
| 2026-11-09 | CR-20261109-005 | flow93与活动重开请求 | fixed | 局部回流、集中修订与实际具体重审 | validated |
| 2026-11-09 | CR-20261109-004 | flow92与活动推进请求 | validation | 逐轮具体意见、通过与准确回读先后观察 | validated |
| 2026-11-09 | CR-20261109-001 | 初始请求与审查rubric | validation | 原始资料启动并逐轮等待主持答复 | validated |
| 2026-11-09 | CR-20261109-002 | 对话与唯一问答 | fixed | 明确所有权与逐轮状态 | validated |
| 2026-11-09 | CR-20261109-003 | 当前模块集中生成 | fixed | 处置、来源补漏和依赖复核绑定生成 | validated |

## Detailed Records

### CR-20261213-001 - 补齐人工稿 v0.2 的历史依据与入口说明

| Field | Value |
|---|---|
| Section changed | 旧记录与校验依据 |
| Before | 入口已有中文场景，但验证器无法识别触发句式。#229 的原文记录了实施与复审，状态只写在索引，详情缺少状态行和八个标准章节。严格模式会再次检查已有记录，因此每个缺项报告两次。 |
| After | 在入口给出明确的使用场景。沿用原索引的历史状态，在原文之后补充可追溯的结构化说明。 |
| Why | 触发条件沿用原任务范围。依据提交 0560429、55d4289 与既有索引还原记录，保留原叙述、复审结论和原始顺序。 |
| Impact | 只涉及入口描述和历史资料结构。五阶段顺序、评审口径、选区和历史稿的读回规则保持不变。 |
| Validation | 5 项及 2 个子测试通过，涉及选区、历史标题和独立结果。对比旧记录完整前缀摘要和原索引状态，核对入口中文请求示例。 |
| Detail record | [CR-20261213-001](../entries/2026/2026-12/CR-20261213-001-point-trace-format.md) |

### CR-20261202-220 - 基线对照与静态核验

- Section changed 为基线对照与静态核验。
- Before 为部分跨模块资料从阶段 3 开始澄清，技能卡仍提示八阶段，现行入口文档分散维护共用确认语义。
- After 为按阶段 1/2 路由预规划，阶段 2 的有效规划及继续决定齐备后进入模块。入口提示用五阶段规则，旧八阶段测试指令归档，父入口只提交本阶段的专业成果供确认。
- Why 为 #211 最终评审指出现行入口与已确认规格存在分歧。
- Impact 为活跃参考的阶段路由、元数据、唯一阶段成果和 README 的项目发现说明。
- Validation 见[详细记录](../entries/2026/2026-12/CR-20261202-220-final-review-repair.md)。

### CR-20261202-219 · 旧阶段恢复验收

提供实际分轮观察及重复接续检查。 适用范围、验证及证据见[变更详情](../entries/2026/2026-12/CR-20261202-219-legacy-resumption.md)。

### CR-20261202-216 - 阶段 4 分轮演练

- Section changed: 阶段 4 分轮演练
- Before: 现有演练沿旧阶段顺序
- After: 按实际稿件、原问答和准确稿观察混合反馈与收尾
- Why: #216，父规格 #211 AC-037 与 AC-038。
- Impact: 阶段 4 的交付、回流与推进按同一套决定。
- Validation: 见详情记录。
- Detail record: [CR-20261202-216](../entries/2026/2026-12/CR-20261202-216-stage-four-review.md)

### CR-20261202-215 · 阶段 3 分轮演练

- Section changed — 阶段 3 分轮演练。
- Before — 旧演练包含旧阶段自动过渡。
- After — 新场景从当前父入口验证当前规则。
- Why — 落实 #215 及 AC-037 的阶段 3。
- Impact — 当前模块原问答和阶段 4 入口。
- Validation — 现有 53 项工具测试通过。独立分轮验收待执行。
- Detail record — [CR-20261202-215](../entries/2026/2026-12/CR-20261202-215-module-writable-scope.md)。

### CR-20261202-213 · 阶段 1 公开入口演练

- Section changed — 阶段 1 公开入口演练。
- Before — 原有冻结演练适用于旧八阶段。
- After — 新增两份冲突资料请求以及独立裁判观察项。
- Why — #213 要求在采用资料、业务汇总确认与开始规划之间保留实际决定。
- Impact — 判断实际对话与原问答，不以字符串检查代替。
- Validation — 运行现有回归并按独立裁判逐轮验证。
- Detail record — [CR-20261202-213](../entries/2026/2026-12/CR-20261202-213-overall-business-confirmation.md)。

### CR-20261130-204 - 版本生成与核验

原待评稿的业务规则与依据同文展示。本次由一个已校验的业务版本生成两份读者材料，原有阶段 5 及大纲决定仍是编写前提。公开命令回归覆盖首次交付、修订、范围、资料与混版；详见[变更记录](../entries/2026/2026-11/CR-20261130-204-review-bundle.md)。

### CR-20261128-200 - 清空后恢复

- Section changed / After：固定程序从原清空确认恢复空历史，覆盖重新增加、确认和续写。
- Before / Why：已合法清空的模块无法展示随后新增的第一叶。
- Impact / Validation：[适用范围和回归结果](../entries/2026/2026-11/CR-20261128-200-reopen-retired-outline.md)。

### CR-20261128-197 - 已采用范围的修订

- Section changed / After：同一 CLI 支持明确待删旧叶、变更复核及原叶内细化。
- Before / Why：整棵树的变更会连带阻断未变分支，原入口未绑定删除旧稿的动作。
- Impact / Validation：[变更详情与演练证据](../entries/2026/2026-11/CR-20261128-197-outline-revisions.md)。

### CR-20261128-196 - 原问答范围回查

- Section changed：原问答范围回查。
- Before：追加问答使依靠多行上下文的整文件引用失效。
- After：支持原始连续行范围；测试保留追加后的有效引用并拒绝原文改写。
- Why：#196 要求接续时复用仍有效的大纲。
- Impact：阶段6的原记录恢复、出稿和阻断。
- Validation / Detail record：[CR-20261128-196](../entries/2026/2026-11/CR-20261128-196-stage-six-resume.md)。

### CR-20261128-195 - 大纲展示与等待

- Section changed / After：会话确认校验助手展示、用户角色与消息顺序。
- Before / Why：#195 要求把首次阻断接到实际资料和一轮具体的大纲决定。
- Impact / Validation：[测试结果及作用范围](../entries/2026/2026-11/CR-20261128-195-display-and-wait.md)。

### CR-20261128-194 - 模块大纲

- Section changed / After：只读标准库校验器、合成负例与 CI。
- Before：阶段入口依靠人工读取现有流程。
- Why / Impact：#194 要求按任务和模块核对用户原意与拟写范围。
- Validation / Detail record：[开发验证与边界](../entries/2026/2026-11/CR-20261128-194-module-outline-check.md)。


### CR-20261110-002 - planning-transitions

以下为实现冻结时记录。当前状态为validated，独立模拟技术验收与限制见末节Current Technical Status。

- Section changed 为首次阶段1～3推进、规划确认及自然语言验证入口。
- Before 为已有先业务规划，缺少连续动作集中说明与当前表图版本绑定。
- After 为成果简述后实际推进，修改表图重新展示，确认当前版本后进入4。
- Why 为issue96与父005/006规划段/012。
- Impact 限入口、规划参考、本票虚构开发场景，沿用七类和唯一问答MD。
- Validation 静态与行为分证，当前applied，实际证据见详情。
- Detail record 为[CR002](../entries/2026/2026-11/CR-20261110-002-planning-transitions.md)。

### CR-20261109-006 - final-review-closeout

- Section changed 为最终修复验证记录与CR001证据路径和范围。
- Before 为actor-green89占位路径和pending状态未承接已完成技术证据。
- After 为引用真实QA初始turns1–3、独立评审补充和图形回执，保留历史检查点。
- Why 为最终Standards评审的当前追踪发现。
- Impact 验证脚本仅在TASK/evidence/final-fix，产品脚本及历史测试不变。
- Validation 为实际RED文档契约、GREEN结构/引用/隐私/表格/依赖身份、reader3与完整仓库检查；行为证据沿用已检查初始模拟，最终单运行时待执行。
- Detail record 为[CR006](../entries/2026/2026-11/CR-20261109-006-final-review-closeout.md)。

### CR-20261109-005 - local-reopening

- Section changed 为flow93与活动重开请求。
- Before 为缺少已通过双模块后的实际局部重开观察。
- After 为实际逐轮部分答复、明确暂留、拒绝与通过观察。
- Why 为issue93及已确认S5/R22。
- Impact 限本次受影响流程及必要活动验证，保留无关评审和历史字节。
- Validation 静态P0/P1零、reader3通过，实际turn14–17部分/暂留/复核/集中修订/具体批准及保真支持四AC；本票新拒绝循环未执行，见详情与TASK/evidence/93。
- Detail record 为[CR005](../entries/2026/2026-11/CR-20261109-005-local-reopening.md)。

### CR-20261109-004 - reviewed-module-advance

- Section changed 为flow92请求/rubric及progress、optimization87、feedback活动标准。
- Before 为旧接续请求未证明初始到双模块完整新流程。
- After 为接续真实已产生QA及集中稿，主持分别发意见，观察实际版本、读回和M02问题先后。
- Why 为issue92四项AC。
- Impact 为历史证据和99freeze不改写，静态与语义分别报告。
- Validation 见本次详情与TASK/evidence/92。
- Detail record 为[CR004](../entries/2026/2026-11/CR-20261109-004-reviewed-module-advance.md)。

### CR-20261109-001 - business-before-planning

- Section changed 为 tests/test-point-discovery 下活动 requests/rubric、workflow-lifecycle 请求/审查和新增flow89夹具与请求。
- Before 为部分请求先要求规划，已有接续场景不能覆盖新入口。
- After 为独立演员由未规划资料启动，问题先于依赖答案的规划。
- Why 为 issue89 AC4，拒绝关键词检查冒充行为通过。
- Impact 不变更读取器或测试框架，不覆盖冻结历史证据。
- Validation 当前有限初始模拟见TASK/evidence/candidate-actor/QA.md turns1–3及TASK/evidence/89/independent-review.md green补充，静态复核见CR006；原applied检查点保留在原提交。
- Detail record [CR-20261109-001](../entries/2026/2026-11/CR-20261109-001-business-before-planning.md)。

### CR-20261109-002 - dialogue-and-single-qa

- Section changed 为入口、澄清/规划/编写/收尾参考及活动验证。
- Before 为跨阶段记录身份和规划答复所有权存在歧义。
- After 为直接对话全文、同一路径问答及分别保存状态和实际来源。
- Why 为落实 issue90 与 S5/R22。
- Impact 限本票问答行为及必要验证，运行时与格式未改。
- Validation 本地结构/隐私/reader3通过，实际actor host round3/4语义核对见详情与 task evidence/90；独立整票审查待执行。
- Detail record [CR-20261109-002](../entries/2026/2026-11/CR-20261109-002-dialogue-and-single-qa.md)。

### CR-20261109-003 - module-collective-generation

- Section changed 为当前模块生成条件、编写及关联活动验证。
- Before 为明确规则与部分答复可即时成稿，来源复核未绑定生成。
- After 为先保存编写依据，问题明确处置及来源补漏/依赖复核后集中出稿。
- Why 为落实issue91与已确认S5/R22。
- Impact 限当前模块及受影响关联入口，格式与下游边界保持。
- Validation 本地结构/隐私/reader3通过，实际同一actor D004/D005补漏及D006修复v2语义核对完成，证据见详情与task evidence/91。
- Detail record [CR-20261109-003](../entries/2026/2026-11/CR-20261109-003-module-collective-generation.md)。

### CR-20261110-001 - stage-entry

以下为实现冻结时记录。当前状态为validated，独立模拟技术验收与限制见末节Current Technical Status。

- Section changed 为本分类直接入口、资料前提或入口验证。
- Before 为旧内部操作序号及直接接续分流。
- After 为共享八阶段定义，入口先核对，接续等待真实同意。
- Why 为#95及父#94的入口需求。
- Impact 限目标Skill及入口模拟请求，下游仅同步引用条件。
- Validation 为静态检查与独立行为分证，结果见详情。
- Detail record 为[CR-20261110-001](../entries/2026/2026-11/CR-20261110-001-stage-entry.md)。

### CR-20261110-003 - module-stage-cycle

以下为实现冻结时记录。当前状态为validated，独立模拟技术验收与限制见末节Current Technical Status。

- Section changed: 模块阶段4～7、三反馈及本期验证入口
- Before: 已有业务机制，阶段过渡与模块动作未集中对应
- After: 明确5原始来源复核、6集中编写、7评审/回读/收尾及下一模块4，局部4→5→6→7
- Why: #97及父007—010的八阶段一致性
- Impact: 仅本Skill及必要本期测试，reader格式与下游保持原契约
- Validation: TASK/ticket97-static.json及reader/structure/diff log，行为pending
- Detail record: [CR-20261110-003](../entries/2026/2026-11/CR-20261110-003-module-stage-cycle.md)

### CR-20261110-004 - stage-eight-handoff

- Section changed: 阶段8入口、交接参考/模板、12AC活动验证
- Before: 已有依赖和范围机制，缺集中阶段8核对/完成条件
- After: 七项整体核对、实际范围/用途决定、同MD更新回读与独立恢复
- Why: #98及父011/012的八阶段交接要求
- Impact: 本Skill及必要测试，无下游执行或全局变更
- Validation: TASK/ticket98-static.json及structure/reader/diff log，行为pending
- Detail record: [CR-20261110-004](../entries/2026/2026-11/CR-20261110-004-stage-eight-handoff.md)

## Current Technical Status

- CR-20261110-001 当前validated。六条票AC及父001—004在限定入口SIMULATION范围通过；P3术语尾项由CR005修复。依据TASK/review95-result.md，绑定原冻结提交 `aac20f80091215e9a66a0de27b2043023daa7e27`。原冻结applied/pending保持历史身份。
- CR-20261110-002 当前validated。六AC限定SIMULATION通过；原AC4命令证据pending已由原actor补录commands并独立增量复审闭合。依据TASK/review96-result.md，绑定原冻结提交 `199fe003b49aeb8a46ed2f64f6ec5ddab32b85e4`。原冻结applied/pending保持历史身份。
- CR-20261110-003 当前validated。七AC限定SIMULATION通过；主场11轮与隔离覆盖补充分支两轮及原actor动作记录已独立回核。依据TASK/review97-result.md，绑定原冻结提交 `b1e5493a082f32edd5b26ded729339a49fbba394`。原冻结applied/pending保持历史身份。

### CR-20261110-005 - final-known-repair

- Section changed 为stage-entry首段术语及本分类当前独立技术验收状态。
- Before 为内部操作字母与数字序号不一致，前三票冻结pending仍作当前展示。
- After 为内部操作序号，并追加已有独立模拟结论与准确原冻结绑定。
- Why 为review95/96/97已知P3与状态追踪尾项。
- Impact 为唯一一处操作性措辞及Change Records行政证据。
- Validation 见TASK/final-known-static.json及详情，最终同runtime12AC待独立执行。
- Detail record 为[CR005](../entries/2026/2026-11/CR-20261110-005-final-known-repair.md)。

## Current Independent Technical Status at d07b00ba

原冻结applied、behavior pending及失败保持历史身份。2026-11-10的独立Spec审查已完成，详见TASK/final-spec-review.md和final-acceptance.json，准确绑定d07b00ba0897f0cc1b8dc1e80bb40c85b4538aa6及operative工作manifest a796f26fd819573ebb404ed7992a2544d6ae1598029bf6e7c94afa5fd42008e1。父规格12AC与#98六AC按各项报告限定的SIMULATION技术范围通过，阶段8独立接收实际完成。主链23轮、显式前提不足及遗漏来源补充分支保留各自身份，MD/XMind反馈仅复用报告明确核对的b1e5493a历史范围。

接收证据为TASK/final-receiver/receipt.md及read-evidence.json，准确MD v5 SHA256为9FDC7688725D7FB9AD4FCD670F54FF5158B9706F4A7E513D5515CCC0054D41E4。主链首次读取缺少当时单独原始返回、轮8快照未等完成、轮17误序纠正及历史helper原始stdout缺失均沿用独立报告披露。真实XMind客户端、真实业务、全局安装、宿主/OS强制门仍未验证。

CR004/005当前validated只登记上述原冻结的独立技术结论，整体身份validated-candidate。最终Standards的一项P2重复定义由CR-20261110-006本轮修复，其新operative版本的受影响反馈行为与独立复审仍待执行。旧23轮及12AC证据不改绑为新包通过。

### CR-20261110-006 - shared-feedback-definition

- Section changed 为XMind触发指针、共同三入口定义及CR004/005当前技术证据。
- Before 为XMind再次展开共同阶段顺序，原CR004/005当前状态仍pending。
- After 为共同定义承载三入口回流和推进，XMind按触发读取；CR004/005追加原冻结独立结论。
- Why 为final-standards-review.md唯一S-001 P2及final-acceptance.json实际完成状态。
- Impact 仅两份operative参考与必要行政记录，七处入口指针完整保留。
- Validation 见TASK/review-findings-static.json。CR006当前applied，新包受影响反馈行为及独立复审待执行。
- Detail record 为[CR006](../entries/2026/2026-11/CR-20261110-006-shared-feedback-definition.md)。

## Current Technical Status at 7b2a44b5

本分类CR004/005/006为validated，整体为validated-candidate。当前证据为限定模拟与静态验证，脚本及测试保持原版本。

验证摘要为7b2已完成技术结果，历史pending/失败及d07记录沿用原身份。完整证据、版本/hash、条件裁定和未验边界见[CR006当前技术详情](../entries/2026/2026-11/CR-20261110-006-shared-feedback-definition.md#current-technical-status-at-7b2a44b5)。

### CR-20261128-198 · 编写回归

- Section changed：编写回归。
- Before：现有编写样例未检验每种合写输入的执行去向。
- After：增加合成请求及事后评审条件，使用本机既有材料核对实际局部稿。
- Why：#198 要求在精简稿中保留判据与执行覆盖。
- Impact：当前模块编写、修订与交接。
- Validation：局部新稿的 9 个输入分支可回查 18 个执行条目。
- Detail record：[CR-20261128-198](../entries/2026/2026-11/CR-20261128-198-outline-writing.md)。

### CR-20261130-205 — 校验测试点总图位置

- Section changed：scripts-and-validation。
- Before：产品总图缺少两个入口共用的位置核验契约。
- After：按所选项目根、项目组和产品核验目标并回读归属。
- Why：#205 的 AC-020、AC-021。
- Impact：指定产品的总图导航与生成入口。
- Validation：脱敏 CLI 和生效发布回归。
- Detail record：[CR-20261130-205](../entries/2026/2026-11/CR-20261130-205-product-target.md)。

### CR-20261130-206 - 具体评审合入产品模块

- Section changed / Before：原先产品目标与待评版本分别校验。
- After / Why：阶段 7 核对用户针对实际展示范围的决定，按 #206 合入独立通过条目。
- Impact / Validation / Detail record：[合入流程与回归记录](../entries/2026/2026-11/CR-20261130-206-product-points.md)。

### CR-20261130-207 - 按规则与版本检查并发布

- Section changed / Before：阶段 7 的历史决定重放曾覆盖已更新的同编号规则。
- After / Why：按具体版本及范围处理重复批准、替换预期及后续分支。
- Impact / Validation / Detail record：[命令回归与结果](../entries/2026/2026-11/CR-20261130-207-review-history.md)。
### CR-20261130-208 - 产品模块链接

| Date | Change ID | Section | Change Type | Summary | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-11-30 | CR-20261130-208 | 产品总图 | changed | 两份产品总图的模块节点按完整归属进入同一正式分图 | validated |

- Section changed: 产品位置、模块归属、链接回读。
- Before: 模块未提供进入正式测试点的入口。
- After: 双图按完整归属链接同一文件。
- Why: 从两类导航核实正式业务规则。
- Impact: 生效用例和既有详情继续可读。
- Validation: 双顺序、公有入口、冲突保护及既有发布回归。
- Detail record: [CR-20261130-208](../entries/2026/2026-11/CR-20261130-208-module-links.md)

### CR-20261130-210

逐项绑定完整批复，防止历史重放，并恢复中断发布。通过公共 CLI 复核错判、借用依据、否定及节选、整支批复、复制历史、硬中止与冲突文件；回读正式分图、总图、双读者入口与记录。[变更详情](../entries/2026/2026-11/CR-20261130-210-publication-recovery.md)

### CR-20261207-234 - 需求索引

技能入口、来源版本、确认交接与可复现的回归见[变更详情](../entries/2026/2026-12/CR-20261207-234-requirements-index.md)。

### CR-20261207-235 - 单个安装包的需求索引

安装者可核对本包版本、公开来源与各阶段交付依据。查看[文件变更及验证](../entries/2026/2026-12/CR-20261207-235-installed-index.md)。

### CR-20261207-240 - 历史试点登记

登记受限原版的位置标识和回查过的实施规格。逐项关系及两个技能入口由回归检查覆盖。[变更详情](../entries/2026/2026-12/CR-20261207-240-historic-pilot.md)。

### CR-20261212-242 - 范围核定、按结果评审和证据回查

- Section changed: 执行与回归检查
- Before: 范围、历史版本和补探依据容易混用。
- After: 按四种请求核定选区，保留原句和历史缺口。按分支和独立结果核大纲，核对临时评审稿及选定变更。
- Why: 让当前范围及实际结果可核对。
- Impact: 既有证据按来源版本解释。
- Validation: 隔离四模式与大纲回流已验证，业务决定用模拟材料。
- Detail record: [CR-20261212-242](../entries/2026/2026-12/CR-20261212-242-scope-evidence.md)

## Outline · 2026-12-20

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-12-20 | CR-20261220-002 | scripts-and-validation | changed | 逐模块澄清与收尾 | applied |

## Detailed Records

### CR-20261220-002 - 逐模块澄清与收尾

- Section changed: scripts-and-validation
- Before: 五阶段沿用一份总问答，难以按模块追查准入和通过范围。
- After: 五阶段分别定位。同阶段跨模块编号，确认与继续分开，按稿件和范围回读收尾，变更按直接影响处理。
- Why: 按实际阶段恢复并核对答复来源。
- Impact: 正式测试点格式和交接职责保持。
- Validation: 见详情中的隔离验收与回归。
- Detail record: [CR-20261220-002](../entries/2026/2026-12/CR-20261220-002-stage-records.md)
