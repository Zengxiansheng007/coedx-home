"""Read-only recording interpretation to candidate batch and two derived views.

The agent supplies business interpretation; this module never evaluates source code.
"""
import copy
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _cell(text):
    return str(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('|', '&#124;').replace('\r', '').replace('\n', '<br>')


def _credential_guard(value):
    """Fail closed on recognizable inline credentials, without echoing values.

    This is a second guard after the skill's mandatory input privacy review,
    not a classifier for every possible secret or personal identifier.
    """
    if isinstance(value, dict):
        for key, child in value.items():
            if key == 'credential_ref':
                if not isinstance(child, str) or not re.fullmatch(r'credential://[A-Za-z0-9_./-]+', child):
                    raise ValueError('Invalid credential reference')
            elif re.search(r'password|passwd|secret|token|authorization|cookie|api[_-]?key', key, re.I):
                raise ValueError('Inline credential field; use credential_ref')
            else:
                _credential_guard(child)
    elif isinstance(value, list):
        for child in value:
            _credential_guard(child)
    elif isinstance(value, str):
        patterns = [r'Bearer\s+[^\s\x22\x27]+', r'-----BEGIN .*PRIVATE KEY',
                    r'(?:password|passwd|secret|token|authorization|cookie|api[_-]?key)[\x22\x27]?\s*[:=]\s*[\x22\x27][^\x22\x27]+',
                    r'(?:password|passwd|密码)[^;]{0,300}?\.(?:fill|type)\(\s*[\x22\x27](?!credential://)[^\x22\x27]+',
                    r'https?://[^\s/]+:[^\s/]+@',
                    r'[?&](?:token|password|secret|api_key)=[^&\s\x22\x27]+']
        if any(re.search(pattern, value, re.I) for pattern in patterns):
            raise ValueError('Inline credential detected; supply a sanitized reference-only input')


def _validate(draft, sources, input_kind='recording'):
    for key in ('batch_id', 'case_id', 'title'):
        if not isinstance(draft.get(key), str) or not draft[key].strip():
            raise ValueError('Missing identity or title')
    if len(draft.get('module_path', [])) != 5 or not all(isinstance(x, str) and x.strip() for x in draft['module_path']):
        raise ValueError('Expected team/product/system/module/function path')
    if not draft.get('steps'):
        raise ValueError('Recording needs at least one business step')
    def check_source(item):
        source, span = item.get('source'), item.get('lines')
        if source == 'inference':
            return
        if source not in sources or not isinstance(span, list) or len(span) != 2 or any(type(x) is not int for x in span):
            raise ValueError('Invalid source range')
        if not 1 <= span[0] <= span[1] <= len(sources[source].splitlines()):
            raise ValueError('Invalid source range')
    def walk(value):  # 仅在已声明的来源对象集合内核来源，不进入实际业务 value。
        if isinstance(value, dict):
            if 'source' in value:
                check_source(value)
                value['basis'] = {'recording': 'recording_observation', 'handwritten': 'material_statement', 'prd': 'material_statement', 'inference': 'ai_inference'}[value['source']]
            # 声明 claim 只核自身来源，未知业务子条件不继承来源类型。
        elif isinstance(value, list):
            for child in value:
                walk(child)
    for claims in draft.get('context', {}).values():
        walk(claims)  # context 的声明 claim 必须有真实来源范围。
    for item in draft.get('data', []):
        check_source(item)  # data 根的来源仍严格检查。
        item['basis'] = {'recording': 'recording_observation', 'handwritten': 'material_statement', 'prd': 'material_statement', 'inference': 'ai_inference'}[item['source']]
    for group in ('steps', 'common_preconditions', 'special_preconditions', 'special_postconditions', 'common_postconditions'):
        for step in draft.get(group, []):
            check_source(step)  # 步骤根与声明 claim 的坏范围仍拒绝。
            step['basis'] = {'recording': 'recording_observation', 'handwritten': 'material_statement', 'prd': 'material_statement', 'inference': 'ai_inference'}[step['source']]
            for field in ('expected', 'verification', 'technical_handoff'):
                walk(step.get(field, []))  # 不把未知扩展条件中的同名键当来源。
    walk(draft.get('technical_handoff', []))  # 技术交接本身的声明来源继续核对。
    covered = set()
    for item in draft.get(input_kind + '_coverage', []):
        check_source(dict(item, source=input_kind))
        if not item.get('reason'):
            raise ValueError('Coverage requires a reason')
        covered.update(range(item['lines'][0], item['lines'][1] + 1))
    if any(i not in covered for i, line in enumerate(sources[input_kind].splitlines(), 1) if line.strip()):
        raise ValueError('Input has unaccounted lines')
    ids = [d['id'] for d in draft['data']]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate data identity')
    for item in draft['data']:
        check_source(item)
        if ('value' in item) == ('credential_ref' in item):
            raise ValueError('Data requires exactly one value or credential_ref')
    for claims in draft['context'].values():
        for claim in claims:
            check_source(claim)
    for group in ('steps', 'common_preconditions', 'special_preconditions', 'special_postconditions', 'common_postconditions'):
        for step in draft.get(group, []):
            check_source(step)
            if not step.get('operation'):
                raise ValueError('Missing business operation')
            if any(ref not in ids for ref in step['data_refs']):
                raise ValueError('Unknown data reference')
            for field in ('expected', 'verification'):
                for claim in step[field]:
                    check_source(claim)


def _view_one(batch):
    case = batch['cases'][0]
    data = {item['id']: item for item in batch['data']}
    version = batch['content_version']
    human = [f"# {case['title']}", f"版本：{version}",  # Identity belongs to the candidate, not its heading.
             '模块：' + ' / '.join(case['module_path']),
             '优先级：' + case['priority'] + '；依据：' + case['priority_basis'],
             f"规则：{case['rule_status']}；评审：{case['review_status']}；合并：{case['merge_status']}；执行：{case['execution_status']}"]
    tree = [f'# 候选批次 {batch["id"]}', f'- 版本：{version}']
    indent = ''
    for part in case['module_path']:
        tree.append(indent + '- ' + _cell(part))
        indent += '  '
    case_heading = indent + f'- {case["id"]} { _cell(case["title"])} [{case["priority"]}；{case["rule_status"]}；{case["review_status"]}；{case["merge_status"]}；{case["execution_status"]}]'
    context_nodes = []
    for decision in case.get('active_rule_decisions', case.get('rule_decisions', [])):
        reply = decision['reply']
        if reply['decision'] == 'provisional':
            note = '暂定，待产品核实：' + reply['product_check']
        elif reply['decision'] == 'deferred':
            note = '搁置依据：' + reply['actual_reply']
        else:
            continue
        human.append(_cell(note))
        context_nodes.append(indent + '  - ' + _cell(note))
    for field, label in [('role', '角色'), ('initial_state', '初始状态')]:
        text = '；'.join(c['text'] for c in case['context'].get(field, [])) or '待澄清'
        human.append(label + '：' + _cell(text))
        context_nodes.append(indent + '  - ' + label + '：' + _cell(text))
    for group, label in [('common_preconditions', '公共前置操作'), ('steps', '测试步骤')]:
        if group == 'steps':
            tree.append(case_heading)
            tree.extend(context_nodes)
            indent += '  '
        tree.append(indent + '- ' + label)
        human.append(label + '：')
        if not case[group]:
            note = case.get('common_preconditions_note', {}).get('text', '输入未提供，待核对')
            tree.append(indent + '  - ' + _cell(note))
            human.append(_cell(note))
            continue
        human.extend(['| 序号 | 操作 | 参数/数据 | 预期结果 |', '| --- | --- | --- | --- |'])
        for i, step in enumerate(case[group], 1):
            values = []
            for ref in step['data_refs']:
                item = data[ref]
                value = f"{ref}：{item.get('credential_ref', item.get('value', '待澄清'))}"
                for key, label in [('object_ref', '业务对象'), ('validity', '有效性'), ('reuse_policy', '复用策略'), ('invalidation_action', '失效处理')]:
                    if key in item:
                        value += f"；{label}：{item[key]}"
                values.append(value)
            expected = [c['text'] for c in step['expected']] or ['待澄清']
            verification = [c['text'] for c in step['verification']] or ['待澄清']
            outcome = '预期：' + '；'.join(expected) + '；验证点：' + '；'.join(verification)
            human.append(f"| {i} | {_cell(step['operation'])} | {_cell('；'.join(values) or '无')} | {_cell(outcome)} |")
            tree.extend([indent + f"  - 步骤 {i}：{_cell(step['operation'])}", indent + '    - 参数/数据'])
            tree.extend(indent + '      - ' + _cell(v) for v in (values or ['无']))
            tree.append(indent + '    - 预期')
            tree.extend(indent + '      - ' + _cell(v) for v in expected)
            tree.append(indent + '      - 验证点：' + _cell('；'.join(verification)))
    pending = [q for q in batch['questions'] if not q.get('history') or q.get('stale')]
    if pending:
        human.append('待澄清：')
        tree.append('- 待澄清')
        for q in pending:
            human.append('- ' + _cell(q['field']) + '：' + q['reason'])
            tree.append('  - ' + _cell(q['field']) + '：' + q['reason'])
    return '\n'.join(human) + '\n', '\n'.join(tree) + '\n'


def _views(batch):
    from scoped_review import _render  # Use the same semantic tree for all batch entry points.
    selected = {s['case_id']: s for s in batch['selection']}  # Clarification may add independent candidates.
    display = dict(batch, selection=[dict(selected.get(c['id'], {'case_id': c['id'], 'reason': '候选评审'}), action=selected.get(c['id'], {}).get('action', 'add')) for c in batch['cases']])
    rendered = _render(display)  # One semantic projection also fixes legacy human output.
    return rendered['human_view'], rendered['xmind_markdown']  # Keep the pure API without separate rule semantics.


def render_batch(batch):
    """Render same-version candidates without changing their content."""
    if batch.get('kind') == 'scoped_review_copy':
        from scoped_review import render_review_batch
        return render_review_batch(batch)
    human, tree = _views(batch)
    return {'artifact_status': 'planned', 'batch': copy.deepcopy(batch), 'human_view': human, 'xmind_markdown': tree}


def build_batch(recording, interpretation, prd=None):
    """Convert an agent interpretation; return batch, human_view, xmind_markdown.

    Inputs are in-memory UTF-8 text and a JSON-compatible interpretation. No writes,
    subprocesses, browser, network calls or execution of recording code occur here.
    """
    return _build_batch(recording, interpretation, prd, 'recording')


def build_handwritten_batch(handwritten, interpretation, prd=None):
    """Adapt a complete hand-authored P0 into the same candidate/review model."""
    return _build_batch(handwritten, interpretation, prd, 'handwritten')


def _build_batch(text, interpretation, prd, input_kind):
    draft = copy.deepcopy(interpretation)
    _credential_guard([text, draft, prd])
    sources = {input_kind: text}
    if prd is not None:
        sources['prd'] = prd
    _validate(draft, sources, input_kind)
    case = {'id': draft['case_id'], 'title': draft['title'], 'priority': 'P0',
            'module_path': draft['module_path'], 'priority_basis': '核心业务路径候选，待用户评审',
            'maintenance_action': 'add', 'review_status': 'pending', 'rule_status': 'unconfirmed',
            'merge_status': 'not_merged', 'execution_status': 'not_run',
            'context': draft['context'], 'steps': draft['steps'],
            'common_preconditions': draft.get('common_preconditions', [])}
    for key in ('common_postconditions', 'common_postconditions_note', 'special_preconditions', 'special_postconditions'):  # Optional source obligations survive generation without inventing absence.
        if key in draft:
            case[key] = draft[key]
    if 'common_preconditions_note' in draft:
        case['common_preconditions_note'] = draft['common_preconditions_note']
    if 'technical_handoff' in draft:  # Retain execution constraints outside business steps and data.
        case['technical_handoff'] = draft['technical_handoff']  # The earlier privacy/source walk also covers these claims.
    questions = []
    for field in ('role', 'initial_state'):
        if not case['context'].get(field):
            questions.append({'field': field, 'reason': '缺少依据，待澄清', 'case_id': case['id']})
    for i, step in enumerate(case['steps']):
        if not step['expected'] or not step['verification']:
            questions.append({'field': f'steps/{i}', 'reason': '预期或验证点缺失，待澄清', 'case_id': case['id']})
    def inspect(claims, field):
        if len({c['text'] for c in claims}) > 1:
            questions.append({'field': field, 'reason': '资料或观察不一致，待用户裁决', 'case_id': case['id'], 'evidence': claims})
        if any(c['source'] == 'inference' for c in claims):
            questions.append({'field': field, 'reason': 'AI 推断，待用户确认', 'case_id': case['id'], 'evidence': claims})
    for field, claims in case['context'].items():
        inspect(claims, field)
    for group in ('steps', 'common_preconditions', 'special_preconditions', 'special_postconditions', 'common_postconditions'):
        for i, step in enumerate(case.get(group, [])):
            step.setdefault('id', f'{case["id"]}/{group}/{i + 1}')
            for field in ('expected', 'verification'):
                inspect(step[field], f'{group}/{i}/{field}')
    for item in draft['data']:
        missing = [key for key in ('object_ref', 'validity', 'reuse_policy', 'invalidation_action') if key not in item]
        if missing:
            questions.append({'field': 'data/' + item['id'], 'reason': '业务数据条件缺失，待澄清', 'missing': missing, 'case_id': case['id']})
        if item['source'] == 'inference':
            questions.append({'field': 'data/' + item['id'], 'reason': 'AI 数据建议，待用户确认', 'case_id': case['id']})
    batch = {'schema_version': 1, 'id': draft['batch_id'], 'stage': 'P0',
             'sources': [{'id': key, 'kind': key, 'sha256': hashlib.sha256(text.encode()).hexdigest()} for key, text in sources.items()],
             'initial_copy_baseline': None, 'selection': [{'case_id': case['id'], 'reason': '核心业务路径'}],
             'approved_validation_scope': [], 'cases': [case], 'data': draft['data'], 'questions': questions}
    batch[input_kind + '_coverage'] = draft[input_kind + '_coverage']
    batch['data_version'] = _digest(batch['data'])
    case['semantic_version'] = _digest(case)
    case['data_version'] = batch['data_version']
    if draft.get('initial_variants'):
        from priority_history import query_priorities
        history = query_priorities(draft['initial_variants'], draft)
        if history:
            batch['initial_history'] = history
        from review_segments import bind_segments
        assessments = {}
        data = {item['id']: item for item in batch['data']}
        for variant in draft['initial_variants']:
            if variant.get('priority') not in ('P1', 'P2', 'P3') or not variant.get('priority_basis') or variant.get('initial_variants'):
                raise ValueError('Initial variants require a separately sourced P1/P2/P3 and priority basis')
            variant_batch = _build_batch(text, variant, prd, input_kind)['batch']
            child = variant_batch['cases'][0]
            child.update(priority=variant['priority'], priority_basis=variant['priority_basis'])
            child['semantic_version'] = _digest({k: v for k, v in child.items() if k not in ('semantic_version', 'data_version')})
            batch['cases'].append(child)
            batch['selection'].append(dict(case_id=child['id'], reason='首次混合交稿'))
            if child['id'] in history:
                batch['selection'][-1]['priority'] = child['priority']
            batch['questions'].extend(variant_batch['questions'])
            for item in variant_batch['data']:
                if item['id'] in data and item != data[item['id']]:
                    raise ValueError('Conflicting initial variant data identity')
                data[item['id']] = item
            if 'review_segment' in variant:
                assessments[child['id']] = variant['review_segment']
        batch['data'] = list(data.values())
        batch['data_version'] = _digest(batch['data'])
        for owner in batch['cases']:
            owner['data_version'] = batch['data_version']
        batch = bind_segments(batch, assessments)
    else:
        batch['content_version'] = _digest(batch)
    human, tree = _views(batch)
    _credential_guard([batch, human, tree])
    return {'artifact_status': 'planned', 'batch': batch, 'human_view': human, 'xmind_markdown': tree}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--recording')
    inputs.add_argument('--handwritten')
    parser.add_argument('--interpretation', required=True)
    parser.add_argument('--prd')
    parser.add_argument('--output-dir', required=True, help='New directory only')
    args = parser.parse_args()
    try:
        text = Path(args.recording or args.handwritten).read_text(encoding='utf-8-sig')
        interpretation = json.loads(Path(args.interpretation).read_text(encoding='utf-8-sig'))
        prd = Path(args.prd).read_text(encoding='utf-8-sig') if args.prd else None
        converter = build_batch if args.recording else build_handwritten_batch
        result = converter(text, interpretation, prd)
        output = Path(args.output_dir)
        output.mkdir(parents=True, exist_ok=False)
        from module_handoff import write_artifacts  # Persist the same module documents across sibling batches.
        write_artifacts(result, output, reader_stage='full')  # The shared writer owns candidate bytes and companion links.
        (output / 'xmind.md').write_text(result['xmind_markdown'], encoding='utf-8')
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        print('Candidate conversion rejected: check input contract, credential references and new output directory.', file=sys.stderr)
        return 1
    print('Candidate views written; pending review, not executed or merged.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
