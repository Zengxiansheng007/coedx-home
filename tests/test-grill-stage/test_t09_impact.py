"""Synthetic announcement decisions through both professional entries."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p / "scripts") for p in (
    "skills/test-point-discovery", ".agents/skills/test-case-authoring", ".agents/skills/test-grill-me")]
import point_stages as point
import qa_record as qa
import stage_records as stages
import guided
from test_clarification import fixture


def topic(key, field, requires=()):
    return dict(id=key, prompt=field + "也采用首次发布时间吗？",
                options={"A": "采用首次时间", "B": "保留编辑时间"},
                recommendation=field + "采用首次时间。", basis="模拟公告规则调整",
                reason="与编辑后展示一致。", tradeoff="旧公告不会因修改刷新。",
                example="周一发布周二编辑，仍按周一处理。", requires=list(requires))


class Impact(unittest.TestCase):
    def setUp(self):
        if os.getenv("T09_CAPTURE") and self._testMethodName == "test_change":
            self.root = Path(tempfile.mkdtemp(dir=os.environ["T09_CAPTURE"], prefix="模拟公告-"))
        else:
            folder = tempfile.TemporaryDirectory(dir=Path.cwd())
            self.addCleanup(folder.cleanup)
            self.root = Path(folder.name)
        (self.root / "资料.md").write_text("模拟公告", encoding="utf8")
        self.base = dict(task="公告", owner=stages.POINT, stage=3, scope="后台", version="v1",
                         source="资料.md", resume="编辑规则", draft="测试点.md")
        (self.root / "测试点.md").write_text("编辑后显示首次发布时间", encoding="utf8")
        self.current = dict(self.base, stage=1)
        self.case = dict(self.base, owner=stages.CASE, draft="用例.json", stage=2)
        batch, questions = fixture()
        batch["cases"][0]["title"] = "编辑预期为最新时间、列表排序、日期筛选、跨时区筛选"
        (self.root / "用例.json").write_text(json.dumps(batch, ensure_ascii=False), encoding="utf8")
        qa.start_record(self.loc(self.case), "公告", batch, [dict(
            q, reason="模拟公告", evidence=["公告模拟条款"], example_kind="hypothetical",
            boundary="本批次") for q in questions[:2]])
        self.old = guided.answer(point.enter(self.root, [self.base], topics=[
            topic("edit", "编辑预期")]), "edit", "编辑后刷新发布时间")
        self.draft = (self.root / "用例.json").read_bytes()

    def loc(self, candidate):
        return stages.locate(self.root, [candidate])

    def record(self, name, dialogue):
        if os.getenv("T09_CAPTURE"):
            import shutil
            path = Path(os.environ["T09_CAPTURE"]) / name
            shutil.copytree(self.root, path)
            (path / "对话.md").write_text("模拟答复，仅演练\n\n" + dialogue, encoding="utf8")

    def test_change(self):
        import impact
        self.record("1-before", self.old["dialogue"])
        current = self.loc(self.current)
        case = self.loc(self.case)
        effects = [dict(target=self.old, state="已同步", excerpt="编辑后显示首次发布时间"),
                   dict(target=case, state="需另行修订", excerpt="编辑预期为最新时间")]
        for item in [topic("sort", "列表排序"), topic("date", "日期筛选"), topic("zone", "跨时区筛选", ["date"])]:
            effects.append(dict(target=case, state="待裁决", excerpt=item["prompt"].split("也")[0], topic=item))
        result = impact.change(current, old=self.old, old_id="edit",
                               raw="编辑后保留首次发布时间", replaces="后台编辑", effects=effects)
        self.assertEqual(set(result["shown"]), {"sort", "date"})
        for text in ("编辑后刷新发布时间", "编辑后保留首次发布时间", "替代范围为后台编辑", "已同步",
                     "需另行修订", "列表排序也采用", "日期筛选也采用", "等待前提", "用例.json"):
            self.assertIn(text, result["dialogue"])
        self.assertNotIn("跨时区筛选也采用", result["dialogue"])
        self.record("2-ask", result["dialogue"])
        answered = guided.answer(result, "sort", "仅排序采用首次发布时间")
        self.assertEqual(answered["shown"], ["date"])
        self.record("3-partial", answered["dialogue"])
        again = point.enter(self.root, [self.current])
        self.assertEqual(again["shown"], ["date"])
        for text in [point.enter(self.root, [self.base])["dialogue"], qa.resume_record(case)["state"]["chat"]]:
            self.assertIn(current["path"], text)
            self.assertNotIn("仅排序采用首次发布时间", text)
        self.assertNotIn(current["path"], point.enter(self.root, [dict(self.base, scope="APP")])["dialogue"])
        self.assertEqual(self.draft, (self.root / "用例.json").read_bytes())
        self.assertEqual((self.root / "测试点.md").read_text(encoding="utf8"), "编辑后显示首次发布时间")
        self.assertEqual(guided.answer(again, "date", "按首次发布时间筛选")["shown"], ["zone"])


    def test_case_origin_and_reentry(self):
        import impact
        result = impact.change(self.loc(self.case), old=self.old, old_id="edit",
            raw="编辑后不刷新时间", replaces="后台",
            effects=[dict(target=self.old, state="待裁决", excerpt="首次发布时间", topic=topic("sort", "排序"))])
        self.assertEqual(result["shown"], ["sort"])
        answered = guided.answer(result, "sort", "按首次时间")
        self.assertIn("已裁决", answered["dialogue"])
        self.assertEqual(qa.resume_record(self.loc(self.case))["state"]["round_ids"], ["Q1", "Q2"])
        self.assertIn(result["path"], point.enter(self.root, [self.base])["dialogue"])

    def test_mismatched_materials_never_change_other_stages(self):
        import impact
        case = self.loc(self.case)
        current = self.loc(self.current)
        effects = [dict(target=case, state="已同步", excerpt="并不存在的依据")]
        for excerpt in ["并不存在的依据", "列表排序"]:
            effects[0]["excerpt"] = excerpt
            if excerpt == "列表排序":
                (self.root / "用例.json").write_bytes(self.draft + b" ")
            with self.assertRaises(ValueError):
                impact.change(current, old=self.old, old_id="edit",
                              raw="改为首次时间", replaces="后台", effects=effects)
            self.assertFalse(Path(current["path"]).exists())
            self.assertEqual(self.loc(self.base)["revision"], self.old["revision"])
