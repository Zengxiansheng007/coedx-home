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


def prose_lines(body):
    """Blank out code blocks while preserving HTMLParser line numbers."""
    fence = None
    columns = [0]  # Root, then each open list item's content column.
    paragraph = False
    for line in body.splitlines():
        expanded = line.expandtabs(4)
        quote = re.match(r'(?: {0,3}> ?)*', expanded)[0]
        depth = quote.count('>')
        content = expanded[len(quote):]
        if fence and depth < fence_depth:
            fence = None
        # Dedenting closes only the exited list items and their code fence.
        if content.strip():
            indent = len(content) - len(content.lstrip(' '))
            while columns[-1] and (depth != list_depth or indent < columns[-1]):
                columns.pop()
                fence = None
                paragraph = False
        content = content[columns[-1]:]
        # Multiple markers can start on the same line, relative to their parent.
        while not fence:
            if re.fullmatch(r' {0,3}([-*_])(?: *\1){2,} *', content):
                content = line = ''  # A thematic break ends the paragraph.
                break
            marker = re.match(r'^ {0,3}(?:[-*+]|\d{1,9}[.)]) {1,4}', content)
            if not marker:
                break
            columns.append(columns[-1] + marker.end())
            list_depth = depth
            content = content[marker.end():]
        mark = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', content)
        if fence:
            if depth == fence_depth and mark and not mark[2].strip() and mark[1].startswith(fence):
                fence = None
            yield ''
        elif mark and (mark[1][0] == '~' or '`' not in mark[2]):
            fence, fence_depth = mark[1], depth
            paragraph = False
            yield ''
        elif content.startswith('    ') and not paragraph:
            yield ''
        else:
            # Indentation alone cannot interrupt a paragraph or its code spans.
            paragraph = bool(content.strip()) and not re.match(r'^ {0,3}#{1,6}\s', content)
            yield line


def blank(match):
    """Remove invisible markup without shifting the lines of later anchors."""
    return ' ' + '\n' * match[0].count('\n')


class Anchors(HTMLParser):
    """Index explicit HTML anchors, independent of heading text and section order."""

    def __init__(self, body):
        super().__init__()
        self.items = {}
        # Code spans may wrap lines within a paragraph. Only an unescaped
        # backtick run opens a span, and its closer must be the same width.
        span = re.compile(r'(?<![\\`])(`+)(?!`).*?(?<!`)\1(?!`)', re.DOTALL)
        # Escaped backslashes and literal opening brackets do not start markup.
        prose = re.sub(r'\\[\\<]', '  ', '\n'.join(prose_lines(body)))
        for block in re.split(r'(\n(?:[ \t]*\n)+)', prose):
            self.feed(span.sub(blank, block))
        self.close()

    def handle_starttag(self, tag, attrs):
        # Any HTML id can collide with an explicit anchor.
        attrs = dict(attrs)
        names = {attrs.get('id')}
        if tag == 'a':
            names.add(attrs.get('name'))
        for name in names - {None, ''}:
            self.items.setdefault(name, []).append((self.getpos(), attrs, tag))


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
    # An editorial comment between a target and its heading isn't visible.
    lines = re.sub(r'<!--.*?-->', blank, body, flags=re.DOTALL).splitlines()

    # An anchor may be reused within a role. Aliases (id/name, URL escapes)
    # on the same element cannot make it both a requirement and an acceptance.
    roles = {}

    def ref(value, where, role):
        dest, mark = resolve(base, value, where)
        require(dest == source and mark and len(anchors.get(mark, [])) == 1,
                f'{where}: missing, ambiguous or wrong-document reference {value}')
        position, attrs, tag = anchors[mark][0]
        require(tag == 'a', f'{where}: missing explicit anchor {value}')
        previous, first_use = roles.setdefault(position, (role, where))
        require(previous == role, f'{where}: {value} already used by {first_use}')
        # The chapter template reserves anchors immediately before numbered H2s.
        # Historic 1.0 clauses may precede an unnumbered heading.
        block = next((lines[i].strip() for i in range(position[0], len(lines)) if lines[i].strip()), '')
        require(not re.match(r'^##\s+\d+\s+', block), f'{where}: chapter reference {value}')
        return block, attrs

    block, attrs = ref(human['status_ref'], 'human_prd.status_ref', 'status_ref')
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
