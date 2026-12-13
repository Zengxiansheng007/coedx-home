"""Read the shipped interview rules and exercise managed routing without a model."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".agents/skills"
ENTRIES = [base / "grill-with-docs" for base in (SKILLS, ROOT / "skill-packages")]


class InterviewContract(unittest.TestCase):
    def test_only_matt_research_is_requested_for_a_fact_gap(self):
        for entry in ENTRIES:
            with self.subTest(entry=entry):
                text = (entry / "SKILL.md").read_text("utf8")
                self.assertRegex(text, r"加载真实 .matt-research. 技能")
                self.assertIn("不自动切换", text)
                self.assertRegex(text, r"分派 .?matt-research.? 子帧")
                self.assertIn("只暂停依赖该事实", text)
                self.assertNotRegex(text, r"(?<!matt-)research 子帧")
                delivery = (entry / "references/requirements-delivery.md").read_text("utf8")
                self.assertNotRegex(delivery, r"(?<!matt-)research")

    def test_managed_route_keeps_two_distinct_research_skills(self):
        for entry in ENTRIES:
            with self.subTest(entry=entry):
                registry = entry.parent / "develop-system/registry.json"
                data = json.loads(registry.read_text("utf8"))
                helpers = {s["id"]: s for s in data["skills"]}
                self.assertIn("matt-research", helpers)
                for name in ("matt-research", "research"):
                    self.assertTrue(helpers[name]["enabled"])
                    self.assertEqual(helpers[name]["fallback"], "blocked")
                    self.assertEqual(helpers[name]["return_to"], "develop-system")
                self.assertEqual(helpers["matt-research"]["role"], "auxiliary")
                self.assertNotIn("matt-research", helpers["grill-with-docs"]["requires"])
                self.assertNotIn("matt-research", data["aliases"])
                self.assertRegex((entry.parent / "matt-research/SKILL.md").read_text("utf8"),
                                 r"(?m)^name: matt-research$")

    def test_one_record_distinguishes_stage_question_and_branch(self):
        for entry in ENTRIES:
            with self.subTest(entry=entry):
                ref = entry / "references/coverage"
                self.assertIn("](record.md)", (ref / "extension.md").read_text("utf8"))
                self.assertFalse((entry / "references/interview-record.md").exists())
                record = (ref / "record.md").read_text("utf8")
                self.assertIn("访谈中 → 汇总待确认 → 统一更新中 → 文档待确认 → 已完成", record)
                self.assertIn("待回答、已回答、已解决、已延期、已排除", record)
                self.assertRegex(record, r"部分答复[^。]*已回答[^。]*未决")
                self.assertLess(record.index("问题状态"), record.index("<!-- grill-coverage:temporary:start -->"))
                self.assertIn("<!-- grill-coverage:temporary:end -->", record)

    def test_summary_gates_all_targets_even_with_eager_helpers(self):
        for entry in ENTRIES:
            with self.subTest(entry=entry):
                main = (entry / "SKILL.md").read_text("utf8")
                ext = (entry / "references/coverage/extension.md").read_text("utf8")
                self.assertIn("优先于辅助技能", main)
                for target in ("术语表", "ADR", "草稿", "其他目标文档"):
                    self.assertRegex(ext, rf"汇总确认前[^。]*不得[^。]*{target}")
                self.assertIn("保留当前文档", ext)
                self.assertIn("重新确认受影响的汇总", ext)
                self.assertIn("只维护访谈记录", ext)
                self.assertNotIn("as decisions land", main)

    def test_update_resumes_only_unfinished_targets_and_gates_delivery(self):
        for entry in ENTRIES:
            with self.subTest(entry=entry):
                ref = entry / "references"
                ext = (ref / "coverage/extension.md").read_text("utf8")
                delivery = (ref / "requirements-delivery.md").read_text("utf8")
                self.assertRegex(ext, r"人工修改[^。]*冲突[^。]*保留原文")
                self.assertIn("只继续未完成", ext)
                self.assertIn("已更新、未更新", ext)
                self.assertIn("不得报告完成", ext)
                checklist = delivery.split("## 结束交付清单")[1].split("## 返回与下游衔接")[0]
                self.assertRegex(checklist, r"- \[ \] 问答记录已保存[^。]*汇总[^。]*确认[^。]*待写入")
                self.assertIn("汇总待确认", delivery)
                self.assertIn("清理回读", (entry / "SKILL.md").read_text("utf8"))

    def test_sidecar_preserves_research_policy_after_an_entry_upgrade(self):
        rules = ROOT / "skill-extensions/grill-with-docs-coverage"
        ext = (rules / "extension.md").read_text("utf8")
        self.assertIn("matt-research", ext)
        self.assertIn("不自动切换", ext)
        self.assertIn("matt-research", (rules / "reintegrate.md").read_text("utf8"))

    def test_dispatch_uses_the_requested_helper_and_never_substitutes_another(self):
        # Exercise both registry copies. An explicit missing path isolates the
        # negative case from any globally installed skill on the test machine.
        for entry in ENTRIES:
            with self.subTest(entry=entry), tempfile.TemporaryDirectory() as folder:
                project = Path(folder)
                script = entry.parent / "develop-system/scripts/workflow_state.py"

                def invoke(command, *args, expected_exit=0):
                    result = subprocess.run(
                        [sys.executable, "-X", "utf8", "-B", str(script), command,
                         "--entry", "develop-system", "--project-root", folder,
                         "--run-id", "interview-routing", *args],
                        capture_output=True, text=True, encoding="utf8", timeout=30)
                    self.assertEqual(result.returncode, expected_exit, result.stdout + result.stderr)
                    return json.loads(result.stdout)

                plan = project / "plan.json"
                plan.write_text(json.dumps([{"step_id": "interview", "skill_id": "grill-with-docs"}]), "utf8")
                acceptance = project / "acceptance.json"
                acceptance.write_text(json.dumps(["review the requirements"]), "utf8")
                state = invoke("init", "--goal", "interview", "--plan", str(plan),
                               "--acceptance", str(acceptance))
                state = invoke("dispatch", "--revision", str(state["revision"]),
                               "--skill-id", "grill-with-docs", "--input-version", "v1",
                               "--step-id", "interview", "--skill-path", str(entry / "SKILL.md"))
                parent = state["frames"][-1]["frame_id"]
                args = ["--revision", str(state["revision"]), "--parent-frame-id", parent,
                        "--input-version", "v1", "--skill-id", "matt-research", "--skill-path"]
                rejected = invoke("dispatch", *args, str(project / "missing.md"), expected_exit=1)
                self.assertIn("Missing specialist skill", rejected["error"])
                self.assertEqual(invoke("show"), state)

                helper = entry.parent / "matt-research/SKILL.md"
                selected = invoke("dispatch", *args, str(helper))["frames"][-1]
                self.assertEqual(selected["skill_id"], "matt-research")
                self.assertEqual(Path(selected["skill_path"]), helper.resolve())
                self.assertEqual(selected["parent_frame_id"], parent)
