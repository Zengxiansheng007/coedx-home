"""Bridge TCA public transitions to the shared task/stage record."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import stage_records as stages
import clarification as flow


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _selected(record, c):
    return [q for q in record['questions'] if q.get('case_question') and
            (q['scope'], q['version']) == (c['scope'], c['version'])]


def open_stage(location, *, creating=False, seen=(), replies=()):
    if location.get('status') != 'ready' or location['candidate']['owner'] != stages.CASE:
        raise ValueError('请明确用例任务及批次')
    c = location['candidate']
    current = stages.locate(location['root'], [c])
    if current['status'] != 'ready' or current['path'] != location['path']:
        raise ValueError(current['dialogue'])
    key = (current['path'], c['scope'], c['version'])
    if key in seen:
        raise ValueError('阶段引用循环')
    record = current['record']
    sessions = [s for s in record.get('case_sessions', [])
                if (s['scope'], s['version']) == key[1:]]
    if creating:
        if sessions:
            raise ValueError('当前批次已有问答，请接续原记录')
        session = dict(scope=c['scope'], version=c['version'], materials=current['materials'],
                       source=str(c['source']), draft=str(c.get('draft', '')), events=[], notes=[])
        record.setdefault('case_sessions', []).append(session)
        return current, session, []
    if len(sessions) != 1:
        raise ValueError('请核对阶段、批次和版本')
    session = sessions[0]
    if (session['materials'] != current['materials'] or session['source'] != str(c['source'])
            or session['draft'] != str(c.get('draft', ''))):
        raise ValueError('来源或候选与原记录不同')
    expected = session.pop('binding')
    # A handwritten addition is admissible only through the normal respond gate.
    # Check the stored copy against events first; a changed event must not masquerade as a reply.
    stored = json.loads(Path(current['path']).with_suffix('.json').read_bytes())
    original = _selected(stored, c)
    if digest([session, original]) != expected:
        raise ValueError('程序事件与原答复存在差异，请核对来源')
    incoming = {r['question_id']: r['actual_reply'] for r in replies}
    for before, item in zip(original, _selected(record, c), strict=True):
        if before['reply'] != item['reply']:
            raw = incoming.get(item['id'])
            if not raw or item['reply'] != (before['reply'] + '\n' + raw).strip():
                raise ValueError('请先核对原题手填答复和本轮原话')
            item['reply'] = before['reply']
    if digest([session, _selected(record, c)]) != expected:
        raise ValueError('程序事件与原答复存在差异，请先核对原题和来源')
    events = []
    if 'upstream' in session:
        ref = session['upstream']
        _, _, events = open_stage(dict(ref, status='ready', root=current['root']), seen=seen + (key,))
        if digest(events) != ref['digest']:
            raise ValueError('上游决定已变更，请核对影响')
    return current, session, events + session['events']


def check_batch(current, batch):
    draft = current['candidate'].get('draft')
    if draft and json.loads((Path(current['root']) / draft).read_text(encoding='utf-8-sig')) != batch:
        raise ValueError('候选内容与问答版本不符')


def enter_stage(location, previous):
    import qa_record as qa
    current, session, _ = open_stage(location, creating=True)
    source, _, events = open_stage(previous)
    c, prior = current['candidate'], source['candidate']
    if (source['root'] != current['root'] or c['task'] != prior['task']
            or c['scope'] != prior['scope'] or current['path'] == source['path']):
        raise ValueError('跨阶段请引用同一任务和批次的原记录')
    restored = qa.resume_record(previous)
    if restored['conflicts']:
        raise ValueError('请先核对原候选和来源冲突')
    check_batch(current, restored['state']['batch'])
    session['upstream'] = dict(candidate=prior, path=source['path'], digest=digest(events))
    session['notes'].append(f"沿用[{prior['scope']} · {prior['version']} · {stages.STAGES[stages.CASE][prior['stage']-1]}](<{source['path']}>)的决定及未决范围。")
    return publish(current, session, None, restored['state'])


def _prompt(question):
    single = deepcopy(question)
    single['depends_on'] = []
    single['stale'] = True
    if isinstance(single.get('evidence'), list):
        single['evidence'] = '、'.join(str(value) for value in single['evidence'])
    return flow._presentation(dict(questions=[single]))['chat'].replace(single['id'] + '：', '', 1)


def chat(location, state):
    # Only questions actually opened here have a file-local number.
    current, _, _ = open_stage(location)
    numbers = {q['id']: q['number'] for q in _selected(current['record'], current['candidate'])}
    from impact import summary
    links = summary(current['record'], current['candidate'])
    return (links + '\n\n' if links else '') + '\n\n'.join(f"第 {numbers[q['id']]} 题　{_prompt(q)}"
                       for q in state['round_questions'] if q['id'] in numbers)


def publish(current, session, event, state):
    import qa_record as qa
    c, record = current['candidate'], current['record']
    if event:
        session['events'].append(event)
        action = event['action']
        payload = event.get('payload')
        if action in ('record_note', 'record_context', 'record_coverage', 'start_feedback'):
            if not (action == 'record_context' and 'recovery' in payload):
                session['notes'].append(event['display'].split('\n' + state['chat'])[0] if action == 'start_feedback' and state['chat'] else event['display'])
        elif action == 'record_actions':
            for request in payload:
                label = '合并' if request['kind'] == 'merge_instruction' else '执行'
                scope = '、'.join(request['case_ids'])
                session['notes'].append(f"{label}请求（仅记录）　{scope}　{request['content_version']}\n\n原话：{request['actual_reply']}")
        elif isinstance(payload, dict) and payload.get('actual_reply'):
            anchor = '<a id="' + event['record_anchor'] + '"></a>' if event.get('record_anchor') else ''
            session['notes'].append(anchor + '本轮意见：' + payload['actual_reply'])
        local = {q['id']: q for q in _selected(record, c)}
        replies = {r['question_id']: r for r in payload} if action == 'respond' else {}
        for q in state['questions']:
            qid = q['id']
            if qid not in local and (qid in replies or (qid in state['round_ids'] and
                    action in ('start', 'start_extension', 'start_feedback', 'append_questions', 'respond'))):
                item = dict(id=qid, number=len(record['questions']) + 1, case_question=True,
                            reply='', scope=c['scope'], version=c['version'], body='',
                            materials=current['materials'], material_source=session['source'],
                            material_draft=session['draft'])
                record['questions'].append(item)
                local[qid] = item
            if qid not in local:
                continue
            item = local[qid]
            if qid in state['round_ids'] or not item['body']:
                prompt = _prompt(q)
                if prompt not in item['body']:
                    item['body'] = (item['body'] + '\n\n' + prompt).strip()
            if qid in replies:
                r = replies[qid]
                anchor = r['qa_ref'].split('#')[-1]
                item['body'] += f'\n\n<a id="{anchor}"></a>来源：{r["source_ref"]}，归纳：{r["interpretation"]}'
                item['reply'] = (item['reply'] + '\n' + r['actual_reply']).strip()
    session['binding'] = digest([session, _selected(record, c)])
    stages.save(current)
    return qa.read_record(current)
