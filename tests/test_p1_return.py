"""#247 exercises the actual point review archive and public P1 extension seam."""
from pathlib import Path
import json
import hashlib
import sys
import pytest
import tempfile

ROOT = Path(__file__).resolve().parents[1]
for directory in (".agents/skills/test-case-authoring/scripts", "skills/test-point-discovery/scripts",
                  "skills/ui-test/scripts", "skills/ui-test/tests"):
    sys.path.insert(0, str(ROOT / directory))

from test_p1_probe import batch, missing, original, approve
from p1_return import request_review, start_p1
import review_bundle
import review_record


@pytest.fixture
def tmp_path():
    # Leave room for 64-character snapshot names on Windows.
    with tempfile.TemporaryDirectory(prefix="p1") as folder:
        yield Path(folder)


def seal(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def point_package(directory, rules, module="sales", *, approved=True):
    directory.mkdir(parents=True)
    source = seal(directory / "prd.json", rules)
    points = []
    for key, text in rules.items():
        points.append(dict(id=key, title=key, condition="open "+key, path=[key],
                           sources=[dict(source, locator="/"+key)], outcomes=[dict(text=text, sources=[1])],
                           expected=text, methods=[], samples=[], existing_ids=[], review_notes=[], context=[]))
    data = dict(owner=dict(group="demo", product="shop", system="lab", category="sales", module=module),
                task="rule check", module=module, scope=[[key] for key in rules], rules=points,
                outline_version="outline1", outline_decision="conversation1", format_version="v0.2")
    data["version"] = review_bundle.fingerprint(data)
    for name, text in review_bundle.views(data).items():
        (directory / name).write_bytes(text.encode())
    seal(directory / "review.json", data)
    request = dict(version=data["version"], scope=list(rules), attachments={"prd":"prd.json"},
                   writer="isolated-writer", axes={})
    for axis in ("format", "requirements"):
        reply = axis+".json"
        request["attachments"][axis] = reply
        items = [dict(item=key, outcome=1, source="prd", locator="/"+key,
                      draft_locator=key, reply_locator=key, result="通过") for key in rules]
        seal(directory / reply, items)
        request["axes"][axis] = dict(task="isolated-"+axis, reply=axis, items=items)
    seal(directory / "request.json", request)
    review_record.seal(directory, directory / "request.json")
    ref = seal(directory / "approval.json", dict(action="approve", version=data["version"], module=module,
               scope=list(rules) if approved else [], reply="模拟审批"))
    return dict(directory=str(directory), approval=ref, version=data["version"])

def test_whole_module_recheck_and_manual_start_revalidate_returned_scope(tmp_path):
    source = original(tmp_path, "r1")
    request = batch(source)
    package = point_package(tmp_path/"point", {"low":"ready","high":"ready","other":"absent","deferred":"pending"})
    request.update(version=package["version"], points=package,
                   comparisons={"low": {"1":"shared"}, "high":{"1":"shared"}, "other":{"1":"shared"}})
    for item in request["items"]:
        item["result_ids"] = [1]
    folder = tmp_path / "exchange"
    result = request_review(request,folder)
    assert [r["state"] for r in result["branches"]] == ["confirmed","confirmed","different","untouched"]
    assert result["ready"] == ["low","high"] and result["status"] == "manual_start_required"
    assert result["branches"][0]["results"][0]["sources"] != result["branches"][1]["results"][0]["sources"]
    assert start_p1(folder,None)["selection"] == []
    grant = seal(tmp_path/"decision.json", dict(action="start_p1", module="sales",
                version=package["version"], scope=["low"], reply="模拟启动 low", return_sha256=result["sha256"]))
    allowed = start_p1(folder,grant)
    assert [i["case_id"] for i in allowed["selection"]] == ["low"]
    assert allowed["selection"][0]["execution_status"] == "not_run"
    (tmp_path/"运行/r1/screen.png").write_bytes(b"changed")
    with pytest.raises(ValueError):
        start_p1(folder,grant)

def test_targeted_supplement_redispatches_full_outline_and_rechecks_the_new_original(tmp_path):
    request = missing(batch(original(tmp_path, "r1")))
    package = point_package(tmp_path/"point", {"low":"ready","high":"ready"})
    request.update(version=package["version"], points=package,
                   comparisons={"low":{"1":"shared"}, "high":{"1":"extra"}})
    for item in request["items"]:
        item["result_ids"] = [1]
    first = request_review(request,tmp_path/"first")
    assert first["ready"] == ["low"]
    assert first["branches"][1]["state"] == "untouched"
    permission = approve(tmp_path, first)
    folder = tmp_path/"second"
    after = request_review(request,folder,approval=permission,
                           executor=lambda plan: original(tmp_path,"probe",step="X",arrival=True))
    assert after["ready"] == ["low","high"]
    assert after["branches"][1]["results"][0]["observation"]["run_id"] == "probe"
    assert after["branches"][0] == first["branches"][0]
    assert json.loads((folder/"initial-return.json").read_text(encoding="utf8"))["ready"] == ["low"]
    grant = seal(tmp_path/"manual.json", dict(action="start_p1", module="sales", version=request["version"],
                  scope=["high"], reply="模拟启动 high", return_sha256=after["sha256"]))
    assert start_p1(folder,grant)["selection"][0]["case_id"]=="high"
    (tmp_path/"运行/probe/screen.png").unlink()
    with pytest.raises(ValueError):
        start_p1(folder,grant)


def test_new_rules_cannot_borrow_old_approval_or_missing_review(tmp_path):
    request = batch(original(tmp_path,"r1"))
    old = point_package(tmp_path/"old", {"low":"different","high":"ready"})
    request.update(version=old["version"], points=old, comparisons={"low":{"1":"shared"}})
    for item in request["items"]:
        item["result_ids"] = [1]
    initial = request_review(request,tmp_path/"first")
    assert initial["ready"] == ["high"] and "business_decision_required" in initial["waiting"]["low"]
    new = point_package(tmp_path/"new", {"low":"ready","high":"ready"})
    request.update(version=new["version"], points=dict(new, approval=old["approval"]))
    assert request_review(request,tmp_path/"second")["ready"] == []
    request.update(points=new)
    assert request_review(request,tmp_path/"third")["ready"] == ["low","high"]
    (tmp_path/"new/review-evidence").rename(tmp_path/"withheld")
    assert request_review(request,tmp_path/"fourth")["ready"] == []

def test_manual_return_is_rechecked_at_the_actual_extension_entry(tmp_path):
    from test_extension import expansion
    from extension import build_extension
    from ui_test_core.evidence_query import index_stage
    from test_evidence_query import publish
    catalog, baseline, reports, entry, design = expansion()
    stage = publish(tmp_path, "p0", case="EDIT")
    metadata = json.loads((stage/"stage.json").read_bytes())
    seal(stage/"stage.json",dict(metadata,module="Notes"))
    source = index_stage({"path":stage,"level":"P0","context_ref":"fixture"})
    package = point_package(tmp_path/"point", {"LOW":"ready", "HIGH":"ready"},module="Notes")
    request = batch(source)
    request.update(version=package["version"], points=package, module="Notes",
                   comparisons={"LOW":{"1":"shared"}, "HIGH":{"1":"shared"}})
    request["facts"][0]["case_id"]="EDIT"
    for item in request["items"]:
        item.update(case_id=item["case_id"].upper(),branch_id=item["branch_id"].upper(), result_ids=[1])
    folder = tmp_path/"return"
    approval = request_review(request, folder)
    direct = dict(module_path=catalog["cases"][0]["module_path"][:-1],
                  basis="sample", uses={"EDIT":{next(iter(baseline["cases"]["EDIT"]["required_checks"])):"read"}})
    entry.update(p1_dependencies={key:dict(direct, point_version=package["version"], branch_id=key, result_ids=[1]) for key in ("LOW","HIGH")}, p1_return={"directory":str(folder)})
    entry["manual_start"]["p1_dependencies"]=entry["p1_dependencies"]
    with pytest.raises(ValueError):
        build_extension(catalog,baseline,reports,entry,design,mode="simulation")
    def begin(scope):
        return seal(tmp_path/"go.json",dict(action="start_p1", scope=scope, module="Notes",
            reply="模拟启动",version=request["version"], return_sha256=approval["sha256"]))
    entry["p1_return"]["manual_start"]=begin(["LOW"])
    with pytest.raises(ValueError):
        build_extension(catalog,baseline,reports,entry,design,mode="simulation")
    entry["p1_return"]["manual_start"]=begin(["LOW","HIGH"])
    result = build_extension(catalog,baseline,reports,entry,design,mode="simulation")
    assert [c["id"] for c in result["batch"]["cases"]]==["LOW","HIGH"]
    assert all(c["execution_status"]=="not_run" for c in result["batch"]["cases"])
    # Changing both the submitted dependency and the #225 copy cannot change the reviewed packet.
    for altered in (dict(point_version="another"), dict(branch_id="HIGH"),
                    dict(result_ids=[2]), dict(result_ids=[]), dict(result_ids=[True])):
        bound = entry["p1_dependencies"]["LOW"]
        entry["p1_dependencies"]["LOW"] = dict(bound, **altered)
        with pytest.raises(ValueError, match="point"):
            build_extension(catalog,baseline,reports,entry,design,mode="simulation")
        entry["p1_dependencies"]["LOW"] = bound
    del entry["p1_dependencies"]["LOW"]["point_version"]
    with pytest.raises(ValueError, match="point"):
        build_extension(catalog,baseline,reports,entry,design,mode="simulation")
