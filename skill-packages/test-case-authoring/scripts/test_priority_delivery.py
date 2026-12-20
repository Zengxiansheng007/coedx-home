"""Synthetic decisions only. Read real isolated run directories through the normal query."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

from extension import build_extension, render_extension
from test_extension import expansion


def setUpModule():
    # Select the actual EX-05 reader for this checkout just as the host does.
    for root in Path(__file__).resolve().parents:
        scripts = root / "skills/ui-test/scripts"
        if (root / "tools/checks.py").is_file() and (scripts / "ui_test_core/evidence_query.py").is_file():
            sys.path.insert(0, str(scripts))
            unittest.addModuleCleanup(sys.path.remove, str(scripts))
            break


def request(source, priorities):
    full, baseline, reports, entry, design = expansion()
    for case, grade in zip(design["candidates"], priorities):
        case["priority"] = grade
    chosen = {case["id"]: case["priority"] for case in design["candidates"]}
    entry["manual_start"].update(priorities=chosen, actual_reply="SIMULATED: start writing " + "/".join(priorities))
    entry["history_sources"] = [str(source)]
    design["review_layout"] = "incremental-v1"
    return full, baseline, reports, entry, design


class PriorityTests(unittest.TestCase):
    def test_query_keeps_the_requested_priority_and_original_p2_dependencies(self):
        with tempfile.TemporaryDirectory() as temp:
            for grades in (("P2", "P2"), ("P3", "P3"), ("P2", "P3")):
                with self.subTest(grades=grades):
                    args = request(Path(temp), grades)
                    batch = build_extension(*args, mode="simulation")["batch"]
                    for case, grade, row in zip(batch["cases"], grades, batch["selection"]):
                        result = batch["extension_entry"]["history"][case["id"]]
                        self.assertEqual(result["requested_scope"],
                                         dict(module="Save", case_id=case["id"], priority=grade))
                        self.assertEqual(result["scope"], {"module": "Save"})
                        self.assertEqual(result["hits"], [])
                        self.assertEqual(result["actions_taken"], 0)
                        self.assertEqual((row["case_id"], row["priority"]), (case["id"], grade))
                        self.assertEqual(case["priority"], grade)
                        self.assertEqual(case["execution_status"], "not_run")
                    self.assertIn(grades[1] + " 模拟上界", render_extension(batch)["xmind_markdown"])
                    for key in ("manual_start", "history_sources"):
                        invalid = copy.deepcopy(args)
                        invalid[3].pop(key)
                        with self.assertRaises(ValueError):
                            build_extension(*invalid, mode="simulation")
                    args[2].pop()
                    with self.assertRaises(ValueError):
                        build_extension(*args, mode="simulation")

    def test_mixed_review_isolated_merge_and_reader_retain_per_case_grade(self):
        from clarification import apply_summary, review, summarize, start_grill
        from module_handoff import write_artifacts
        from partial_merge import merge_reviewed
        from scoped_review import build_scoped_review
        from single_case import get_agent_case

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            args = request(root, ["P2", "P3"])
            original = copy.deepcopy(args[0])
            ids = ["LOW", "HIGH"]
            batch = build_extension(*args, mode="simulation")["batch"]
            self.assertEqual(batch["questions"], [])
            session = summarize(start_grill(batch, []))
            session = apply_summary(session, dict(confirmed=True, actual_reply="SIMULATED: agree",
                                                   summary_id=session["summary"]["id"]))
            approved = review(session, dict(approved=True, actual_reply="SIMULATED: approve",
                                            content_version=session["batch"]["content_version"], case_ids=ids))
            batch = approved["batch"]
            self.assertIn("P3", approved["next_step"])
            instruction = dict(kind="merge_instruction", actual_reply="SIMULATED: merge isolated",
                               content_version=batch["content_version"], baseline_version=original["content_version"],
                               case_ids=ids)
            merged = merge_reviewed(args[0], batch, instruction, target_kind="isolated")
            self.assertEqual([r["status"] for r in merged["cases"]], ["applied", "applied"])
            self.assertEqual(original, args[0])
            catalog = merged["catalog"]
            result = build_scoped_review(catalog, "SIMULATED delivery",
                [dict(case_id=cid, action="reuse", reason="deliver") for cid in ids],
                review_layout="incremental-v1")
            self.assertEqual([r["priority"] for r in result["batch"]["selection"]], ["P2", "P3"])
            output = root / "delivery"
            output.mkdir()
            notes = write_artifacts(result, output, source_catalog=catalog, reader_stage="full")
            note = Path(notes[0]).read_text(encoding="utf8")
            index = output / "agent.json"
            meta = json.loads(index.read_text(encoding="utf8"))
            md = (output / "xmind.md").read_text(encoding="utf8")
            for cid, grade in zip(ids, ["P2", "P3"]):
                item = get_agent_case(index, meta["content_version"], cid)["case"]
                self.assertEqual(item["priority"], grade)
                self.assertEqual(meta["cases"][cid]["priority"], grade)
                self.assertIn(grade + " " + item["title"], md)
                self.assertIn("用例编号：" + cid, md)
                self.assertIn("等级：" + grade, note.split("[" + cid + "]", 1)[1].split("<!-- /case:", 1)[0])
            meta["cases"]["HIGH"]["priority"] = "P2"
            index.write_text(json.dumps(meta), encoding="utf8")
            with self.assertRaises(ValueError):
                get_agent_case(index, meta["content_version"], "HIGH")

    def test_initial_mixed_and_p0_reuse_keep_explicit_p3_identity(self):
        from authoring import build_handwritten_batch
        from test_handwritten import handwritten_sample
        from test_review_segments import assessment
        from test_input_reuse import fixture
        from input_reuse import bind_inputs
        from test_step_reuse import reuse_design
        from single_case import get_case

        with tempfile.TemporaryDirectory() as root:
            text, draft = handwritten_sample()
            draft.update(title="相册选图 JPG", case_id="JPG")
            actions = ["打开相册", "选择 JPG", "提交", "查接收记录", "比较 SHA-256"]
            draft["steps"] = [dict(copy.deepcopy(draft["steps"][0]), operation=op) for op in actions]
            variant = copy.deepcopy(draft)
            variant.update(case_id="GIF", title="相册选图 GIF", priority="P3", priority_basis="SIMULATED: rare",
                           review_segment=assessment("JPG", 5))
            variant["steps"][1]["operation"] = "选择本次 GIF"
            variant["steps"][-1]["verification"][0]["text"] = "核对本次源 GIF 的 SHA-256"
            draft.update(initial_variants=[variant], history_sources=[root],
                         manual_start=dict(priorities={"GIF": "P3"}, actual_reply="SIMULATED P3"))
            batch = build_handwritten_batch(text, draft)["batch"]
            self.assertEqual([r["priority"] for r in batch["cases"]], ["P0", "P3"])
            self.assertEqual(batch["initial_history"]["GIF"]["requested_scope"]["priority"], "P3")
            self.assertEqual(batch["selection"][1]["priority"], "P3")
            draft.pop("manual_start")
            with self.assertRaises(ValueError):
                build_handwritten_batch(text, draft)

            source, decisions = fixture()
            source["cases"][1]["priority"] = "P3"
            self.assertEqual(bind_inputs(source, decisions)["cases"][1]["priority"], "P3")
            args = reuse_design()
            args[3].update(history_sources=[root])
            args[3]["manual_start"].update(priorities={"LOW": "P3"}, actual_reply="SIMULATED: start writing P3")
            args[4]["candidates"][0]["priority"] = "P3"
            with self.assertRaisesRegex(ValueError, "manual-start"):
                build_extension(*args, mode="simulation")  # HIGH is still P1.
            args[3]["manual_start"]["actual_reply"] = "SIMULATED: start writing P1/P3"
            batch = build_extension(*args, mode="simulation")["batch"]
            self.assertTrue(batch["step_definitions"])
            restored = get_case(batch, batch["content_version"], "LOW", source_catalog=args[0])
            self.assertEqual(restored["case"]["priority"], "P3")

    def test_reopening_the_qa_record_retains_the_original_query_after_directory_changes(self):
        from qa_record import start_record, advance_record, read_record

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            qa = folder / "QA.md"
            runs = folder / "runs"
            runs.mkdir()
            args = request(runs, ["P2", "P3"])
            initial = build_extension(*args, mode="simulation")["batch"]
            start_record(qa, "SIMULATED", initial, [])
            envelope = dict(zip(("catalog", "baseline", "reports", "entry_request", "design"), args))
            state = advance_record(qa, "start_extension",
                dict(envelope=envelope, questions=[], source_ref="SIMULATED", mode="simulation"))
            (runs / "stage.json").write_text("{}", encoding="utf8")
            refreshed = build_extension(*args, mode="simulation")["batch"]
            self.assertNotEqual(refreshed["extension_entry"]["history"],
                                state["batch"]["extension_entry"]["history"])
            self.assertEqual(state["batch"], read_record(qa)["batch"])

    def test_a_grade_change_cannot_reuse_a_different_priority_query(self):
        from clarification import apply_summary, respond, start_grill, summarize

        with tempfile.TemporaryDirectory() as root:
            args = request(root, ["P2", "P3"])
            bad = copy.deepcopy(args)
            bad[3]["manual_start"].pop("priorities")
            with self.assertRaises(ValueError):
                build_extension(*bad, mode="simulation")
            batch = build_extension(*args, mode="simulation")["batch"]
            question = dict(id="Q1", case_id="HIGH", field="priority", reason="SIMULATED: changed risk",
                            depends_on=[], options=["P2", "P3"], recommendation="P2",
                            rationale="SIMULATED: frequency", example="SIMULATED", affected_checks=["HIGH-CHECK"],
                            target_paths=[["cases", 1, "priority"]])
            session = start_grill(batch, [question])
            session = respond(session, [dict(question_id="Q1", decision="formal", actual_reply="SIMULATED P2",
                                             updates=[dict(path=["cases", 1, "priority"], value="P2")])])
            session = summarize(session)
            with self.assertRaisesRegex(ValueError, "priority"):
                apply_summary(session, dict(confirmed=True, actual_reply="SIMULATED",
                                            summary_id=session["summary"]["id"]))
