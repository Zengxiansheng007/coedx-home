"""Send P0 observations to the selected test-point skill and re-open its full answer."""
from pathlib import Path
import hashlib
import json

from ui_test_core.p1_probe import collect_facts, read_receipt
from point_recheck import recheck


def _bytes(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2).encode()


def _return(request, evidence):
    branches = recheck(request, evidence)
    indexed = {b["branch_id"]: b for b in branches}
    waiting, ready = {}, []
    for item in evidence["items"]:
        branch = indexed[item["branch_id"]]
        ids = [r["result_id"] for r in branch["results"]]
        if (any(type(i) is not int for i in item["result_ids"])
                or item["result_ids"] != [i for i in ids if i in item["result_ids"]]):
            raise ValueError("Unknown or reordered point result")
        reasons = branch["blockers"] + item["missing_direct"] + item["missing_facts"]
        if reasons:
            waiting[item["case_id"]] = reasons
        else:
            ready.append(item["case_id"])
    return dict(version=request["version"], module=request["module"], branches=branches,
                status="manual_start_required" if ready else "waiting",
                ready=ready, waiting=waiting, items=evidence["items"], probe_plan=evidence["probe_plan"])


def request_review(request, directory, *, executor=None, approval=None):
    root = Path(directory)
    evidence = collect_facts(request)
    answer = _return(request, evidence)
    root.mkdir(parents=True, exist_ok=False)
    if approval and executor and evidence["probe_plan"]:
        blocked = {b["branch_id"] for b in answer["branches"] if b["blockers"]}
        if any(i["branch_id"] in blocked for job in evidence["probe_plan"] for i in job["selection"]):
            raise ValueError("Resolve pending rules or review before requesting new observations")
        (root / "initial-return.json").write_bytes(_bytes(answer))
        evidence = collect_facts(request, executor=executor, approval=approval)
        evidence["approval"] = dict(approval)
        answer = _return(request, evidence)
    (root / "request.json").write_bytes(_bytes(request))
    (root / "evidence.json").write_bytes(_bytes(evidence))
    answer["request_sha256"] = hashlib.sha256(_bytes(request)).hexdigest()
    answer["evidence_sha256"] = hashlib.sha256(_bytes(evidence)).hexdigest()
    (root / "return.json").write_bytes(_bytes(answer))
    return dict(answer, sha256=hashlib.sha256(_bytes(answer)).hexdigest())


def start_p1(directory, manual_start):
    root = Path(directory)
    decision = read_receipt(manual_start)
    if not decision:
        return {"selection": [], "status": "manual_start_required"}
    raw = (root / "return.json").read_bytes()
    answer = json.loads(raw)
    if (decision.get("action") != "start_p1" or decision.get("module") != answer["module"]
            or not decision.get("reply", "").strip() or decision.get("version") != answer["version"]
            or not decision.get("scope") or decision.get("return_sha256") != hashlib.sha256(raw).hexdigest()
            or decision["scope"] != [i for i in answer["ready"] if i in decision["scope"]]):
        raise ValueError("Manual start does not bind this review and exact ready scope")
    request = read_receipt(dict(path=root / "request.json", sha256=answer["request_sha256"]))
    saved = read_receipt(dict(path=root / "evidence.json", sha256=answer["evidence_sha256"]))
    if saved.get("approval"):
        # Re-open the returned stage bytes. No live executor is available here.
        checked = collect_facts(request, executor=lambda job: saved["captures"][job["id"]],
                                approval=saved["approval"])
        checked["approval"] = saved["approval"]
    else:
        checked = collect_facts(request)
    if saved != checked or _return(request, checked) != {k:v for k,v in answer.items()
                                                       if k not in ("request_sha256", "evidence_sha256")}:
        raise ValueError("Evidence or point review changed")
    return dict(status="start", module=answer["module"], version=answer["version"],
                facts={f["id"]: f for f in request["facts"]}, selection=[dict(i, execution_status="not_run") for i in answer["items"]
                                           if i["case_id"] in decision["scope"]])


def check_entry(request, candidates):
    """Rebind the exact manually started scope at #225's existing extension gate."""
    dependencies = request.get("p1_dependencies")
    ref = request["p1_return"]
    approved = start_p1(ref["directory"], ref.get("manual_start"))
    selected = approved["selection"]
    if not selected or [i["case_id"] for i in selected] != candidates or not dependencies:
        raise ValueError("P1 writing requires the exact user-started selections")
    for item in selected:
        dependency = dependencies.get(item["case_id"], {})
        reviewed = dict(point_version=approved["version"], branch_id=item["branch_id"],
                        result_ids=item["result_ids"])
        if _bytes({k: dependency.get(k) for k in reviewed}) != _bytes(reviewed):
            raise ValueError("P1 point version, branch or ordered results differ from the reviewed scope")
        required = {approved["facts"][key]["case_id"] for key in item["requires"]}
        if (set(dependency["uses"]) != required or
                not dependency["module_path"] or dependency["module_path"][-1] != approved["module"]):
            raise ValueError("Direct module or P0 dependency differs from the reviewed scope")
