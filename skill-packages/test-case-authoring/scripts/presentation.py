"""Resolve typed case references without rewriting business literals."""
def case_name(batch, identity):
    cases = {c['id']: c for c in (batch.get('initial_copy_baseline') or {}).get('cases', [])}  # Include prior reference names.
    cases.update({c['id']: c for c in batch['cases']})  # Current title wins after rename.
    return cases.get(identity, {}).get('title', '关联用例（名称待核对）')  # Unknown references need clarification.


def render_chat(batch, case_ids=None, *, source_catalog=None):  # Exact original parent is separate from current display selection.
    """Project only an explicitly requested 1–9 complete cases, without writes."""
    from authoring import _credential_guard  # Same privacy boundary as other views.
    from scoped_review import _render  # Reuse complete business groups and data rules.
    _credential_guard(batch)  # Protect returned text too.
    result = {'content_version': batch['content_version'], 'case_ids': []}  # Bind the actual source version.
    if case_ids is None:  # Batch delivery remains XMind by default.
        return result  # Never infer a request to display all cases.
    if not isinstance(case_ids, (list, tuple)) or not 1 <= len(case_ids) <= 9:  # Bound the actual selection.
        raise ValueError('Request 1–9 distinct cases for chat')  # No truncation or automatic paging.
    if any(not isinstance(cid, str) for cid in case_ids) or len(set(case_ids)) != len(case_ids):  # Reject ambiguous requests.
        raise ValueError('Request distinct stable case identities')  # Business identity resolution happens before this seam.
    cases = {case['id']: case for case in batch['cases']}  # Keep the complete source for references.
    if any(cid not in cases for cid in case_ids):  # Reject stale or unknown selection.
        raise ValueError('Unknown case requested for chat')  # Never silently skip requested content.
    selection = {row['case_id']: row for row in batch.get('selection', [])}  # Preserve historical authoring defaults without mutating the candidate.
    notes = [dict(selection.get(cid, {'case_id': cid, 'reason': '候选评审'})) for cid in cases]  # Complete membership stays intact.
    for note in notes:
        note.setdefault('action', 'add')  # Existing authoring selections omit the maintenance action.
    preparations = batch.get('source_preparations', {}).get('definitions', [])
    needs_evidence = any(item.get('kind') == 'evidence' for item in preparations)
    if needs_evidence or any(cases[cid].get('review_segment') for cid in case_ids):
        from single_case import get_case
        sections = []
        for cid in case_ids:
            packet = get_case(batch, batch['content_version'], cid, source_catalog=source_catalog)
            display = dict(batch, cases=[packet['case']], data=list(packet['data'].values()), selection=notes,
                           questions=batch.get('questions', []), approved_validation_scope=batch.get('approved_validation_scope', []))
            view = _render(display, flat=True, reference_batch=source_catalog or batch,
                           _skip_preflight=True, _independent_case=packet,
                           module_review=True)
            sections.append(view['human_view'] + '\n' + packet['evidence_policy'])
        result.update(case_ids=list(case_ids), human_view='\n\n'.join(sections))
        return result
    view = _render(dict(batch, selection=notes), reference_batch=source_catalog, _display_case_ids=case_ids,
                   module_review=True,
                   _expand_whole_steps=len(case_ids) == 1)  # Assess current membership once with the exact original parent.
    result.update(case_ids=list(case_ids), human_view=view['human_view'])  # Shared definitions appear once per module.
    return result  # No human-view file or secondary business source.
