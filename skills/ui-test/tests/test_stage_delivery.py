"""Public, non-browser examples for same-version stage delivery."""
import json
from pathlib import Path
import subprocess
import sys

from tests.test_evidence_query import publish, digest, write
from scripts.ui_test_core.case_intake import fingerprint

ENTRY = Path(__file__).resolve().parents[1] / "scripts/ui_test_suite.py"


def command(*args):
    return subprocess.run([sys.executable, "-B", str(ENTRY), *args], encoding="utf8", capture_output=True)


def sample(root):
    stage = publish(root)
    source = stage / "observations.json"
    doc = json.loads(source.read_bytes())
    case = doc["cases"][0]
    result = dict(id="available", expected=False, source="catalog rule 5", wait="visible", target="available")
    pending = dict(result, id="changed")
    plan = dict(schema_version="case-plan.v1", selection=["C1"], strategy="explore", version="v2",
                gaps=[], project="shop", environment="qa", module="sales",
                cases=[dict(id="C1", level="P1", steps=[dict(id="A", checks=[result]),
                                                       dict(id="later", checks=[pending])])])
    plan["plan_sha256"] = fingerprint(plan)
    write(root / "input.json", dict(plan=plan))
    for step, check in zip(case["planned_steps"], (result, pending)):
        step.update(result_checks=[check], case_plan_sha256=plan["plan_sha256"],
                    case_binding=dict(plan_file="input.json", branch_id="stock", case_id="C1"))
    write(root / "values.json", [dict(id="available", value=False, run_id=doc["run_id"],
          case_id="C1", step_id="A", attempt_id=case["attempt_ref"], case_plan_sha256=plan["plan_sha256"])])
    case["steps"][0]["results"] = [dict(result_id="available", status="passed", expected=False, actual=False,
                                        evidence=dict(file="values.json", pointer="/0/value", sha256=digest(root / "values.json")))]
    write(source, doc)
    refs = stage / "step-evidence.json"
    write(refs, dict(json.loads(refs.read_bytes()), source_sha256=digest(source)))
    return source


def test_partial_delivery_and_lost_readback(tmp_path):
    source = sample(tmp_path)
    result = command("case-delivery", str(source))
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    history = json.loads(Path(data["case_history"]).read_bytes())
    assert not history["gaps"] and history["actions_taken"] == 0
    assert [(h["result_status"], h["actual"]) for h in history["hits"]] == [
        ("passed", False), ("not-executed", None)]
    index = json.loads(Path(data["case_index"]).read_bytes())
    (tmp_path / "values.json").unlink()
    write(tmp_path / "query.json", dict(sources=[index], scope={"branch_id": "stock"}))
    repeat = command("case-history", str(tmp_path / "query.json"))
    result = json.loads(repeat.stdout)
    assert result["hits"][0]["result_status"] == "pending"
    assert "missing_result_evidence" in {g["code"] for g in result["gaps"]}


def test_wrong_plan_rejected(tmp_path):
    source = sample(tmp_path)
    plan = tmp_path / "input.json"
    write(plan, {"plan": {"gaps": ["wrong version"]}})
    result = command("case-delivery", str(source))
    assert result.returncode == 2 and "E_CASE_PLAN" in result.stderr
    assert not (source.parent / "case-index.json").exists()


def test_query_rejects_changed_input_after_indexing(tmp_path):
    source = sample(tmp_path)
    delivery = json.loads(command("case-delivery", str(source)).stdout)
    index = json.loads(Path(delivery["case_index"]).read_bytes())
    write(tmp_path / "input.json", {"plan": {"version": "another"}})
    write(tmp_path / "query.json", dict(sources=[index], scope={"result_id": "available"}))
    report = json.loads(command("case-history", str(tmp_path / "query.json")).stdout)
    assert report["hits"][0]["result_status"] == "pending"
    assert "case_plan_mismatch" in {gap["code"] for gap in report["gaps"]}


def test_chrome_stopped_before_first_action(tmp_path):
    source = sample(tmp_path)
    stage = source.parent
    plan = json.loads((tmp_path/"input.json").read_bytes())["plan"]
    plan.pop("plan_sha256")
    plan["strategy"] = "explore-chrome"
    plan["plan_sha256"] = fingerprint(plan)
    write(tmp_path/"input.json", dict(plan=plan))
    doc = json.loads(source.read_bytes())
    case = doc["cases"][0]
    case.update(status="not_executed", steps=[], dispatch_count=0, attempt_progress="not_started")
    for step in case["planned_steps"]:
        step["case_plan_sha256"] = plan["plan_sha256"]
    write(stage/"chrome-plan.json", dict(run_id="r1", case_id="C1", branch_id="main",
          attempt_ref="1", steps=case["planned_steps"]))
    doc.update(stage="explore-chrome", plan_sha256=digest(stage/"chrome-plan.json"))
    write(source, doc)
    for name in ("stage.json", "step-evidence.json", "evidence-index.json", "execution-summary.json"):
        path = stage/name
        data = json.loads(path.read_bytes())
        if name == "stage.json":
            data.update(stage_type="explore-chrome")
            data["cases"][0].update(attempts=[], status="not_executed")
        else:
            data["stage"] = "explore-chrome"
            if name == "step-evidence.json":
                data.update(steps=[],source_sha256=digest(source))
            elif name == "evidence-index.json":
                entry = data["cases"][0]
                entry["planned_attempt_ref"] = entry.pop("attempt_ref")
            else:
                data["cases"][0]["status"] = "not_executed"
        write(path, data)
    delivery = json.loads(command("case-delivery", str(source)).stdout)
    history = json.loads(Path(delivery["case_history"]).read_bytes())
    assert not history["gaps"]
    assert len(history["hits"]) == 2
    assert all(h["result_status"]=="not-executed" and h["action_count"]==0 for h in history["hits"])


def test_original_bound_items_cannot_be_reassigned_or_omitted(tmp_path):
    from copy import deepcopy
    from scripts.ui_test_core.evidence_query import query_history
    source = sample(tmp_path)
    delivery = json.loads(command("case-delivery", str(source)).stdout)
    baseline = json.loads(Path(delivery["case_index"]).read_bytes())
    for change in (dict(branch_id="wrong"), dict(clause_ref="catalog rule 6"), None):
        index = deepcopy(baseline)
        if change:
            index["bindings"][0].update(change)
        else:
            index["bindings"].pop(0)
        report = query_history([index], {})
        assert "case_binding_mismatch" in {g["code"] for g in report["gaps"]}
        assert not any(h.get("result_status") == "passed" for h in report["hits"])


def test_delivery_uses_the_same_dynamic_expected_value(tmp_path):
    source = sample(tmp_path)
    plan = json.loads((tmp_path / "input.json").read_bytes())["plan"]
    plan.pop("plan_sha256")
    plan["cases"][0]["steps"][0]["checks"][0]["expected"] = "$available"
    plan["plan_sha256"] = fingerprint(plan)
    write(tmp_path / "input.json", dict(plan=plan))
    doc = json.loads(source.read_bytes())
    case = doc["cases"][0]
    for step in case["planned_steps"]:
        step["case_plan_sha256"] = plan["plan_sha256"]
    case["planned_steps"][0]["case_binding"]["values"] = dict(available=False)
    facts = tmp_path / "values.json"
    rows = json.loads(facts.read_bytes())
    rows[0]["case_plan_sha256"] = plan["plan_sha256"]
    write(facts, rows)
    case["steps"][0]["results"][0]["evidence"]["sha256"] = digest(facts)
    write(source, doc)
    refs = source.parent / "step-evidence.json"
    write(refs, dict(json.loads(refs.read_bytes()), source_sha256=digest(source)))
    result = command("case-delivery", str(source))
    assert result.returncode == 0, result.stderr
    history = json.loads((source.parent / "case-history.json").read_bytes())
    assert not history["gaps"]
    assert history["hits"][0]["expected"] is False
    assert history["hits"][0]["result_status"] == "passed"


def test_query_cannot_append_a_different_branch_to_a_sealed_result(tmp_path):
    from scripts.ui_test_core.evidence_query import query_history
    source = sample(tmp_path)
    delivery = json.loads(command("case-delivery", str(source)).stdout)
    index = json.loads(Path(delivery["case_index"]).read_bytes())
    wrong = dict(index["bindings"][0], branch_id="wrong")
    direct = {k: v for k, v in index.items() if k not in ("kind", "bindings", "items", "gaps")}
    other = dict(index, bindings=[wrong])
    for sources, extra in (([index], [wrong]), ([direct], [wrong]), ([index, other], [])):
        report = query_history(sources, {"branch_id": "wrong"}, bindings=extra)
        assert "case_binding_mismatch" in {g["code"] for g in report["gaps"]}
        assert not any(h.get("result_status") == "passed" for h in report["hits"])
