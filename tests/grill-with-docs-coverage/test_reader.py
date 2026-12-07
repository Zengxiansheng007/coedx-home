import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[1] / 'skill-extensions/grill-with-docs-coverage/validate_appendix.py'


class ReaderTests(unittest.TestCase):
    def run_cli(self, path, *args):
        return subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPT), str(path), *args],
                              capture_output=True, encoding='utf-8')

    def test_original_samples(self):
        for case, name, topic, count in [
            ('skill', 'inventory-compare', 'inventory-compare', 4),
            ('mixed', 'returns', 'counter-returns-and-weekly-report', 3),
        ]:
            with self.subTest(case=case):
                path = HERE / 'fixtures' / case / 'docs/requirements/agent' / (name + '.json')
                r = self.run_cli(path, '--document-id', topic, '--content-version', 'v0.1', '--status', '待确认')
                self.assertEqual(r.returncode, 0, r.stderr)
                data = json.loads(r.stdout)
                self.assertEqual((data['document_id'], data['format_version'], data['content_version'],
                                  data['status'], len(data['checks'])), (topic, '1.0', 'v0.1', '待确认', count))
                if case == 'mixed':
                    reqs = {a.split('#')[1] for c in data['checks'] for a in c['requirement_refs']}
                    self.assertEqual(reqs, {'req-003', 'req-004', 'req-005'})
        product = HERE / 'fixtures/product/docs/requirements'
        self.assertTrue((product / 'library-renew.md').is_file())
        self.assertFalse(list(product.rglob('*.json')))


    def test_changed_documents_and_precise_failures(self):
        src = HERE / 'fixtures/skill'
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'example'
            shutil.copytree(src, target)
            md = target / 'docs/requirements/inventory-compare.md'
            appendix = md.parent / 'agent/inventory-compare.json'
            original_md = md.read_text(encoding='utf-8')
            original_json = appendix.read_text(encoding='utf-8')
            head, start, tail = original_md.partition('## 两份清单')
            first, marker, rest = (start + tail).partition('## 已要求比对')
            moved = head + marker + rest + '\n' + first.replace('两份清单都在时，能看到新增和移除的货号', '新版标题')
            md.write_bytes(moved.encode())
            data = json.loads(original_json)
            data['human_prd']['sha256'] = hashlib.sha256(md.read_bytes()).hexdigest()
            appendix.write_text(json.dumps(data), encoding='utf-8')
            r = self.run_cli(appendix, '--document-id', 'inventory-compare')
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)['checks'][0]['requirement_refs'],
                             ['../inventory-compare.md#REQ-001', '../inventory-compare.md#REQ-002'])
            for fault, expected in [('field', 'CHK-001.requirement_refs'),
                                    ('anchor', 'CHK-001.acceptance_refs'),
                                    ('hash', 'human_prd.sha256'),
                                    ('topic', 'human_prd.document_id'),
                                    ('state', 'human_prd.status_ref'),
                                    ('version', 'human_prd.content_version')]:
                with self.subTest(fault=fault):
                    d = json.loads(json.dumps(data))
                    args = ['--document-id', 'inventory-compare']
                    if fault == 'field':
                        d['checks'][0]['req_refs'] = d['checks'][0].pop('requirement_refs')
                    if fault == 'anchor':
                        d['checks'][0]['acceptance_refs'] = ['../inventory-compare.md#AC-missing']
                    if fault == 'hash':
                        d['human_prd']['sha256'] = '0' * 64
                    if fault == 'topic':
                        d['human_prd']['document_id'] = 'substitute'
                    if fault == 'state':
                        args += ['--status', '已确认']
                    if fault == 'version':
                        d['human_prd']['content_version'] = 'v0'
                    appendix.write_text(json.dumps(d), encoding='utf-8')
                    r = self.run_cli(appendix, *args)
                    self.assertNotEqual(r.returncode, 0)
                    self.assertIn(expected, r.stderr)
                    self.assertNotIn('Traceback', r.stderr)

    def test_original_command_has_one_reachable_extension(self):
        # Run against an isolated copy of the real entry when one is supplied.
        import os
        import re
        entry = os.getenv('GRILL_PRD_ENTRY')
        if not entry:
            self.skipTest('set GRILL_PRD_ENTRY to the original SKILL.md for the runtime check')
        p = Path(entry)
        body = p.read_text(encoding='utf-8-sig')
        self.assertEqual(body.count('<!-- grill-coverage:integration:start -->'), 1)
        [link] = re.findall(r'\[覆盖扩展\]\(([^)]+)\)', body)
        ext = (p.parent / link).resolve()
        self.assertTrue(ext.is_file(), str(ext))
        # Reuse the exact current entry bytes and sibling layout without changing the installation.
        isolated = tempfile.TemporaryDirectory()
        self.addCleanup(isolated.cleanup)
        root = Path(isolated.name)
        entry_copy = root / 'skills/grill-with-docs/SKILL.md'
        entry_copy.parent.mkdir(parents=True)
        shutil.copyfile(p, entry_copy)
        shutil.copytree(SCRIPT.parent, root / 'skill-extensions/grill-with-docs-coverage')
        ext = (entry_copy.parent / link).resolve()
        self.assertEqual(ext.read_bytes(), (SCRIPT.parent / 'extension.md').read_bytes())
        extension = ext.read_text(encoding='utf-8')
        for relative in ('record.md', 'skill-prd.md', 'reintegrate.md'):
            self.assertIn('(' + relative + ')', extension)
            self.assertTrue((ext.parent / relative).is_file())
        self.assertIn('(validate_appendix.py)', (ext.parent / 'skill-prd.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
