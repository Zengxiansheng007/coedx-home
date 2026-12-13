"""Trace reviewed paragraphs to the interview and the original format 1.0 CLI."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from markdown_it import MarkdownIt

from appendix_pairs import clause_pairs

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
READER = ROOT / 'skill-extensions/grill-with-docs-coverage/validate_appendix.py'
DRAFTS = ROOT / 'evidence/prd-reading-273/277'


class ReviewDrafts(unittest.TestCase):
    def test_visible_relations_point_to_the_interview_for_this_case(self):
        expected = {
            'product': ('library-renew', [('REQ-001', 'AC-001'), ('REQ-002', 'AC-002')]),
            'skill': ('inventory-compare', [
                ('REQ-001', 'AC-001'), ('REQ-002', 'AC-001'),
                ('REQ-003', 'AC-002'), ('REQ-002', 'AC-002'),
                ('REQ-004', 'AC-003'), ('REQ-005', 'AC-004')]),
        }
        for kind, (name, relations) in expected.items():
            with self.subTest(kind=kind):
                interview = HERE / 'fixtures' / kind / 'docs/interviews' / (name + '.md')
                body = (DRAFTS / (name + '.md')).read_text('utf-8')
                pairs = []
                for line in body.splitlines():
                    if not line.startswith('*REQ-'):
                        continue
                    reqs, ac, link = line.strip('*').split(' · ')
                    pairs.extend((req, ac) for req in reqs.split('、'))
                    target = re.fullmatch(r'\[.+?\]\((.+?)#(.+?)\)', link)
                    self.assertIsNotNone(target, line)
                    path, slug = target.groups()
                    self.assertEqual((DRAFTS / path).resolve(), interview)
                    self.assertEqual(slug, '最终汇总-s1')
                    self.assertIn('## 最终汇总 S1', interview.read_text('utf-8'))
                self.assertCountEqual(pairs, relations)
                if kind == 'skill':
                    companion = Path('agent/inventory-compare.json')
                    checks = json.loads((DRAFTS / companion).read_text('utf-8'))['checks']
                    legacy = HERE / 'fixtures/skill/docs/requirements' / companion
                    prior = json.loads(legacy.read_text('utf-8'))['checks']
                    def refs(items):
                        return {c['check_id']: (c['requirement_refs'], c['acceptance_refs']) for c in items}
                    self.assertEqual(refs(checks), refs(prior))
                    self.assertCountEqual(pairs, clause_pairs(checks))
        self.assertFalse((DRAFTS / 'agent/library-renew.json').exists())


class ClauseTracingTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        docs = shutil.copytree(DRAFTS, Path(work.name) / 'docs')
        self.source = docs / 'inventory-compare.md'
        self.appendix = docs / 'agent/inventory-compare.json'
        self.data = json.loads(self.appendix.read_text('utf-8'))

    def read(self, version='v0.2', status='待确认'):
        self.appendix.write_text(json.dumps(self.data), encoding='utf-8')
        return subprocess.run(
            [sys.executable, '-S', '-X', 'utf8', str(READER), str(self.appendix),
             '--document-id', 'inventory-compare', '--content-version', version, '--status', status],
            capture_output=True, encoding='utf-8')

    def assert_invalid(self, result, *details):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn('Traceback', result.stderr)
        for detail in details:
            self.assertIn(detail, result.stderr)

    def test_anchors_cannot_double_as_other_kinds_of_clause(self):
        # These fragments all resolve. None is an independent acceptance target.
        for fragment in ('review-status', 'REQ-001', '%52EQ-002', 'REQ-005'):
            with self.subTest(fragment=fragment):
                self.data['checks'][1]['acceptance_refs'] = ['../inventory-compare.md#' + fragment]
                self.assert_invalid(self.read(), 'CHK-002.acceptance_refs', fragment)

    def test_numbered_chapter_is_not_a_clause(self):
        for field, chapter in [('requirement_refs', 'overview'), ('acceptance_refs', 'review')]:
            with self.subTest(field=field):
                refs = self.data['checks'][0][field]
                original = refs[0]
                refs[0] = '../inventory-compare.md#' + chapter
                self.assert_invalid(self.read(), 'CHK-001.' + field, '#' + chapter)
                refs[0] = original

    def test_comment_before_numbered_chapter_does_not_make_it_a_clause(self):
        source = self.source.read_text('utf-8')
        body = source.replace('## 1 改动概览', '<!-- 编辑提示\n续行 -->\n\n## 1 改动概览')
        self.source.write_bytes(body.encode())
        self.refresh_digest()
        self.data['checks'][0]['requirement_refs'][0] = '../inventory-compare.md#overview'
        self.assert_invalid(self.read(), 'CHK-001.requirement_refs', '#overview')

    def test_alias_is_still_the_same_status_anchor(self):
        body = self.source.read_text('utf-8').replace('id="review-status"', 'id="review-status" name="alias"')
        self.source.write_bytes(body.encode())
        self.refresh_digest()
        self.data['checks'][0]['requirement_refs'] = ['../inventory-compare.md#alias']
        self.assert_invalid(self.read(), 'CHK-001.requirement_refs', '#alias', 'human_prd.status_ref')

    def refresh_digest(self):
        self.data['human_prd']['sha256'] = hashlib.sha256(self.source.read_bytes()).hexdigest()

    def test_missing_or_ambiguous_targets_even_with_current_digest(self):
        source = self.source.read_text('utf-8')
        ac = '<a id="AC-001"></a>'
        span = '<span id="AC-001"></span>'
        for replacement in (
            '', rf'\{ac}', f'{ac}\n{ac}', span, f'{span}\n{ac}',
            f'示例 `{ac}`', f'~~~html\n{ac}\n~~~',
            f'示例 ``标签\n{ac}\n``', f'`示例\n{ac}`',
            f'    {ac}', f'\t{ac}', f'> ```html\n> {ac}\n> ```',
        ):
            with self.subTest(replacement=replacement):
                self.source.write_bytes(source.replace(ac, replacement).encode())
                self.refresh_digest()
                self.assert_invalid(self.read(), 'CHK-001.acceptance_refs', '#AC-001')

    def test_code_in_lists_and_continued_paragraphs_has_no_rendered_target(self):
        ac = '<a id="AC-003"></a>'
        source = self.source.read_text('utf-8')
        for example in (
            f'---\n    {ac}',
            f'- ~~~html\n  {ac}\n  ~~~',
            f'- item\n  - ~~~html\n    {ac}\n    ~~~',
            f'- - ~~~html\n    {ac}\n    ~~~',
            f'- item\n  - nested\n    1. ~~~html\n       {ac}\n       ~~~',
            f'> - ```html\n>   {ac}\n>   ```',
            f'`示例\n    续行\n{ac}`',
        ):
            with self.subTest(example=example):
                body = source.replace(ac, example)
                self.assertNotIn(ac, MarkdownIt().render(body))
                self.source.write_bytes(body.encode())
                self.refresh_digest()
                self.assert_invalid(self.read(), 'CHK-003.acceptance_refs', '#AC-003')

    def test_code_examples_do_not_hide_a_custom_anchor(self):
        ac = '<a name="checked-items"></a>'
        source = self.source.read_text('utf-8')
        self.data['checks'][0]['acceptance_refs'] = ['../inventory-compare.md#checked-items']
        for context in (
            rf'\` {ac} \`', f'`示例\n\n{ac}\n\n`', f'> ```html\n> {ac}\n\n{ac}',
            f'10. ~~~html\n    {ac}\n    ~~~\n\n{ac}',
            f'10. ~~~html\n    {ac}\n\n{ac}',
            f'10. ~~~html\n    {ac}\n    ~~~\n    {ac}',
            f'- item\n  - ~~~html\n    {ac}\n  {ac}',
            f'- - ~~~html\n    {ac}\n    ~~~\n  {ac}',
        ):
            with self.subTest(context=context):
                body = source.replace('<a id="AC-001"></a>', context)
                self.assertEqual(MarkdownIt().render(body).count(ac), 1)
                self.source.write_bytes(body.encode())
                self.refresh_digest()
                result = self.read()
                self.assertEqual(result.returncode, 0, result.stderr)

    def edit_and_refresh(self, body, version='v0.2'):
        self.source.write_bytes(body.encode())
        self.assert_invalid(self.read(version), 'human_prd.sha256')
        self.refresh_digest()

    def test_edit_version_and_review_state_all_require_a_fresh_appendix(self):
        original = self.read()
        self.assertEqual(original.returncode, 0, original.stderr)
        self.assertEqual(json.loads(original.stdout)['status'], '待确认')

        # Move the sections with their anchors and update their local numbering.
        body = self.source.read_text('utf-8')
        head, rest = body.split('### 2.1 ')
        full, rest = rest.split('### 2.2 ')
        missing, tail = rest.split('<a id="browse">')
        moved = (head + '### 2.1 ' + missing +
                 '### 2.2 ' + full.replace('两份清单都在', '已提供新旧清单') + '<a id="browse">' + tail)
        self.edit_and_refresh(moved)
        result = self.read()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['checks'], json.loads(original.stdout)['checks'])

        # Only the version changes here. A fresh digest alone cannot fix the mismatch.
        revision = moved.replace('v0.2', 'v0.3')
        self.edit_and_refresh(revision)
        self.assert_invalid(self.read('v0.3'), 'human_prd.content_version')
        self.data['human_prd']['content_version'] = 'v0.3'
        self.assertEqual(self.read('v0.3').returncode, 0)

        # Simulate a status edit in the temporary copy without claiming approval.
        self.edit_and_refresh(revision.replace('待确认', '需重新确认'), 'v0.3')
        self.assert_invalid(self.read('v0.3'), 'human_prd.status_ref', '需重新确认')
        result = self.read('v0.3', '需重新确认')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'], '需重新确认')
