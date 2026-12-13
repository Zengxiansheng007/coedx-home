"""Check the two archived #279 deliverables against the confirmed v1.1 sample."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

from markdown_it import MarkdownIt


ROOT = Path(__file__).resolve().parents[2]
TRIAL = ROOT / 'evidence/prd-reading-273/279'
READER = Path('grill-with-docs/references/coverage/validate_appendix.py')
DRAFTS = {'project': ('outline', 'v1.1-project'),
          'package': ('test-point-discovery-测试点大纲门禁', 'v1.2.1')}

# Original v1.1 requirements tables, indexed by AC. A count alone misses swaps.
PAIRS = [(f'REQ-{r:03}', f'AC-{a:03}')
         for a, requirements in enumerate([(1, 2), (2, 3), (3,), (1, 3), (1,),
                                           (4,), (5,), (5, 6), (7,)], start=1)
         for r in requirements]
QUESTIONS = dict(zip(sorted({req for req, _ in PAIRS}),
                     ['Q002', 'Q001', 'Q003', 'Q004', 'Q005', 'Q006', 'Q007']))

EXAMPLES = [
    '相册选图\n  maxSelectNum = 9\n    最多可选 9 张图，选第 10 张提示「至多可支持 9 个文件」\n',
    '相册选图\n  url 未传或为空字符串\n    方式 0 → 回参报错，无上传请求\n    方式 1 → 正常返回可解码的 Base64 图片\n',
    '相册选图\n  单图格式\n    支持 GIF、BMP、JPG、PNG、JPEG，上传或回传后的文件内容与原图一致\n',
]


def read_appendix(entry, path):
    topic, version = DRAFTS[entry]
    reader = ROOT / ('.agents/skills' if entry == 'project' else 'skill-packages') / READER
    return subprocess.run(
        [sys.executable, '-X', 'utf8', '-B', str(reader), str(path), '--document-id',
         topic, '--content-version', version, '--status', '待确认'],
        capture_output=True, encoding='utf8')


def move_chapters(body):
    """Replay the archived edit, leaving the clauses and their anchors untouched."""
    head, third, fourth, tail = re.split(r'(?m)(?=^<a id="[^"]+"></a>\n\n## [345] )', body)
    head = re.sub(r'\[3 (.+?) · \[4 (.+?\))', r'[3 \2 · [4 \1', head).replace('第 3 章', '第 4 章')
    return head + fourth.replace('## 4', '## 3') + third.replace('## 3', '## 4') + tail


class OutlineTrial(unittest.TestCase):
    def check_navigation(self, doc, resume):
        blocks = list(doc)
        headings = doc.findall('h2')
        links = [a for a in doc.iter('a') if a.get('href', '').startswith('#')]
        self.assertEqual([h.text for h in headings], [a.text for a in links[:-1]])
        self.assertEqual(len(headings), 5)
        for i, (link, heading) in enumerate(zip(links, headings), 1):
            self.assertTrue(heading.text.startswith(f'{i} '))
            target, = [a for a in doc.iter('a') if a.get('id') == link.get('href')[1:]]
            self.assertIn(target, blocks[blocks.index(heading) - 1].iter())
        self.assertEqual(headings[resume - 1].text, f'{resume} 接续与修改')
        self.assertEqual(links[-1].get('href'), links[resume - 1].get('href'))
        self.assertTrue(links[-1].text.startswith(f'第 {resume} 章'))
        chapter, section = None, 0
        for block in doc:
            if block.tag == 'h2':
                chapter, section = block.text.split()[0], 0
            if block.tag == 'h3':
                section += 1
                self.assertTrue(block.text.startswith(f'{chapter}.{section} '))
            for anchor in block.iter('a'):
                if anchor.get('id') == 'AC-005':
                    self.assertEqual((chapter, section), (str(resume), 1))
                if anchor.get('id') in ('REQ-004', 'AC-006'):
                    self.assertEqual((chapter, section), (str(resume), 2))

    def check_draft(self, body, result, resume):
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertCountEqual(
            [(r.split('#')[1], a.split('#')[1]) for c in json.loads(result.stdout)['checks']
             for r in c['requirement_refs'] for a in c['acceptance_refs']], PAIRS)
        doc = ElementTree.fromstring('<article>' + MarkdownIt().enable('table').render(body) + '</article>')
        self.check_navigation(doc, resume)
        self.assertEqual([e.text for e in doc.findall('pre/code')], EXAMPLES)
        actual = []
        for block in re.split(r'(?m)^### ', body):
            for line in re.findall(r'(?m)^\*(REQ-.*)\*$', block):
                requirements, ac, sources = line.split(' · ', 2)
                self.assertIn(f'<a id="{ac}"></a>', block)
                self.assertIn('v1.1', sources)
                for req in requirements.split('、'):
                    actual.append((req, ac))
                    self.assertIn(QUESTIONS[req], sources)
        self.assertCountEqual(actual, PAIRS)

    def test_both_deliveries_before_and_after_moving_the_chapters(self):
        for entry in DRAFTS:
            with self.subTest(entry=entry), tempfile.TemporaryDirectory() as tmp:
                article = TRIAL / entry / 'docs/requirements/outline.md'
                body = article.read_text('utf8')
                appendix = article.parent / 'agent/outline.json'
                self.check_draft(body, read_appendix(entry, appendix), 3)
                moved = move_chapters(body)
                new_file = Path(tmp) / 'outline.md'
                new_file.write_bytes(moved.encode())
                copy = new_file.parent / 'agent/outline.json'
                copy.parent.mkdir()
                copy.write_bytes(appendix.read_bytes())
                stale = read_appendix(entry, copy)
                self.assertNotEqual(stale.returncode, 0)
                self.assertIn('human_prd.sha256', stale.stderr)
                data = json.loads(copy.read_text('utf8'))
                data['human_prd']['sha256'] = hashlib.sha256(new_file.read_bytes()).hexdigest()
                copy.write_text(json.dumps(data), encoding='utf8')
                self.check_draft(moved, read_appendix(entry, copy), 4)

    def test_overview_alone_distinguishes_the_gate_from_the_new_writing_rule(self):
        for entry in DRAFTS:
            with self.subTest(entry=entry):
                body = (TRIAL / entry / 'docs/requirements/outline.md').read_text('utf8')
                overview = body.split('## 1 改动概览\n')[1].strip().split('\n\n')[0]
                self.assertRegex(overview, r'v1\.0[^。]*按模块校验大纲[^。]*放行')
                self.assertRegex(overview, r'v1\.1[^。]*(新增|补充)成稿写法[^。]*一行[^。]*分支')

    def test_waiting_is_unambiguous_inside_the_affected_section(self):
        for entry in DRAFTS:
            with self.subTest(entry=entry):
                body = (TRIAL / entry / 'docs/requirements/outline.md').read_text('utf8')
                sections = {part[:3]: part for part in re.split(r'(?m)^### ', body)[1:]}
                self.assertRegex(sections['2.2'], r'确认前(聊天和文件|两处)都不新增正文')
                self.assertRegex(sections['3.2'], r'确认前[^。]*(保留原有录音测试点|原录音测试点仍在)')
