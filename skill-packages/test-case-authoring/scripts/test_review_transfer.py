import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from task_scope import open_task


class Transfer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.directory = self.root / "session"
        self.kind = "case" if "case" in Path(__file__).resolve().parents[1].name else "point"
        self.current = dict(kind=self.kind, object="文档", module="编辑", version="2",
                            items=[dict(id="A", rule="保存两次", locator="清单/保存")])

    def start(self, text):
        return open_task(text, self.current, self.directory,
                         query=lambda s: dict(requested_scope=s, scope={"module": "编辑"}, hits=[], actions_taken=0))

    def html(self):
        return (self.directory / "review.html").read_text(encoding="utf-8")

    def test_selection_creates_live_html_and_read_only_findings_stay_open(self):
        self.start("只评现稿")
        self.assertIn("清单/保存", self.html())
        self.assertIn("只评现稿", self.html())
        from review_transfer import record, publish
        record(self.directory, [dict(id="F", item="A", category="冲突", detail="稿件漏写<script>",
                                     locator="清单/保存", source="约定第 2 条")])
        self.assertIn("稿件漏写&lt;script&gt;", self.html())
        with self.assertRaisesRegex(ValueError, "只读"):
            publish(self.directory, self.root / "target", dialogue={})
        self.assertIn("跟踪中", self.html())
        self.assertFalse((self.root / "target").exists())


    def prepare(self):
        self.current["items"] += [dict(id="B", rule="查看历史", locator="历史")]
        self.start("全量核对现稿")
        self.source = self.root / "requirements.md"
        self.source.write_text("保存两次\n查看历史", encoding="utf-8")
        self.draft = self.root / "业务.md"
        self.draft.write_text("# 文档\n- 保存两次\n  - 查看历史\n", encoding="utf-8")
        self.locations = {"A": [2, 2], "B": [3, 3]}
        self.findings = [
            dict(id=str(n), item=key, category="独立结果", detail=rule, locator=key+"/结果", source="条款"+key,
                 disposition="保留", coverage="已覆盖", original=dict(path=str(self.source), quote=rule),
                 quote=rule)
            for n, (key, rule) in enumerate([("A", "保存两次"), ("B", "查看历史")])]
        self.target = self.root / "catalog"
        self.qa = self.root / "qa.md"
        self.qa.write_text("模拟同意两条并写回\n", encoding="utf-8")

    def approval(self, binding, **change):
        decision = dict(task="文档", version="2", scope=["A", "B"], quote="模拟同意两条并写回", lines=[1, 1],
                        actions=["approve_review","write_back"], receipt=binding, approved=["0", "1"])
        return dict(qa=str(self.qa), decisions=[dict(decision, **change)])

    def test_draft_binding_and_exact_confirmation_are_required_for_every_finding(self):
        self.prepare()
        from review_transfer import record, bind, publish
        record(self.directory, self.findings)
        receipt = bind(self.directory, self.draft, self.locations)
        for delta in [dict(version="1"), dict(scope=["B","A"]), dict(actions=["approve_review"]),
                      dict(approved=["0"]), dict(receipt="stale")]:
            with self.assertRaises(ValueError):
                publish(self.directory, self.target, dialogue=self.approval(receipt, **delta))
            self.assertFalse(self.target.exists())
        self.draft.write_text("替换稿件", encoding="utf-8")
        with self.assertRaises(ValueError):
            publish(self.directory, self.target, dialogue=self.approval(receipt))
        self.assertIn("跟踪中", self.html())


    def test_isolated_total_reopens_both_backlinks_without_html(self):
        self.prepare()
        from review_transfer import record, bind, publish, readback
        record(self.directory, self.findings)
        binding = bind(self.directory, self.draft, self.locations)
        publish(self.directory, self.target, dialogue=self.approval(binding))
        self.assertIn("已废弃", self.html())
        article = readback(self.target, "2", ["A", "B"])
        self.assertEqual(article["results"]["A"][0]["original"]["quote"], "保存两次")
        self.assertEqual(article["results"]["B"][0]["quote"], "查看历史")
        self.assertEqual(len(list(self.target.glob("*.json"))), 1)
        self.assertEqual(len(list(self.target.glob("*.md"))), 1)
        page = next(self.target.glob("*.md"))
        self.assertIn("保存两次", page.read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError, "选区外"):
            readback(self.target, "2", ["D"])
        page.write_text("wrong", encoding="utf-8")
        with self.assertRaises(ValueError):
            readback(self.target, "2", ["A", "B"])

    def test_bad_evidence_does_not_retire_temporary_page(self):
        self.prepare()
        from review_transfer import record, bind, publish
        self.findings[0]["evidence"] = [dict(path=str(self.source), sha256=hashlib.sha256(
            self.source.read_bytes()).hexdigest(), locator="第1条")]
        record(self.directory, self.findings)
        binding = bind(self.directory, self.draft, self.locations)
        self.source.write_text("保存两次\n查看历史\n记录被替换", encoding="utf-8")
        with self.assertRaises(ValueError):
            publish(self.directory, self.target, dialogue=self.approval(binding))
        self.assertIn("跟踪中", self.html())


    def test_same_quote_on_another_item_does_not_cover_the_whole_selected_business(self):
        self.prepare()
        from review_transfer import record, bind
        record(self.directory, self.findings)
        self.draft.write_text("# 文档\n- 保存两次\n  - 查看历史\n", encoding="utf-8")
        trace = self.root / "trace.json"
        trace.write_text(json.dumps(dict(version="2", cases=[
            dict(id="A", steps=[dict(id="S", action="保存两次", data="文档", expected="成功")]),
            dict(id="B", steps=[])])), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "步骤|选区"):
            bind(self.directory, self.draft, self.locations, trace=trace)

    def test_missing_parent_blocks_both_selected_cases_before_disposal(self):
        if self.kind != "case":
            self.skipTest("only case deliveries have a source catalog")
        self.prepare()
        from review_transfer import record, bind
        record(self.directory, self.findings)
        (self.root / "agent.json").write_text(json.dumps(dict(
            case_ids=["A", "B"], content_version="2", source_catalog="source-catalog.json")), encoding="utf-8")
        draft = self.draft.rename(self.root / "xmind.md")
        with self.assertRaisesRegex(ValueError, "父目录.*A.*B"):
            bind(self.directory, draft, self.locations)
        self.assertIn("跟踪中", self.html())

    def test_unresolved_risk_and_replaced_original_rejected(self):
        self.prepare()
        from review_transfer import record, bind, publish
        self.findings[-1].pop("disposition")
        record(self.directory, self.findings)
        binding = bind(self.directory, self.draft, self.locations)
        with self.assertRaisesRegex(ValueError, "未处置"):
            publish(self.directory, self.target, dialogue=self.approval(binding))
        self.assertIn("跟踪中", self.html())


    def test_missing_independent_result_cannot_be_replaced_by_a_risk(self):
        self.current["items"][0]["outcomes"] = ["A1", "A2"]
        self.prepare()
        self.findings[0]["outcome"] = "A1"
        self.findings[1]["category"] = "风险"
        from review_transfer import record, bind, publish
        record(self.directory, self.findings)
        receipt = bind(self.directory, self.draft, self.locations)
        with self.assertRaisesRegex(ValueError, "A2"):
            publish(self.directory, self.target, dialogue=self.approval(receipt))
        self.assertIn("跟踪中", self.html())

    def test_file_changed_after_formal_readback_reports_the_affected_item(self):
        self.prepare()
        from review_transfer import record, bind, publish, readback
        record(self.directory, self.findings)
        binding = bind(self.directory, self.draft, self.locations)
        publish(self.directory, self.target, dialogue=self.approval(binding))
        self.source.write_text("已失效", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "A.*结果"):
            readback(self.target, "2", ["A"])

    def test_shown_selected_order_preserved_on_merge_and_unselected_kept(self):
        self.prepare()
        from review_transfer import record, bind, publish, readback
        record(self.directory, self.findings)
        binding = bind(self.directory, self.draft, self.locations)
        publish(self.directory, self.target, dialogue=self.approval(binding))
        self.current["version"] = "3"
        self.current["items"] = self.current["items"][:1]
        self.directory = self.root / "next"
        self.start("全量核对")
        record(self.directory, self.findings[:1])
        binding = bind(self.directory, self.draft, {"A": [2, 2]})
        approval = self.approval(binding, version="3", scope=["A"], approved=["0"])
        other = self.root / "next-catalog"
        publish(self.directory, other, dialogue=approval, previous=self.target)
        self.assertEqual(readback(other, "2", ["B"])["results"]["B"][0]["quote"], "查看历史")
        self.assertEqual(readback(other, "3", ["A"])["version"], "3")
        with self.assertRaises(ValueError):
            readback(other, "2", ["A", "B"])


if __name__ == "__main__":
    unittest.main()
