"""Synthetic historical announcements. T07_TRACE preserves the round-by-round files."""
import json
import os
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '.agents/skills/test-grill-me/scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'skills/test-point-discovery/scripts'))
import manual_entry
import stage_records as stages


class Legacy(unittest.TestCase):
    def setUp(self):
        if os.getenv('T07_TRACE'):
            self.root = Path(tempfile.mkdtemp(prefix=self._testMethodName, dir=os.environ['T07_TRACE']))
        else:
            temp = tempfile.TemporaryDirectory()
            self.addCleanup(temp.cleanup)
            self.root = Path(temp.name)
        self.app = dict(task='公告模拟', owner=stages.POINT, stage=1, scope='APP',
                        version='v1', source='规则.md', draft='稿.md', resume='核实接收条件')
        self.review = dict(self.app, owner=stages.MANUAL, scope='执行复核', resume='核对执行证据')
        self.rows = []
        self.audit = []
        mixed, later, report = ['# 模拟旧混合记录'], ['# 模拟补答'], ['# 模拟独立复核']
        self.write('规则.md', ['模拟公告，区分 APP 和执行复核。'])
        self.write('稿.md', ['模拟公告 v1，核实接收条件，核对执行证据。'])
        self.write('停点.md', ['APP 核实接收条件', '执行复核 核对执行证据'])
        self.app['stop'] = dict(file='停点.md', line=1)
        self.review['stop'] = dict(file='停点.md', line=2)
        for n, field in enumerate('标题 正文 摘要 作者 时间 排序 置顶 图片 附件 回复 标签 阅读数 分类 栏目 日期 范围 组织 链接'.split(), 10):
            prompt = f'APP 是否展示{field}？'
            mixed.extend([f'**第 {n} 题。{prompt}**', 'A 展示，B 隐藏', '未回复'])
            row = self.row(field, prompt, n, '混合.md', len(mixed)-2)
            if n == 14:
                row['topic']['parts'] = ['字段', '格式']
                for part, raw in [('字段', '发布时间'), ('格式', '精确到分')]:
                    later.append(f'> 第 14 题{part}答复 {raw}')
                    row['answers'].append(dict(file='补答.md', line=len(later), raw=raw, parts={part: raw}))
            elif n < 22:
                later.append(f'> 第 {n} 题 允许展示{field}')
                row['answers'].append(dict(file='补答.md', line=len(later), raw='允许展示' + field))
            self.rows.append(row)
        for n in range(1, 10):
            prompt = f'第{n}轮有截图吗？'
            if n <= 7:
                mixed.extend([f'### Q{n + 48} {prompt}', '未回复'])
                row = self.row(str(n), prompt, n + 48, '混合.md', len(mixed)-1)
            else:
                row = self.row(str(n), prompt, n, '复核.md', len(report)+1)
            report.append(f'### 第 {n} 题。{prompt}')
            report.append('> 已核实截图')
            row['answers'].append(dict(file='复核.md', line=len(report), raw='已核实截图'))
            self.audit.append(row)
        self.write('混合.md', mixed)
        self.write('补答.md', later)
        self.write('复核.md', report)
        self.original = self.hashes()

    def row(self, key, prompt, number, file, line):
        topic = dict(id=key, prompt=prompt, options={'A': '展示', 'B': '隐藏'} if prompt.startswith('APP')
                     else {'A': '是', 'B': '否'}, recommendation='请先核实记录',
                     reason='资料待核', tradeoff='需要时间', basis='规则.md', example='假设证据不足，等待核实')
        return dict(topic=topic, file=file, line=line, number=number, answers=[])

    def write(self, name, lines):
        (self.root / name).write_text('\n'.join(lines), encoding='utf8')

    def hashes(self):
        return {p.name: sha256(p.read_bytes()).hexdigest() for p in self.root.glob('*.md')}

    def trace(self, turn, words):
        path = Path(turn.get('path', ''))
        with (self.root / '模拟逐轮.jsonl').open('a', encoding='utf8') as f:
            f.write(json.dumps(dict(模拟输入=words, 回复=turn['dialogue'], 停点=turn.get('shown'),
                状态=turn['status'], 记录=turn.get('record'), 初始原件=self.original, 当前原件=self.hashes(),
                人工稿=path.read_text(encoding='utf8') if path.is_file() else ''), ensure_ascii=False)+'\n')
        return turn

    def enter(self, candidate=None, rows=None):
        target = candidate or self.app
        intent = 'execution-review' if target['owner'] == stages.MANUAL else 'business-rules'
        turn = manual_entry.enter(self.root, [target], intent, legacy=rows or self.rows)
        return self.trace(turn, f"{target['task']} 接回{target['scope']}")

    def test_history(self):
        app = self.enter()
        self.assertEqual(app['shown'], ['分类', '栏目', '日期', '范围', '组织', '链接'])
        self.assertIn('第 13 题（原第 22 题）', app['dialogue'])
        self.assertIn('第 13 题（原第 22 题）', Path(app['path']).read_text(encoding='utf8'))
        self.assertEqual(len(list(self.root.rglob('*.json'))), 1)
        questions = app['record']['questions']
        self.assertEqual([h['raw'] for h in questions[4]['history']], ['发布时间', '精确到分'])
        self.assertEqual([q['reply'] for q in questions[6:12]], ['允许展示'+q['id'] for q in questions[6:12]])
        review = self.enter(self.review, self.audit)
        self.assertEqual(review['shown'], [])
        self.assertEqual([(q['legacy']['number'], q['number']) for q in review['record']['questions']],
                         list(zip([*range(49, 56), 8, 9], range(1, 10))))
        self.assertEqual(self.enter()['revision'], app['revision'])
        self.assertEqual(self.hashes(), self.original)

    def test_answer_by_number(self):
        from legacy_questions import reply
        app = self.enter()
        other = self.enter(dict(self.app, task='另一模拟公告'))
        review = self.enter(self.review, self.audit)
        for choices, number, system in [([app], 13, ''), ([app, other], 22, 'old'), ([app, review], 1, 'current')]:
            turn = reply(choices, number, 'A', system=system)
            self.trace(turn, f'第 {number} 题 A')
            self.assertEqual(turn['status'], 'ambiguous')
            self.assertEqual(turn['pending'], 'A')
        self.assertEqual(self.enter()['revision'], app['revision'])
        resolved = self.trace(reply([app], 13, 'B', prompt='APP 是否展示分类？'), '分类答 B')
        self.assertEqual(resolved['shown'][0], '栏目')
        updated = self.trace(reply([resolved], 23, 'A', system='old'), '原第 23 题 A')
        path = Path(updated['path'])
        text = path.read_text(encoding='utf8')
        self.assertNotIn('原第 23 题', text)
        self.assertIn('第 14 题 · v1', text)
        head, tail = text.split('第 15 题（原第 24 题）')
        path.write_text(head + '第 15 题（原第 24 题）' + tail.replace(
            '**我的答复**\n\n', '**我的答复**\n\n不展示日期', 1), encoding='utf8')
        turn = self.enter()
        self.assertEqual(turn['shown'], ['范围', '组织', '链接'])
        self.assertNotIn('原第 24 题', path.read_text(encoding='utf8'))
        self.assertEqual(turn['record']['questions'][14]['legacy']['number'], 24)
        self.assertEqual(self.enter()['revision'], turn['revision'])
        self.assertEqual(self.hashes(), self.original)

    def test_later_snapshot_and_missing(self):
        app = self.enter()
        self.rows[12]['answers'].append(dict(file='另轮.md', line=2, raw='隐藏分类'))
        missing = self.enter()
        self.assertEqual(missing['status'], 'ready')
        self.assertEqual(missing['shown'], app['shown'][1:])
        self.assertEqual(list(missing['review']['blocked']), ['分类'])
        self.assertIn('核实接收条件', missing['dialogue'])
        self.assertTrue(self.enter(self.review, self.audit)['review']['complete'])
        self.write('另轮.md', ['模拟后续快照', '> 第 22 题 隐藏分类'])
        later = self.enter()
        self.assertEqual(later['shown'], app['shown'][1:])
        self.assertEqual(later['record']['questions'][12]['reply'], '隐藏分类')
        self.assertEqual(self.enter()['revision'], later['revision'])
        self.rows[12]['number'] = 33
        self.assertEqual(self.enter()['status'], 'blocked')

    def test_source_and_correction(self):
        from legacy_questions import reply
        self.assertEqual(self.enter(dict(self.app, stop=self.review['stop']))['status'], 'blocked')
        self.rows[0]['answers'][0]['raw'] = '展示标题'
        self.assertEqual(self.enter()['status'], 'blocked')
        self.rows[0]['answers'][0]['raw'] = '允许展示标题'
        app = self.enter()
        disputed = self.trace(reply([app], 10, 'B', system='old'), '原第 10 题 B')
        self.assertEqual(disputed['conflicts'], ['标题'])
        self.assertIn('允许展示标题', disputed['dialogue'])
        decided = self.trace(reply([disputed], 10, 'B', system='old', correct=True), '明确仅标题改 B')
        self.assertEqual(decided['shown'], app['shown'])
        history = self.enter()['record']['questions'][0]['history']
        self.assertEqual([h['raw'] for h in history], ['允许展示标题', 'B', 'B'])
        self.assertEqual(history[-1]['replaces'], ['结论'])

    def test_missing_one_independent_source(self):
        candidate = dict(self.app, stage=3)
        self.rows[13]['answers'].append(dict(file='遗漏.md', line=1, raw='展示栏目'))
        def resume():
            return self.trace(manual_entry.enter(self.root, [candidate], 'continue', legacy=self.rows),
                              '继续模块澄清，核对独立遗漏')
        part = resume()
        self.assertEqual(part['shown'], ['分类', '日期', '范围', '组织', '链接'])
        self.assertEqual(list(part['review']['blocked']), ['栏目'])
        self.assertIn('遗漏.md', part['dialogue'])
        self.assertEqual(manual_entry.enter(self.root, [candidate], 'continue')['shown'], part['shown'])
        self.write('遗漏.md', ['展示栏目'])
        restored = resume()
        self.assertEqual(restored['review']['blocked'], {})
        self.assertIn('栏目', restored['review']['formal'])
