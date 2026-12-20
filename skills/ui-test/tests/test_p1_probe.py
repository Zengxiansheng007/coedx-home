"""Offline EX-06 probe tests exercise the standard published stage format."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ui_test_core.evidence_query import index_stage
from ui_test_core.p1_probe import collect_facts
from test_evidence_query import publish


def original(root, run, step="A", *, case="P0", version="v2", status="passed", arrival=False):
    stage = publish(root, run, case=case, step=step, version=version, status=status)
    if arrival:
        source, evidence = stage / "observations.json", stage / "step-evidence.json"
        rows, proof = json.loads(source.read_bytes()), json.loads(evidence.read_bytes())
        first = rows["cases"][0]["steps"][0]
        opening = dict(first, step_id="open", images=[dict(first["images"][0], step_id="open")])
        rows["cases"][0]["steps"].insert(0, opening)
        source.write_text(json.dumps(rows))
        proof["source_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
        proof["steps"].insert(0, dict(proof["steps"][0], step_id="open"))
        proof["steps"][1]["pointer"] = "/cases/0/steps/1"
        evidence.write_text(json.dumps(proof))
    return index_stage({"path": stage, "level": "P0", "context_ref": "approved P0 fixture"})


def batch(source):
    return dict(project="shop", module="sales", environment="qa", version="points-v2",
                strategy="explore-chrome", sources=[source],
                items=[dict(case_id=i, branch_id=i, result_ids=[i+"-check"], requires=["shared"])
                       for i in ("low", "high")],
                facts=[dict(id="shared", case_id="P0", version="v2", step_id="A",
                            kind="read", criterion="ready")])


def test_shared_observation_is_read_once_and_missing_direct_report_blocks_all_users(tmp_path):
    request = batch(original(tmp_path, "r1"))
    result = collect_facts(request, executor=lambda _: 1/0)
    assert result["actions_taken"] == 0 and result["stops"] == []
    assert [item["status"] for item in result["items"]] == ["evidenced", "evidenced"]
    assert result["prior"]["shared"]["actual"] == "ready"
    assert result["prior"]["shared"]["screenshots"][0]["verified"]
    assert result["items"][0]["result_ids"] != result["items"][1]["result_ids"]
    for name, value in (("module", "other"), ("project", "other"), ("environment", "other")):
        assert all(i["missing_direct"] for i in collect_facts(dict(request, **{name: value}))["items"])
    (tmp_path / "运行/r1/report.html").unlink()
    blocked = collect_facts(request, executor=lambda _: 1/0)
    assert [i["missing_direct"] for i in blocked["items"]] == [["P0"], ["P0"]]
    assert blocked["actions_taken"] == 0 and not blocked["probe_plan"]

def approve(tmp_path, result):
    plan = result["probe_plan"]
    path = tmp_path / "approval.json"
    path.write_text(json.dumps(dict(scope=plan, reply="Allow this read", action="probe")))
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def missing(request):
    request["facts"].append(dict(id="extra", case_id="P0", version="v2", step_id="X",
                                 kind="read", criterion="ready", arrival=["open"]))
    request["items"][1]["requires"].append("extra")
    return request


def test_execute_only_the_missing_read_and_arrival_with_bound_approval(tmp_path):
    request = missing(batch(original(tmp_path, "r1")))
    denied = collect_facts(request, executor=lambda _: 1/0)
    assert denied["stops"][0]["code"] == "approval_required"
    assert [row["status"] for row in denied["items"]] == ["evidenced", "waiting"]
    approval = approve(tmp_path, denied)
    changed = collect_facts(dict(request, version="v3"), approval=approval, executor=lambda _: 1/0)
    assert changed["actions_taken"] == 0 and changed["stops"]
    calls = []

    def take(plan):
        calls.append(plan)
        return original(tmp_path, "fresh", step="X", arrival=True)

    result = collect_facts(request, approval=approval, executor=take)
    assert len(calls) == 1 and calls[0]["steps"] == ["open", "X"]
    assert result["probe_results"]["extra"]["actual"] == "ready"
    assert result["probe_results"]["extra"]["screenshots"][0]["verified"]
    assert [i["status"] for i in result["items"]] == ["evidenced", "evidenced"]
    assert not collect_facts(request, approval=approval, executor=lambda _: request["sources"][0])["probe_results"]
    assert not collect_facts(request, approval=approval,
                             executor=lambda _: original(tmp_path, "r3", "X", version="v1"))["probe_results"]
    assert not collect_facts(request, approval=approval,
                             executor=lambda _: original(tmp_path, "r4", "X", status="blocked"))["probe_results"]
    assert not collect_facts(dict(request, strategy="explore"), approval=approval, executor=lambda _: 1/0)["actions_taken"]

def test_fact_payload_cannot_override_executor_and_stop_if_arrival_is_not_evidenced(tmp_path):
    request = missing(batch(original(tmp_path, "r1")))
    first = collect_facts(request)
    approval = approve(tmp_path, first)
    incomplete = collect_facts(request, approval=approval, executor=lambda _: original(tmp_path,"noarrival","X"))
    assert not incomplete["probe_results"] and incomplete["stops"]
    request["facts"][1]["strategy"] = "explore"
    import pytest
    with pytest.raises(ValueError):
        collect_facts(request, approval=approval, executor=lambda _: 1/0)


def test_p1_probe_requires_original_approved_model_boundary_and_no_draft(tmp_path):
    request = missing(batch(original(tmp_path, "initial")))
    request["strategy"] = "explore"
    assert collect_facts(request)["stops"][0]["code"] == "model_scope_required"
    request["model_scope"] = "only isolated extra screenshot"
    approval = approve(tmp_path,collect_facts(request))
    calls = []
    def read(job):
        calls.append(job)
        return original(tmp_path, "probe", "X", arrival=True)
    result = collect_facts(request, approval=approval, executor=read)
    assert result["probe_results"]["extra"]["step_id"] == "X" and len(calls) == 1
    assert result["actions_taken"] == 2
    import pytest
    with pytest.raises(ValueError, match="p1_handoff"):
        collect_facts(dict(request, draft={"status":"complete"}))

def test_verified_difference_is_returned_and_never_silently_probed_again(tmp_path):
    request = batch(original(tmp_path, "r1"))
    request["facts"][0]["criterion"] = "closed"
    result = collect_facts(request, executor=lambda _: 1/0)
    assert not result["probe_plan"] and result["differences"]["shared"]["actual"] == "ready"
    assert all(row["status"] == "waiting" for row in result["items"])
    assert result["stops"][0]["code"] == "observed_difference"
    request["facts"][0].update(action="different action")
    assert "shared" not in collect_facts(request)["differences"]
