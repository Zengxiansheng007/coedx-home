"""Stage 4 admission and isolated handoff, simulated users only."""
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
from extension import build_extension
from partial_merge import merge_reviewed
from p0_evidence import approve_p0_scope
import report_reconciliation as intake
from test_extension import expansion


class Admission(unittest.TestCase):
    def test_bare_continue_does_not_start_extension(self):
        args = expansion()
        args[3]['manual_start']['actual_reply'] = '确认并继续。'
        with self.assertRaises(ValueError):
            build_extension(*args, mode='simulation')

    def test_report_to_handoff(self):
        if os.getenv('TGR_T10_DEMO'):
            root = Path(os.environ['TGR_T10_DEMO']).resolve()
            root.mkdir()
        else:
            temp = tempfile.TemporaryDirectory(dir=Path.cwd())
            self.addCleanup(temp.cleanup)
            root = Path(temp.name)

        def write(name, value):
            (root / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
            return root / name

        def locate(stage, draft):
            return stages.locate(root, [dict(task='模拟公告', owner=stages.CASE,
                stage=stage, scope='保存', version='v1', source='范围.json', draft=draft,
                resume='等待核对', target='模拟公告保存批次')])

        def snapshot(name, loc):
            (root / name).write_bytes(Path(loc['path']).read_bytes())

        full, _, reports, request, design = expansion()
        full['questions'] = []
        for case, report, title in zip(full['cases'], reports, ['编辑公告', '关联公告']):
            case['title'] = title
            case['module_path'][3] = '公告'
            report['module_path'] = case['module_path']
        for case in design['candidates']:
            case['module_path'][3] = '公告'
        baseline = approve_p0_scope(full, 'synthetic-round', ['EDIT', 'LINK'], '模拟批准两条公告 P0')
        write('范围.json', baseline)
        catalog = write('隔离总稿.json', full)
        before = catalog.read_bytes()
        report = locate(4, catalog.name)
        qa.start_record(report, '模拟公告', full, [])
        snapshot('01-核对前.md', report)
        attachment = root / '保存观察.txt'
        proof = reports[1]['evidence'][0]
        proof['path'] = attachment.name
        attachment.write_text(proof['content'], encoding='utf-8')
        paths = [write(r['case_id'] + '.json', r) for r in reports]
        originals = [p.read_bytes() for p in paths]
        request['manual_start'] = dict(actual_reply='模拟：确认并继续', baseline_id=baseline['id'])

        def check(allowed):
            return intake.reconcile_stage(report, full, baseline, paths, request,
                                          authorized_paths=allowed, mode='simulation')

        missing = check(paths)
        self.assertFalse(missing['check']['can_extend'])
        self.assertEqual([c['execution_status'] for c in missing['check']['cases']], ['passed', 'pending_check'])
        self.assertFalse(missing['needs_selection'])
        self.assertIn('LINK', missing['chat'])
        self.assertIn('返回', missing['chat'])
        snapshot('02-缺附件.md', report)
        del request['manual_start']
        allowed = paths + [attachment]
        waiting = check(allowed)
        self.assertEqual(waiting['check']['blockers'], ['manual_start_required'])
        self.assertIn('启动', waiting['chat'])
        self.assertIn('返回', waiting['chat'])
        snapshot('03-待启动.md', report)
        for words in ('不要启动 P1/P2', '暂不扩写', '讨论 P1/P2', '是否开始 P1/P2？',
                      '启动 P3', '开始复核 P1/P2 报告', '启动 P1/P2 执行'):
            request['manual_start'] = dict(actual_reply=words, baseline_id=baseline['id'])
            with self.subTest(words=words):
                self.assertEqual(check(allowed)['check']['blockers'], ['manual_start_required'])
        raw = '模拟：启动公告 P1/P2 扩写'
        qa.advance_record(report, 'record_note', dict(actual_reply=raw, source_ref='模拟第3轮'))
        request['manual_start'] = dict(actual_reply=raw, baseline_id=baseline['id'])
        ready = check(allowed)
        self.assertTrue(ready['check']['can_extend'])
        self.assertIn('可进入', ready['chat'])
        self.assertEqual(originals, [p.read_bytes() for p in paths])
        snapshot('04-符合准入.md', report)
        ext = locate(5, catalog.name)
        qa.enter_stage(ext, report)
        args = full, baseline, ready['reports'], request, design
        batch = build_extension(*args, mode='simulation')['batch']
        questions = [dict(q, id='EXT' + str(i), depends_on=[], options=['P1', 'P2'],
                          recommendation='P1', rationale='公告保存风险高', example='模拟公告标题',
                          affected_checks=['LOW-CHECK', 'HIGH-CHECK'], target_paths=q['suggested_target_paths'],
                          evidence=['模拟扩写设计'], boundary='仅当前扩写', example_kind='hypothetical')
                     for i, q in enumerate(batch['questions'])]
        envelope = dict(zip(('catalog', 'baseline', 'reports', 'entry_request', 'design'), args))
        payload = dict(mode='simulation', questions=questions, source_ref=report['path'], envelope=envelope)
        attachment.write_text('模拟：原件已变', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '返回'):
            qa.advance_record(ext, 'start_extension', payload)
        attachment.write_text(proof['content'], encoding='utf-8')
        qa.advance_record(ext, 'start_extension', payload)
        snapshot('05-扩写前.md', ext)
        qa.advance_record(ext, 'respond', [dict(question_id=q['id'], decision='formal',
                          actual_reply='模拟：上下界都按 P1', updates=[], source_ref='模拟第4轮',
                          interpretation='本批次公告标题长度') for q in questions])
        snapshot('06-扩写后.md', ext)
        self.assertIn('上下界都按 P1', Path(ext['path']).read_text(encoding='utf-8'))
        self.assertEqual((root / '04-符合准入.md').read_bytes(), Path(report['path']).read_bytes())
        state = qa.advance_record(ext, 'summarize')
        state = qa.advance_record(ext, 'apply_summary', dict(summary_id=state['summary']['id'],
                                  confirmed=True, actual_reply='模拟：同意本批汇总并继续'))
        review = locate(3, write('具体稿.json', state['batch']).name)
        qa.enter_stage(review, ext)
        version = state['batch']['content_version']
        reviewed = qa.advance_record(review, 'review', dict(content_version=version, approved=True,
                           actual_reply='模拟：通过两条具体稿', case_ids=['LOW', 'HIGH']))
        self.assertEqual(reviewed['actions'], [])
        self.assertEqual(catalog.read_bytes(), before)
        self.assertTrue(all(c['execution_status'] == 'not_run' for c in reviewed['batch']['cases']))
        snapshot('07-仅批准.md', review)
        handoff = locate(7, write('批准稿.json', reviewed['batch']).name)
        qa.enter_stage(handoff, review)
        instruction = dict(kind='merge_instruction', case_ids=['LOW'], actual_reply='模拟：仅合并下界到隔离副本',
                           content_version=version, baseline_version=full['content_version'])
        state = qa.advance_record(handoff, 'record_actions', [instruction])
        self.assertIn(instruction['actual_reply'], Path(handoff['path']).read_text(encoding='utf-8'))
        result = merge_reviewed(full, state['batch'], state['actions'][0], target_kind='isolated')
        write('08-隔离合并.json', result)
        self.assertEqual(result['execution'], 'not_started')
        self.assertEqual([c['id'] for c in result['catalog']['cases']], ['EDIT', 'LINK', 'OTHER', 'LOW'])
        self.assertEqual(catalog.read_bytes(), before)
