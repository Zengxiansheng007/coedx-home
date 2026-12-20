"""Storage tests use isolated synthetic tasks and simulate each conversation afresh."""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".agents/skills/test-grill-me/scripts"))
from stage_records import POINT, CASE, ask, locate, save


class StageRecords(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "公告.md"
        self.source.write_text("公告需求", encoding="utf8")
        self.task = dict(task="a", title="公告", owner=POINT, stage=1, scope="整体",
                         source=str(self.source), version="v1", resume="核对范围", target=POINT)

    def test_first_record_and_reentry(self):
        first = locate(self.root, [self.task])
        self.assertFalse(Path(first["path"]).exists())
        planning = dict(self.task, stage=2)
        for context, question in [(self.task, "范围？"), (planning, "顺序？")]:
            location = ask(locate(self.root, [context]), [dict(id="q", body=question)])
            self.assertIn(location["path"], location["dialogue"])
            self.assertIn("第 1 题", Path(location["path"]).read_text(encoding="utf8"))
        again = ask(locate(self.root, [self.task]), [dict(id="q", body="范围？")])
        self.assertEqual(first["path"], again["path"])
        self.assertEqual(["范围？"], [q["body"] for q in again["record"]["questions"]])
        self.assertEqual(2, len(list(self.root.glob("docs/interviews/**/*.md"))))


    def test_ambiguity_keeps_pending_and_both_candidates_untouched(self):
        tasks = []
        before = {}
        for n in ("1", "2"):
            draft = self.root / f"公告v{n}.md"
            draft.write_text(f"公告待评 v{n}", encoding="utf8")
            candidate = dict(self.task, stage=4, version="v" + n, draft=str(draft), task=n)
            tasks.append(candidate)
            selected = ask(locate(self.root, [candidate]), [dict(id="a", body="保留日期？")])
            path = Path(selected["path"])
            before[path] = path.read_bytes()
        unclear = locate(self.root, tasks, dict(title="公告"), "1A")
        self.assertEqual("ambiguous", unclear["status"])
        self.assertIn("v1", unclear["dialogue"])
        self.assertIn("v2", unclear["dialogue"])
        self.assertEqual("1A", unclear["pending"])
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        chosen = locate(self.root, tasks, dict(version="v2"))
        self.assertEqual("2", chosen["candidate"]["task"])
        self.assertIn("公告v2.md", chosen["dialogue"])
        draft.unlink()
        self.assertEqual("blocked", locate(self.root, tasks, dict(version="v2"))["status"])


    def test_scoped_reentry_reads_user_input_and_rejects_stale_writes(self):
        for owner, stage in ((POINT, 3), (CASE, 2)):
            task = dict(self.task, owner=owner, stage=stage)
            for section, item in (("创建", "a"), ("编辑", "a"), ("创建", "b")):
                current = locate(self.root, [dict(task, scope=section)])
                stale = ask(current, [dict(id=item, body="日期？")])
            path = Path(stale["path"])
            text = path.read_text(encoding="utf8")
            self.assertEqual(1, text.count("## 创建"))
            path.write_text(text.replace("**我的答复**", "**我的答复**\n\n保留首次时间", 1), encoding="utf8")
            resumed = locate(self.root, [dict(task, scope="创建")])
            self.assertEqual("ready", resumed["status"])
            questions = resumed["record"]["questions"]
            self.assertEqual([1, 2, 3], [q["number"] for q in questions])
            self.assertEqual(["保留首次时间", "", ""], [q["reply"] for q in questions])
            with self.assertRaises(ValueError):
                save(stale)
            questions[0]["body"] += "\n\n补问时区？"
            save(resumed)
            self.assertIn("保留首次时间", path.read_text(encoding="utf8"))


    def test_material_revision_blocks_reuse_and_preserves_business_basis(self):
        q = dict(id="b", body="范围？", basis="资料第2条")
        location = ask(locate(self.root, [self.task]), [q])
        self.assertEqual("资料第2条", location["record"]["questions"][0]["basis"])
        self.source.write_text("更正后的范围", encoding="utf8")
        self.assertEqual("blocked", locate(self.root, [self.task])["status"])
        self.assertEqual("ready", locate(self.root, [dict(self.task, version="v2")])["status"])


if __name__ == "__main__":
    unittest.main()
