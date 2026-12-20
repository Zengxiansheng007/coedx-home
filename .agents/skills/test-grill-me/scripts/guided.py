"""Stage-scoped, source-grounded questions. Business interpretation belongs to the Skill."""
from copy import deepcopy
from stage_records import ask, save, question_label


BULK = frozenset({'全部采用', '采用剩余'})
ADOPT = BULK | {'采用'}
UNKNOWN = frozenset({'不知道', '不清楚', '不确定'})
AWAIT_PRODUCT = frozenset({'待确认', '待产品确认', '后续问产品'})


def remaining(question):
    return [p for p in question.get('parts', ['结论']) if p not in question.get('decisions', {})]


def apply_reply(question, raw, *, parts=None, disposition='正式', source='对话',
                purpose='', product_check=''):
    """Record only the explicit aspects of an attributed answer."""
    pending = remaining(question)
    words = raw.strip().rstrip('。')
    if not words or not source.strip() or words == '未回复' or (not parts and words in ADOPT):
        raise ValueError('请提供真实答复及来源')
    if words in UNKNOWN:
        disposition = '待处置'
    elif words in AWAIT_PRODUCT:
        disposition = '待产品确认'
    elif words == '搁置':
        disposition = '搁置'
    if disposition not in ('正式', '暂定', '搁置', '待产品确认', '待处置'):
        raise ValueError('请明确答复的用途')
    if disposition == '暂定' and not (purpose.strip() and product_check.strip()):
        raise ValueError('暂定需要明确获准用途和产品核对条件')
    if parts is None and disposition in ('待处置', '待产品确认', '搁置'):
        parts = dict.fromkeys(pending, raw)
    if parts is None and len(pending) == 1:
        parts = {pending[0]: raw}
    if not isinstance(parts, dict) or not parts or not set(parts) <= set(pending) or not all(v.strip() for v in parts.values()):
        raise ValueError('请定位原题中本次实际答复的部分')
    status = dict(disposition=disposition, purpose=purpose, product_check=product_check)
    if disposition != '待处置':
        for part, value in parts.items():
            question.setdefault('decisions', {})[part] = dict(value=value, **status)
    question.setdefault('history', []).append(dict(raw=raw, parts=dict(parts), source=source, **status))
    question['active_recommendation'] = _verification(question) if remaining(question) else ''
    if 'body' in question:
        details = '，'.join(f'{k}为{v}' for k, v in parts.items())
        question['body'] += f'\n\n{source}【{disposition}】{details}。{purpose} {product_check}'.rstrip()
        if remaining(question):
            question['body'] += '\n\n**原题追问**　' + render(question)
    question['reply'] = '\n'.join(item['raw'] for item in question['history'])


def _verification(question):
    return '请向产品核实' + '、'.join(remaining(question)) + '后再补充。'


def render(question):
    """A follow-up can never silently reuse a recommendation for an answered aspect."""
    if question.get('conflict'):
        return question['conflict'] + '。请明确采用哪项及替代范围。'
    pending = '、'.join(remaining(question))
    if question.get('history') and not question.get('recheck'):
        unknown = question['history'][-1]['disposition'] == '待处置'
        return (f'{pending}如何处置？' if unknown else f'请补充{pending}。') + (
            '\n\n选项 A 补充规则，B 后续问产品，也可自定义。'
            f'\n\n**推荐答案**　{_verification(question)}'
            '\n\n**理由与取舍**　避免预设业务规则，但相关预期需要等待。'
            f'\n\n**假设例子**　可答“{pending}后续问产品”，独立部分继续。'
            f'\n\n**依据**　{question["basis"].rstrip("。，")}，原题仍有未决条件。')
    options = '，'.join(f'{k} {v}' for k, v in question['options'].items())
    reason = question.get('recheck', '')
    return (f"{reason}{question['prompt']}\n\n选项 {options}，也可自定义。"
            f"\n\n**推荐答案**　{question['recommendation']}"
            f"\n\n**理由**　{question['reason']}\n\n**取舍**　{question['tradeoff']}"
            f"\n\n**假设例子**　{question['example']}\n\n**依据**　{question['basis']}")


def _local(location, field):
    c = location['candidate']
    return {q['id']: q for q in location['record'].get(field, [])
            if q['scope'] == c['scope'] and q['version'] == c['version']}


def audit(location, required=(), dependencies=None):
    """Compare against independently reread sources. Propagate blockers only downstream."""
    qs = _local(location, 'questions')
    topics = _local(location, 'topics')
    needs = {k: list(t.get('requires', [])) for k, t in topics.items()}
    holds = _local(location, 'legacy_holds')
    for key in holds:
        needs.setdefault(key, [])
    for key, parents in (dependencies or {}).items():
        needs.setdefault(key, []).extend(parents)
    required = dict.fromkeys([*required, *needs, *(p for parents in needs.values() for p in parents)])
    report = dict(formal=[], provisional=[], deferred=[], product=[], pending={}, blocked={},
                  unasked=[k for k in required if k not in topics])
    unresolved = set(needs)
    while unresolved:
        ready = [k for k in needs if k in unresolved and unresolved.isdisjoint(needs[k])]
        if not ready:
            raise ValueError('依赖存在循环，请先核实前提')
        for key in ready:
            unresolved.remove(key)
            blocked = [p for p in needs[key] if p not in report['formal']]
            if key in holds:
                report['blocked'][key] = [holds[key]['message']]
            elif blocked:
                report['blocked'][key] = blocked
            elif key in topics:
                q = qs.get(key, topics[key])
                states = {d['disposition'] for d in q.get('decisions', {}).values()}
                if remaining(q):
                    report['pending'][key] = remaining(q)
                for decision, bucket in [('待产品确认', 'product'), ('搁置', 'deferred'), ('暂定', 'provisional')]:
                    if decision in states:
                        report[bucket].append(key)
                if states == {'正式'} and not remaining(q):
                    report['formal'].append(key)
    report['complete'] = bool(required) and set(required) == set(report['formal'])
    return report


def _present(location):
    base = location.get('intro', location['dialogue'])
    report = audit(location)
    questions = _local(location, 'questions')
    shown = sorted(report['pending'], key=lambda key: questions[key]['number'])
    conflicts = [key for key in shown if questions[key].get('conflict')]
    shown = conflicts or shown
    messages = [base]
    messages.extend(h['message'] for h in _local(location, 'legacy_holds').values())
    for key in shown:
        q = questions[key]
        messages.append(f"{question_label(q)}　{render(q)}")
    return dict(location, intro=base, dialogue='\n\n'.join(messages), shown=shown, review=report, conflicts=conflicts)


def resume(location, *, _checked=False):
    """Use a fresh locate result after re-entry. Never display before a checked save."""
    if location['status'] != 'ready':
        return location
    if not _checked and any(
            q.get('reply') != '\n'.join(h['raw'] for h in q.get('history', []))
            for q in _local(location, 'questions').values() if 'prompt' in q):
        from reply_merge import merge
        return merge(location)
    questions = _local(location, 'questions')
    topics = _local(location, 'topics')
    new = [dict(topics[k], body=render(topics[k]), active_recommendation=topics[k]['recommendation']) for k in audit(location)['pending'] if k not in questions]
    if new:
        location = ask(location, new)
    if location['record'].get('changes'):
        from stage_records import locate
        refreshed = locate(location['root'], [location['candidate']])
        if refreshed.get('revision') != location['revision']:
            raise ValueError('变更记录已更新，请重新接续')
        location = dict(location, intro=refreshed['dialogue'])
    return _present(location)


def start(location, topics, *, _changed=False):
    if location['status'] != 'ready':
        return location
    updated = deepcopy(location)
    c = updated['candidate']
    for spec in deepcopy(topics):
        if {'body', 'decisions', 'reply', 'history', 'number'} & spec.keys():
            raise ValueError('请勿预填个人答复或既有记录')
        if 'verify' in spec:
            spec['recommendation'] = spec['verify']
        if not all(isinstance(spec.get(k), str) and spec[k].strip() for k in (
                'id', 'prompt', 'recommendation', 'reason', 'tradeoff', 'example', 'basis')):
            raise ValueError('请提供完整问题与建议，依据不足时改为核实办法')
        opts = spec.get('options')
        if not isinstance(opts, dict) or len(opts) < 2 or not all(v.strip() for v in opts.values()):
            raise ValueError('请提供可供选择的答案')
        if spec['recommendation'].strip() in opts:
            raise ValueError('请写完整推荐答案')
        parts = spec.get('parts', ['结论'])
        if (not isinstance(parts, list) or not parts or not all(p.strip() for p in parts)
                or len(set(parts)) != len(parts)):
            raise ValueError('请明确各部分的范围')
        item = dict(spec, scope=c['scope'], version=c['version'])
        old = _local(updated, 'topics').get(spec['id'])
        if old and old != item:
            raise ValueError('原题依据或建议发生变化，请先核对影响')
        if not old:
            if spec['id'] in _local(updated, 'questions'):
                raise ValueError('原编号已占用')
            updated['record'].setdefault('topics', []).append(item)
    audit(updated)
    return resume(save(updated) if _changed or updated != location else location)


def answer(location, qid, raw, **kwargs):
    if qid not in location.get('shown', []) or qid not in audit(location)['pending']:
        raise ValueError('请核对本轮展示的题目和前提')
    from reply_merge import merge
    return merge(location, [dict(id=qid, raw=raw, source=kwargs.pop('source', '对话'), **kwargs)])
