"""Reconcile only the displayed stage and version, before presenting newly eligible questions."""
import json
from pathlib import Path
import re

import guided
from stage_records import locate, save


def _words(item):
    if not item.get('source', '').strip() or not item.get('raw', '').strip():
        raise ValueError('请先核实答复来源及原话')
    return item['raw'].strip().rstrip('。')


def _choice(item, options, recommendation):
    words = _words(item)
    if words in guided.ADOPT:
        return recommendation
    match = re.fullmatch(r'(?:选择?|选项)?\s*([A-Za-z])', words)
    if match:
        return options.get(match[1].upper())
    return words


def _handwritten(current, questions):
    before = json.loads(Path(current['path']).with_suffix('.json').read_bytes())
    original = {q['number']: q['reply'] for q in before['questions']}
    result = []
    for key, q in questions.items():
        old = original[q['number']]
        if not q.get('case_question'):
            old = '\n'.join(h['raw'] for h in q.get('history', []))
        raw = q['reply']
        if raw != old:
            if not raw.strip():
                raise ValueError('答复被清空，请核对原题')
            result.append(dict(id=key, raw=raw.removeprefix(old + '\n').strip(), source='手填'))
    return result


def _affected(keys, requires):
    affected = set(keys)
    while True:
        additional = {key for key, needs in requires.items() if affected.intersection(needs)} - affected
        if not additional:
            return affected
        affected.update(additional)


def _inputs(hand, replies, bulk, shown, requires):
    # A changed premise makes the old presentation of its descendants inapplicable.
    entries = [*hand, *replies]
    if bulk:
        if bulk not in guided.BULK:
            raise ValueError('请明确本轮采用范围')
        explicit = _affected((e['id'] for e in entries), requires)
        entries.extend(dict(id=key, raw=bulk, source='对话') for key in shown if key not in explicit)
    return entries


def _verification(value):
    return bool(re.search('核实|核对|问产品|产品确认后|待产品确认', value))


def _choice_data(item, q):
    pending = guided.remaining(q)
    previous = q.get('history', [])
    correction = item.get('correct') is True
    if q.get('conflict') and not correction:
        raise ValueError('请明确是否替代原答复')
    if correction or not pending:
        pending = list(item.get('parts') or q.get('parts', ['结论']))
    followup = bool(previous and guided.remaining(q) and not correction and not q.get('recheck'))
    recommendation = q.get('active_recommendation') or q['recommendation']
    options = {'B': '后续问产品'} if followup else q['options']
    value = _choice(item, options, recommendation)
    if not value or (followup and _words(item) == 'A'):
        raise ValueError('请核对原题所示选项并补充具体规则')
    kwargs = {k: item[k] for k in ('parts', 'disposition', 'purpose', 'product_check') if k in item}
    if _words(item) in guided.ADOPT:
        kwargs['parts'] = dict.fromkeys(pending, value)
        if q.get('verify') or followup or _verification(value):
            kwargs['disposition'] = '待处置'
    elif len(pending) == 1:
        kwargs.setdefault('parts', {pending[0]: value})
    if value in options.values() and _verification(value):
        kwargs['disposition'] = '待处置'
    if value in guided.AWAIT_PRODUCT:
        kwargs['disposition'] = '待产品确认'
    if value.startswith('搁置'):
        kwargs['disposition'] = '搁置'
    return kwargs, recommendation


def _record(q, item):
    kwargs, recommendation = _choice_data(item, q)
    decisions = q.setdefault('decisions', {})
    overlap = [key for key in kwargs.get('parts', {}) if key in decisions]
    old = {k: decisions.pop(k) for k in overlap}
    correction = item.get('correct') is True
    if old and not correction and any(old[k]['value'] != kwargs['parts'][k] for k in overlap):
        q['conflict'] = '、'.join(f"{k}原为{old[k]['value']}，另答{kwargs['parts'][k]}" for k in overlap)
        kwargs['disposition'] = '待处置'
    if correction:
        q.pop('conflict', None)
        q['body'] += '\n\n明确改口，仅替代' + '、'.join(kwargs.get('parts', {}))
    q.pop('recheck', None)
    guided.apply_reply(q, item['raw'], source=item['source'], **kwargs)
    q['history'][-1].update(scope=q['scope'], version=q['version'], number=q['number'],
                             recommendation=recommendation,
                             replaces=list(kwargs.get('parts', {})) if correction else [])


def _reopen_dependents(questions, requires, premise):
    for key in _affected([premise], requires) - {premise}:
        q = questions.get(key)
        if q and q.get('decisions'):
            q['decisions'].clear()
            q['waiting_for_recheck'] = f'前提「{premise}」已变更，原答复保留，需重新核对。'


def _check(location, current, shown):
    if location['path'] != current['path']:
        raise ValueError('请先核对展示阶段')
    before = guided._local(location, 'questions')
    now = guided._local(current, 'questions')
    scope = current['candidate']['scope']
    def versions(turn):
        return {q['version'] for q in turn['record']['questions'] if q['scope'] == scope}
    if shown and versions(current) != versions(location):
        raise ValueError('存在新的展示版本，请明确本轮采用的范围')
    for key in shown:
        if key not in before or key not in now or dict(before[key], reply='') != dict(now[key], reply=''):
            raise ValueError('原建议已变化，请先核对展示版本')


def merge(location, replies=(), *, bulk=''):
    """Use the returned presentation for bulk. Raw locate results support handfill recovery."""
    if location['status'] != 'ready':
        return location
    current = locate(location['root'], [location['candidate']])
    if current['status'] != 'ready':
        return current
    questions = guided._local(current, 'questions')
    hand = _handwritten(current, questions) if questions else []
    shown = location.get('shown', [])
    if bulk and 'shown' not in location:
        raise ValueError('请先核对本轮展示版本')
    _check(location, current, [*shown, *(r['id'] for r in replies)])
    topics = guided._local(current, 'topics')
    case_ids = {key for key, q in questions.items() if q.get('case_question')}
    if case_ids:
        requested = set(shown if bulk else ()) | {r['id'] for r in (*hand, *replies)}
        if requested.intersection(case_ids) and requested.intersection(topics):
            raise ValueError('请分别核对用例答复与影响裁决，保留原话后分开接续')
        if not requested.intersection(topics):
            return _case(current, questions, hand, replies, bulk, shown)
    requires = {k: q.get('requires', []) for k, q in topics.items()}
    entries = _inputs(hand, replies, bulk, shown, requires)
    for item in entries:
        key = item['id']
        report = guided.audit(current)
        if key not in questions or key not in topics or key in report['blocked']:
            raise ValueError('请先核对题号和前提')
        if _words(item) in guided.BULK and key not in report['pending']:
            raise ValueError('请先核对本轮展示版本')
        previous = questions[key].get('decisions', {}).copy()
        _record(questions[key], item)
        if previous and previous != questions[key]['decisions']:
            _reopen_dependents(questions, requires, key)
    # Invalidate the whole chain, but record a follow-up only once its
    # prerequisites allow the same question to be shown in this turn.
    if entries:
        for key in guided.audit(current)['pending']:
            q = questions.get(key)
            if q and q.get('waiting_for_recheck'):
                q['recheck'] = q.pop('waiting_for_recheck')
                q['active_recommendation'] = q['recommendation']
                q['body'] += '\n\n**原题追问**　' + guided.render(q)
    result = guided.resume(save(current) if entries else current, _checked=True)
    if 'approved' in location:
        result['approved'] = location['approved']
    return result


def _case(current, questions, hand, replies, bulk, shown):
    import qa_record as qa
    if hand:
        state = qa.read_before_replies(current, [
            dict(question_id=r['id'], actual_reply=r['raw']) for r in hand])
    else:
        state = qa.read_record(current)
    active = {q['id']: q for q in state['questions']}
    entries = _inputs(hand, replies, bulk, shown, {k: q['depends_on'] for k, q in active.items()})
    payload = {}
    for item in entries:
        key = item['id']
        q = active[key]
        previous = payload.get(key) or (q['history'][-1] if q['history'] and not q.get('stale') else None)
        adopt = _words(item) in guided.ADOPT
        if previous and previous.get('conflict') and item.get('correct') is not True:
            raise ValueError('请明确冲突项的替代范围')
        if key not in state['round_ids'] and not previous:
            raise ValueError('请核对展示版本和前提')
        if adopt and (key not in state['round_ids'] or previous):
            raise ValueError('请先核对实际展示的建议')
        if q.get('remaining_parts'):
            raise ValueError('请按原题分别确认未答条件')
        options = {chr(65+i): v for i, v in enumerate(q['options'])}
        if previous and previous['decision'] == 'unknown' and not previous.get('conflict'):
            # The professional follow-up has different options from the original question.
            previous = None
            options = {'B': '搁置'}
        value = _choice(item, options, q['recommendation'])
        if not value:
            raise ValueError('请核对本轮选项')
        decision = 'formal'
        if (adopt and q.get('verify')) or _verification(value) or value in guided.UNKNOWN:
            decision = 'unknown'
        if value == '搁置' or value in guided.AWAIT_PRODUCT:
            decision = 'deferred'
        answer = dict(question_id=key, actual_reply=item['raw'], source_ref=item['source'],
                      decision=decision, interpretation=value, scope=questions[key]['scope'],
                      version=questions[key]['version'], recommendation=q['recommendation'])
        if item.get('correct') is True:
            answer['replaces'] = [key]
        elif previous and previous['interpretation'] != value:
            answer.update(decision='unknown', conflict=True, alternatives=[dict(
                raw=r['actual_reply'], source=r['source_ref'], value=r['interpretation'])
                for r in (previous, answer)])
            answer['interpretation'] = '答复冲突，请明确选择。' + '；'.join(
                f"{r['source']}答{r['raw']}（{r['value']}）" for r in answer['alternatives'])
            if key in payload:
                answer['actual_reply'] = previous['actual_reply']
                answer['source_ref'] = previous['source_ref']
        payload[key] = answer
    if payload:
        state = qa.advance_record(current, 'respond', list(payload.values()))
        current = locate(current['root'], [current['candidate']])
    conflicts = {q['id']: q['history'][-1]['interpretation'] for q in state['round_questions']
                 if q['history'] and q['history'][-1].get('conflict')}
    questions = guided._local(current, 'questions')
    dialogue = '\n'.join(f"第 {questions[k]['number']} 题　{v}" for k, v in conflicts.items()) or state['chat']
    return dict(current, shown=list(conflicts) or state['round_ids'], conflicts=list(conflicts),
                review=state, dialogue=current['dialogue'] + '\n' + dialogue)
