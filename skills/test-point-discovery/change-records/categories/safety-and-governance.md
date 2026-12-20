# Safety And Governance Change Ledger

### CR-20261202-217

记录实际版本与原话，只有明确交接范围及用途的选择才完成交接。 [变更详情](../entries/2026/2026-12/CR-20261202-217-stage-five-handoff.md)

## Purpose

追踪工作流决定依据和作用边界。

## Outline

| Date | Change ID | Section | Change Type | Summary | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-12 | CR-20261212-242 | 权限与证据边界 | changed | 范围核定、按结果评审和证据回查 | applied |
| 2026-12-02 | [CR-20261202-219](../entries/2026/2026-12/CR-20261202-219-legacy-resumption.md) | 历史授权适用 | fixed | 接续沿用可查的原版范围，具体评审、发布及下游按各自条件处理。 | validated |
| 2026-12-02 | CR-20261202-216 | 部分更新与有界收尾 | changed | 实际回读准确稿和永久依据后只清理通过范围，其他分支保留 | validated |
| 2026-12-02 | CR-20261202-215 | 可写范围与继续 | changed | 实际汇总确认和继续分别绑定，经大纲校验才出稿 | validated |
| 2026-12-02 | CR-20261202-214 | 规划、采用与具体稿评审 | governance | 依据各自实际展示和回复保存独立决定 | validated |
| 2026-12-02 | CR-20261202-213 | 确认与继续 | changed | 汇总确认和继续各自绑定，产品正式稿仍须具体评审 | validated |
| 2026-11-30 | CR-20261130-207 | 历史评审 | fixed | 旧决定不得覆盖后来有效的预期 | validated |
| 2026-11-28 | CR-20261128-200 | 清空后恢复 | fixed | 恢复已确认的空历史仅支持比较，新增正文仍须本次答复 | validated |
| 2026-11-28 | CR-20261128-197 | 已采用范围的修订 | changed | 在两种出稿渠道的实际修订前绑定写入与删除各自的范围 | validated |
| 2026-11-28 | CR-20261128-196 | 复用采用决定的范围 | changed | 在聊天和文件出稿前核对原决定与后续变更，缺口回原阶段。 | validated |
| 2026-11-28 | CR-20261128-195 | 大纲展示与等待 | changed | 聊天与待评审文件共同等待当前版本的用户决定 | validated |
| 2026-11-28 | CR-20261128-194 | 模块大纲 | changed | 以原话和原范围核对决定，区分 Skill 流程和宿主权限 | validated |

## Detailed Records

### CR-20261202-219 · 历史授权适用

只沿用可追溯的范围和版本决定。 适用范围、验证及证据见[变更详情](../entries/2026/2026-12/CR-20261202-219-legacy-resumption.md)。

### CR-20261202-216 - 部分更新与有界收尾

- Section changed: 部分更新与有界收尾
- Before: 旧推进条件在参考之间不一致
- After: 实际回读准确稿和永久依据后只清理通过范围，其他分支保留
- Why: #216，父规格 #211 AC-037 与 AC-038。
- Impact: 阶段 4 的交付、回流与推进按同一套决定。
- Validation: 见详情记录。
- Detail record: [CR-20261202-216](../entries/2026/2026-12/CR-20261202-216-stage-four-review.md)

### CR-20261202-215 · 可写范围与继续

- Section changed — 可写范围与继续。
- Before — 覆盖复核后可能直接出稿。
- After — 单独确认记录范围并等待，继续核实阶段 4 前提。
- Why — 落实 #215 及 AC-037 的阶段 3。
- Impact — 当前模块原问答和阶段 4 入口。
- Validation — 现有 53 项工具测试通过。独立分轮验收待执行。
- Detail record — [CR-20261202-215](../entries/2026/2026-12/CR-20261202-215-module-writable-scope.md)。

### CR-20261202-213 · 确认与继续

- Section changed — 确认与继续。
- Before — 资料足够即开始表图。
- After — 汇总确认和继续各自绑定，产品正式稿仍须具体评审。
- Why — #213 要求在采用资料、业务汇总确认与开始规划之间保留实际决定。
- Impact — 保留作品范围和真实授权。
- Validation — 复核裸确认和复合答复的停点。
- Detail record — [CR-20261202-213](../entries/2026/2026-12/CR-20261202-213-overall-business-confirmation.md)。

### CR-20261128-200 - 清空后恢复

- Section changed / After：恢复已确认的空历史仅支持比较，新增正文仍须本次答复。
- Before / Why：已合法清空的模块无法展示随后新增的第一叶。
- Impact / Validation：[适用范围和回归结果](../entries/2026/2026-11/CR-20261128-200-reopen-retired-outline.md)。

### CR-20261128-197 - 已采用范围的修订

- Section changed / After：在两种出稿渠道的实际修订前绑定写入与删除各自的范围。
- Before / Why：整棵树的变更会连带阻断未变分支，原入口未绑定删除旧稿的动作。
- Impact / Validation：[变更详情与演练证据](../entries/2026/2026-11/CR-20261128-197-outline-revisions.md)。

### CR-20261128-196 - 复用采用决定的范围

- Section changed：复用采用决定的范围。
- Before：未专门说明接续中的过期、撤回与错配。
- After：在聊天和文件出稿前核对原决定与后续变更，缺口回原阶段。
- Why：#196 要求接续时复用仍有效的大纲。
- Impact：阶段6的原记录恢复、出稿和阻断。
- Validation / Detail record：[CR-20261128-196](../entries/2026/2026-11/CR-20261128-196-stage-six-resume.md)。

### CR-20261128-195 - 大纲展示与等待

- Section changed / After：聊天与待评审文件共同等待当前版本的用户决定。
- Before / Why：#195 要求把首次阻断接到实际资料和一轮具体的大纲决定。
- Impact / Validation：[测试结果及作用范围](../entries/2026/2026-11/CR-20261128-195-display-and-wait.md)。

### CR-20261128-194 - 模块大纲

- Section changed / After：以原话和原范围核对决定，区分 Skill 流程和宿主权限。
- Before：阶段入口依靠人工读取现有流程。
- Why / Impact：#194 要求按任务和模块核对用户原意与拟写范围。
- Validation / Detail record：[开发验证与边界](../entries/2026/2026-11/CR-20261128-194-module-outline-check.md)。

### CR-20261130-206 - 具体评审合入产品模块

- Section changed / Before：原先产品目标与待评版本分别校验。
- After / Why：阶段 7 核对用户针对实际展示范围的决定，按 #206 合入独立通过条目。
- Impact / Validation / Detail record：[合入流程与回归记录](../entries/2026/2026-11/CR-20261130-206-product-points.md)。

### CR-20261130-207 - 旧决定不得覆盖后来有效的预期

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

### CR-20261207-235 - 单个安装包的需求索引

安装者可核对本包版本、公开来源与各阶段交付依据。查看[文件变更及验证](../entries/2026/2026-12/CR-20261207-235-installed-index.md)。

### CR-20261212-242 - 范围核定、按结果评审和证据回查

- Section changed: 权限与证据边界
- Before: 范围、历史版本和补探依据容易混用。
- After: 按四种请求核定选区，保留原句和历史缺口。按分支和独立结果核大纲，核对临时评审稿及选定变更。
- Why: 让当前范围及实际结果可核对。
- Impact: 既有证据按来源版本解释。
- Validation: 隔离四模式与大纲回流已验证，业务决定用模拟材料。
- Detail record: [CR-20261212-242](../entries/2026/2026-12/CR-20261212-242-scope-evidence.md)

## Outline · 2026-12-20

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-12-20 | CR-20261220-002 | safety-and-governance | changed | 逐模块澄清与收尾 | applied |

## Detailed Records

### CR-20261220-002 - 逐模块澄清与收尾

- Section changed: safety-and-governance
- Before: 五阶段沿用一份总问答，难以按模块追查准入和通过范围。
- After: 五阶段分别定位。同阶段跨模块编号，确认与继续分开，按稿件和范围回读收尾，变更按直接影响处理。
- Why: 按实际阶段恢复并核对答复来源。
- Impact: 正式测试点格式和交接职责保持。
- Validation: 见详情中的隔离验收与回归。
- Detail record: [CR-20261220-002](../entries/2026/2026-12/CR-20261220-002-stage-records.md)
