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
            qa.start_record(first, '模拟公告', self.batch, self.questions)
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


if __name__ == '__main__':
    unittest.main()

