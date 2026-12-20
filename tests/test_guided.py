"""Isolated, scripted examples. No production decisions or business calls."""
import json
import os
import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".agents/skills/test-grill-me/scripts"))
import guided


def topic(key, prompt, **extra):
    return dict(id=key, prompt=prompt, options={'A': '核实后补充', 'B': '搁置此项'},
                recommendation='先向产品核实规则再补充。', reason='现有说明未定义细节',
                tradeoff='等待答复会延后本项', example='产品确认后再编写相关预期',
                basis='模拟公告 §1', **extra)


class Guidance(unittest.TestCase):
    def test_followup_preserves_visible_order_and_business_basis(self):
        turn = guided.start(self.enter(), [topic('card', '何时已读？'),
            topic('list', '列表是否同步？', requires=['card'])])
        turn = guided.answer(turn, 'card', '打开详情')
        title = topic('title', '上限及超限处理？', parts=['上限', '超限处理'])
        title['basis'] = '模拟规则未注明。'
        turn = guided.start(turn, [title])
        turn = guided.answer(turn, 'title', '最多20字', parts={'上限': '最多20字'})
        self.assertEqual(turn['shown'], ['list', 'title'])
        self.assertNotIn('。，', turn['dialogue'])

    def test_only_pending_parts_are_asked_in_followup(self):
        question = topic('title', '标题上限和超限处理如何规定？', parts=['上限', '超限处理'])
        guided.apply_reply(question, '最多 20 字', parts={'上限': '最多 20 字'})
        text = guided.render(question)
        self.assertIn('超限处理', text)
        self.assertNotIn('上限', text)
        self.assertIn('推荐答案', text)
        self.assertEqual(question['decisions']['上限']['value'], '最多 20 字')

    def test_unknown_requires_disposition_before_product_referral(self):
        q = topic('read', '何时标记已读？')
        guided.apply_reply(q, '不知道')
        self.assertIn('如何处置', guided.render(q))
        self.assertNotIn('待产品确认', guided.render(q))
        self.assertEqual(guided.remaining(q), ['结论'])
        guided.apply_reply(q, '后续问产品')
        self.assertEqual(guided.remaining(q), [])
        self.assertEqual(q['decisions']['结论']['disposition'], '待产品确认')
        self.assertEqual(q['reply'], '不知道\n后续问产品')

    def setUp(self):
        from stage_records import CASE, locate
        demo = os.environ.get('GUIDED_DEMO')
        if demo:
            root = Path(tempfile.mkdtemp(dir=demo))
        else:
            scratch = tempfile.TemporaryDirectory()
            self.addCleanup(scratch.cleanup)
            root = Path(scratch.name)
        source = root / '模拟公告.md'
        source.write_text('模拟公告 §1 标题、作者、通知渠道、重试。§2 未问内容。', encoding='utf8')
        task = dict(owner=CASE, stage=2, task='模拟公告', scope='发布', version='v1',
                    resume='澄清', target=CASE, source=str(source))
        self.enter = lambda: locate(root, [task])
        self.trace = root / '模拟答复与实际输出.jsonl'

    def capture(self, words, result):
        item = dict(模拟输入=words, 输出=result['dialogue'], 停点=result['review'],
                    原件快照=Path(result['path']).read_text(encoding='utf8'))
        with self.trace.open('a', encoding='utf8') as log:
            log.write(json.dumps(item, ensure_ascii=False) + '\n')
        return item['原件快照']

    def test_rounds_readback_and_partial_recovery(self):
        topics = [topic('title', '标题上限和超限处理？', parts=['上限', '超限处理']),
                  topic('author', '显示作者吗？'),
                  topic('channel', '通知渠道？', requires=['author']),
                  topic('retry', '重试规则？', requires=['title'])]
        loc = guided.start(self.enter(), topics)
        first = self.capture('启动', loc)
        self.assertEqual(loc['shown'], ['title', 'author'])
        self.assertEqual(first.count('**我的答复**\n\n\n\n---'), 2)
        self.assertNotIn('通知渠道？', first)
        for field in ('推荐答案', '理由', '取舍', '假设例子', '依据', '可自定义', '显示作者吗？'):
            self.assertIn(field, first)
            self.assertIn(field, loc['dialogue'])
        again = guided.resume(self.enter())
        self.assertEqual(first, self.capture('只打开后关闭', again))
        loc = guided.answer(again, 'author', '显示作者')
        self.capture('显示作者', loc)
        self.assertIn('通知渠道？', loc['dialogue'])
        loc = guided.answer(loc, 'channel', '站内信')
        self.capture('站内信', loc)
        loc = guided.answer(loc, 'title', '最多 20 字', parts={'上限': '最多 20 字'})
        self.capture('最多 20 字', loc)
        loc = guided.resume(self.enter())
        self.assertEqual(loc['shown'], ['title'])
        self.assertIn('请补充超限处理', loc['dialogue'])
        self.assertNotIn('标题上限', loc['dialogue'])
        loc = guided.answer(loc, 'title', '不知道')
        self.capture('不知道', loc)
        self.assertIn('如何处置', loc['dialogue'])
        loc = guided.answer(loc, 'title', '后续问产品')
        final = self.capture('后续问产品', loc)
        self.assertIn('最多 20 字', final)
        self.assertIn('【待产品确认】', final)
        self.assertEqual(loc['shown'], [])
        audit = guided.audit(self.enter(), required=['missing'], dependencies={'channel': ['retry']})
        self.assertEqual(audit['unasked'], ['missing'])
        self.assertEqual(audit['formal'], ['author'])
        self.assertEqual(audit['blocked'], {'retry': ['title'], 'channel': ['retry']})
        self.assertEqual(audit['product'], ['title'])
        self.assertFalse(audit['complete'])

    def test_provisional_is_scoped_and_cannot_close_review(self):
        loc = guided.start(self.enter(), [topic('read', '何时清除未读？'), topic('sync', '同步规则？')])
        with self.assertRaises(ValueError):
            guided.answer(loc, 'read', '暂定打开后已读', disposition='暂定')
        loc = guided.answer(loc, 'read', '暂定打开后已读', disposition='暂定',
                            purpose='仅编写草稿', product_check='提交评审前核对产品说明')
        self.capture('暂定打开后已读，仅编写草稿，提交评审前核对产品说明', loc)
        loc = guided.answer(loc, 'sync', '搁置')
        self.capture('搁置', loc)
        self.assertEqual(loc['review']['provisional'], ['read'])
        self.assertEqual(loc['review']['deferred'], ['sync'])
        self.assertFalse(loc['review']['complete'])
        self.assertEqual(loc['shown'], [])

    def test_unverified_business_rule_can_only_recommend_verification(self):
        q = topic('read', '已读时机？', verify='请产品澄清查看是否要求详情成功加载。')
        q.update(recommendation='点击后标记已读。')
        loc = guided.start(self.enter(), [q])
        self.assertNotIn('点击后标记已读。', loc['dialogue'])
        self.assertIn('请产品澄清', loc['dialogue'])
        self.assertEqual(loc['review']['formal'], [])
        with self.assertRaises(ValueError):
            guided.start(loc, [topic('new', '预填？', reply='示例')])

    def test_followup_never_adopts_the_superseded_full_recommendation(self):
        q = topic('title', '标题规则？', parts=['上限', '超限处理'])
        guided.apply_reply(q, '最多 20 字', parts={'上限': '最多 20 字'})
        self.assertEqual(q['active_recommendation'], '请向产品核实超限处理后再补充。')
        with self.assertRaises(ValueError):
            guided.apply_reply(q, '采用')
        guided.apply_reply(q, '采用', parts={'超限处理': q['active_recommendation']},
                           disposition='待产品确认')
        self.assertEqual(q['history'][-1]['raw'], '采用')
        self.assertEqual(q['decisions']['上限']['value'], '最多 20 字')
