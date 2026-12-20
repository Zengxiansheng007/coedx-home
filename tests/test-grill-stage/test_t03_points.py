"""Synthetic announcement dialogues via the point and shared Skill entries."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / ".agents/skills/test-grill-me/scripts"))
sys.path.insert(0, str(REPO / "skills/test-point-discovery/scripts"))
import point_stages as point
import guided
from draft_handoff import authorize


class Stages(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.getenv("POINT_DEMO", temp.name)) / self._testMethodName
        self.root.mkdir()
        (self.root / "公告.md").write_text("模拟资料：创建和编辑的保存规则。", encoding="utf8")

    def log(self, loc):
        text = Path(loc["path"]).read_text(encoding="utf8")
        self.assertIn(loc["path"], loc["dialogue"])
        with (self.root / "模拟对话与回读.md").open("a", encoding="utf8") as out:
            out.write(loc["dialogue"] + "\n\n回读快照\n\n" + text + "\n")
        return loc

    def enter(self, stage, scope, *approved):
        draft = f"{stage}-{scope}.md"
        path = self.root / draft
        if not path.exists():
            path.write_text(f"{scope}保存后列表展示标题", encoding="utf8")
        candidate = dict(task="模拟公告", scope=scope, stage=stage, version="v1",
                         source="公告.md", draft=draft, resume="核对保存", owner="test-point-discovery")
        topic = dict(id="保存", prompt="保存后展示什么？", options={"A":"标题", "B":"标题和作者"},
                     recommendation="保存后显示标题", reason="可识别公告", tradeoff="不能区分同名",
                     example="例如显示假期通知", basis="模拟列表约定")
        return self.log(point.enter(self.root, [candidate], topics=[topic], approved=approved))

    def show(self, stage, scope):
        loc = self.enter(stage, scope)
        if loc["shown"]:
            loc = self.log(guided.answer(loc, "保存", "展示标题", source="模拟答复"))
        return self.log(point.present(loc, ["标题"], "新增标题", "作者待核对"))

    def test_scoped_continue(self):
        shown = self.show(3, "创建")
        base = self.root
        self.root = base / "独立对照"
        shutil.copytree(base, self.root, ignore=shutil.ignore_patterns("独立对照"))
        counterpart = self.enter(3, "创建")
        self.assertEqual(counterpart["record"], shown["record"])
        go = self.log(point.decide(counterpart, "确认并继续", missing=[]))
        self.assertTrue(go["advance"])
        self.assertIn("派写一次", authorize(point.draft_request(go), self.root))
        self.root = base
        wait = self.log(point.decide(shown, "确认", missing=[]))
        self.assertFalse(wait["advance"])
        self.assertIn("阶段 4", wait["dialogue"])
        self.assertIn("等待", authorize(point.draft_request(wait), self.root))
        blocked = self.log(point.decide(wait, "继续", missing=["大纲"]))
        self.assertFalse(blocked["advance"])
        go = self.log(point.decide(self.show(3, "创建"), "确认并继续", missing=[]))
        self.assertTrue(go["advance"])
        self.assertIn("派写一次", authorize(point.draft_request(go), self.root))


    def test_no_empty_record(self):
        loc = point.enter(self.root, [dict(task="模拟公告", scope="整体", stage=1, version="v1",
                              source="公告.md", resume="核对资料", owner="test-point-discovery")])
        self.assertFalse(Path(loc["path"]).exists())

    def test_modules(self):
        for stage in [1, 2]:
            self.log(point.decide(self.show(stage, "整体"), "确认并继续", missing=[]))
        create = self.log(point.decide(self.show(3, "创建"), "确认并继续", missing=[]))
        edit = self.enter(3, "编辑")
        self.assertEqual(create["path"], edit["path"])
        self.assertIn("第 2 题", edit["dialogue"])
        create = self.enter(3, "创建")
        self.assertFalse(create["shown"])
        self.assertEqual(create["record"]["questions"][0]["reply"], "展示标题")
        review = self.show(4, "创建")
        self.assertIn("请直接评审", review["dialogue"])
        self.assertNotEqual(review["path"], create["path"])
        with self.assertRaises(ValueError):
            point.decide(review, "确认", missing=[])
        review = self.log(point.decide(review, "评审通过", missing=[]))
        final = self.root / "准确.md"
        excerpt = {"标题":"创建保存后列表展示标题"}
        final.write_text("未保存标题", encoding="utf8")
        with self.assertRaises(ValueError):
            point.close(review, create, final, excerpt)
        self.assertIn("临时覆盖", Path(create["path"]).read_text(encoding="utf8"))
        final.write_text(excerpt["标题"], encoding="utf8")
        closed = self.log(point.close(review, create, final, excerpt))
        again = point.close(self.enter(4, "创建"), self.enter(3, "创建"), final, excerpt)
        self.assertEqual(again["revision"], closed["revision"])
        self.assertNotIn("临时覆盖", Path(create["path"]).read_text(encoding="utf8"))
        self.assertIn("作者待核对", Path(review["path"]).read_text(encoding="utf8"))
        self.assertIn("第 2 题", self.enter(3, "编辑")["dialogue"])
        handoff = self.enter(5, "创建", closed)
        handoff = self.log(guided.answer(handoff, "保存", "只交接标题"))
        with self.assertRaises(ValueError):
            point.present(handoff, ["作者"], "首次", "无")
        self.log(point.decide(self.log(point.present(handoff, ["标题"], "首次", "作者除外")), "确认", missing=[]))
        self.log(point.decide(self.show(3, "编辑"), "确认并继续", missing=[]))
        self.assertIn("第 2 题", self.enter(4, "编辑")["dialogue"])
        self.assertIn("3-创建.md", self.enter(3, "创建")["dialogue"])
        self.assertEqual(len(list((self.root / "docs").rglob("*.md"))), 5)
        final.write_text("版本已变", encoding="utf8")
        with self.assertRaises(ValueError):
            self.enter(5, "创建", closed)


if __name__ == "__main__":
    unittest.main()
