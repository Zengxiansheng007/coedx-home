"""Read the decision tables in #275's historical example, not arbitrary PRD prose."""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / ".agents/skills/grill-with-docs"
DRAFT = ROOT / "evidence/prd-reading-273/275/docs/requirements/outline.md"


class ScenarioReadingTests(unittest.TestCase):
    def scenario(self, acceptance):
        """Discard other sections, including the chapter introduction."""
        body = DRAFT.read_text("utf8")
        sections = re.split(r"(?=^#{1,3} )", body, flags=re.M)
        matches = [s for s in sections if f'id="{acceptance}"' in s]
        self.assertEqual(len(matches), 1, acceptance)
        return matches[0]

    def assert_branches(self, acceptance, headers, answers):
        # Match each condition to its results, including the order of the before/after columns.
        rows, row = [], None
        for token in MarkdownIt().enable("table").parse(self.scenario(acceptance)):
            if token.type == "tr_open":
                row = []
            elif row is not None and token.type == "inline":
                row.append(token.content)
            elif token.type == "tr_close":
                rows.append(tuple(row))
                row = None
        self.assertTrue(rows, acceptance)
        self.assertEqual(rows[0], headers)
        self.assertCountEqual(rows[1:], answers)

    def test_resume_depends_on_confirmation_of_the_current_scope(self):
        self.assertIn("从阶段 6 继续", self.scenario("AC-005"))
        self.assert_branches("AC-005", ("当前大纲", "怎样处理确认", "聊天和文件中的测试点正文"), [
            ("待确认", "等待确认", "不新增"),
            ("已采用且校验通过", "沿用有效确认", "接着写"),
        ])

    def test_examples_trigger_the_skill_but_do_not_authorize_drafting(self):
        self.assert_branches("AC-002", ("你怎么说", "技能先做什么", "还要确认大纲吗"), [
            ("按这个写", "直接采用", "无需重复确认"),
            ("例如可以这样拆", "展示整理稿", "等待确认"),
        ])
        self.assertRegex(self.scenario("AC-002"), r"确认前[^。]*聊天和文件都不新增测试点正文")

    def test_changes_wait_for_the_new_scope_but_refinements_do_not(self):
        self.assert_branches("AC-006", ("本次修改", "等你确认时", "新版获准编写后"), [
            ("新增“从云盘选择”", "不写云盘正文", "补写云盘正文"),
            ("移除“录音”", "保留录音正文", "移除录音正文"),
        ])
        self.assertRegex(self.scenario("AC-006"), r"只细化“拍照 → 方式 0”的预期[^。]*无需重新确认")

    def test_output_quality_is_a_separate_check_from_permission_to_write(self):
        process = subprocess.run([
            sys.executable, "-X", "utf8", "-B",
            str(PROJECT / "references/coverage/validate_appendix.py"),
            str(DRAFT.parent / "agent/outline.json"),
            "--document-id", "outline", "--content-version", "v0.1", "--status", "待确认",
        ], capture_output=True, encoding="utf8")
        self.assertEqual(process.returncode, 0, process.stderr)
        checks = json.loads(process.stdout)["checks"]
        self.assertCountEqual(
            [(ac.split("#")[1], req.split("#")[1]) for check in checks
             for ac in check["acceptance_refs"] for req in check["requirement_refs"]],
            [("AC-002", "REQ-002"), ("AC-002", "REQ-003"), ("AC-005", "REQ-001"),
             ("AC-006", "REQ-004"), ("AC-007", "REQ-005")],
        )
        examples = re.findall("^> (.+)$", self.scenario("AC-007"), re.M)
        self.assertEqual(examples, ["最多可选 9 张图，选第 10 张提示「至多可支持 9 个文件」"])
