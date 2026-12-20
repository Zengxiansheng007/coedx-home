"""Public, offline round trips through the stage evidence reader."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ui_test_core.evidence_query import query_history


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def publish(root, run="r1", *, case="C1", page="create", step="A", version="v2",
            obj="42", status="passed"):
    stage = root / "运行" / run
    stage.mkdir(parents=True)
    (stage / "report.html").write_text(f"<html>{run} {case}</html>", encoding="utf-8")
    (stage / "screen.png").write_bytes(b"image-" + run.encode())
    owner = {"case_id": case, "branch_id": "main"}
    attempt = {"attempt_ref": "1", "status": "observed"}
    key = {**owner, "attempt_ref": "1"}
    meta = {"stage": "midscene", "run_id": run}
    planned = [{"step_id": step, "action": "read"}, {"step_id": "later", "action": "wait"}]
    shot = {"path": "screen.png", "sha256": digest(stage / "screen.png")}
    actual = {"step_id": step, "action": "read", "page": page, "status": status,
              "actual_result": "ready", "object_id": obj, "object_ref": "same name",
              "images": [{**shot, **key, "run_id": run, "step_id": step}]}
    write(stage / "stage.json", {"stage_id": run, "stage_type": "midscene",
          "started_at": "2026-02-01T10:00:00Z", "module": "sales", "project": "shop",
          "environment": "qa", "cases": [{**owner, "attempts": [{**attempt, "version": version}]}]})
    write(stage / "observations.json", {**meta, "cases": [{**key, "run_id": run,
          "status": "observed", "planned_steps": planned, "steps": [actual]}]})
    write(stage / "execution-summary.json", {**meta, "cases": [{**owner, **attempt, "run_id": run}]})
    write(stage / "evidence-index.json", {**meta, "cases": [{**key, "source": "observations.json"}]})
    write(stage / "step-evidence.json", {"source_name": "observations.json",
          "source_sha256": digest(stage / "observations.json"), "steps": [{**key,
          "run_id": run, "step_id": step, "pointer": "/cases/0/steps/0", "screenshots": [shot],
          "status": status}]})
    return stage


class HistoryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.first = publish(self.root)

    def test_existing_project_and_standalone_original_are_read_only(self):
        scope = dict(project="shop", environment="qa", module="sales", page="create",
                     case_id="C1", step_id="A", version="v2", since="2026-02-01T18:00:00+08:00",
                     until="2026-02-01T11:00:00Z")
        for source in (self.root, self.root / "运行", self.first / "observations.json"):
            with self.subTest(source=source):
                result = query_history([source], scope)
                self.assertEqual(result["scope"], scope)
                self.assertEqual(result["actions_taken"], 0)
                self.assertEqual(result["gaps"], [])
                row, = result["hits"]
                self.assertEqual((row["run_id"], row["attempt_id"], row["observation"]),
                                 ("r1", "1", "ready"))
                self.assertEqual(row["pointer"], "/cases/0/steps/0")
                self.assertTrue(row["screenshots"][0]["verified"])
                self.assertTrue(row["artifacts"]["observations.json"]["verified"])
                self.assertEqual(len(row["artifacts"]), 6)
        self.assertFalse((self.root / "runs.sqlite3").exists())
        for key in scope:
            value = "2030-01-01" if key == "since" else "1990-01-01" if key == "until" else "other"
            miss = query_history([self.first], {key: value})
            self.assertEqual(miss["hits"], [], key)
            self.assertIn("no_match", [g["code"] for g in miss["gaps"]])

    def test_untrusted_or_incomplete_originals_have_distinct_gaps(self):
        old = publish(self.root, "r2", version=None)
        (old / "screen.png").unlink()
        (self.first / "screen.png").write_bytes(b"altered")
        bad = publish(self.root, "r3")
        (bad / "observations.json").write_text("{}", encoding="utf-8")
        escaped = publish(self.root, "r4")
        index = json.loads((escaped / "step-evidence.json").read_bytes())
        index["steps"][0]["screenshots"][0]["path"] = "../r1/screen.png"
        write(escaped / "step-evidence.json", index)
        before = {p: digest(p) for p in self.root.rglob("*") if p.is_file()}
        result = query_history([self.root], {"step_id": "A"})
        self.assertEqual(before, {p: digest(p) for p in before})
        gaps = {g["code"] for g in result["gaps"]}
        self.assertTrue({"missing_screenshot", "digest_mismatch", "unknown_version",
                         "unsafe_path", "invalid_source"} <= gaps, gaps)
        self.assertFalse(any(s["verified"] for h in result["hits"] for s in h["screenshots"]))
        self.assertTrue(all(h["gaps"] for h in result["hits"]))
        self.assertTrue(any(g.get("path", "").endswith("observations.json")
                            and g["code"] == "digest_mismatch" for g in result["gaps"]))
        self.assertTrue(query_history([self.root / "absent"], {})["gaps"])
        with self.assertRaises(ValueError):
            query_history([self.root], {"typo": "something"})

    def test_follow_typed_relationships_without_crossing_objects(self):
        publish(self.root, "r2", case="C2", page="audit", step="B")
        publish(self.root, "r3", case="C3", page="send", step="C")
        publish(self.root, "r4", case="C4", page="other", step="D", obj="XX")
        edges = [{"from": {"run_id": source, "step_id": a},
                  "to": {"run_id": target, "step_id": b},
                  "kind": kind, "basis": "plan §2"}
                 for source, a, target, b, kind in (("r1", "A", "r2", "B", "call"),
                                                    ("r2", "B", "r3", "C", "data"),
                                                    ("r3", "C", "r4", "D", "navigation"))]
        source = {"path": self.root, "level": "P0", "context_ref": "project catalog"}
        result = query_history([source], {"page": "create", "level": "P0"}, links=edges)
        self.assertEqual([h["page"] for h in result["hits"]], ["create", "audit", "send"])
        self.assertEqual([e["kind"] for e in result["links"]], ["call", "data"])
        self.assertEqual(result["hits"][2]["match_basis"]["basis"], "plan §2")
        self.assertIn("object_conflict", [g["code"] for g in result["gaps"]])
        reverse = query_history([source], {"page": "send"}, links=edges)
        self.assertEqual({h["step_id"] for h in reverse["hits"]}, {"A", "B", "C"})
        broken = query_history([source], {"page": "create"}, links=[dict(edges[0], basis="")])
        self.assertEqual(len(broken["hits"]), 1)
        self.assertIn("link_unproven", [g["code"] for g in broken["gaps"]])

    def test_version_and_stage_correlation_are_anchored_in_originals(self):
        plan = self.root / "版本" / "sample.json"
        plan.parent.mkdir()
        write(plan, {"version": "v9", "run_id": "r1", "source_sha256": {"cases.md": "abcd"}})
        stage_path = self.first / "stage.json"
        stage = json.loads(stage_path.read_bytes())
        a = stage["cases"][0]["attempts"][0]
        a["version"] = "sha256:opaque"
        a["binding"] = {"version": "sha256:opaque", "dependencies": [{"source": "plan.json",
                         "entry": "版本/sample.json", "sha256": digest(plan)}]}
        write(stage_path, stage)
        row, = query_history([self.root], {"step_id": "A", "version": "v9"})["hits"]
        self.assertEqual(row["execution_version"], "sha256:opaque")
        self.assertEqual(row["source_sha256"], {"cases.md": "abcd"})
        plan.write_bytes(b"{}")
        index_path = self.first / "step-evidence.json"
        evidence = json.loads(index_path.read_bytes())
        evidence["steps"][0]["attempt_ref"] = "other"
        write(index_path, evidence)
        (self.first / "report.html").write_text("another run")
        result = query_history([self.root], {"step_id": "A"})
        self.assertEqual(result["hits"][0]["version"], "sha256:opaque")
        self.assertTrue({"digest_mismatch", "identity_mismatch", "report_mismatch"}
                        <= {g["code"] for g in result["hits"][0]["gaps"]})

    def test_branch_result_and_reverse_lookup_keep_unexecuted_scope(self):
        source = self.root / "rule.md"
        source.write_text("1. ready\n2. next", encoding="utf-8")
        where = dict(run_id="r1", attempt_id="1", case_id="C1", source_branch_id="main",
                     version="v2", branch_id="branch", object_id="42")
        bindings = [dict(where, step_id=step, result_id=rid, expected=expected,
                         clause_ref={"path": str(source), "sha256": digest(source), "line": index})
                    for index, (step, rid, expected) in enumerate((("A", "R", "ready"),
                                                                   ("later", "S", "next")), 1)]
        result = query_history([self.root], {"branch_id": "branch", "result_id": "R"},
                               bindings=bindings)
        row, = result["hits"]
        self.assertEqual((row["actual"], row["expected"], row["status"]), ("ready", "ready", "passed"))
        self.assertEqual(row["clause_ref"], bindings[0]["clause_ref"])
        self.assertTrue(row["screenshots"][0]["verified"])
        recovered = query_history([self.first / "stage.json"], {"run_id": "r1"}, bindings=bindings)
        self.assertEqual([h["result_id"] for h in recovered["hits"]], ["R", "S"])
        self.assertEqual(recovered["hits"][1]["status"], "not-executed")
        self.assertIsNone(recovered["hits"][1]["actual"])
        self.assertEqual(recovered["hits"][1]["screenshots"], [])
        self.assertEqual(recovered["stages"][0]["report"]["path"], str((self.first / "report.html").resolve()))
        self.assertEqual(recovered["actions_taken"], 0)
        for bad, code in ((dict(bindings[0], object_id="other"), "object_conflict"),
                          (dict(bindings[0], version="v3"), "version_mismatch"),
                          (dict(bindings[0], attempt_id="3"), "binding_missing")):
            rejected = query_history([self.root], {"result_id": "R"}, bindings=[bad])
            self.assertEqual(rejected["hits"], [])
            self.assertIn(code, [g["code"] for g in rejected["gaps"]])

    def test_publish_index_is_idempotent_and_rechecks_all_sealed_digests(self):
        from ui_test_core.evidence_query import index_stage
        binding = dict(run_id="r1", attempt_id="1", source_branch_id="main", case_id="C1",
                       step_id="A", result_id="R", branch_id="rules", version="v2",
                       clause_ref="§4", expected="ready")
        published = index_stage(self.first, bindings=[binding])
        self.assertEqual(published, index_stage(self.first, bindings=[binding]))
        self.assertEqual(published["actions_taken"], 0)
        self.assertEqual(len(published["artifact_sha256"]), 6)
        job = json.loads(json.dumps(published))
        (self.first / "report.html").write_text("r1 changed")
        hit, = query_history([job], {"result_id": "R"})["hits"]
        self.assertFalse(hit["artifacts"]["report.html"]["verified"])
        self.assertTrue(any(g["code"] == "digest_mismatch" and g["path"].endswith("report.html")
                            for g in hit["gaps"]))

    @unittest.skipUnless(sys.platform == "win32", "Windows short path alias")
    def test_action_count_from_short_directory_keeps_original_reference(self):
        from ctypes import create_unicode_buffer, windll

        folder = self.root / "Evidence directory with long name"
        folder.mkdir()
        buf = create_unicode_buffer(32768)
        self.assertGreater(windll.kernel32.GetShortPathNameW(str(folder), buf, len(buf)), 0)
        if Path(buf.value) == folder.resolve():
            self.skipTest("8.3 aliases disabled on this volume")
        log = folder / "actions.json"
        write(log, {"counts": {"confirm": 1}})
        counter = dict(path=str(Path(buf.value) / log.name), sha256=digest(log), key="confirm")
        binding = dict(run_id="r1", attempt_id="1", case_id="C1", source_branch_id="main",
                       step_id="A", branch_id="rules", result_id="R", clause_ref="§1",
                       version="v2", action_ref=counter)
        hit, = query_history([self.first], {"step_id": "A"}, bindings=[binding])["hits"]
        self.assertEqual(hit["action_count"], 1)
        self.assertEqual(hit["action_ref"], counter)
        write(log, {"counts": {"confirm": 2}})
        result = query_history([self.first], {"step_id": "A"}, bindings=[binding])
        self.assertIsNone(result["hits"][0]["action_count"])
        self.assertIn("digest_mismatch", [g["code"] for g in result["gaps"]])

    def test_result_mapping_keeps_individual_readings_and_original_action_count(self):
        original = self.root / "cases.md"
        original.write_text("§1 ready\n§2 name", encoding="utf-8")
        action_log = self.root / "actions.json"
        write(action_log, {"counts": {"confirm": 1}, "task": "same name"})
        origin = dict(path=str(original), sha256=digest(original))
        counter = dict(path=str(action_log), sha256=digest(action_log), key="confirm")
        key = dict(run_id="r1", attempt_id="1", case_id="C1", source_branch_id="main",
                   step_id="A", branch_id="rules", version="v2", action_ref=counter)
        mapped = [dict(key, result_id="R", clause_ref=dict(origin, line=1), expected="ready"),
                  dict(key, result_id="S", clause_ref=dict(origin, line=2), expected="name")]
        a, b = query_history([self.first], {"step_id": "A"}, bindings=mapped)["hits"]
        self.assertEqual(a["action_count"], 1)
        self.assertEqual(a["action_ref"], counter)
        self.assertEqual(a["result_status"], "pending")
        self.assertEqual(b["result_status"], "pending")
        self.assertNotEqual(a["clause_ref"], b["clause_ref"])
        write(action_log, {"counts": {"confirm": 2}})
        original.write_text("§1 changed")
        result = query_history([self.first], {"step_id": "A"}, bindings=mapped)
        self.assertIsNone(result["hits"][0]["action_count"])
        self.assertTrue({"digest_mismatch", "clause_invalid"} <= {g["code"] for g in result["gaps"]})

    def test_each_result_uses_its_own_published_reading_and_verdict(self):
        from ui_test_core.evidence_query import index_stage

        key = dict(run_id="r1", attempt_id="1", case_id="C1", source_branch_id="main",
                   step_id="A", branch_id="rules", version="v2")
        mapped = [dict(key, result_id="recipient", clause_ref="§1", expected="test"),
                  dict(key, result_id="count", clause_ref="§2", expected=1)]
        legacy = query_history([self.first], {"step_id": "A"}, bindings=mapped)["hits"]
        self.assertTrue(all(r["actual"] is None and r["observation"] == "ready" for r in legacy))
        self.assertTrue(all(r["result_status"] == "pending" and
                            r["result_source"] == "legacy_step" for r in legacy))
        source, proof = self.first/"observations.json", self.first/"step-evidence.json"
        data, index = json.loads(source.read_bytes()), json.loads(proof.read_bytes())
        values = [dict(result_id="count", expected=1, actual=0, status="mismatch", reason="wrong count"),
                  dict(result_id="recipient", expected="test", actual="test", status="passed")]
        step = data["cases"][0]["steps"][0]
        step.update(results=values, status="mismatch")
        index["steps"][0]["status"] = "mismatch"

        def update():
            write(source, data)
            index["source_sha256"] = digest(source)
            write(proof, index)
            return index_stage(self.first, bindings=mapped)

        sealed = update()
        recipient, count = query_history([sealed], {"branch_id": "rules"})["hits"]
        self.assertEqual((recipient["actual"], recipient["result_status"]), ("test", "passed"))
        self.assertEqual((count["actual"], count["result_status"], count["reason"]),
                         (0, "mismatch", "wrong count"))
        self.assertEqual(count["result_pointer"], "/cases/0/steps/0/results/0")
        self.assertEqual(sealed["items"][0]["result_status"], "passed")
        self.assertEqual(sealed["items"][1]["actual"], 0)
        for wrong in ([values[0]], values + [values[1]],
                      [values[0], dict(values[1], expected="other")],
                      [values[0], dict(values[1], step_id="wrong")]):
            step["results"] = wrong
            bad, = query_history([update()], {"result_id": "recipient"})["hits"]
            self.assertIsNone(bad["actual"])
            self.assertEqual(bad["result_status"], "pending")
            self.assertTrue(bad["gaps"])
        reused = query_history([sealed], {"result_id": "count"})["hits"][0]
        self.assertEqual(reused["result_status"], "pending")
