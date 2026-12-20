import os
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import test_t06_merge as base
import stage_records as stages
import qa_record as qa
from reply_merge import merge
from test_clarification import fixture
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'skills/test-point-discovery/scripts'))
import point_stages


class Interrupted(unittest.TestCase):
    locate, fill, topics = base.SimulatedReplies.locate, base.SimulatedReplies.fill, base.SimulatedReplies.topics

    def prepare(self, owner):
        base.SimulatedReplies.setUp(self)
        self.owner = owner
        if owner == stages.CASE:
            batch, questions = fixture()
            qa.start_record(self.locate(owner, 2), '模拟公告', batch,
                [dict(q, reason='公告何时显示？', evidence=['模拟 §1'], boundary='本批次',
                      example_kind='hypothetical', options=['立即显示', '延时显示'],
                      recommendation='发布后显示') for q in questions])
        else:
            self.c = self.locate()['candidate']
            point_stages.enter(self.root, [self.c], topics=self.topics())
        turn = self.resume()
        self.md = Path(turn['path'])
        self.meta = self.md.with_suffix('.json')
        return turn

    def resume(self):
        if self.owner == stages.POINT:
            return point_stages.enter(self.root, [self.c])
        return merge(self.locate(self.owner, 2))

    def log(self, words, dialogue):
        with (self.root / '模拟.jsonl').open('a', encoding='utf8') as f:
            f.write(json.dumps(dict(模拟输入=words, 输出=dialogue, 正文=self.md.read_text(encoding='utf8'),
                                    程序=json.loads(self.meta.read_bytes())), ensure_ascii=False)+'\n')

    def test_state_only_change_is_not_a_user_decision(self):
        for owner in (stages.POINT, stages.CASE):
            turn = self.prepare(owner)
            saved = merge(turn, [dict(id=turn['shown'][0], raw='B', source='聊天')])
            original = self.meta.read_bytes()
            altered = json.loads(original)
            if owner == stages.CASE:
                altered['case_sessions'][0]['events'][-1]['payload'][0]['decision'] = 'formal-edited'
            else:
                altered['questions'][0]['decisions']['结论']['value'] = '误改'
            self.meta.write_bytes(json.dumps(altered).encode())
            before = [p.read_bytes() for p in (self.md, self.meta)]
            answer = self.resume()
            self.log('模拟仅程序记录变化', answer['dialogue'])
            self.assertEqual(answer['status'], 'blocked')
            self.assertEqual(before, [p.read_bytes() for p in (self.md, self.meta)])
            self.meta.write_bytes(original)
            self.assertEqual(saved['revision'], self.resume()['revision'])

    def test_interrupted(self):
        for owner in (stages.POINT, stages.CASE):
            for stop in ('before', 'partial', 'readback'):
                with self.subTest(owner=owner, stop=stop):
                    turn = self.prepare(owner)
                    self.log('开始', turn['dialogue'])
                    self.fill(turn, '次日展示')
                    replace, read = os.replace, Path.read_bytes
                    changed = set()
                    def interrupt(src, dst):
                        if Path(dst) in (self.md, self.meta):
                            if stop == 'before' or (stop == 'partial' and changed):
                                raise OSError(stop)
                            changed.add(Path(dst))
                        replace(src, dst)
                    def check(path):
                        if stop == 'readback' and len(changed) == 2 and path in changed:
                            raise OSError(stop)
                        return read(path)
                    key = turn['shown'][1]
                    with patch('os.replace', interrupt), patch.object(Path, 'read_bytes', check):
                        with self.assertRaises(OSError) as err:
                            merge(turn, [dict(id=key, raw='B', source='聊天')])
                    self.log('手填次日展示，聊天 B，模拟中断 '+stop, str(err.exception))
                    for word in ('已核实','待保存', '核实发布'):
                        self.assertIn(word, str(err.exception))
                    source = self.root / '公告.md'
                    source.rename(self.root / '暂缺')
                    blocked = self.resume()
                    self.log('缺少来源', blocked['dialogue'])
                    self.assertEqual('blocked', blocked['status'])
                    (self.root / '暂缺').rename(source)
                    saved = self.resume()
                    self.log('补回资料，新对话', saved['dialogue'])
                    self.assertEqual(['次日展示','B'], [q['reply'] for q in saved['record']['questions'][:2]])
                    self.assertNotIn(key, saved['shown'])
                    self.assertTrue(saved['shown'])
                    self.assertEqual(self.resume()['revision'], saved['revision'])
                    self.assertNotIn('tca-event', self.md.read_text(encoding='utf8'))
