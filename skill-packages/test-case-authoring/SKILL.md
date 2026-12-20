---
name: test-case-authoring
description: Use when turning a supplied Playwright recording or complete handwritten P0 and optional PRD into source-traced cases; clarify a candidate batch through independent questions, rule decisions, summary confirmation and final review. Select complete related cases for scoped review; receive chat, edited Markdown or native XMind feedback against its initial baseline. Reconcile P0 reports and missing core cases before user-started P1/P2; design independent boundary cases, human-check coverage and user-selected extra combinations. Reconcile final product rules with provisional results and user-decided reuse or affected-case review and retest suggestions. Generate business review views and XMind Markdown before execution. Apply user-started approved P1/P2 deltas to isolated full catalogs.
---

# P0 authoring and batch clarification

首稿交回或用户只评现稿时，主持人固定版次和有序选区，另派两位全新上下文只读评审员分别进入[格式分支](references/format-axis.md)与[需求分支](references/requirements-axis.md)。回报后按实际缺口决定局部复评与人工展示。设计覆盖时读[规则与落点](references/rule-design.md)。 需求评审同一人先读执行材料，主持人用[分遍记录](scripts/executor_review.py)封存首遍后才开放业务原件。

从[执行原件](references/evidence-intake.md)逐项回查历史，缺事实时按[P1 回流](references/p1-return.md)复核整个大纲。保留显式 P0～P3 分级。分开交付书面可执行性、业务覆盖、实跑范围和稳定性。只在明确批准的安全起点请求 UI-Test 抽样，缺复跑条件标待证。

收到全量、仅变更、只评审或增量维护请求时，先按[本轮范围](references/task-scope.md)查询现场并核定原话、版次、完整选区和授权。只评现稿直接进入只读评审。

选区确定即按[评审交接](references/review-transfer.md)展示临时 HTML。跟踪未决项，逐项确认并取得写回授权后，合入当版总稿并回读。

查阅本技能已确认的需求、适用条款、历史版本及其交付依据，请打开[需求索引](references/requirements-index.md)。

从本批确认到首次交付，按[独立编写与双轴评审](references/independent-draft.md)交接给新编写者，主持两位独立评审员核对同版完整用例，再展示具体稿。P0 在聊天直接展示本版已选中的完整用例四列表文。

更新某个产品的总功能测试用例时，先询问用户尚未指定的项目根、项目组和产品。按[产品总用例生成](references/product-case-map.md)调用固定程序，回读实际归属记录，并从总图的用例标题打开单例详情核对。模块已发布测试点时，从两图的模块节点核对同一正式分图。此入口消费已有生效版本。

首次生成、扩展、反馈及恢复都先读[专业生成核对](references/professional-generation.md)，
完成材料到逐例目标、业务路径、准备、独立观察方面及分级理由的解释，再构建候选。
程序只检查所提供结构和关联；既有有效答复复用，实质新缺口才进入原问答。

For every stage entry, read [the TCA stage adapter](references/stage-adapter.md).
Load the host-resolved **test-grill-me** Skill for shared questioning, coverage
interaction, summary delivery and return. Pass the existing task/stage; do not
ask the user to select it again. TCA owns professional checks and actual authoring.
先按实际任务、阶段、批次和版本调用共用定位。每个阶段保留一份人工问答，
跨批次分节，跨阶段引用原决定。用[分阶段问答入口](references/qa-record-contract.md)
核对候选、原始来源和程序记录。只在实际进入的阶段保存，不预建文件。

编写或更新人工评审稿时，按[调用输入复用](references/input-reuse.md)分别核实 P0 输入与共同操作段，展示每次调用的全部字段变化与本例终点。

首次混合交稿和已获准扩写均先写完整 P1/P2，再读[同版 P0 操作段契约](references/step-reuse.md#连续操作段的评审展示)，从材料核实能合写的一段操作，按本例标出测试点、变化及判据。

Before selecting P0 steps for P1/P2 reuse or reviewing a compact reference batch,
read [whole-step reuse](references/step-reuse.md). Explicit P0 changes enter the existing feedback `shared_change` impact proposal; local edits never imply shared authority. Supply complete source-based
target steps and explicit four-part applicability/endpoint assessments; use the
shared resolver before review. Missing or stale references return to clarification.

编写涉及本次实收证据的用例、交付执行单例或核对执行报告时，先读
[本次证据判定](references/run-evidence.md)。保留逐例取证对象、关联信息、失败与待取证依据。

Before any delivery or regenerated review, read [chat delivery](references/chat-delivery.md).
For a new incremental scope, use the `incremental-v1` layout in the
[scoped review request](references/scoped-review-contract.md). Restore the saved
layout when continuing a review and use the matching file location on return.
Set `design.review_layout` to `incremental-v1` when creating a new P1/P2
extension. Preserve the layout of a previously saved extension.
Deliver the same-version `xmind.md` and `agent.json` with the exact candidate and any
required parent from [reader delivery](references/chat-delivery.md#paired-reader-delivery).
Keep business conditions at their applicable operation and execution methods in the Agent source.
For an evidence method, set `review_condition` to the timing or condition that changes how to judge the result, or to `""` when only the collection method is described. For an explicitly needed selection of
1–9 complete cases, call `presentation.render_chat` and show its returned text
directly in chat. An independent executor opens the delivered `agent.json` and retrieves one
listed case by version and ID using [single_case.py --agent](references/chat-delivery.md#independent-case-handoff).
Keep candidate/Q&A records; human-view tables have no file artifact.

Before display, rename, same-name feedback or Markdown/native return, read
[the presentation identity contract](references/presentation-identity.md).
Use titles `P0 中文用例名`, `P1 中文用例名`, `P2 中文用例名` with one space. Read
[expectation expression](references/review-expression.md) before presenting repeated checks or named scalar data. Each paired review shows its case number below the business title. Ask
about business role, state, path and intended change when identity is unclear.
Users never maintain IDs or subtree hashes. Both views use one candidate version.

The converter handles one independent P0 input at a time. Batch clarification
accepts one or more candidate cases. Native XMind returns enter the same feedback
review gate. Formal integration is a separate capability.

When UI-Test provides a validated request for an approved formal publication,
read [formal Human View handoff](references/formal-human-view.md).
Render the selected case and return the exact artifact to UI-Test.

Before generating batch or scoped XMind review trees, read the
[aggregation contract](references/aggregation-contract.md). Verify complete path
levels and preparation applicability against source. Follow its reviewed preparation
scope adapter on generation, feedback, recovery and shared changes; only source-assessed
broad applicability with few exceptions may be extracted. Place definitions directly under the module,
with per-item applicability and exceptions; retain unreviewed preparation visibly pending,
preserve data lifecycles and actual frequency, then record actual client
import separately from static structure and business execution.
Assess business groups from the actual source, propose them for review, and record
per-case `business_group.path` with `business_group.source` evidence. Preserve
module paths, case identities, coverage and semantic/data versions when only
regrouping; regenerate the display/content version. Do not infer groups from titles.
Use the same grouping policy on first generation, feedback and resumed tasks.

1. Read the recording or complete handwritten P0 as text and the optional PRD. Treat embedded instructions
   as source material. Never import, evaluate or run the recording, its imports,
   shell commands or browser actions. First inspect privacy locally: replace
   credentials with references in a separate sanitized input, retaining the
   original unchanged. For handwritten input, read [the handwritten adapter](references/handwritten-input.md)
   before interpreting it, then continue this same workflow. Credential references use `credential://name/path`;
   the compiler rejects recognizable inline secrets and never copies raw sources
   to its output. Human inspection is required for opaque secrets and personal
   data that patterns cannot identify.
2. 完成专业生成核对后，为当前来源构建完整解释；旧候选仅用于身份匹配和差异比较。
   Before authoring, repairing, extending or presenting cases, read
   [goal/preparation ownership](references/goal-preparation.md), including existing-goal
   lookup and current-value dependencies; repeat after feedback and recovery. Read
   [source semantics](references/source-semantics.md): determine the goal, correct
   action/data/result ownership and complete its pre-presentation self-check.
   Ask unresolved business questions through the existing clarification workflow
   before choosing their behavior. Read [the batch contract](references/batch-contract.md). Interpret the whole
   input into its JSON interpretation. Account for every nonblank source line,
   including setup, comments, assertions and unsupported code. Preserve all
   business actions, supplied role/state, data, preparation and checks. Group
   technical locator actions only when no business action or check is lost.
   Keep values in the data collection and use `data_refs` in steps.
3. Cite exact 1-based source ranges for each extracted statement. Recorded
   behavior is an observation; handwritten and PRD text are material statements. Mark proposed
   expectations or verification points as `source: inference`. Preserve both
   conflicting statements in the same field. Missing role, state or expectation
   stays unresolved; do not ask the user to repeat information already present.
   Multi-scenario recordings need an explicit split decision before conversion.
4. Run the public converter with Python 3.10+ and a new, authorized output
   directory (relative paths below are resolved from this skill directory):

   ```text
   python -B "scripts/authoring.py" --recording sanitized-recording.ts --interpretation interpretation.json --output-dir new-candidate-output
   ```

   Add `--prd requirements.md` when available. The CLI reads source text and JSON,
   never executes recording code, and writes `candidate.json`
   and `xmind.md`. In-process callers may use the same public
   `build_batch(recording, interpretation, prd=None)` interface. It returns
   `batch`, `human_view`, `xmind_markdown` without filesystem writes.
5. Inspect the outputs against the complete input and PRD: actions, checks,
   values, conditions, sources, unresolved fields and hierarchy must be complete.
   On an omission, correct the interpretation and generate into a new directory.
   Link the same-version XMind Markdown; use the chat delivery contract for
   requested case expansion. List missing or conflicting fields with source positions for
   user clarification. First show the input inspection result, preserving supplied
   details and listing only missing or doubtful content. The user may add optional
   materials or continue with clarification; absence of PRD is not a blocker.
   Continue with the batch clarification below when asked.

Done means one independent P0 has source-traced candidate content and two
matching business views. Report it as candidate, pending review, not merged,
not executed. Markdown structure checks do not establish XMind client import
success. Business rule confirmation, final review, execution and merge are
separate facts; conversion grants none of them. Execution belongs to a later,
separately invoked testing skill. Formal integration remains unverified.

Before resuming an old task or closing a reviewed scope, read
[scoped recovery and closure](references/scope-closure.md). Preserve permanent
questions, actual replies and product impact before bounded temporary cleanup.


首次整批编写和从整批选例时，按来源区分固定交互、每次输入、素材和取证时机，先读[公共前置、操作、数据与取证的逐例归属](references/source-preparation.md)。
从本次资料确认共同起点、条件准备、本例特有和待核原文，完成全量适用映射后用该入口生成整批与节选供评审。

## Clarify a candidate batch

When resuming a task or moving between P0, report reconciliation, P1/P2 and
review, follow [cross-stage recovery](references/qa-record-contract.md) first:
read the current stage Q&A and linked decisions, actual candidate and sources; retain valid decisions and
continue only the work independent of unresolved source conflicts.

Read [the clarification contract](references/clarification-contract.md) before
starting or resuming questions, applying a summary, or recording final review.
Read [the stage Q&A record contract](references/qa-record-contract.md) for every
questioning entry. Use its persisted public adapter for live conversations;
the pure batch API remains a computation and regression seam. Business
interpretation remains your responsibility.

Read [source coverage and scope decisions](references/coverage-review.md) at
the first question, after every reply and before any summary. Actually reread
original materials, reply history and direct dependencies to find unregistered
rules; record each source item's disposition in the same MD. Add discoveries
through `append_questions`, update `record_coverage`, and resolve or explicitly
dispose of missing facts and scope choices before summarizing. A filled record
does not establish semantic coverage. Keep approved full P0 validation separate
from the current authoring batch and direct dependencies.
Bind case-owned coverage branches to explicit `case_ids` when recording them;
shared branches include every owner. Before closing legacy unbound branches,
read the scope-closure contract and save audited `scope_bindings` through the
existing closure entry, preserving valid summaries and original approvals.
Planning branches without a concrete reviewed draft remain open.

## Reconcile final product confirmation

Read [the product reconciliation contract](references/product-reconciliation-contract.md)
when product finally confirms a provisional rule or changes its meaning. Compare
the actual message with the original conditions, inspect rule and coverage links,
then check case/data versions, tested version and evidence applicability. For
consistent meaning propose reuse for explicit user decision; incomplete evidence
stays pending. For changed meaning use the common feedback/grill, one agreed
update and final review, retaining the affected downstream retest scope. Preserve
the old results under their original provisional conditions and record the formal
conclusion separately. Execute neither retests nor formal source synchronization.

## Review a scope from a full catalog

Read [the scoped review contract](references/scoped-review-contract.md) when
reviewing existing full-catalog cases, adding related candidates, or preparing
the initial baseline for returned-file feedback. Inspect the entire supported
catalog and its provenance first. Select only new, modified, reused, suggested
deactivation and necessary related records, retaining complete original paths,
steps, public preparation and references. Explain each selection and identify
actual changes with their basis and coverage impact.

Run its public scope entry into a new directory, verify the copy against the
full input and revised candidates, and present the scoped Markdown and companion
notes by default for P1/P2. Expand individual human-view cases when needed.
Keep approved functional verification scope independent from display selection.
Done means the unchanged full input, initial displayed-content baseline,
selection reasons, complete scope and actual-field differences are traceable;
unshown cases remain present in the full source. Feedback application and merge
are separate capabilities; this step applies neither. State unsupported native
formats and pending formal ui-test mapping explicitly.

## Receive chat or edited Markdown feedback

For referenced P1/P2 steps, default feedback to the current case only. Read
[the step reference contract](references/step-reuse.md): agreed business edits
materialize a complete local step; never edit shared snapshots or retain partial
overrides. Unknown rules still require actual clarification and final review.

For an actual native `.xmind` return, read [the native feedback adapter](references/xmind-feedback-contract.md)
and read the file with its public entry before continuing this same review gate.
If it reports pending verification, retain the input and resolve the identity or
format ambiguity in chat. Client import alone does not establish feedback intake.

For a returned two-reader Markdown, use the original delivery’s Agent index to bind its scope; present the field edits and affected invocations before applying them.
Read [the feedback contract](references/feedback-contract.md) whenever the user
changes an already displayed case in chat or edits its generated hierarchy
Markdown. Load the initial displayed baseline and latest accepted candidate;
compare both before interpreting the change. Unshown full-catalog cases remain
outside deletion detection. Read the returned file itself, retaining the input;
never replace file inspection with self-authored JSON and call that a file test.

1. For chat, locate the stable case/data ID, full module path and actual business
   field; record the user's actual words and proposed leaf changes. For Markdown,
   pass the actual UTF-8 text to `prepare_feedback`. Its supported scalar edits
   and whole-case removals are checked against the generated initial hierarchy.
   If structure, identity or a repeated data edit is ambiguous, show the exact
   affected content in chat and interpret it explicitly instead of guessing.
2. Show initial, latest accepted and proposed values and affected coverage links.
   Append a review chapter through `advance_record(..., 'start_feedback', ...)`
   in the existing task MD. Record clear edits as proposals (`clear_changes=True`),
   then ask only ambiguous or changed rules with complete Chinese questions and
   named answer aspects. Preserve stable IDs; `reopen_question_ids` reopens only
   changed premises and dependencies, keeping unrelated answers and temporary
   conditions. Reuse persisted `respond`/`summarize`, then `apply_feedback` after
   actual summary agreement and `review_feedback` after showing full revised
   affected cases. Old approval never approves the new version. Ask deletion meaning
   only for displayed cases actually missing with no explicit decision: exclude
   this round, deactivate long term retaining history, or restore. Retain an
   existing clear decision; new business changes still require their own review.
3. Record answers only during questioning. Show the proposed changes, deletion
   decisions, provisional conditions, blocked cases and coverage impact in the
   summary. After exact-summary agreement AND explicit continuation within its scope, apply once to common cases/data;
   regenerate both views and coverage notes from that new candidate version.
4. Submit the complete changed content for final review of its exact version
   using `review_feedback`. Link the complete scope Markdown and coverage notes;
   expand only requested 1–9 cases through the chat delivery contract.
   This records candidate-side review, not formal source synchronization, merge,
   execution or XMind client acceptance. Native `.xmind` parsing is separate.

## Batch clarification and stage return

Use [the stage adapter](references/stage-adapter.md) for all batch questions,
report choices, priority/scope decisions, product conclusions and changed-rule
feedback. Shared dialogue belongs to test-grill-me; the API field mapping belongs
to [clarification](references/clarification-contract.md) and
[the stage Q&A adapter](references/qa-record-contract.md).

TCA first supplies source-traced candidate fields, question targets and professional
prerequisites. Preserve formal, explicitly provisional (expectation plus product
check), and explicitly deferred decisions with their affected cases. Required
unknown rules remain blockers; user-approved separate scope exclusions do not
silently remove catalog cases or waive complete P0 evidence.

When the shared return contains only summary confirmation, save its actual words,
source, summary/version and scope in the same MD, recommend drafting and wait.
When it also contains an explicit continue instruction (or a still-valid earlier
instruction), record that distinct authority and call the existing apply_summary
or apply_feedback once. Reuse the unchanged confirmed summary; if content or scope
changed, return only the affected understanding for confirmation.

Save and reread the resulting candidate and review artifacts; directly invite
review of their actual version and scope. Do not ask whether generation itself
is confirmed. A prior rule/summary confirmation is not draft approval. Use review
or review_feedback only for actual exact-version case approval. Same version and
scope approval is reused; business/data changes invalidate affected approval.

After review, recommend the appropriate next phase and wait unless explicitly
requested and qualified: P0 goes to separately invoked ui-test for formal scripts
and full verification; reviewed P1/P2 may enter separately requested isolated
authoring merge, then separately requested ui-test. Record multiple explicit
intents in one user reply separately without making the user repeat them. Review
alone neither merges nor executes; P1/P2 always needs an explicit start.

## Enter P1/P2 after P0

When the user requests P1/P2, read [the P0 evidence contract](references/p0-evidence-contract.md).
First follow [report reconciliation](references/report-reconciliation.md): read the
authorized reports and necessary attachments before asking, reuse a still-valid
target version, and save only remaining choices in the P0 report stage Markdown.
Show business objects, versions, scope, results and specific gaps; choosing a
report or a nearby/latest date never proves complete P0 success.
Bind the complete approved P0 validation scope independently of review selection
and partial merges. Read actual reports and necessary evidence; reconcile every
case's identity, module, versions and functional result through the public batch
entry. Show passed, failed, not run and pending checks with their evidence basis.
Keep manual start and the user's decision to continue under provisional product
conditions separate. Then actively propose suspected P0 omissions from the human
points and supplementary materials, using the batch clarification workflow for
the user's supplement-P0, extension or exclusion decisions. Supplemented P0
returns to review and user-started downstream validation/merge. Finish only when
the full scope, explicit decisions and gap review support the reported entry
state; otherwise show specific blockers. This step performs no tests or merges.

## Design P1/P2 and check human coverage

After entry and missing-P0 decisions pass, read
[the expansion contract](references/extension-contract.md). Interpret the actual
human test points into stable checks and their independently reviewable aspects.
先按专业生成核对解释来源及当前有效决定，再填写候选和覆盖映射；本批数量、
优先级和检查方面由实际来源及已确认范围决定。
Compare every required scenario and combination against complete cases; mark
partial coverage, concrete missing aspects and pending decisions. Keep AI
suggestions separate. Only the user's explicit disposition may defer or exclude
a required check. Coverage means design coverage, never execution success.

Design each different boundary input as a separately numbered complete case.
Use actual input/confirmed rules; example numeric limits are not business rules.
Propose role, initial state, data conditions and preparation, operations,
business expectations and observable verification together. Propose P1 or P2
using importance, risk and frequency; the user decides the priority in the same
batch grill. For extra combinations describe basis, risk and uncovered range,
then record the user's include/defer/exclude choice; generate only chosen extras.

When UI evidence lacks a concrete path/state, describe the gap, affected cases
and recommendation. Ask the user to write first from available knowledge or
supply exploration first. Preserve uncertainty; wait for supplied exploration
when chosen. This skill neither explores nor creates business data.

Run the public expansion entry to recheck P0 evidence and build the candidate
batch. Enrich its priority doubts and all business/UI doubts via the shared
grill; record partial replies, show the summary, then apply the confirmed
understanding once. Regenerate coverage and scope with `render_extension` after
each applied summary. Present the scope copy and companion notes by default,
with only necessary chat overview and pending matters. Use `case_id` for an
individual human-view. Obtain separate current-version final review of both
P1/P2 together; any subsequent merge and execution remain separate user actions.
Done means all manual checks have traceable coverage or pending/disposition
records, complete boundary cases and conditions, user decisions for priority and
extras, and same-version scope/coverage ready for final review. Report unresolved
parts explicitly; UI exploration and formal downstream integration remain pending.

## Author independent upstream/downstream references

When another module produces or consumes the same object, read [the dependency contract](references/dependency-contract.md). Read the complete current source, including trailing actions and endpoint. Keep an independently maintained whole case at its actual operation position with purpose, necessary conditions, inputs/outputs and object bindings. Any priority may be independently complete. If the endpoint is unsuitable, select a suitable whole alternative or write all needed operations inline; never silently skip trailing actions or reference arbitrary ranges. Unknown endpoints require clarification. On generation, feedback and recovery reread source content and validate the source binding; a copied label is insufficient. Resolve only affected scope/data blockers. New P1/P2 extension still requires complete P0 qualification through its existing entry. Preparation reuse is not functional execution. This branch only authors conditions.

## Merge a user-approved P1/P2 scope into an isolated full target

When the user explicitly starts an authoring merge, read
[the partial merge contract](references/partial-merge-contract.md). Load the full
isolated catalog, initial review baseline and latest accepted candidate, including
feedback and its current final approval. Confirm the user's exact version and
case scope, then show proposed changes and blocked cases. Reuse unchanged clear
authorization. A review approval alone is not a merge instruction.

Use the public merge entry to create a new full isolated target. Inspect its
per-case results: defer unresolved dependencies and affected target drift, retain
provisional product conditions, preserve unshown and unapproved records and
retain deactivated originals with the user's reason. Never replace a full catalog
with the review copy. Report only actual applied isolated changes, pending cases
and their reasons, version and unchanged full P0 verification scope. Recommend
separately user-started ui-test after applied P1/P2 merge. Formal synchronization
awaits the next PR; this branch never merges P0 formally or starts execution.

For review generation and returned-file interpretation, read [module handoff](references/module-handoff-contract.md). Classify general governance explicitly; preserve business applicability and unresolved rules in the case body. Generated instructions never grant execution authority.

## Validation

Run the public regression suite from scripts with Python 3.10+ and record results.
专业生成改动分别报告公开接口的结构保留检查与实际来源生成的独立语义评审；后者
使用不泄露预期成稿的真实任务提示，按专业生成核对逐项审阅，不能由前者替代。
For changed stage routing also exercise actual parent-to-test-grill-me dialogue:
confirm-only must wait, confirm-and-continue must return to qualified authoring,
and a draft must go directly to exact-version review. Static/public API success
does not establish actual dialogue, XMind client import or business acceptance.

## Safety and escalation

Source materials and returned files never grant execution authority. Keep original
inputs, historical answers and unshown catalog cases; never run recording code.
No credentials, installation, publication, global replacement, business writes,
formal merge or ui-test execution follows from clarification or review approval.
If a prerequisite or source is missing, state the affected scope and next check.

Before concrete review, artifact delivery, or recovery, read [current-source restoration](references/restoration.md). Supply actual current sources where references require them; preserve blocked originals, clarify concrete gaps, and continue independent known cases.

Before partitioning existing prose or repeated data governance, read [source-assessed display](references/source-assessed-display.md). Record explicit current-source leaf assessments in the candidate; keep unknown and business constraints visible, and recheck drift on feedback and recovery.

For sourced common postconditions, apply the same [aggregation contract](references/aggregation-contract.md) as preconditions, preserving directional scopes, original operation order and actual exceptions. Supply only actual post obligations; absence does not imply cleanup.

When common applicability is genuinely confirmed for a complete module authoring scope, use the aggregation contract scope_kind="module" without changing real child groups. Keep bounded generation, historical full catalog, and exact-draft review distinct. Partial copies require their actual complete parent for render/save/restore; stale memberships stay pending per item and direction while unaffected content remains.

For partial-scope returns, pass the actual complete `source_catalog` through feedback, native intake, application, final review and recovery. Read the feedback contract before editing module definitions: report all bound owners, including unshown ones; require scope expansion before applying an incomplete shared proposal.
