"""Render the two offline review views from normalized JSBridge evidence."""
import argparse
import base64
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from string import Template
import sys
from tempfile import NamedTemporaryFile


LABELS = {
    'passed': '通过', 'failed': '失败', 'pending_confirmation': '待确认',
    'pending_evidence': '待取证', 'not_executed': '未执行',
}
ISSUES = {'failed', 'pending_confirmation', 'pending_evidence'}
COLUMNS = ('编号', '用例', '结果与分析', '证据')
SECRET_FIELDS = {'authorization', 'proxyauthorization', 'cookie', 'setcookie',
                 'password', 'accesstoken', 'refreshtoken', 'idtoken', 'token',
                 'apikey', 'clientsecret', 'secret', 'privatekey'}
TEMPLATE = Path(__file__).resolve().parents[1] / 'assets/report.html'


def required_text(record, key):
    value = record[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{key} 必须为非空文本')
    return value


def select(case):
    attempts = {}
    used_times = set()
    for attempt in case['attempts']:
        identifier = required_text(attempt, 'id')
        started = datetime.fromisoformat(attempt['started_at'].replace('Z', '+00:00'))
        sequence = attempt.get('sequence', 0)
        if started.utcoffset() is None or type(sequence) is not int or sequence < 0:
            raise ValueError(f'{identifier} 须有带时区的时间和有效顺序')
        order = (started, sequence)
        if identifier in attempts or order in used_times:
            raise ValueError(f'{identifier} 标识或运行先后有歧义')
        if attempt['status'] not in LABELS or attempt['status'] == 'not_executed':
            raise ValueError(f'{identifier} 的执行状态无效')
        attempts[identifier] = (order, attempt)
        used_times.add(order)
    if not attempts:
        return 'not_executed', None, None
    order, latest = max(attempts.values())
    status = latest['status']
    if 'carry_forward' not in latest:
        return status, latest, None
    decision = latest['carry_forward']
    previous_order, previous = attempts[decision['id']]
    reason = required_text(decision, 'reason')
    if status != 'pending_evidence' or previous_order >= order or previous['status'] not in {'passed', 'failed'}:
        raise ValueError(f'{latest["id"]} 的沿用依据无效')
    return previous['status'], latest, (previous, reason)


def redact(value):
    if isinstance(value, dict):
        return {
            key: '已脱敏' if re.sub(r'[^a-z0-9]', '', key.lower()) in SECRET_FIELDS else redact(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def json_html(value):
    return '<pre>' + escape(json.dumps(redact(value), ensure_ascii=False, indent=2, allow_nan=False)) + '</pre>'


def fold(label, content):
    return f'<details><summary>{label}</summary>{content}</details>'


def call_html(call):
    label = escape(required_text(call, 'label'))
    state = call['state']
    if state == 'observed':
        return f'<p><strong>{label}</strong></p>' + json_html(call['input'])
    if state not in {'missing', 'not_executed'} or 'input' in call:
        raise ValueError(f'调用状态无效 {label}')
    status = '未执行' if state == 'not_executed' else '入参未留存'
    return f'<p><strong>{label} · {status}</strong><br>{escape(required_text(call, "note"))}</p>'


def image_html(image, base):
    path = base / image['path']
    data = path.read_bytes()
    digest = sha256(data).hexdigest()
    if digest != image['sha256']:
        raise ValueError(f'截图散列不一致 {path.name}')
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        mime = 'png'
    elif data.startswith(b'\xff\xd8\xff'):
        mime = 'jpeg'
    elif data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        mime = 'webp'
    else:
        raise ValueError(f'截图格式不支持 {path.name}')
    label = escape(required_text(image, 'label'))
    encoded = base64.b64encode(data).decode('ascii')
    return (f'<button type="button" data-screenshot="{digest}" title="点击放大">'
            f'<img src="data:image/{mime};base64,{encoded}" alt="{label}" loading="lazy">{label}</button>')


def make_row(case, base):
    identifier = escape(required_text(case, 'id'))
    title = escape(required_text(case, 'title'))
    expected = escape(required_text(case, 'expected'))
    status, latest, carry = select(case)
    category = LABELS[status]
    if latest:
        run = escape(latest['id'])
        calls = latest['calls']
        inputs = ''.join(call_html(c) for c in calls) or '<p>本次无可展示的调用记录。</p>'
        screenshots = ''.join(image_html(item, base) for item in latest['screenshots'])
        missing = ''.join(f'<li>{escape(item)}</li>' for item in latest.get('missing', ()))
        missing = f'<ul>{missing}</ul>' if missing else ''
        extra = ''.join(fold(label, json_html(latest[key]) if key in latest else '<p>本次未留存。</p>')
                        for key, label in (('returned', '返回结果'), ('callback', '回调与接收证据'), ('steps', '用例步骤')))
        evidence = (f'<div class="attempt" data-run="{run}"><p class="run">最新执行 · {run} · '
                    f'{escape(latest["started_at"])}</p><div class="pictures">{screenshots}</div>'
                    f'{fold("入参", inputs)}{extra}{fold("缺失证据", missing) if missing else ""}</div>')
        actual = escape(required_text(latest, 'actual'))
        category = required_text(latest, 'category') if status in ISSUES else category
        if carry:
            previous, reason = carry
            category = required_text(previous, 'category') if status in ISSUES else category
            actual += f'<br>本次待取证。沿用上次已确认结论（{escape(previous["id"])}）。{escape(reason)}'
    else:
        actual = '无实际执行记录。'
        inputs = '<p>未执行。</p>'
        if 'template' in case:
            inputs += '<p>原用例模板（未执行）</p>' + json_html(case['template'])
        evidence = '<p>暂无执行证据。</p>'
    result = f'<span class="status status-{status}">结果　{LABELS[status]}</span>'
    analysis = f'{result}<p><strong>预期</strong>　{expected}<br><strong>实际</strong>　{actual}</p>'
    row = (f'<tr id="{identifier}" data-state="{status}"><th scope="row">{identifier}</th>'
           f'<td data-label="用例"><strong>{title}</strong>{inputs}</td>'
           f'<td data-label="结果与分析">{analysis}</td><td data-label="证据">{evidence}</td></tr>')
    return status, category, row


def render(template, document, groups, *, issues_only):
    title = escape(required_text(document, 'title')) + (' · 失败及待确认报告' if issues_only else ' · 总报告')
    context = ' · '.join(escape(required_text(document, field)) for field in ('platform', 'version', 'window'))
    statuses = [status for status in LABELS if not issues_only or status in ISSUES]
    tallies = Counter()
    sections, directory = [], []
    columns = ''.join(f'<th scope="col">{column}</th>' for column in COLUMNS)
    for status in statuses:
        for category, rows in groups[status].items():
            tallies[status] += len(rows)
            anchor = f'category-{len(sections) + 1}'
            label = LABELS[status] if category == LABELS[status] else f'{LABELS[status]} · {escape(category)}'
            label += f'（{len(rows)} 条）'
            directory.append(f'<li><a href="#{anchor}">{label}</a></li>')
            sections.append(f'<section id="{anchor}"><h2>{label}</h2><div class="table-wrap">'
                            f'<table><thead><tr>{columns}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></section>')
    tally = ' · '.join([f'共 {sum(tallies.values())} 条', *(f'{LABELS[s]} {tallies[s]}' for s in statuses)])
    return template.substitute(title=title, context=context, tally=tally,
                               directory=''.join(directory) or '<li>本范围无符合条件的用例。</li>',
                               sections=''.join(sections))


def write(path, content):
    with NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
    try:
        temporary.write_bytes(content)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--check', action='store_true', help='对照相同输入和模板，校验现有报告')
    options = parser.parse_args()
    document = json.loads(options.input.read_text(encoding='utf-8-sig'))
    groups = defaultdict(lambda: defaultdict(list))
    seen = set()
    for case in document['cases']:
        identifier = required_text(case, 'id')
        if identifier in seen:
            raise ValueError(f'重复用例 {identifier}')
        seen.add(identifier)
        status, category, row = make_row(case, options.input.parent)
        groups[status][category].append(row)
    template = Template(TEMPLATE.read_text(encoding='utf-8'))
    if not options.check:
        options.output.mkdir(parents=True, exist_ok=True)
    for name, issues_only in (('总报告.html', False), ('失败及待确认报告.html', True)):
        path = options.output / name
        content = render(template, document, groups, issues_only=issues_only).encode('utf-8')
        if options.check:
            if path.read_bytes() != content:
                raise ValueError(f'报告与输入和模板不一致 {path}')
        else:
            write(path, content)
        print(path.resolve())


if __name__ == '__main__':
    try:
        main()
    except (KeyError, TypeError, ValueError, OSError) as error:
        sys.exit(f'报告校验失败：{error}')
