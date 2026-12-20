"""Synthetic conversations. No external execution or change to a report."""
import os
import sys
import tempfile
import unittest
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills/test-point-discovery/scripts"))
sys.path.insert(0, str(ROOT / ".agents/skills/test-grill-me/scripts"))
import stage_records as stages
import guided
import manual_entry


class Manual(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.environ.get("MANUAL_DEMO", temp.name)) / self._testMethodName
        self.root.mkdir()
        self.report = self.root / "执行报告.json"
        self.report.write_text('{"模拟判定":"未通过","P1":"无接收截图","P2":"待核对"}', encoding="utf8")
        self.rule = self.root / "业务规则.md"
        self.rule.write_text("模拟资料，公告可发至 APP，范围待确认。", encoding="utf8")
        case = dict(task="模拟公告", scope="公告接收", owner=stages.CASE, stage=4,
                    source=self.report.name, version="v1", resume="核对原报告", draft="批次.json")
        review = dict(case, owner=stages.MANUAL, stage=1, resume="复核现场证据", draft=None)
        point = dict(review, owner=stages.POINT, source=self.rule.name, resume="确认接收范围")
        self.candidates = [case, review, point]

    def test_explicit_review_only(self):
        choices = manual_entry.enter(self.root, self.candidates, "continue", pending="模拟选 A")
        self.assertEqual(choices["status"], "ambiguous")
        self.assertEqual(choices["pending"], "模拟选 A")
        self.assertEqual(len(choices["candidates"]), 2)
        wrong = manual_entry.enter(self.root, self.candidates, "p0-report", {"owner": stages.MANUAL})
        self.assertEqual(wrong["status"], "blocked")
        self.assertFalse((self.root / "docs").exists())

    def trace(self, loc, text):
        self.assertEqual(loc["status"], "ready", loc["dialogue"])
        self.assertIn(loc["path"], loc["dialogue"])
        with (self.root / "模拟逐轮对话与快照.md").open("a", encoding="utf8") as log:
            log.write(f"## 模拟输入 · {text}\n\n{loc['dialogue']}\n\n### 当前记录\n\n")
            log.write(Path(loc["path"]).read_text(encoding="utf8"))
        return loc

    def test_three_entries(self):
        sys.path.insert(0, str(ROOT / ".agents/skills/test-case-authoring/scripts"))
        import qa_record as qa
        from test_clarification import fixture
        batch, questions = fixture()
        case = self.candidates[0]
        (self.root / case["draft"]).write_text(json.dumps(batch), encoding="utf8")
        before = self.report.read_bytes()
        original = stages.locate(self.root, [dict(case, stage=1, source=self.rule.name)])
        qa.start_record(original, case["task"], batch, [dict(q, evidence=["模拟公告需求"], boundary="仅公告接收",
            example_kind="hypothetical", reason="核对接收规则") for q in questions[:2]])
        report = stages.locate(self.root, [case])
        qa.enter_stage(report, original)
        qa.advance_record(report, "record_note", dict(actual_reply="模拟答复，先核对完整范围", source_ref="模拟第1轮"))
        report = self.trace(manual_entry.enter(self.root, self.candidates, "p0-report"), "接着核对 P0 准入")
        self.assertIn("P0 报告核对", report["dialogue"])
        snapshot = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file() and "快照" not in p.name}
        for n, item in enumerate(("接收截图", "设备版本", "接收时间", "消息标题", "已读状态",
                                  "发送回执", "对象范围", "列表刷新", "重复通知"), 1):
            topic = dict(id=item, prompt=f"P1/P2 的{item}证据是否充分？", options={"A":"充分", "B":"补证"},
                         recommendation=f"先核对{item}原件", reason="避免误判", tradeoff="需等待原件",
                         example=f"核对{item}的相关截图", basis=f"执行报告，另参见{report['path']}")
            review = self.trace(manual_entry.enter(self.root, self.candidates, "execution-review",
                                                   topics=[topic]), "单独复核 P1/P2 的" + item)
            self.assertIn("执行结果复核", review["dialogue"])
            self.assertIn(f"第 {n} 题", review["dialogue"])
            raw = "模拟答复，补证" + item
            review = self.trace(guided.answer(review, item, raw, source="模拟用户"), raw)
        self.assertEqual(len(review["review"]["formal"]), 9)
        self.assertEqual(review["shown"], [])
        snapshot.update({p: p.read_bytes() for p in Path(review["path"]).parent.glob("test-grill-me-1.*")})
        rule = dict(topic, id="对象范围", prompt="APP 的接收对象如何确定？", options={"A":"指定人", "B":"全员"},
                    recommendation="先核对 APP 接收名单", example="例如仅指定人可见", basis=self.rule.name)
        app = self.trace(manual_entry.enter(self.root, self.candidates, "business-rules", topics=[rule]),
                         "梳理 APP 接收规则")
        self.assertIn("第 1 题", app["dialogue"])
        self.assertEqual(len({report["path"], review["path"], app["path"]}), 3)
        self.assertEqual(len(app["record"]["questions"]), 1)
        self.assertEqual(app["record"]["questions"][0]["reply"], "")
        resumed = self.trace(manual_entry.enter(self.root, self.candidates, "continue",
                             {"owner": stages.CASE, "stage": 4}), "返回 P0，停在核对完整范围")
        self.assertEqual(report["path"], resumed["path"])
        self.assertEqual(report["case"], resumed["case"])
        self.assertEqual(before, self.report.read_bytes())
        for p, data in snapshot.items():
            self.assertEqual(data, p.read_bytes(), str(p))
        self.report.write_bytes(before + b" ")
        drift = manual_entry.enter(self.root, self.candidates, "p0-report")
        self.assertEqual(drift["status"], "blocked")
        self.report.write_bytes(before)
