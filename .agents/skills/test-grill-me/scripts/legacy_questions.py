"""Restore only the caller-attributed scope. Read excerpts in their evidenced order."""
import re
from pathlib import Path

import manual_entry
from reply_merge import merge
from stage_records import MANUAL


def _excerpt(root, ref, quote):
    path = (Path(root) / ref['file']).resolve()
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    index = ref['line']
    if (not 1 <= index <= len(lines) or not quote.strip()
            or quote not in lines[index-1]):
        raise ValueError(f'{path.name} 第 {index} 行与原话不符')
    return lines[index-1], f'{ref["file"]}#L{index}'


def _collect(loc, rows):
    topics, replies = [], []
    c = loc['candidate']
    _, stop = _excerpt(loc['root'], c['stop'], c['resume'])
    for row in rows:
        topic = row['topic']
        old = row['number']
        line, source = _excerpt(loc['root'], row, topic['prompt'])
        if old < 1 or not re.search(rf'(?:第\s*{old}\s*题|Q\s*{old}(?!\d))',
                                    line.partition(topic['prompt'])[0], re.I):
            raise ValueError(f'{source} 请核对题号和原题')
        legacy = dict(number=old, source=source, resume=c['resume'], stop=stop)
        topics.append(dict(topic, legacy=legacy, basis=f"{topic['basis']}，原题见 {source}"))
        for item in row['answers']:
            raw = item['raw']
            reply_line, ref = _excerpt(loc['root'], item, raw)
            if not re.search(r'(?<!\w)' + re.escape(raw) + r'(?!\w)', reply_line):
                raise ValueError(f'{ref} 请核对完整原话')
            if raw.strip() != '未回复':
                replies.append(dict(id=topic['id'], raw=raw, source=ref,
                    **{k: item[k] for k in ('parts', 'correct', 'disposition', 'purpose', 'product_check') if k in item}))
    if len({q['id'] for q in topics}) != len(topics) or len({q['legacy']['source'] for q in topics}) != len(topics):
        raise ValueError('请核对重复的原题或归属')
    return topics, replies


def restore(loc, rows):
    c = loc['candidate']
    try:
        if not c.get('draft') or not c['resume'].strip():
            raise ValueError('需要核实当前稿件及停点')
        topics, replies = _collect(loc, rows)
        intent = 'execution-review' if c['owner'] == MANUAL else 'business-rules'
        turn = manual_entry.enter(loc['root'], [c], intent, pending=loc.get('pending', ''), topics=topics)
        if turn['status'] != 'ready':
            return turn
        prior = {(q['id'], h['source'], h['raw']) for q in turn['record']['questions']
                 if q['scope'] == c['scope'] and q['version'] == c['version']
                 for h in q.get('history', [])}
        new = [r for r in replies if (r['id'], r['source'], r['raw']) not in prior]
        return merge(turn, new) if new else turn
    except (ValueError, OSError, KeyError) as error:
        return dict(loc, status='blocked',
                    dialogue=f"暂停{c['scope']}，请从{c['resume']}核对历史来源。{error}")


def reply(turns, number, raw, *, system='', prompt='', **details):
    """Use all plausible presentations. Never prefer unanswered questions or newer files."""
    if system not in ('', 'old', 'current') or type(number) is not int or number < 1:
        raise ValueError('请核对所指题号')
    matches = {}
    for turn in turns:
        if turn['status'] != 'ready':
            return dict(turn, pending=raw)
        c = turn['candidate']
        for q in turn['record']['questions']:
            if q['scope'] != c['scope'] or q['version'] != c['version']:
                continue
            if prompt and prompt != q.get('prompt'):
                continue
            numbers = {'old': q.get('legacy', {}).get('number'), 'current': q['number']}
            if number not in ([numbers[system]] if system else numbers.values()):
                continue
            text = q.get('prompt') or q['body']
            label = f"{c['task']} · {c['owner']} 阶段 {c['stage']} · {q['scope']} · {q['version']} · 第 {q['number']} 题 {text}"
            matches[(turn['path'], q['number'])] = (turn, q['id'], label)
    if len(matches) != 1:
        options = [m[2] for m in matches.values()]
        return dict(status='ambiguous' if matches else 'blocked', pending=raw,
                    dialogue='请确认补答所指的任务和原题。' + ''.join('\n- ' + s for s in options))
    turn, key, _ = next(iter(matches.values()))
    return merge(turn, [dict(id=key, raw=raw, source='按题号补答', **details)])
