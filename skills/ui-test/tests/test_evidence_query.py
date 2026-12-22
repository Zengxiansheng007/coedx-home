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

    def project_report(self):
        report = self.root / "report" / "演练" / "catalogue.html"
        report.parent.mkdir(parents=True)
        report.write_text("<h1>目录 · r1</h1>", encoding="utf8")
        stage = self.first / "stage.json"
        write(stage, dict(json.loads(stage.read_bytes()), report_ref=report.relative_to(self.root).as_posix(),
                          report_owner={"sha256": digest(report)}))
        return report

    def test_project_report_roundtrip_and_tampering(self):
        from ui_test_core.evidence_query import index_stage
        report = self.project_report()
        (self.first / "report.html").unlink()
        index = index_stage(self.first)
        self.assertEqual(index["artifact_sha256"]["report.html"], digest(report))
        history = query_history([index], {})
        self.assertEqual(history["gaps"], [])
        archived = history["stages"][0]["report"]
        # A Windows temporary directory may use the short alias of the same file.
        self.assertTrue(report.samefile(archived["path"]))
        self.assertIs(archived["verified"], True)
        self.assertEqual(archived["sha256"], digest(report))
        report.write_text("<h1>changed r1</h1>", encoding="utf8")
        self.assertIn("digest_mismatch", {g["code"] for g in query_history([index], {})["gaps"]})
        report.unlink()
        self.assertIn("missing_artifact", {g["code"] for g in query_history([index], {})["gaps"]})

    def test_report_requires_exact_run_and_owner_digest_even_after_reindex(self):
        from ui_test_core.evidence_query import index_stage
        report = self.project_report()
        stage = self.first / "stage.json"
        data = json.loads(stage.read_bytes())
        for html, code in [("r10", "report_mismatch"), ("r1", "digest_absent"), ("r1", "digest_mismatch")]:
            report.write_text(html, encoding="utf8")
            expected = {"report_mismatch": digest(report), "digest_absent": None, "digest_mismatch": "wrong"}
            write(stage, dict(data, report_owner={"sha256": expected[code]}))
            history = query_history([index_stage(self.first)], {})
            self.assertIn(code, {g["code"] for g in history["gaps"]})
            self.assertFalse(history["stages"][0]["report"]["verified"])

    def test_unsafe_references_never_fall_back_to_local_report(self):
        report = self.project_report()
        stage = self.first / "stage.json"
        data = json.loads(stage.read_bytes())
        for ref in ["../report/x.html", "report/../report/x.html", "report/x.json", str(report),
                    "other/x.html", "report/a/b.html:stream.html", "https://example.invalid/a.html", None]:
            with self.subTest(ref=ref):
                write(stage, dict(data, report_ref=ref))
                history = query_history([self.first], {})
                self.assertIn("unsafe_path", {g["code"] for g in history["gaps"]})
                self.assertIsNone(history["stages"][0]["report"]["sha256"])

    def chrome(self, **override):
        stage = self.first / "stage.json"
        meta = json.loads(stage.read_bytes())
        meta["cases"][0]["attempts"][0]["version"] = None
        write(stage, dict(meta, stage_type="explore-chrome"))
        plan = self.first / "chrome-plan.json"
        row = dict(case_id="C1", branch_id="main", attempt_ref="1",
                   steps=[dict(step_id="A"), dict(step_id="later")])
        write(plan, {**row, "run_id": "r1", **override})
        obs = self.first / "observations.json"
        write(obs, dict(json.loads(obs.read_bytes()), stage="explore-chrome", plan_sha256=digest(plan)))
        proof = self.first / "step-evidence.json"
        write(proof, dict(json.loads(proof.read_bytes()), source_sha256=digest(obs)))
        return plan

    def test_chrome_execution_revision_requires_frozen_plan(self):
        from ui_test_core.evidence_query import index_stage
        plan = self.chrome()
        version = "sha256:" + digest(plan)
        index = index_stage(self.first)
        hit, = query_history([index], {"step_id": "A", "version": version})["hits"]
        self.assertEqual(hit["execution_version"], version)
        self.assertTrue(hit["plan"]["verified"])
        self.assertEqual(hit["gaps"], [])
        (self.root / "plan.json").write_bytes(plan.read_bytes())
        plan.write_bytes(b"{}")
        for code in ("digest_mismatch", "missing_artifact"):
            history = query_history([index], {})
            self.assertTrue({code, "unknown_version"} <= {g["code"] for g in history["gaps"]})
            self.assertIsNone(history["hits"][0]["version"])
            plan.unlink(missing_ok=True)

    def test_chrome_unproven_identity_never_yields_a_version(self):
        for changes in [dict(case_id="B"), dict(attempt_ref="other"), dict(branch_id="other"),
                        dict(run_id="wrong"), dict(steps=[dict(step_id="other")])]:
            self.chrome(**changes)
            result = query_history([self.first], {})
            self.assertTrue({"identity_mismatch", "unknown_version"} <= {g["code"] for g in result["gaps"]})
            self.assertIsNone(result["hits"][0]["version"])
        self.chrome()
        (self.first / "observations.json").write_bytes((self.first / "observations.json").read_bytes() + b" ")
        self.assertIn("unknown_version", {g["code"] for g in query_history([self.first], {})["gaps"]})

    def test_chrome_batch_identifies_one_attempt_even_if_report_is_lost(self):
        plan = self.chrome()
        source = json.loads(plan.read_bytes())
        del source["run_id"]
        plan = self.chrome(cases=[source, dict(source, case_id="other")])
        data = json.loads(plan.read_bytes())
        for key in ("case_id", "branch_id", "attempt_ref", "steps"):
            del data[key]
        (self.first / "report.html").unlink()
        for duplicate in (False, True):
            if duplicate:
                data["cases"].append(source)
            write(plan, data)
            obs = self.first / "observations.json"
            write(obs, dict(json.loads(obs.read_bytes()), plan_sha256=digest(plan)))
            proof = self.first / "step-evidence.json"
            write(proof, dict(json.loads(proof.read_bytes()), source_sha256=digest(obs)))
            history = query_history([self.first], {})
            self.assertIn("missing_artifact", {g["code"] for g in history["gaps"]})
            self.assertEqual(history["hits"][0]["version"], None if duplicate else "sha256:" + digest(plan))

    def test_legacy_stage_relative_report_still_checks_recorded_digest(self):
        stage = self.first / "stage.json"
        data = json.loads(stage.read_bytes())
        write(stage, dict(data, report_ref="运行/r1/report.html"))
        self.assertFalse(query_history([self.first], {})["gaps"])
        write(stage, dict(data, report_ref="report.html", report_owner={"sha256": "wrong"}))
        self.assertIn("digest_mismatch", {g["code"] for g in query_history([self.first], {})["gaps"]})
