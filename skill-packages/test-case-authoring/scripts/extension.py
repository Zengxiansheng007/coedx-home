"""Deterministic P1/P2/P3 design completeness; business interpretation is the skill's job."""
import argparse
import copy
import json
from pathlib import Path
import sys

from authoring import _credential_guard, _digest
from p0_evidence import check_extension
from scoped_review import build_scoped_review, GROUPS, _render


def _coverage(batch, *, source_catalog=None):  # coverage 与其他投影沿用调用方准确完整父源。
    from restoration import preflight  # Coverage counts only restorable cases; whole P0 entry qualification remains unchanged.
    checked = preflight(batch, source_catalog=source_catalog)  # 保留缺失、漂移和局部失败的同一还原规则。
    blocked = {b['case_id']: b['reason'] for b in checked['blockers']}
    batch = checked['complete_batch']
    design = batch['extension_design']
    cases = {c['id']: c for c in batch['cases']}
    entries = design['coverage']
    rows = {e['check_id']: e for e in entries}
    checks = [c for p in design['manual_points'] for c in p['checks']]
    point_ids = [p['id'] for p in design['manual_points']]
    if len(set(point_ids)) != len(point_ids):
        raise ValueError('Unique manual point identities required')
    ids = [c['id'] for c in checks]
    if not ids or len(set(ids)) != len(ids) or len(rows) != len(entries) or set(rows) != set(ids):
        raise ValueError('Every unique manual check needs exactly one coverage record')
    results, points, boundaries = [], [], {}
    for point in design['manual_points']:
        if not point.get('id') or not point.get('basis') or not point.get('checks'):
            raise ValueError('Manual point identity, source basis and checks required')
        statuses = []
        for check in point['checks']:
            if not check.get('description') or not check.get('aspects') or len(set(check['aspects'])) != len(check['aspects']):
                raise ValueError('Concrete check and unique required aspects needed')
            row = rows[check['id']]
            links = row.get('links', [])
            covered, summaries, pending_sources = set(), [], []
            for link in links:
                if link['case_id'] in blocked:
                    pending_sources.append(blocked[link['case_id']])  # A blocked case cannot count as completed coverage.
                    continue
                if link['case_id'] not in cases or not link.get('aspects') or not set(link['aspects']) <= set(check['aspects']):
                    raise ValueError('Coverage needs known complete cases and check aspects')
                case = cases[link['case_id']]
                covered.update(link['aspects'])
                summaries.append({'case_id': case['id'], 'module_path': case['module_path'],
                    'expected': [c['text'] for g in GROUPS for s in case.get(g, []) for c in s['expected']],
                    'verification': [c['text'] for g in GROUPS for s in case.get(g, []) for c in s['verification']]})
            missing = sorted(set(check['aspects']) - covered)
            decision = row.get('decision', {})
            if decision:
                if decision.get('route') not in ('deferred', 'excluded') or not decision.get('actual_reply', '').strip() or not decision.get('basis'):
                    raise ValueError('Explicit user disposition and basis required')
                if links:
                    raise ValueError('Disposition cannot hide linked coverage; split the check')
                status = decision['route']
            else:
                status = 'complete' if not missing else 'partial' if covered else 'gap'
            if missing and not decision and not row.get('pending') and not pending_sources:
                raise ValueError('Missing aspects need a concrete pending explanation')
            if check.get('boundary_group') and links:
                if 'input' not in check or check['input'] is None or len(links) != 1:
                    raise ValueError('Each boundary input needs one independently numbered case')
                key = (check['boundary_group'], links[0]['case_id'])
                if key in boundaries and boundaries[key] != check['input']:
                    raise ValueError('Different boundary inputs cannot share one case')
                boundaries[key] = check['input']
            results.append({'point_id': point['id'], 'check_id': check['id'], 'description': check['description'],
                            'status': status, 'cases': summaries, 'missing': missing,
                            'pending': '; '.join(pending_sources) or row.get('pending'), 'decision': copy.deepcopy(decision)})
            statuses.append(status)
        aggregate = statuses[0] if len(set(statuses)) == 1 else 'partial'
        points.append({'point_id': point['id'], 'basis': point['basis'], 'status': aggregate})
    return {'content_version': batch['content_version'], 'nature': 'design_coverage_not_execution',
            'checks': results, 'points': points,
            'ai_suggestions': copy.deepcopy(design['ai_suggestions']),
            'uncovered_combinations': copy.deepcopy(design['uncovered_combinations'])}


def render_extension(batch, case_id=None, *, case_ids=None, source_catalog=None):  # Preserve original provenance for genuine partial copies.
    """Regenerate scoped review and coverage from the current clarified batch version."""
    _credential_guard(batch)
    result = _render(batch, reference_batch=source_catalog)  # Exact parent, never current candidate substituted as catalog.
    coverage = _coverage(batch, source_catalog=source_catalog)  # 正文与覆盖采用同一当前来源证据。
    lines = ['# Design coverage (not execution)', 'Version: ' + batch['content_version']]
    for point in coverage['points']:
        lines.append(f"- {point['point_id']}: {point['status']}; basis: {point['basis']}")
    for row in coverage['checks']:
        lines.append(f"- {row['check_id']} {row['description']}: {row['status']}; missing: {', '.join(row['missing'])}; pending: {row['pending'] or 'none'}")
        for case in row['cases']:
            lines.append(f"  - {case['case_id']} ({' / '.join(case['module_path'])}); expected: {'; '.join(case['expected'])}; verification: {'; '.join(case['verification'])}")
        if row['decision']:
            lines.append('  - User disposition: ' + json.dumps(row['decision'], ensure_ascii=False))
    lines.extend(['## AI suggestions (separate from mandatory human baseline)',
                  *['- ' + json.dumps(s, ensure_ascii=False) for s in coverage['ai_suggestions']],
                  '## Uncovered combinations', *['- ' + x for x in coverage['uncovered_combinations']],
                  '## UI gaps and user write/explore decisions',
                  *['- ' + json.dumps(g, ensure_ascii=False) for g in batch['extension_design']['ui_gaps']]])
    result.update(coverage=coverage, coverage_notes='\n'.join(lines) + '\n')
    if case_id is not None and case_ids is not None:  # Avoid two competing selection inputs.
        raise ValueError('Choose one chat selection input')  # Never guess which request wins.
    from presentation import render_chat  # One selection contract for every authoring stage.
    chat = render_chat(batch, [case_id] if case_id is not None else case_ids, source_catalog=source_catalog)  # Same exact parent at both delivery seams.
    result.pop('human_view', None)  # Default delivery is the complete scoped XMind copy.
    if 'human_view' in chat:  # Only a real selection exposes chat text.
        result['human_view'] = chat['human_view']  # Same candidate and complete reference context.
    return result


def build_extension(catalog, baseline, reports, entry_request, design, mode='production'):
    """Recheck P0 entry, then build one shared P1/P2/P3 candidate/review batch."""
    from priority_history import query_priorities
    selected = [c["id"] for c in design["candidates"] if c["priority"] == "P1"]
    if selected and (mode == "production" or "p1_return" in entry_request):
        if "p1_return" not in entry_request:
            raise ValueError("P1 requires the point return and manual start")
        from p1_return import check_entry
        check_entry(entry_request, selected)
    history = query_priorities(design['candidates'], entry_request)
    return _build_extension(catalog, baseline, reports, entry_request, design, mode=mode, history=history)


def _build_extension(catalog, baseline, reports, entry_request, design, *, mode, history):
    """Keep live intake separate from deterministic reconstruction of the Q&A journal."""
    _credential_guard(design)
    _credential_guard(history)
    entry = check_extension(catalog, baseline, reports, entry_request, mode=mode,
                            candidate_priorities={case['priority'] for case in design['candidates']})
    if history:
        entry['history'] = history
    if not entry['can_extend']:
        raise ValueError('P0 entry blocked; resolve report, manual-start or gap decisions first')
    design = copy.deepcopy(design)
    if not design.get('manual_points'):
        raise ValueError('Mandatory human baseline required')
    candidates = design['candidates']
    dependencies = entry_request.get('p1_dependencies')
    if dependencies is not None:
        if {case['id'] for case in candidates} != set(dependencies):
            raise ValueError('Candidate scope differs from the user-started P1 dependency scope')
        for case in candidates:
            module = dependencies[case['id']]['module_path']
            if case.get('priority') != 'P1' or case['module_path'][:len(module)] != module:
                raise ValueError('Module-scoped entry applies only to the selected P1 cases')
    candidate_ids = {c['id'] for c in candidates}
    for gap in design['ui_gaps']:
        decision = gap.get('decision', {})
        if not gap.get('description') or not gap.get('basis') or not gap.get('recommendation') or not gap.get('case_ids') or not set(gap['case_ids']) <= candidate_ids:
            raise ValueError('Concrete UI gap, affected cases, source and recommendation required')
        if decision.get('route') != 'write_first' or not decision.get('actual_reply', '').strip():
            raise ValueError('User must choose write-first; explore-first waits for supplied exploration')
    for suggestion in design['ai_suggestions']:
        decision = suggestion.get('decision', {})
        if not all(suggestion.get(k) for k in ('id', 'proposal', 'basis', 'risk', 'uncovered_scope')):
            raise ValueError('AI combinations need basis, risk and uncovered scope')
        if decision.get('route') not in ('include', 'defer', 'exclude') or not decision.get('actual_reply', '').strip():
            raise ValueError('Extra combinations require an explicit user choice')
        if decision['route'] == 'include' and (not suggestion.get('case_ids') or not set(suggestion['case_ids']) <= candidate_ids):
            raise ValueError('Included suggestions need independent complete cases')
        if decision['route'] != 'include' and suggestion.get('case_ids'):
            raise ValueError('Unselected suggestions cannot become candidate cases')
    for case in candidates:
        if case.get('priority') not in ('P1', 'P2', 'P3') or not case.get('priority_basis') or not all(case.get('priority_factors', {}).get(k) for k in ('importance', 'risk', 'frequency')):
            raise ValueError('Priority proposal needs importance, risk and frequency')
        if not all(case.get('context', {}).get(k) for k in ('role', 'initial_state')) or not case.get('data_preparation') or not case.get('steps'):
            raise ValueError('Role, initial state, preparation and operations required')
        for group in GROUPS:
            for step in case.get(group, []):
                if not step.get('operation') or not step.get('expected') or not step.get('verification'):
                    raise ValueError('Independent complete expected and observable verification required')
                if any(not claim.get('text', '').strip() or not claim.get('source')
                       for field in ('expected', 'verification') for claim in step[field]):
                    raise ValueError('Nonempty source-traced business claims required')
        case.update(rule_status='unconfirmed', review_status='pending', merge_status='not_merged', execution_status='not_run')
        for field in ('final_review', 'supplied_content_confirmation', 'rule_decisions'):
            case.pop(field, None)
    grades = 'P1/P2/P3' if any(case['priority'] == 'P3' for case in candidates) else 'P1/P2'
    selections = design.get('selection') or [{'case_id': c['id'], 'action': 'add', 'reason': grades + ' design expansion'} for c in candidates]
    result = build_scoped_review(catalog, design['batch_id'], selections, candidates=candidates,
                                 candidate_data=design['candidate_data'],
                                 review_layout=design.get('review_layout'))  # 保存的旧阶段继续使用其原始布局。
    batch = result['batch']
    from step_reuse import select_reuse  # Selection follows complete source-design validation.
    reused, definitions = select_reuse(catalog, candidates, design['candidate_data'])
    by_id = {case['id']: case for case in reused}
    if definitions:  # Preserve old complete-candidate representation when reuse is absent.
        for case in batch['cases']:
            if case['id'] in by_id:
                if 'reuse_target_digest' in by_id[case['id']]:
                    case['reuse_target_digest'] = by_id[case['id']]['reuse_target_digest']
                for group in GROUPS:
                    if group in by_id[case['id']]:
                        case[group] = by_id[case['id']][group]
                case.pop('reuse_assessments', None)
        batch['step_definitions'] = definitions
        batch['initial_copy_baseline']['step_definitions'] = copy.deepcopy(definitions)
    data = {d['id']: d for d in batch['data']}
    for item in data.values():
        if not all(item.get(k) for k in ('object_ref', 'validity', 'reuse_policy', 'invalidation_action')):
            raise ValueError('Explicit business data conditions required')
    batch['extension_design'] = {k: v for k, v in design.items() if k not in ('candidates', 'candidate_data')}
    batch['extension_entry'] = entry
    for index, case in enumerate(batch['cases']):
        if case['id'] not in candidate_ids:
            continue
        if 'review_segment' in case:
            from review_segments import bind_case
            bind_case(case, case['review_segment'], catalog, batch['data'])
        case['data_version'] = batch['data_version']
        case['semantic_version'] = _digest({k: v for k, v in case.items() if k not in ('semantic_version', 'data_version')})
        if dependencies is None and case['id'] not in entry_request['manual_start'].get('priorities', {}):
            batch['questions'].append({'case_id': case['id'], 'field': 'priority',
                'reason': f'Confirm {grades} priority proposal using importance, risk and frequency',
                'suggested_target_paths': [['cases', index, 'priority'], ['cases', index, 'priority_basis']]})
    batch['initial_copy_baseline']['cases'] = copy.deepcopy(batch['cases'])
    batch['initial_copy_baseline']['copy_version'] = _digest({
        key: batch['initial_copy_baseline'][key] for key in ('cases', 'data', 'selection', *(['step_definitions'] if 'step_definitions' in batch else []))})
    batch['content_version'] = _digest({k: v for k, v in batch.items() if k != 'content_version'})
    rendered = render_extension(batch, source_catalog=catalog)  # 初次生成已有准确父源，同时核对活动 P0 引用。
    rendered.update(changes=result['changes'], review_notes=result['review_notes'])
    rendered['review_notes'] += rendered['coverage_notes']
    return rendered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, help='Envelope: catalog, baseline, reports, entry_request, design')
    parser.add_argument('--mode', choices=['production', 'simulation'], default='production')
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    try:
        envelope = json.loads(Path(args.input).read_text(encoding='utf-8-sig'))
        result = build_extension(**envelope, mode=args.mode)
        output = Path(args.output_dir)
        output.mkdir(parents=True, exist_ok=False)
        from module_handoff import write_artifacts  # Persist the same module documents across sibling batches.
        write_artifacts(result, output, source_catalog=envelope['catalog'], reader_stage='draft')  # Reuse the actual current P0 input.
        for filename, key in [('coverage.json', 'coverage'), ('changes.json', 'changes')]:
            (output / filename).write_text(json.dumps(result[key], ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        for filename, key in [('xmind.md', 'xmind_markdown'), ('review-notes.md', 'review_notes')]:
            (output / filename).write_text(result[key], encoding='utf-8')
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        print('Expansion rejected: inspect P0 gate, human coverage, decisions and business completeness.', file=sys.stderr)
        return 1
    print('P1/P2/P3 scope and design coverage written; pending grill and final review, not executed or merged.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
