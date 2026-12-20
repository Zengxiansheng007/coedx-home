import json
import tempfile
import unittest
from pathlib import Path

import task_scope


class Scope(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.item = dict(id="A", rule="保存两次", locator="清单/保存")
        self.link = dict(id="B", rule="核对记录", locator="清单/历史", depends_on={"A": "查本次保存的历史"})
        self.other = dict(id="C", rule="取消", locator="清单/取消")
        self.now = dict(kind="case" if "case" in str(Path(__file__).resolve().parents[1].name) else "point",
                        object="文档", module="编辑", version="2", items=[self.item, self.link, self.other])
        self.old = dict(self.now, version="1", items=[dict(self.item, rule="保存一次"), self.link, self.other])

    @staticmethod
    def history(scope):
        return dict(requested_scope=scope, scope={"module": scope["module"]}, sources=["模拟"],
                    hits=[], gaps=[], links=[], actions_taken=0)

    def start(self, text, **kw):
        directory = self.root / str(len(list(self.root.iterdir())))
        task = task_scope.open_task(text, self.now, directory, query=self.history, baseline=self.old, **kw)
        self.assertEqual(task, json.loads((directory / "task.json").read_text(encoding="utf-8")))
        return task

    def test_only_review_changes_returns_whole_affected_items_without_dispatch(self):
        task = self.start("只评上版中改过的部分")
        self.assertEqual(task["selection"], ["A", "B"])
        self.assertTrue(task["read_only"])
        self.assertFalse(task["allow_draft"])
        self.assertEqual(task["history"]["requested_scope"]["selection"], ["A", "B"])
        self.assertEqual(task["inventory"][0]["before"], "保存一次")
        self.assertEqual(task["inventory"][0]["after"], "保存两次")
        self.assertIn("查本次保存的历史", task["inventory"][1]["impact"]["A"])
        self.assertFalse(list(self.root.rglob("draft-*.json")))


    def test_incremental_retains_old_body_and_report_apart_from_proposals(self):
        path = self.root / "run.md"
        path.write_text("old", encoding="utf-8")
        self.old["reports"] = [{"id": "A", "path": str(path)}]
        self.old["items"].append(dict(self.item, id="D"))
        self.now["retired"] = {"D": "该操作下线"}
        self.now["items"] += [dict(self.item, id="E"), dict(self.item, id="F", pending="取值待定")]
        task = self.start("增量维护")
        self.assertEqual([r["status"] for r in task["inventory"]], ["变更", "未变", "未变", "新增", "待确认", "废弃"])
        self.assertEqual(task["baseline"]["items"][0]["rule"], "保存一次")
        self.assertNotIn("E", [row["id"] for row in task["baseline"]["items"]])
        self.assertIn("E", task["pending_review"])
        self.assertEqual(task["baseline"]["reports"][0]["version"], "1")
        self.assertEqual(task_scope.reopen(self.root / "1")["baseline"]["items"][0]["rule"], "保存一次")
        path.write_text("drift", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "报告.*A"):
            task_scope.reopen(self.root / "1")

    def test_unreadable_old_body_or_implicit_deletion_keeps_item_open(self):
        self.old["items"][0].pop("rule")
        self.old["items"][0]["sha256"] = "0"*64
        self.now["items"].pop()
        task = self.start("仅变更")
        self.assertEqual(task["selection"], ["A", "B", "C"])
        self.assertEqual(task["inventory"][0]["status"], "待确认")
        self.assertEqual(task["inventory"][2]["status"], "待确认")
        self.assertIn("A", task["questions"])
        self.assertIn("C", task["questions"])


    def test_four_modes_and_missing_or_cross_task_query(self):
        for text, ids, mode, read_only in [
            ("全量梳理", "ABC", "full", False), ("仅变更", "AB", "changes", False),
            ("只评审现稿", "ABC", "full", True), ("增量维护", "ABC", "incremental", False),
            ("只评这次变更", "AB", "changes", True), ("只评已有版本中改过的部分", "AB", "changes", True),
        ]:
            task = self.start(text)
            self.assertEqual((task["mode"], task["selection"], task["read_only"]), (mode, list(ids), read_only))
            self.assertEqual(task["history"]["requested_scope"]["mode"], mode)
        for query in [None, lambda scope: {}, lambda scope: dict(self.history(scope), requested_scope={})]:
            with self.assertRaisesRegex(ValueError, "查询"):
                task_scope.open_task("全量", self.now, self.root / "bad", query=query)

    def test_authority_bound_to_original_lines_object_version_and_exact_order(self):
        path = self.root / "qa.md"
        path.write_text("汇总准确\n继续编写\n", encoding="utf-8")
        summary = dict(task="文档", version="2", scope=list("ABC"), actions=["confirm_scope"],
                       quote="汇总准确", lines=[1, 1])
        go = dict(summary, actions=["continue"], quote="继续编写", lines=[2, 2])
        def start(*decisions, text="全量"):
            return self.start(text, dialogue=dict(qa=str(path), decisions=list(decisions)))
        self.assertFalse(start(summary)["allow_draft"])
        for delta in [dict(version="3"), dict(task="另一文档"), dict(scope=list("BAC"))]:
            self.assertFalse(start(summary, dict(go, **delta))["allow_draft"])
        self.assertFalse(start(summary, go, text="只评现稿")["allow_draft"])
        self.assertTrue(start(go, summary)["allow_draft"])
        with self.assertRaises(ValueError):
            start(summary, dict(go, quote="继续写"))
        self.assertFalse(list(self.root.rglob("draft-*.json")))


    def test_real_draft_entry_reuses_only_verified_original_dispatch(self):
        path = self.root / "qa.md"
        path.write_text("确认并继续\n", encoding="utf-8")
        decision = dict(task="文档", version="2", scope=list("ABC"), actions=["confirm_scope","continue"],
                        quote="确认并继续", lines=[1, 1])
        dialog = dict(qa=str(path), decisions=[decision])
        self.start("只评现稿", dialogue=dialog)
        with self.assertRaises(ValueError):
            task_scope.dispatch(self.root / "1", self.root)
        self.start("全量", dialogue=dialog)
        self.assertIn("可以派写一次", task_scope.dispatch(self.root / "2", self.root))
        self.assertIn("恢复既有", task_scope.dispatch(self.root / "2", self.root))
        path.write_text("稍等", encoding="utf-8")
        with self.assertRaises(ValueError):
            task_scope.dispatch(self.root / "2", self.root)

    def test_missing_dependency_is_not_silently_skipped(self):
        self.link["depends_on"] = {"missing": "未知引用"}
        task = self.start("全量")
        self.assertIn("missing", task["questions"]["B"])


if __name__ == "__main__":
    unittest.main()
