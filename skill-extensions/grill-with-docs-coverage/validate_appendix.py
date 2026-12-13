"""Read a local format 1.0 appendix and return its references to the human PRD."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path, PureWindowsPath
import re
import sys
from urllib.parse import unquote, urlsplit


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f'duplicate JSON field: {key}')
        obj[key] = value
    return obj


def text_field(obj, field, where):
    value = obj.get(field)
    require(isinstance(value, str) and value.strip(), f'{where}.{field} must be a nonempty string')
    return value


class Anchors(HTMLParser):
    """Index explicit HTML anchors, independent of heading text and section order."""

    def __init__(self, body):
        super().__init__()
        self.items = {}
        # A fenced Markdown example containing an anchor is not a rendered target.
        fence = None
        for line in body.splitlines(keepends=True):
            mark = re.match(r'^ {0,3}(\x60{3,}|~{3,})(.*)$', line.rstrip())
            if fence:
                if mark and not mark[2].strip() and mark[1][0] == fence[0] and len(mark[1]) >= len(fence):
                    fence = None
                self.feed('\n')
            elif mark:
                fence = mark[1]
                self.feed('\n')
            else:
                # Ignore literal anchors in single-line Markdown code spans.
                self.feed(re.sub(r'(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)', ' ', line))
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag != 'a':
            return
        attrs = dict(attrs)
        for name in {attrs.get('id'), attrs.get('name')} - {None, ''}:
            self.items.setdefault(name, []).append((self.getpos(), attrs))


def resolve(base, location, where):
    url = urlsplit(location)
    rel = unquote(url.path)
    require(not (url.scheme or url.netloc or url.query or not rel or
                 PureWindowsPath(rel).anchor or '\\' in rel or rel.startswith('/')),
            f'{where}: expected a relative file path')
    return (base / rel).resolve(), unquote(url.fragment)


def read(path, topic=None, version=None, status=None):
    data = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_keys)
    require(isinstance(data, dict) and data.get('format_version') == '1.0', 'format_version must be "1.0"')
    human = data.get('human_prd')
    require(isinstance(human, dict), 'human_prd object missing')
    for field in ('document_id', 'content_version', 'path', 'status_ref', 'sha256'):
        text_field(human, field, 'human_prd')
    base = path.parent
    source, fragment = resolve(base, human['path'], 'human_prd.path')
    require(not fragment and source.is_file(), 'human_prd.path: file missing or contains fragment')
    raw = source.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == human['sha256'].lower(), 'human_prd.sha256 mismatch')
    body = raw.decode('utf-8-sig')
    anchors = Anchors(body).items

    # An anchor may be reused within a role. Aliases (id/name, URL escapes)
    # on the same element cannot make it both a requirement and an acceptance.
    roles = {}

    def ref(value, where, role):
        dest, mark = resolve(base, value, where)
        require(dest == source and mark and len(anchors.get(mark, [])) == 1,
                f'{where}: missing, ambiguous or wrong-document reference {value}')
        position, attrs = anchors[mark][0]
        previous, first_use = roles.setdefault(position, (role, where))
        require(previous == role, f'{where}: {value} already used by {first_use}')
        return position[0], attrs

    line, attrs = ref(human['status_ref'], 'human_prd.status_ref', 'status_ref')
    # Historic 1.0 documents use a status anchor followed by the visible declaration.
    block = next((s.strip() for s in body.splitlines()[line:] if s.strip()), '')
    declaration = re.match(r'^\s*\*{0,2}([^\s·*]+)\s*·\s*(需重新确认|待确认|已确认|待审|草稿)(?=[\s*·（(]|$)', block)
    require(declaration, 'human_prd.status_ref: missing version and review status at anchor')
    doc_version, doc_status = declaration.groups()
    require(doc_version == human['content_version'] and (version is None or version == doc_version),
            'human_prd.content_version mismatch at status_ref')
    require(status is None or status == doc_status, f'human_prd.status_ref: expected {status}, found {doc_status}')
    declared_id = attrs.get('data-document-id')
    require(all(i is None or i == human['document_id'] for i in (topic, declared_id)),
            'human_prd.document_id mismatch')
    checks = data.get('checks')
    require(isinstance(checks, list) and checks, 'checks must be a nonempty array')
    seen = set()
    relations = []
    for i, check in enumerate(checks):
        require(isinstance(check, dict), f'checks[{i}] must be an object')
        cid = text_field(check, 'check_id', f'checks[{i}]')
        require(cid not in seen, f'duplicate check_id: {cid}')
        seen.add(cid)
        for field in ('requirement_refs', 'acceptance_refs', 'inputs', 'method', 'capture'):
            values = check.get(field)
            require(isinstance(values, list) and all(isinstance(x, str) and x.strip() for x in values),
                    f'{cid}.{field} must be an array of strings')
            if field.endswith('_refs'):
                require(values, f'{cid}.{field} must be nonempty')
                for value in values:
                    ref(value, f'{cid}.{field}', field)
        relations.append({k: check[k] for k in ('check_id', 'requirement_refs', 'acceptance_refs')})
    return {'format_version': '1.0', 'document_id': human['document_id'],
            'topic_verified': topic is not None or declared_id is not None,
            'content_version': doc_version, 'status': doc_status, 'checks': relations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('appendix', type=Path)
    parser.add_argument('--document-id', help='expected stable topic from the interview')
    parser.add_argument('--content-version', help='expected reviewed content version')
    parser.add_argument('--status', help='expected status text from the review')
    args = parser.parse_args()
    try:
        print(json.dumps(read(args.appendix, args.document_id, args.content_version, args.status), ensure_ascii=True))
    except (OSError, ValueError) as exc:
        parser.exit(1, f'Invalid appendix: {exc}\n')


if __name__ == '__main__':
    main()
