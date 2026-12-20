import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / '.agents/skills'
sys.path[:0] = [str(SKILLS / name / 'scripts') for name in ('test-case-authoring', 'test-grill-me')]
import guided
import stage_records as stages


class SimulatedReplies(unittest.TestCase):
    def setUp(self):
        if os.environ.get('T06_TRACE'):
            self.root = Path(tempfile.mkdtemp(dir=os.environ['T06_TRACE']))
        else:
            folder = tempfile.TemporaryDirectory()
            self.addCleanup(folder.cleanup)
            self.root = Path(folder.name)
        (self.root / '公告.md').write_text('模拟公告 §1 仅已发布内容展示。', encoding='utf8')

    def locate(self, owner=stages.POINT, stage=3, version='初稿'):
        return stages.locate(self.root, [dict(task='模拟公告', owner=owner, stage=stage,
            scope='发布', version=version, source='公告.md', resume='核实发布', target=owner)])

    def capture(self, turn, words):
        with (self.root / '模拟答复.jsonl').open('a', encoding='utf8') as log:
            log.write(json.dumps(dict(模拟输入=words, 输出=turn['dialogue'],
                停点=turn.get('shown'), 原件=Path(turn['path']).read_text(encoding='utf8')),
                ensure_ascii=False) + '\n')

    def fill(self, turn, words):
        path = Path(turn['path'])
        path.write_text(path.read_text(encoding='utf8').replace('**我的答复**\n\n',
            '**我的答复**\n\n' + words, 1), encoding='utf8')

    def topics(self):
        return [dict(id=key, prompt=key + '何时显示？', options={'A': '立即显示', 'B': '延时显示'},
                recommendation='发布后显示', reason='依据公告条款', tradeoff='草稿不可见',
                example='草稿保存后不展示', basis='模拟公告 §1',
                requires=['标题'] if key == '摘要' else []) for key in ('标题', '作者', '正文', '摘要')]

    def test_restore_then_exceptions(self):
        turn = guided.start(self.locate(), self.topics())
        self.capture(turn, '开始')
        self.fill(turn, '次日显示')
        turn = guided.resume(self.locate())
        self.capture(turn, '手填次日显示，另开对话')
        self.assertEqual(turn['shown'], ['作者', '正文', '摘要'])
        from reply_merge import merge
        turn = merge(turn, [dict(id='作者', raw='B', source='聊天')], bulk='采用剩余')
        self.capture(turn, '作者 B，采用剩余')
        items = self.locate()['record']['questions']
        self.assertEqual([q['decisions']['结论']['value'] for q in items],
                         ['次日显示', '延时显示', '发布后显示', '发布后显示'])
        self.assertEqual(items[0]['history'][0]['source'], '手填')
        self.assertEqual(items[0]['history'][0]['version'], '初稿')
        self.assertEqual(items[0]['history'][0]['scope'], '发布')
        self.assertTrue(turn['review']['complete'])

    def test_conflict_then_correction(self):
        from reply_merge import merge
        turn = guided.start(self.locate(), self.topics())
        other = guided.start(self.locate(stage=1), self.topics())
        self.capture(turn, '开始')
        self.fill(turn, '采用')
        turn = merge(turn, [dict(id='标题', raw='B', source='第2轮')], bulk='全部采用')
        self.capture(turn, '手填采用，聊天选 B，全部采用')
        self.assertEqual(turn['shown'], ['标题'])
        self.assertEqual(turn['conflicts'], ['标题'])
        self.assertIn('发布后显示', turn['dialogue'])
        self.assertEqual(other['record'], self.locate(stage=1)['record'])
        turn = guided.resume(self.locate())
        self.assertEqual(turn['conflicts'], ['标题'])
        turn = merge(turn, [dict(id='标题', raw='A', source='第3轮', correct=True)])
        self.capture(turn, '明确改为 A')
        self.assertEqual(turn['shown'], ['摘要'])
        q = turn['record']['questions'][0]
        self.assertEqual([h['raw'] for h in q['history']], ['采用', 'B', 'A'])
        self.assertEqual(q['history'][-1]['replaces'], ['结论'])
        self.assertEqual(q['decisions']['结论']['value'], '立即显示')

    def test_stale_and_verification(self):
        from reply_merge import merge
        topics = self.topics()
        topics[0]['verify'] = '请核实标题的发布时间'
        turn = guided.start(self.locate(), topics)
        old = dict(turn, shown=['标题'])
        turn = merge(old, bulk='全部采用')
        self.assertEqual(turn['review']['product'], ['标题'])
        self.assertEqual(turn['shown'], ['作者', '正文'])
        with self.assertRaises(ValueError):
            merge(old, bulk='全部采用')
        with self.assertRaises(ValueError):
            merge(turn, [dict(id='作者', raw='A')])

    def test_case_session_handfill_round_and_conflict(self):
        import qa_record as qa
        from test_clarification import fixture
        from reply_merge import merge
        batch, questions = fixture()
        questions.insert(2, dict(questions[0], id='Q3', field='正文'))
        questions = [dict(q, reason='公告何时显示？', evidence=['模拟 §1'], boundary='本批次',
            example_kind='hypothetical', options=['立即显示', '延时显示'], recommendation='发布后显示')
                     for q in questions]
        enter = lambda: self.locate(stages.CASE, 2)
        qa.start_record(enter(), '模拟公告', batch, questions)
        turn = merge(enter())
        self.capture(turn, '开始')
        self.fill(turn, '次日展示')
        turn = merge(turn, [dict(id='Q2', raw='B', source='对话')], bulk='采用剩余')
        self.capture(turn, '手填次日展示，聊天选 B，采用剩余')
        self.assertEqual(turn['shown'], ['FOLLOW'])
        state = qa.resume_record(enter())['state']
        self.assertEqual([q['history'][0]['interpretation'] for q in state['questions'][:3]],
                         ['次日展示', '延时显示', '发布后显示'])
        turn = merge(turn, [dict(id='Q1', raw='A', source='聊天')])
        self.capture(turn, '改口意图不明')
        self.assertEqual(turn['conflicts'], ['Q1'])
        self.assertEqual(turn['shown'], ['Q1'])
        turn = merge(enter(), [dict(id='Q1', raw='B', source='第3轮', correct=True)])
        self.capture(turn, '明确改为 B')
        self.assertEqual(turn['shown'], ['FOLLOW'])
        history = qa.resume_record(enter())['state']['questions'][0]['history']
        self.assertEqual([h['actual_reply'] for h in history], ['次日展示', 'A', 'B'])
        self.assertEqual(history[-1]['replaces'], ['Q1'])

