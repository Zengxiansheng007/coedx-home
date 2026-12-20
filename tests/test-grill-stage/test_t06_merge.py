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
        self.assertEqual(turn['review']['product'], [])
        self.assertEqual(turn['shown'], ['标题', '作者', '正文'])
        with self.assertRaises(ValueError):
            merge(old, bulk='全部采用')
        with self.assertRaises(ValueError):
            merge(turn, [dict(id='作者', raw='A')])

    def test_handfill_survives_another_batch_and_reference_save(self):
        import qa_record as qa
        from test_clarification import fixture
        from reply_merge import merge
        batch, questions = fixture()
        questions = [dict(q, evidence=['模拟 §1'], boundary='本批次', example_kind='hypothetical')
                     for q in questions]
        first = self.locate(stages.CASE, 2)['candidate']
        a = lambda: stages.locate(self.root, [first])
        b = lambda: stages.locate(self.root, [dict(first, scope='另一个批次')])
        qa.start_record(a(), '模拟公告', batch, questions)
        current = a()
        path = Path(current['path'])
        self.fill(current, '模拟公告次日展示')
        qa.start_record(b(), '模拟公告', batch, questions)
        merge(b(), [dict(id='Q1', raw='立即展示', source='对话')])
        other = a()
        other['record']['change_refs'] = [dict(scope='发布', version='初稿', text='变更见另一个阶段')]
        stages.save(other)
        state = json.loads(path.with_suffix('.json').read_bytes())
        self.assertEqual(state['case_sessions'][0], current['record']['case_sessions'][0])
        self.assertEqual(state['questions'][0]['reply'], '')
        self.assertIn('模拟公告次日展示', path.read_text(encoding='utf8'))
        turn = merge(a())
        self.capture(turn, '切回首批次自动接回手填')
        self.assertEqual(turn['shown'], ['Q2'])
        self.assertEqual(qa.read_record(a())['questions'][0]['history'][0]['source_ref'], '手填')
        self.assertEqual(qa.read_record(b())['questions'][0]['history'][0]['actual_reply'], '立即展示')
        self.assertEqual(path.read_text(encoding='utf8').count('变更见另一个阶段'), 1)
        self.assertEqual(len(merge(a())['review']['questions'][0]['history']), 1)

    def test_postpone_transitive_recheck_in_both_chat_and_markdown(self):
        from reply_merge import merge
        topics = self.topics()
        topics.append(dict(topics[-1], id='角标', prompt='角标何时显示？', requires=['摘要']))
        turn = merge(guided.start(self.locate(), topics), bulk='全部采用')
        turn = guided.answer(turn, '摘要', 'A')
        turn = guided.answer(turn, '角标', 'B')
        self.assertTrue(turn['review']['complete'])
        path = Path(turn['path'])
        before = path.read_text(encoding='utf8').count('角标何时显示？')
        turn = merge(turn, [dict(id='标题', raw='B', source='对话', correct=True)])
        self.capture(turn, '改标题，摘要需复核，角标尚无前提')
        self.assertEqual(turn['shown'], ['摘要'])
        self.assertNotIn('角标何时显示？', turn['dialogue'])
        self.assertEqual(path.read_text(encoding='utf8').count('角标何时显示？'), before)
        turn = guided.answer(guided.resume(self.locate()), '摘要', 'B')
        self.capture(turn, '核对摘要后再问角标')
        self.assertEqual(turn['shown'], ['角标'])
        self.assertIn('角标何时显示？', turn['dialogue'])
        again = guided.resume(self.locate())
        self.assertEqual(path.read_text(encoding='utf8').count('角标何时显示？'), before + 1)
        self.assertEqual(again['revision'], turn['revision'])
        self.assertTrue(guided.answer(again, '角标', 'A')['review']['complete'])

    def test_corrected_premise_reopens_only_answered_dependents(self):
        from reply_merge import merge
        turn = merge(guided.start(self.locate(), self.topics()), bulk='全部采用')
        turn = guided.answer(turn, '摘要', 'A')
        self.assertTrue(turn['review']['complete'])
        turn = merge(turn, [dict(id='标题', raw='B', source='对话', correct=True)])
        self.capture(turn, '改为延时展示，重新核对摘要')
        self.assertEqual(turn['review']['formal'], ['标题', '作者', '正文'])
        self.assertFalse(turn['review']['complete'])
        self.assertEqual(turn['shown'], ['摘要'])
        self.assertIn('标题', turn['dialogue'])
        self.assertIn('摘要', turn['dialogue'])
        turn = guided.resume(self.locate())
        self.assertEqual(turn['shown'], ['摘要'])
        self.assertEqual(turn['record']['questions'][-1]['reply'], 'A')
        turn = guided.answer(turn, '摘要', 'B')
        self.assertTrue(turn['review']['complete'])
        self.assertEqual([h['raw'] for h in turn['record']['questions'][-1]['history']], ['A', 'B'])
        self.assertEqual(turn['record']['questions'][-1]['decisions']['结论']['value'], '延时显示')

    def test_uncertain_replies_keep_case_rules_unconfirmed(self):
        import qa_record as qa
        from test_clarification import fixture
        from reply_merge import merge
        for words, decision in [('待确认', 'deferred'), ('待产品确认', 'deferred'), ('不确定', 'unknown')]:
            with self.subTest(words=words):
                enter = lambda: self.locate(stages.CASE, 2, version=words)
                batch, questions = fixture()
                questions = [dict(q, evidence=['模拟 §1'], boundary='本批次', example_kind='hypothetical')
                             for q in questions]
                qa.start_record(enter(), '模拟公告', batch, questions)
                turn = merge(enter())
                path = Path(turn['path'])
                head, marker, tail = path.read_text(encoding='utf8').rpartition('**我的答复**')
                path.write_text(head + marker + '\n\n' + words + tail, encoding='utf8')
                turn = merge(turn, [dict(id='Q1', raw=words, source='对话')])
                self.capture(turn, '对话和手填' + words)
                rows = qa.read_record(enter())['questions'][:2]
                self.assertEqual([q['history'][-1]['decision'] for q in rows], [decision, decision])
                self.assertEqual([q['history'][-1]['source_ref'] for q in rows], ['对话', '手填'])
                self.assertNotIn('FOLLOW', turn['shown'])

    def test_case_session_handfill_round_and_conflict(self):
        import qa_record as qa
        from test_clarification import fixture
        from reply_merge import merge
        batch, questions = fixture()
        questions.insert(2, dict(questions[0], id='Q3', field='正文'))
        questions = [dict(q, reason='公告何时显示？', evidence=['模拟 §1'], boundary='本批次',
            example_kind='hypothetical', rationale='公告条款仅说明发布后展示',
            example='草稿不展示', options=['立即显示', '延时显示'], recommendation='发布后显示')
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

    def test_point_entry_preserves_handfill_and_rejects_old_display(self):
        sys.path.insert(0, str(SKILLS.parents[1] / 'skills/test-point-discovery/scripts'))
        import point_stages
        from reply_merge import merge
        topics = self.topics()
        c = self.locate()['candidate']
        turn = point_stages.enter(self.root, [c], topics=topics)
        self.fill(turn, '选B')
        turn = point_stages.enter(self.root, [c])
        self.assertEqual(turn['record']['questions'][0]['decisions']['结论']['value'], '延时显示')
        self.capture(turn, '手填选B，另开对话')
        newer = dict(c, version='修订稿')
        topics[1]['recommendation'] = '次日显示'
        point_stages.enter(self.root, [newer], topics=topics)
        with self.assertRaises(ValueError):
            merge(turn, bulk='采用剩余')
        fresh = point_stages.enter(self.root, [newer])
        fresh = merge(fresh, [dict(id='标题', raw='B', source='对话')], bulk='全部采用')
        self.assertEqual(fresh['shown'], ['摘要'])
        self.capture(fresh, '修订稿重新展示后采用')

    def test_unresolved_choice_is_not_authority(self):
        from reply_merge import merge
        turn = guided.start(self.locate(), self.topics())
        turn = merge(turn, [dict(id='标题', raw='不知道', source='对话')])
        turn = merge(turn, [dict(id='标题', raw='B', source='对话')])
        self.assertEqual(turn['review']['product'], ['标题'])
        self.assertNotIn('标题', turn['review']['formal'])

    def test_explicit_correct_cannot_adopt_unshown_followup(self):
        from reply_merge import merge
        turn = guided.start(self.locate(), self.topics())
        self.fill(turn, '选B')
        turn = merge(turn, [dict(id='标题', raw='A', source='对话')])
        self.assertEqual(turn['conflicts'], ['标题'])
        with self.assertRaises(ValueError):
            merge(turn, bulk='全部采用')
        with self.assertRaises(ValueError):
            guided.answer(turn, '标题', 'A')

    def test_premise_change_excludes_old_dependent_recommendation(self):
        from reply_merge import merge
        turn = guided.start(self.locate(), self.topics())
        turn = guided.answer(turn, '标题', 'A')
        turn = merge(turn, [dict(id='标题', raw='B', source='聊天', correct=True)], bulk='采用剩余')
        self.assertEqual(turn['shown'], ['摘要'])
        self.assertEqual(turn['review']['formal'], ['标题', '作者', '正文'])
        self.capture(turn, '修正前提并采用其他建议，摘要需重新核对')

    def test_case_same_turn_conflict_and_verify(self):
        import qa_record as qa
        from test_clarification import fixture
        from reply_merge import merge
        batch, questions = fixture()
        questions = [dict(q, reason='公告何时显示？', evidence=['模拟 §1'], boundary='本批次',
            example_kind='hypothetical', rationale='公告条款仅说明发布后展示',
            example='草稿不展示', options=['立即显示', '延时显示'], recommendation='发布后显示')
                     for q in questions]
        questions[1]['recommendation'] = '先向产品核实作者规则'
        enter = lambda: self.locate(stages.CASE, 2)
        qa.start_record(enter(), '模拟公告', batch, questions)
        turn = merge(enter())
        self.assertIn('第 1 题', turn['dialogue'])
        self.fill(turn, '采用')
        turn = merge(turn, [dict(id='Q1', raw='B', source='对话')], bulk='采用剩余')
        self.capture(turn, '手填采用，聊天选B，采用剩余核实办法')
        self.assertEqual(turn['conflicts'], ['Q1'])
        qs = qa.resume_record(enter())['state']['questions']
        self.assertEqual([r['raw'] for r in qs[0]['history'][-1]['alternatives']], ['采用', 'B'])
        self.assertEqual(qs[1]['history'][-1]['decision'], 'unknown')
        turn = merge(turn, [dict(id='Q1', raw='A', source='聊天', correct=True)])
        self.assertEqual(turn['shown'], ['Q2'])
        self.capture(turn, '明确改口 A')
    def test_previous_display_reused_across_conversations_before_new_presentation(self):
        sys.path.insert(0, str(SKILLS.parents[1] / 'skills/test-point-discovery/scripts'))
        import point_stages
        from reply_merge import merge
        original = point_stages.enter(self.root, [self.locate()['candidate']], topics=self.topics())
        self.capture(original, '模拟第1轮实际展示前三题')
        receipt = self.root / '模拟原轮展示回执.json'
        receipt.write_text(json.dumps(original, ensure_ascii=False), encoding='utf8')
        self.fill(original, '次日显示')
        del original
        with self.assertRaises(ValueError):
            merge(self.locate(), bulk='全部采用')
        turn = merge(json.loads(receipt.read_text(encoding='utf8')),
                     [dict(id='作者', raw='B', source='新对话')], bulk='采用剩余')
        self.capture(turn, '新对话直接回复第2题 B 并采用剩余，未再次展示')
        self.assertEqual(turn['shown'], ['摘要'])
        self.assertEqual(turn['record']['questions'][-1]['reply'], '')
        self.assertEqual([q['decisions']['结论']['value'] for q in turn['record']['questions'][:3]],
                         ['次日显示', '延时显示', '发布后显示'])
