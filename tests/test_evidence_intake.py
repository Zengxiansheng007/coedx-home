"""Normal intake is always read-only and has no authoring authority."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/ui-test/scripts"))


def load_reader(skill):
    path = ROOT / skill / "scripts" / "evidence_intake.py"
    spec = importlib.util.spec_from_file_location("reader", path)
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    return reader


class AuthoringQueryTest(unittest.TestCase):
    def test_both_skills_and_all_modes_keep_the_actual_search(self):
        with tempfile.TemporaryDirectory() as d:
            for kind, root in (("point", "skills/test-point-discovery"),
                               ("case", ".agents/skills/test-case-authoring")):
                query = load_reader(root).history_reader([d])
                for mode, review in (("full", False), ("changes", False),
                                     ("changes", True), ("incremental", False)):
                    scope = dict(kind=kind, mode=mode, read_only=review, selection=["C1"],
                                 module="订单", object="需求", version="v4")
                    result = query(scope)
                    self.assertEqual(result["requested_scope"], scope)
                    self.assertEqual(result["scope"], {"module": "订单"})
                    self.assertEqual(result["hits"], [])
                    self.assertEqual(result["actions_taken"], 0)
                    self.assertIn("no_match", [g["code"] for g in result["gaps"]])
                    self.assertEqual(result["sources"][0]["path"], str(Path(d).resolve()))
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_rule_evidence_conflict_and_localized_followup(self):
        rule = {"id": "R", "version": "v4", "trigger": "save", "expected": "closed",
                "locator": {"clause": "§2", "table": "row 1", "figure": "fig.2", "note": "below"}}
        old = {"run_id": "old", "observation": "open", "step_id": "A",
               "screenshots": [{"path": "old.png"}]}
        add = {"kind": "coverage", "answer": "纳入场景", "source_ref": "Q1", "version": "v4"}
        change = {"kind": "change", "source_ref": "CR", "expected": "hidden",
                  "version": "v4", "trigger": "save", "effective": True, "replaces": "R", "id": "R2"}
        for root in ("skills/test-point-discovery", ".agents/skills/test-case-authoring"):
            assess = load_reader(root).resolve_rule
            result = assess(rule, [old], [add])
            self.assertEqual(result["expected"], "closed")
            self.assertEqual(result["history"], [old])
            self.assertEqual(result["coverage"], [add])
            self.assertEqual(result["rule"]["locator"], rule["locator"])
            self.assertEqual(assess(rule, [old], [change])["expected"], "hidden")
            self.assertEqual(assess(rule, [], [dict(change, version="v1")])["expected"], "closed")
            self.assertEqual(assess(rule, [], [dict(change, effective=False)])["expected"], "closed")
            self.assertEqual(assess(rule, [], [dict(change, trigger="cancel")])["expected"], "closed")
            undecided = assess(rule, [], [dict(change, replaces="")])
            self.assertEqual(undecided["status"], "decision_required")
            self.assertIsNone(undecided["expected"])
            self.assertEqual(undecided["disputes"][0]["source_ref"], "CR")
            answer = dict(change, kind="human", answer="本版改为隐藏", explicit=True)
            self.assertEqual(assess(rule, [], [answer])["expected"], "hidden")
            self.assertIsNone(assess(rule, [], [dict(answer, explicit=False)])["expected"])

    def test_unlaunched_point_remains_pending_p0_and_review_never_drafts(self):
        reader = load_reader("skills/test-point-discovery")
        rule = dict(id="R", version="v4", trigger="save", expected="closed", locator="§2")
        scope = dict(kind="point", module="orders", mode="full", read_only=False, version="v4")
        result = reader.history_reader([])(scope)
        resolved = reader.resolve_rule(rule)
        point = reader.point_basis(result, "branch", resolved)
        self.assertEqual(point["status"], "rule_only")
        self.assertEqual(point["pending_p0"], ["branch"])
        self.assertFalse(point["field_verified"])
        scope["read_only"] = True
        review = reader.point_basis(reader.history_reader([])(scope), "branch", resolved)
        self.assertEqual(review["status"], "review_only")
        self.assertFalse(review["draft_allowed"])

    def test_targeted_p0_answers_are_human_and_do_not_grant_verification(self):
        reader = load_reader(".agents/skills/test-case-authoring")
        scope = dict(kind="case", module="orders", mode="changes", read_only=False, version="v4")
        result = reader.history_reader([])(scope)
        source = {"kind": "recording", "source_ref": "recording#2", "case_id": "C1",
                  "version": "v4", "steps": [{"step_id": "A", "action": "save", "data": "draft",
                                             "expected": "closed"},
                                            {"step_id": "B", "action": "confirm"}]}
        ask = reader.p0_basis(result, source)
        self.assertEqual([(q["step_id"], q["field"]) for q in ask["questions"]],
                         [("B", "data"), ("B", "expected")])
        self.assertEqual(ask["ready_steps"], ["A"])
        answers = [dict(case_id="C1", version="v4", step_id="B", field=field,
                        value=value, source_ref="Q1") for field, value in
                   (("data", "none"), ("expected", "dialog closed"))]
        ready = reader.p0_basis(result, source, answers)
        self.assertFalse(ready["field_verified"])
        self.assertEqual(ready["questions"], [])
        self.assertEqual(ready["candidate"][1]["expected"], "dialog closed")
        self.assertEqual(ready["candidate"][1]["sources"]["expected"], "human")
        self.assertEqual(ready["agent_material"]["answers"][0]["source"], "human")
        self.assertNotIn("data", source["steps"][1])
        for invalid in (dict(source, kind="prd"), dict(source, kind="handwritten")):
            self.assertEqual(reader.p0_basis(result, invalid)["status"], "source_required")
        full = dict(source, kind="handwritten", steps=[source["steps"][0]])
        self.assertEqual(reader.p0_basis(result, full)["ready_steps"], ["A"])
        self.assertEqual(len(reader.p0_basis(result, source,
                                             [dict(answers[0], version="old")])["questions"]), 2)
        review = reader.history_reader([])(dict(scope, read_only=True))
        self.assertEqual(reader.p0_basis(review, source)["candidate"], [])

    def test_permission_to_include_is_not_authority_to_replace_an_expectation(self):
        rule = dict(id="R", version="v1", trigger="flag", expected="off", locator="§1")
        approval = dict(id="Q2", version="v1", trigger="flag", kind="human", answer="纳入场景",
                        expected="on", replaces="R", explicit=True, source_ref="§2")
        reader = load_reader("skills/test-point-discovery")
        decision = reader.resolve_rule(rule, [], [approval])
        self.assertEqual(decision["expected"], "off")
        self.assertEqual(decision["coverage"], [approval])

    def test_verified_recording_action_is_not_asked_twice_or_guessed_from_the_actual_value(self):
        reader = load_reader(".agents/skills/test-case-authoring")
        history = reader.history_reader([])(dict(kind="case", module="orders", version="v1"))
        history["hits"] = [{"case_id": "C", "version": "v1", "step_id": "A", "run_id": "r",
                            "attempt_id": "1", "action": "Save", "actual": "ok", "gaps": [],
                            "screenshots": [{"verified": True}], "status": "passed",
                            "pointer": "/cases/0/steps/0", "artifacts": {"observations.json": {"verified": True}}}]
        source = dict(kind="recording", source_ref="recording", version="v1", case_id="C",
                      steps=[dict(step_id="A", run_id="r", attempt_id="1", data="name")])
        check = reader.p0_basis(history, source)
        self.assertEqual([q["field"] for q in check["questions"]], ["expected"])
        self.assertEqual(check["candidate"][0]["sources"]["action"], "observation")
        history["hits"][0]["gaps"] = [{"code": "digest_mismatch"}]
        self.assertEqual(len(reader.p0_basis(history, source)["questions"]), 2)
