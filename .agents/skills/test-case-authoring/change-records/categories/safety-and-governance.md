# safety-and-governance Change Ledger

## CR-20261118-002 - 复核当前来源与收尾保存边界

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-12-12 | CR-20261212-246 | 权限与证据边界 | changed | 用例独立分遍评审、分级与执行回流 | applied |
| 2026-11-18 | CR-20261118-002 | 当前来源及保存一致性 | fixed | 确认实际来源，发现保存冲突时保留临时行并重新读取 | applied |

候选与问答快照在原有原子替换前核对。已生效的合法写入和原审批证据继续保留，重试由当前原问答决定。详见 [CR-20261118-002](../entries/2026/2026-11/CR-20261118-002-scope-closure-current-sources.md)。

## CR-20261118-001 - 原审批证明与明确范围收尾

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-11-18 | CR-20261118-001 | 原审批/永久范围依据 | fixed | 缺归属、未知来源、冲突及越范围仍 fail closed | applied |

- Section changed: 原审批有效证明及关闭参数验证。
- Before: 安全拒绝缺 scope，但无法原样复用局部反馈后有效旧审批。
- After: 不接受 caller unchanged/hash；原审批不改；永久原观察绑定摘要与真实 case_ids。
- Why: 既定 REQ-020 与保存/回读/部分范围边界。
- Impact: 仅工作区候选代码，不授予新审批、执行、安装、发布或全局权限。
- Validation: 负向漂移/缺依赖/外部未绑定、错误范围、原子故障/恢复/幂等；详见 detail。
- Detail record: [CR-20261118-001](../entries/2026/2026-11/CR-20261118-001-scope-closure-review-reuse.md)。

## CR-20261117-119 - 旧候选问题的准确历史索引

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-11-17 | CR-20261117-119 | safety-and-governance | fixed | 复用非空id索引约定，旧建议保留且不给只读例外 | applied |

- Section changed：准确已应用历史索引及直接契约。
- Before：合法旧候选无id导致反馈KeyError。
- After：只索引非空id；完整相等、已答、已应用及typed范围门不变。
- Why：338整套两处继承错误及原单例RED。
- Impact：单行产品修复、公开mixed正反回归、镜像；不改旧fixture/CR118。
- Validation：最终受影响24项通过，静态/扫描证据见详细记录。
- Detail record：[CR-20261117-119](../entries/2026/2026-11/CR-20261117-119-legacy-question-index.md)。


## CR-20261117-118 - 历史技术定位与反馈目标分工

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-11-17 | CR-20261117-118 | safety-and-governance | fixed | 准确已完成技术历史只读复用，本轮业务目标保持本例归属 | applied |

- Before：全部历史目标都作为当前业务写目标检查，合法技术历史阻断无编辑反馈。
- After：共享类型角色识别准确技术历史；新增、重开和实际答复仍拒绝跨例暗写。
- Why：合成公开QA与真实生成MD独立red。
- Impact：单一反馈适配器、直接引用、公开恢复正反例；无新schema或答案权威。
- Validation：定向、恢复及新进程结果见详细记录；历史失败保留。
- Detail record：[CR-20261117-118](../entries/2026/2026-11/CR-20261117-118-feedback-technical-history.md)。


## CR-20261117-113 - QA 与业务投影生命周期

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-11-17 | CR-20261117-113 | safety-and-governance | fixed | 单份答案权威、原审批与 source/digest 守卫、全树凭据保护及历史证据保持 | applied |

- Before：纯评估无法回到唯一 QA；来源、审计和字面业务字段用途混淆，真实公共/特殊归属与空格回流有断点。
- After：单份答案权威、原审批与 source/digest 守卫、全树凭据保护及历史证据保持；沿原候选/QA 保存，同版回放，业务批准与执行边界不升级。
- Why：RTA-02 真实失败与已确认 REQ/AC；共享 seam 经 Root 核准后基于 RTA-01 集成 tip 修改。
- Impact：仅本票包与镜像；原试用、原 P0、全局 Skill、业务执行及发布保持原边界。
- Validation：公开接口先红后绿、真实文件与子进程恢复；full01 失败保留，最终 full-final.txt 与结构扫描按 detail 记录，独立 P2 留给后续 fresh implementer。
- Detail record：[CR-20261117-113](../entries/2026/2026-11/CR-20261117-113-qa-projection-lifecycle.md)。

## Purpose

Track source semantics and technical handoff changes in this category.

## Outline

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-12-13 | [CR-20261213-002](../entries/2026/2026-12/CR-20261213-002-authoring-negative-fixtures.md) | 合成敏感输入与可用引用 | fixed | 保留凭据拒绝测试的原始输入语义 | validated |
| 2026-11-11 | CR-20261111-201 | Source semantics | fixed | Goal-bounded authoring and retained constraints | applied |

## Detailed Records

### CR-20261213-002 - 保留凭据拒绝测试的原始输入语义

| Field | Value |
|---|---|
| Section changed | 合成敏感输入与可用引用 |
| Before | 三个测试模块把拒绝用的示例值连同字段赋值或认证方案直接写在源码中。静态扫描按文件报告，每个文件只报告最先命中的行。 |
| After | 嵌套字段按普通映射构造，标题和澄清答复共用仅供测试的认证格式，手写稿从字段名和值生成原始文本。 |
| Why | 拒绝测试仍须让产品收到原来的不合规输入。以合成字段和具体格式构造样本，保留原始调用、异常类型、异常信息和引用正例。 |
| Impact | 变更仅触及测试及对应维护记录。生产检查、引用渲染、编写流程和接口不变。 |
| Validation | 17 项通过，拒绝和仅保留引用的断言均保留。在原测试函数调用处对比 5 组合成负例的序列化摘要与长度。 |
| Detail record | [CR-20261213-002](../entries/2026/2026-12/CR-20261213-002-authoring-negative-fixtures.md) |

### CR-20261111-201 - Source semantics

- Section changed: source interpretation and technical handoff.
- Before: generic source comparison; separate technical handoff dropped by conversion.
- After: explicit authoring checks and candidate-only technical constraints.
- Why: wrong data ownership cannot be repaired by rendering.
- Impact: existing candidate and presentation contracts; no business execution.
- Validation: 97 candidate tests passed; actual multi-turn correction and exact-version public review completed for three simulated cases. Historical missed questions and orchestration failures retained; no host acceptance.
- Detail record: [CR-20261111-201](../entries/2026/2026-11/CR-20261111-201-source-semantics.md).

## CR-20261116-008 - Whole-step consistency

- Section changed: semantic signature, local data feedback and reuse contract.
- Before: nested identities erased, formatting inconsistent, mixed data edits could change P0.
- After: retain nested business identity, normalize only operation outer whitespace, route mixed-source data through explicit shared review.
- Why: TAS-08 / AC-014, AC-015 and AC-021.
- Impact: existing public generation, reconstruction and feedback paths; candidate-only.
- Validation: three public red/green regressions and 23 focused checks passed; broader evidence in ticket record.
- Detail record: [CR-20261116-008](../entries/2026/2026-11/CR-20261116-008-whole-step-consistency.md).

## CR-20261116-003 - Shared stage adapter

| Date | Change ID | Section | Change Type | Summary | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-11-16 | CR-20261116-003 | safety-and-governance | changed | Shared dialogue and distinct continuation | applied |

- Section changed: TCA stage routing and linked public-entry instructions.
- Before: duplicated parent dialogue and automatic application after summary agreement.
- After: host-resolved test-grill-me interaction; confirm-only note waits; explicit continuation applies existing API.
- Why: TAS-03 and parent AC-001/002/003/004/006/024/025.
- Impact: existing candidate and sole MD authority; no production API or execution-layer change.
- Validation: 34 targeted public tests passed; actual changed-route dialogue and client unverified.
- Detail record: [CR-20261116-003](../entries/2026/2026-11/CR-20261116-003-stage-adapter.md).

### CR-20261116-004 - scoped-recovery-closure

- Section changed: Recovery and scoped closure
- Before: Upgrade recovery/cleanup gap
- After: Actual-file recovery, permanent basis before bounded cleanup
- Why: TAS-04 AC-007/026/027/028
- Impact: Isolated candidate only; existing authority retained
- Validation: Public API tests passed; dialogue pending
- Detail record: [CR-004](../entries/2026/2026-11/CR-20261116-004-scoped-recovery-closure.md)


## CR-20261117-115 - 准确 typed 反馈与来源职责

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-11-17 | CR-20261117-115 | safety-and-governance | fixed | 控制行按准确源字段归一化；实际输入/产出保留同名业务叶；每个typed来源完整绑定 | applied |

- Section changed：本记录对应脚本、反馈与显示来源契约。
- Before：文字/键名被误当框架角色，业务编辑丢失或同胞source被篡改；混合片段/未分辨引用漏绑。
- After：瞬时owner/源行绑定与共享typed角色贯穿显示、反馈和应用；未分辨来源保守失效，明确未用来源局部复用。
- Why：独立Spec/Standards四项P2及既有REQ-008/017、AC-034。
- Impact：canonical与镜像；无全局安装、真实业务执行、旧trial修改或发布。
- Validation：RED-01/02/03/04保留；targeted-02共25项通过；93项通过后补整例省略偏移修复，最终受影响25项通过；175文件同字节、87 Python语法通过，三继承扫描无新增；见detail与外部证据。
- Detail record：[CR-20261117-115](../entries/2026/2026-11/CR-20261117-115-typed-feedback-source-roles.md)。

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

### CR-20261207-235 - 单个安装包的需求索引

安装者可核对本包版本、公开来源与各阶段交付依据。查看[文件变更及验证](../entries/2026/2026-12/CR-20261207-235-installed-index.md)。

### CR-20261212-246 - 用例独立分遍评审、分级与执行回流

- Section changed: 权限与证据边界
- Before: 先看评审答案会掩盖用例本身的执行信息缺口。
- After: 先封存执行者读稿，再交业务材料。分别标明业务覆盖、可执行性和实跑。按四种请求、原件与完整大纲管理修订和启动。
- Why: 让当前范围及实际结果可核对。
- Impact: 既有证据按来源版本解释。
- Validation: 独立首遍及第二遍回报已匹配，实跑与稳定性不继承书面结论。
- Detail record: [CR-20261212-246](../entries/2026/2026-12/CR-20261212-246-executor-review.md)

## Outline · 2026-12-20

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-12-20 | CR-20261220-003 | safety-and-governance | changed | 批次问答与证据接续 | applied |

## Detailed Records

### CR-20261220-003 - 批次问答与证据接续

- Section changed: safety-and-governance
- Before: 同一 Markdown 承载完整事件与跨阶段问答，手工答复会干扰回放。
- After: 按七个实际工作分支接续批次。分离事件与人工内容，保留旧记录核对，复用当前 P0 证据和启动意图。
- Why: 按实际阶段恢复并核对答复来源。
- Impact: 不更改执行报告、合并权限或业务执行职责。
- Validation: 见详情中的隔离验收与回归。
- Detail record: [CR-20261220-003](../entries/2026/2026-12/CR-20261220-003-stage-records.md)
