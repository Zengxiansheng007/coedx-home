# Chat and returned hierarchy Markdown feedback v1

Read when existing scoped-review content receives chat or edited Markdown.
Use host-resolved test-grill-me for shared interaction and the [stage adapter](stage-adapter.md)
for separate summary confirmation, continuation and actual draft review.
For live conversations use `qa_record.advance_record` on the existing task MD;
`scripts/feedback.py` remains the pure computation and regression interface. The input is the current
`scoped_review_copy` batch from [scoped review](scoped-review-contract.md), with
its unchanged `initial_copy_baseline`. Full source and formal assets stay read-only.
`baseline.cases/data` are the FIRST DISPLAYED candidates, possibly already revised
from the catalog. `catalog_cases/catalog_data` remain the old selected catalog
records; they must never replace the displayed diff baseline.

## Returned reader Markdown and submitted JSON

Use the feedback stage Q&A and its upstream references with the actual returned file and the **original delivery’s** `agent.json`.

```python
from input_feedback import start_reader_feedback, describe_proposal
from qa_record import advance_record
from module_handoff import write_artifacts

state = start_reader_feedback(record, returned_md, original_agent, actual_reply=reply)
proposal = describe_proposal(state['feedback_pending'])
# Present the proposal and resolve any open questions. Capture the actual agreement.
state = advance_record(record, 'summarize')
state = advance_record(record, 'apply_feedback', {
    'confirmed': True, 'summary_id': state['summary']['id'], 'actual_reply': agreement,
    # Include source_catalog for a physically scoped copy.
})
write_artifacts(state['feedback_result'], new_directory, source_catalog=parent, reader_stage=stage)
```

The original Agent index supplies the ordered selection, not the edited file. Pure
`prepare_feedback` callers must supply that saved `review_ids` for a selected reader
file. Without it the expected scope is the complete current case list. A P0 JSON
block accepts legal JSON. A variant accepts the generated field sentences, or
`省略 完整字段路径`, `保留 完整字段路径，值为 JSON值` and `新增 完整字段路径，值为 JSON值`.
Keep unchanged sentences and use bracketed JSON strings for keys containing
punctuation. An outside P0 copy appendix is read-only. Return that P0's own
review if its input is to change.

The case number identifies the returned topic within its source directory. A missing whole
case enters the usual deletion clarification. For a multi-case return from an earlier layout
without individual numbers, pass the clarified `case_bindings` to `start_reader_feedback`
as described in [presentation identity](presentation-identity.md). Kept and added keys
must agree with the indicated P0 input. A contradictory verb requires clarification at that field.

The default edit belongs to the named case and invocation. Explicit shared
changes pass `shared_input=[p0_case_id, step_id, data_id]` to the same call.
Read every inherited field and preserved override, including outside the review.
Use the complete candidate to apply changes to physical records outside a scoped
copy. A stale or ambiguous return keeps its source intact. Recheck affected
titles, operations, expected outcomes, and previous applicability assessments.
Changed inputs can invalidate a compact operation segment; the complete case
then supplies its steps for renewed assessment. Changes made only in a runtime
input box do not enter the returned-file and confirmation workflow.

## Same-task review chapter

Read the existing MD and current candidate before interpreting feedback. Save
`advance_record(path, 'start_feedback', payload)` before presenting anything.
The payload includes `channel`, actual user `actual_reply`, `source_ref`, and
the supported `prepare_feedback` arguments below. Clear textual changes use
`clear_changes=True`; they are proposals for the existing summary confirmation,
not newly approved cases and not a separate rule-approval questionnaire.

Ambiguous or partial changes use `questions` with stable IDs, full Chinese
question/options/recommendation/reason/boundary/example/evidence, `answer_parts`
for object/condition/behavior gaps, and explicit `depends_on`. Include existing
questions unchanged; add only the relevant new questions. Candidate answer
`target_paths` for new, changed, reopened or actually answered feedback questions must
belong to that question's case; shared-data edits use explicit `changes`, which
account for all selected consumers. An unchanged completed and summary-applied question may retain
cross-case targets only at declared case `technical_handoff` or typed
case/step/claim provenance positions. These historical targets stay read-only
and are not applied again. Eligibility comes from exact same-QA history and
shared field roles, never the question's `field` text. Unknown structures and
source/technical_handoff keys under actual input/output or data.value remain
business fields. New replies or appended questions during feedback use the
normal case ownership guard; changed cross-case technical facts return to
normal clarification with explicit scope. History, IDs and prior answer payloads
remain intact. Unnumbered or empty-ID generated candidate doubts remain valid
inputs but cannot establish an applied historical identity; they are neither
renumbered nor granted the read-only exception. Checkpoint/resume replay this same boundary; source/version and
hidden-consumer guards still apply. New scope stays a suggestion.

For a changed old condition, pass `reopen_question_ids` naming those premises.
The adapter reopens only them and their declared dependencies; old actual words,
answer versions, approvals and provisional product checks remain in the record.
Use ordinary persisted `respond` for actual later answers and partial corrections.
An unchanged decision is reused, and an unanswered aspect remains a question.
If the user changes the proposed textual edit itself during clarification, finish
recording that feedback as a note and reconcile the pending proposal explicitly;
never mutate the returned projection or silently overwrite the proposal on disk.

After all relevant replies, call persisted `summarize`; display its decisions,
the pending before/current/proposed values, conditions and affected scope. Only
after actual summary agreement AND explicit continuation, pass that agreement to
`apply_feedback`. Confirm-only is recorded as a note and waits. Then render and present
the complete revised affected cases and use `review_feedback` for their distinct
current-version approval. Pending feedback rejects ordinary `apply_summary` or
`review` as a shortcut. No step starts execution or merges the catalog.

Both newly shown questions and actual replies are saved/read back in the same
MD. The technical `feedback_pending`/`feedback_result` values are replayed
projections, not independently editable business answer files. Existing pure API
examples below illustrate computations; live answers must take this persisted path.

```python
from feedback import prepare_feedback, apply_feedback, review_feedback
from clarification import respond, summarize

# Chat interpretation; actual_reply contains the actual user words.
pending = prepare_feedback(batch, 'chat', actual_reply=reply, changes=[
    {'collection': 'cases', 'id': 'EXAMPLE-1',
     'path': ['steps', 0, 'expected', 0, 'text'], 'value': 'Revised business result'}])
# Or read the actual file; do not overwrite it with regenerated content first.
pending = prepare_feedback(batch, 'markdown', actual_reply=file_reply,
                           markdown=returned_file.read_text(encoding='utf-8-sig'))
# Ask all independent questions from pending['grill']['chat'] in chat prose.
pending['grill'] = respond(pending['grill'], replies)
pending['grill'] = summarize(pending['grill'])
# Show its summary PLUS pending changes/deletions, affected cases and coverage.
# Only after explicit continuation; confirm-only is a sole-MD note and waits.
result = apply_feedback(pending, agreement)
# Later, a separate final approval of full cases at result['batch']['content_version']:
result = review_feedback(result, final_approval)
```

The two `prepare_feedback` calls above are alternatives. Replies, agreement
and final approval follow the [clarification contract](clarification-contract.md).
Agreement binds the current `summary_id`, `confirmed: true`, actual reply;
final approval binds `content_version`, `case_ids`, `approved: true`, actual reply.
Synthetic evaluations label all replies SIMULATED. No external model is needed.

Chat changes identify `collection: cases|data`, stable `id`, and a leaf `path`
within that record. Existing nonempty business string leaves are supported.
Identity, module paths, reference lists, credentials and workflow fields cannot
be patched as business answers. Declared actual value/input/inputs/output/outputs
subtrees retain literal business keys through rendering, Markdown/chat mapping
and application, including nested source, id and step_reference. Applying a
sibling edit preserves those keys; only actual framework step/claim provenance
is updated to user_decision. Credential, raw-return identity and version guards
remain unchanged. Structural edits require a fresh scoped candidate
or explicit interpretation at the existing authoring boundary, retaining history.

Returned Markdown is the generated `xmind_markdown` hierarchy from the initial
scope copy or a current same-version review display, not arbitrary Markdown or native XMind. Edit business scalar leaves
(title, operations, expected and verification text, context or data) while retaining
labels, hierarchy, header/version and row counts. Case identity follows the
[Chinese presentation contract](presentation-identity.md): stable IDs remain
internal; edited subtrees need agent-maintained business clarification bindings.
Historic generated ID headings remain explicit identity within the exact baseline
version and module path. Known pre-PRE04-repair exports with rule-audit rows also
remain supported: the reader reconstructs that exact historical layout from the
retained semantic baseline and applies the same scalar/identity checks. Rule-audit
rows are protected and must match unchanged. Unknown layouts, edited audit rows,
stale bindings and conflicting repeated data remain rejected. Current display
continues to project effective business rules only; retain the original returned
file and history rather than regenerating them before interpretation.
Whole-case removals
include their full module subtree. Repeated projections of one data leaf must
agree. Unsupported structural edits fail closed and return to chat clarification.
Markup entities use the renderer's escaping. For native returns use
[the XMind adapter](xmind-feedback-contract.md), which reads the file before
entering this same feedback workflow.

Each returned change is compared three ways: first displayed value, latest
accepted candidate value, proposed value. Unchanged first-display fields preserve
later accepted edits. Already applied changes are no-ops; conflicts require
clarification rather than reversion. Both views come from the latest candidate.
Current-version Markdown binds its edits to the current candidate, allowing a
second edit of an accepted field to enter grill. For an explicit chat revision
of an already accepted field, pass `source_version=batch['content_version']`
and `before` with the current field value in each change. The skill obtains
these from the current display and the user's explicit correction. Stale version,
mismatched `before`, unbound overwrites and unknown structure remain rejected.
Initial values and earlier accepted proposals remain in their existing history;
the revised field still needs summary agreement and a new final review.
Final review may add workflow prose without changing the semantic version. A
pre-approval displayed file remains eligible: the reader ignores only exact
trusted same-version final-review/history prose at the exact case-root source
field positions and normalizes pending versus approved only for the displayed
review_status field. The renderer supplies transient owner/field line bindings;
business text with identical wording remains editable. Ambiguous control/business
alignment returns to clarification. It never imports those fields as decisions. Altered or
unknown metadata, business structure and conflicting semantics remain rejected;
the immutable initial baseline and current accepted decisions stay authoritative.

Chat can supply `removed_case_ids` and `deletion_decisions`, mapping each missing
ID to `{action: exclude|deactivate|restore, actual_reply: ...}`. Only IDs in the
initial display are eligible; absent unshown IDs never become deletion proposals.
Clear decisions are reused from the batch. Ambiguous deletion uses the existing
grill, with three options; record `deletion_action` in its actual answer. Summary
agreement plus explicit continuation then applies that answer. Do not supply an unagreed action only at apply.
Excluded cases stay recorded as `feedback_disposition: excluded_this_round` and
are absent from the regenerated review view. Deactivation retains complete content
and history with `maintenance_action: deactivate`; restore retains the current
accepted content. None of these actions deletes full catalog content.

Changes remain proposals during grill. `apply_feedback` applies one agreed
summary, saves feedback history, preserves the initial baseline, updates common
data and affected case versions, archives prior final approvals and marks affected
cases pending review. Provisional answers retain their product-check condition
in feedback rule history. Deferred cases remain unapplied. Shared clarification
and feedback maintain `active_rule_decisions` separately from historical answers.
The latest agreed answer for the same stable rule_id (otherwise question_id)
supersedes only that identity's active predecessor. Distinct identities on the
same field remain independent. A chat change may explicitly include `rule_id`
when the actual reply resolves that identified rule; field equality alone never
establishes supersession. Decisions without identities are preserved individually
and conservatively. Any active deferred rule blocks the case;
otherwise any active provisional rule keeps it provisional. Only with all active
conditions resolved can it become formal. An unscoped legacy condition remains
pending clarification rather than being cleared by an unrelated field answer.
Explicit product-change reconciliation resolves the identified product rule in
that proposal only, preserving unrelated rules and historical conditions.
Generated feedback question IDs bind the initial source scope and full proposal,
not a per-session counter. Automatically enriched existing doubts bind their
original source/question fingerprint, retained as `feedback_origin` for repeat
rounds. Distinct source doubts at the same list position remain independent.
Recording an answer alone changes no candidate state; exact-summary agreement
and application are required. Existing decisions and conditions remain history.
An affected existing
coverage mapping uses `{check_id, case_ids, expected_summary,
verification_summary, status}`; associations are retained, summaries regenerated
from complete linked cases, data references refreshed and status set to
`pending_review` with its old record in history. This describes design coverage,
never execution success or full manual-point coverage.

Results contain `batch`, both views, actual `changes`, `review_notes` and a
`review_session` for the existing final-review gate. Write these only to a NEW
authorized candidate directory. Candidate content is the common semantic source;
formal derived files are not an update target. Review/merge/execution remain
distinct. Formal ui-test readers, synchronization and business execution await
their separate integration and approval.

## Review repair boundary

Before applying feedback, combine explicit proposals and current answer-derived writes. Unequal writes to the same path or overlapping parent/child paths require focused clarification; equal values deduplicate. A refused application preserves recorded answers and candidate content. New discoveries use append_questions on the same MD. Retain coverage from the prior phase as stale, reread sources and record_coverage before the new summary.

## Named scalar data returns

The combined object/value line retains two original field bindings. A single-field
edit is anchored by the unchanged counterpart; changing both requires a uniquely
identifiable display separator. ASCII colons within configuration references are
part of the value. Additional full-width colons with no unique boundary return
to focused chat interpretation; never guess which original field changed.
All repeated projections must agree, including unchanged occurrences. Each
proposal still enters the existing summary and exact-version review workflow.

Pre-TCO exports with separate object/value leaves are read using their exact
pre-TCO projection over the retained baseline. This fallback is separate from the
older audit-row layout. Preserve returned files and old candidates; no bulk
migration is needed. Unchanged returns create no business differences.

An explicitly empty string in the original data value field is a valid negative
input and may be proposed through feedback. Object names and other business prose
still require nonempty text. Typed scalar replacement keeps the existing explicit
interpretation boundary rather than guessing numeric or boolean types from text.

## Common-operation and typed-data returns

Pass the actual complete source_catalog to prepare_feedback, apply_feedback and review_feedback for partial copies; native prepare_xmind_feedback and --source-catalog use the same binding. Persisted apply/review payloads accept source_catalog. Parent version/digest remain initial_copy_baseline authority; never replace them with visible subset membership.

Shared Markdown definition or linked-data edits expose shared_scope_impact and the complete affected_case_ids, excluding actual exceptions. Unshown owners are listed explicitly and application stops until a newly authorized expanded review contains the complete impact. Never mutate hidden parent records or apply only the visible occurrence while claiming a shared definition change. A local chat edit remains explicitly case-scoped. Changed operation/data bindings need fresh applicability review; independent valid items continue.

Scalar feedback retains exact source types: strings remain strings, booleans use True/False, integers reject fractional text, floats must be finite. Malformed/ambiguous values require clarification. Every shared source ordinal is retained while the action is edited. Old emitted layouts use original semantics; conflicts with later accepted changes remain pending.

Recovered files retain candidate identity, answers, questions, source/data bindings, original baseline and Agent-note/local-link lifecycle. These local interface checks do not establish actual client or business acceptance.

### Complete data-consumer impact

Shared data edits use actual consumers across every step group and current reference binding in the exact complete parent, independently of each common operation's exclusions. A hidden exception may still consume the same data in its own test. Partial copies without an exact parent keep dependent data edits pending; unchanged returns and independent local edits retain their existing behavior. Preparation reports data impact using a data-prefixed scope identity; application recomputes ownership, including older prepared proposals, and rejects unshown consumers until an authorized expanded review includes them. No parent snapshot becomes candidate authority.
