"""Check the two sanitized readings of the pilot and both real package entries."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / 'evidence' / 'skill-prd-232'
TOPIC = 'test-authoring-modes-and-evidence'
DIGEST = 'a7d8b5e8ed1d37fadc0dd5ae31a0955d87e0eae5d328153086bc53d72d38b1c0'
SPEC = 'https://github.com/Zengxiansheng007/coedx-home/issues/231'
# Independent manual reading of the confirmed edition's AC table.
EXPECTED = ((1,), (2,), (3,), (4,), (5,), (5, 6), (7, 8), (3, 8, 10),
            (9, 10), (10,), (9, 11), (12,))


class Pilot(unittest.TestCase):
    def test_confirmed_and_split_relations_preserve_every_endpoint(self):
        index = json.loads((PILOT / 'pilot-comparison.json').read_text(encoding='utf8'))
        self.assertEqual(index['original_sha256_before'], DIGEST)
        self.assertEqual(index['original_sha256_after'], DIGEST)
        self.assertEqual(index['split_status'], 'pending-review')
        expected = {f'AC-{a:03}': sorted(f'REQ-{r:03}' for r in reqs)
                    for a, reqs in enumerate(EXPECTED, 1)}
        for version in ('original', 'split'):
            with self.subTest(version=version):
                observed = index[version]
                self.assertEqual(sorted(observed['requirement_ids']), [f'REQ-{n:03}' for n in range(1, 13)])
                self.assertEqual({a: sorted(rs) for a, rs in observed['requirements_by_acceptance'].items()}, expected)
                self.assertEqual(sum(map(len, observed['requirements_by_acceptance'].values())), 18)

    def test_both_reader_entries_find_confirmed_archive_and_verified_spec(self):
        for folder in ('skills/test-point-discovery', '.agents/skills/test-case-authoring',
                       'skill-packages/test-case-authoring'):
            with self.subTest(folder=folder):
                skill = ROOT / folder
                entry = (skill / 'SKILL.md').read_text(encoding='utf8')
                link = re.search(r'\[需求索引\]\(([^)]+)\)', entry)
                self.assertIsNotNone(link)
                page_path = skill / link[1]
                page = page_path.read_text(encoding='utf8')
                index = json.loads(page_path.with_suffix('.json').read_text(encoding='utf8'))
                versions = [v for v in index['versions'] if v['topic_id'] == TOPIC and v['version'] == 'v0.1']
                self.assertEqual(len(versions), 1)
                record = versions[0]
                self.assertEqual(record['source']['sha256'], DIGEST)
                self.assertEqual(record['source']['visibility'], 'restricted')
                self.assertIn(DIGEST, page)
                self.assertIn(TOPIC, page)
                self.assertIn(f']({SPEC})', page)
                spec, = [d for d in record['deliveries'] if d['url'] == SPEC]
                self.assertEqual((spec['kind'], spec['number'], spec['id']), ('issue', 231, 6825189056))
                self.assertFalse(any(v['version'] == 'v0.1-split.1' and v['topic_id'] == TOPIC for v in index['versions']))
