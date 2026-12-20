import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / '.agents/skills'
sys.path[:0] = [str(SKILLS / name / 'scripts') for name in ('test-case-authoring', 'test-grill-me')]
import qa_record as qa
import stage_records as stages
from test_clarification import fixture


class StageCases(unittest.TestCase):
    """Only synthetic Chinese turns and disposable candidate copies."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.batch, questions = fixture()
        self.questions = [dict(q, reason='公告保存范围如何处理？', evidence=['模拟需求第1条'],
                               example_kind='hypothetical', boundary='影响本批次') for q in questions[:2]]
        for scope in ('创建', '编辑'):
            (self.root / (scope + '.md')).write_text('模拟公告需求', encoding='utf-8')
            (self.root / (scope + '.json')).write_text(json.dumps(self.batch), encoding='utf-8')

    def locate(self, scope, stage):
        return stages.locate(self.root, [dict(task='模拟公告', owner=stages.CASE,
            stage=stage, scope=scope, version='初稿', source=scope + '.md',
            draft=scope + '.json', resume='待核对', target='回到本批次')])

    def test_switch_and_return(self):
        for scope in ('创建', '编辑'):
            first = self.locate(scope, 2)
            opened = qa.start_record(first, '模拟公告', self.batch, self.questions)
            self.assertIn('第 1 题' if scope == '创建' else '第 3 题', opened['chat'])
            for text in (opened['chat'], Path(first['path']).read_text(encoding='utf-8')):
                self.assertNotIn('Q1：', text)
                self.assertNotIn("['模拟需求第1条']", text)
                self.assertIn('模拟需求第1条', text)
            qa.advance_record(first, 'respond', [dict(question_id='Q1', decision='formal',
                actual_reply='模拟确认' + scope, source_ref='模拟用户第1轮', interpretation='仅本批次')])
            review = self.locate(scope, 3)
            qa.enter_stage(review, first)
            feedback = self.locate(scope, 6)
            qa.enter_stage(feedback, review)
            qa.advance_record(feedback, 'record_note', dict(actual_reply='模拟意见' + scope, source_ref='模拟第2轮'))
            self.assertEqual(qa.read_notes(feedback)[-1]['payload']['actual_reply'], '模拟意见' + scope)
        first = self.locate('创建', 2)
        path = Path(first['path'])
        self.assertEqual([q['number'] for q in first['record']['questions']], [1, 2, 3, 4])
        self.assertEqual(len(list(path.parent.glob('*.md'))), 3)
        self.assertNotIn('tca-event', path.read_text(encoding='utf-8'))
        self.assertIn('模拟确认编辑', path.read_text(encoding='utf-8'))
        current = qa.resume_record(first)['state']
        self.assertEqual(current['round_ids'], ['Q2'])
        self.assertEqual(current['questions'][0]['history'][0]['actual_reply'], '模拟确认创建')
        self.assertNotIn('模拟确认创建', Path(review['path']).read_text(encoding='utf-8'))
        self.assertIn(path.name, Path(review['path']).read_text(encoding='utf-8'))


    def test_report_extension_and_handoff(self):
        from test_extension import expansion
        from extension import build_extension
        source = self.locate('创建', 1)
        qa.start_record(source, '模拟公告', self.batch, self.questions)
        report = self.locate('创建', 4)
        qa.enter_stage(report, source)
        qa.advance_record(report, 'record_note', dict(actual_reply='模拟选择本轮完整报告', source_ref='模拟用户'))
        from report_reconciliation import reconcile_stage
        args = expansion()
        paths = []
        for i, entry in enumerate(args[2]):
            path = self.root / f'P0-{i}.json'
            path.write_text(json.dumps(entry), encoding='utf-8')
            paths.append(path)
        checked = reconcile_stage(report, args[0], args[1], paths, args[3], authorized_paths=paths, mode='simulation')
        self.assertTrue(checked['check']['can_extend'])
        extension = self.locate('创建', 5)
        qa.enter_stage(extension, report)
        batch = build_extension(*args, mode='simulation')['batch']
        questions = [dict(q, id='EXT' + str(i), depends_on=[], options=['P1', 'P2'],
                          recommendation='P1', rationale='模拟风险', example='模拟公告',
                          affected_checks=['LOW-CHECK'], target_paths=q['suggested_target_paths'],
                          evidence=['模拟扩写设计'], boundary='仅当前扩写', example_kind='hypothetical')
                     for i, q in enumerate(batch['questions'])]
        envelope = dict(zip(('catalog', 'baseline', 'reports', 'entry_request', 'design'), args))
        payload = dict(mode='simulation', questions=questions, source_ref=report['path'])
        before = Path(extension['path']).read_bytes()
        with self.assertRaises(ValueError):
            qa.advance_record(extension, 'start_extension', dict(payload, envelope=dict(envelope, reports=[])))
        self.assertEqual(Path(extension['path']).read_bytes(), before)
        state = qa.advance_record(extension, 'start_extension', dict(payload, envelope=envelope))
        self.assertEqual(state['prior_stages'][0]['questions'][0]['id'], 'Q1')
        self.assertEqual(qa.read_notes(extension)[0]['payload']['actual_reply'], '模拟选择本轮完整报告')
        candidate = self.root / '扩写.json'
        candidate.write_text(json.dumps(state['batch']), encoding='utf-8')
        evidence = self.root / '报告.json'
        evidence.write_text(json.dumps(dict(zip(('catalog', 'baseline', 'reports', 'request'), args[:4]),
                                            mode='simulation')), encoding='utf-8')
        qa.checkpoint_record(extension, 'p1-p2', candidate, [dict(path=self.root / '创建.md', question_ids=['Q1'])],
                             '模拟等待用户确认', extension_evidence=evidence)
        self.assertEqual(qa.resume_record(extension)['conflicts'], [])
        target = stages.locate(self.root, [dict(extension['candidate'], stage=7, draft='扩写.json')])
        self.assertEqual(qa.enter_stage(target, extension)['batch'], state['batch'])
        self.assertEqual(len(list(Path(target['path']).parent.glob('*.md'))), 4)
        evidence.write_text('{}', encoding='utf-8')
        self.assertTrue(qa.resume_record(target)['conflicts'])

    def test_review_version_and_close(self):
        first = self.locate('创建', 2)
        qa.start_record(first, '模拟公告', self.batch, self.questions)
        qa.advance_record(first, 'respond', [dict(question_id=q['id'], decision='formal',
            actual_reply='模拟确认' + q['id'], source_ref='模拟用户', interpretation='仅本批次')
            for q in self.questions])
        case_id = self.batch['cases'][0]['id']
        branch = dict(id='B1', topic='保存', source='模拟需求', dependencies=[], status='resolved',
                      basis='模拟确认', next_step='单独评审', case_ids=[case_id])
        qa.advance_record(first, 'record_coverage', dict(scope=dict(batch_cases=[case_id], direct_dependencies=[],
            p0_scope_ref='模拟P0'), sources=[dict(ref='模拟需求', finding='本批次保存')],
            history_basis='模拟已答', branches=[branch], conclusion='已覆盖'))
        state = qa.advance_record(first, 'summarize')
        state = qa.advance_record(first, 'apply_summary', dict(summary_id=state['summary']['id'],
                                  confirmed=True, actual_reply='模拟确认并继续'))
        self.assertEqual(state['batch']['cases'][0]['review_status'], 'pending')
        draft = self.root / '更新稿.json'
        draft.write_text(json.dumps(state['batch']), encoding='utf-8')
        sources = [dict(path=self.root / '创建.md')]
        qa.checkpoint_record(first, 'p0', draft, sources, '模拟等评审')
        review = stages.locate(self.root, [dict(first['candidate'], stage=3, draft=draft.name)])
        qa.enter_stage(review, first)
        with self.assertRaises(ValueError):
            qa.advance_record(review, 'review', dict(approved=True, content_version='旧版本',
                              actual_reply='模拟旧稿确认', case_ids=[case_id]))
        approval = dict(approved=True, content_version=state['batch']['content_version'],
                        actual_reply='模拟同版确认', case_ids=[case_id])
        final = qa.advance_record(review, 'review', approval)
        self.assertEqual(final['batch']['cases'][0]['review_status'], 'approved')
        saved = self.root / '评审稿.json'
        saved.write_text(json.dumps(final['batch']), encoding='utf-8')
        closed = qa.close_record_scope(review, saved, [case_id], ['B1'])
        self.assertEqual(closed['batch'], final['batch'])
        self.assertIn('模拟同版确认', Path(review['path']).read_text(encoding='utf-8'))

    def test_manual_and_drift(self):
        loc = self.locate('创建', 2)
        qa.start_record(loc, '模拟公告', self.batch, self.questions)
        path = Path(loc['path'])
        def answer(raw):
            return qa.advance_record(loc, 'respond', [dict(question_id='Q1', decision='formal',
                actual_reply=raw, source_ref='手填第1题', interpretation='仅本批次')])
        path.write_text(path.read_text(encoding='utf-8').replace('**我的答复**', '**我的答复**\n\n模拟手填', 1), encoding='utf-8')
        before = path.read_bytes()
        with self.assertRaises(ValueError):
            answer('错误覆盖')
        self.assertEqual(path.read_bytes(), before)
        saved = answer('模拟手填')
        self.assertEqual(path.read_text(encoding='utf-8').count('模拟手填'), 1)
        ref = saved['questions'][0]['history'][0]['qa_ref']
        self.assertIn(ref.split('#')[1], path.read_text(encoding='utf-8'))
        downstream = self.locate('创建', 3)
        qa.enter_stage(downstream, loc)
        with self.assertRaises(ValueError):
            qa.advance_record(downstream, 'start_feedback', {})
        before = path.read_bytes()
        meta = path.with_suffix('.json')
        original = meta.read_bytes()
        for file, old in ((path, before), (meta, original), (self.root / '创建.json', (self.root / '创建.json').read_bytes()),
                          (self.root / '创建.md', (self.root / '创建.md').read_bytes())):
            changed = old.replace('模拟手填'.encode(), '改写原答复'.encode(), 1) if old in (before, original) else old + b' '
            file.write_bytes(changed)
            with self.assertRaises(ValueError):
                qa.read_record(downstream)
            self.assertEqual(file.read_bytes(), changed)
            file.write_bytes(old)
        self.assertEqual(qa.read_record(loc), saved)

    def test_path_compatibility(self):
        path = self.root / '历史问答.md'
        from clarification import start_grill
        first = dict(action='start', task_id='旧任务', path=str(path.resolve()), batch=self.batch,
                     questions=self.questions, display=start_grill(self.batch, self.questions)['chat'])
        raw = '# 任务问答记录\n\n实际答复以本文件事件原文为准；候选及程序状态由此推导。\n\n## 记录 1 · start\n\n' + first['display'] + '\n\n```tca-event\n' + json.dumps(first, ensure_ascii=False, sort_keys=True) + '\n```\n'
        path.write_text(raw, encoding='utf-8')
        self.assertEqual(qa.read_record(path)['batch'], self.batch)
        path.write_text(raw.replace('公告保存', '改写原题', 1), encoding='utf-8')
        with self.assertRaises(ValueError):
            qa.read_record(path)
        path = self.root / '兼容新问答.md'
        qa.start_record(path, '模拟公告', self.batch, self.questions)
        qa.advance_record(path, 'record_note', dict(actual_reply='模拟意见', source_ref='模拟用户'))
        self.assertNotIn('tca-event', path.read_text(encoding='utf-8'))
        self.assertEqual(qa.read_notes(path)[0]['payload']['actual_reply'], '模拟意见')


if __name__ == '__main__':
    unittest.main()

