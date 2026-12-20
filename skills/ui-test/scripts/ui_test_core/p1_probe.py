"""Acquire pre-draft facts from published P0 stages; never click or invoke a model here."""
import hashlib
import json
from pathlib import Path
from copy import deepcopy

from .evidence_query import query_history


def read_receipt(ref):
    """A host-recorded decision must be re-openable and byte-identical."""
    if not ref:
        return {}
    path = Path(ref["path"])
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != ref["sha256"]:
        raise ValueError("Decision changed")
    return json.loads(data)


def _probe(stages, plan, executor, approval):
    if not plan:
        return {}, [], {}, 0
    decision = read_receipt(approval)
    ok = (decision.get("action") == "probe" and str(decision.get("reply") or "").strip()
          and decision.get("scope") == plan)
    if not ok or not executor:
        return {}, [{"code": "executor_required" if ok else "approval_required",
                     "step_id": plan[0]["steps"][0]}], {}, 0
    found, captures, stops = {}, {}, []
    old = {stage["run_id"] for stage in stages}
    actions = 0
    for job in plan:
        key = job["id"]
        try:
            delivery = executor(deepcopy(job))
            captures[key] = delivery
            scope = {k: job[k] for k in ("project", "module", "environment", "version", "case_id")}
            rows = [h for h in query_history([delivery], {})["hits"] if h["status"] != "not-executed"]
            actions += len(rows)
            attempts = {(r["run_id"], r["attempt_id"], r["source_branch_id"]) for r in rows}
            if (len(attempts) == 1 and rows[0]["run_id"] not in old
                    and [r["step_id"] for r in rows] == job["steps"]
                    and all(_usable(r) and all(r[k] == v for k, v in scope.items()) for r in rows)):
                hit = dict(rows[-1], arrival_evidence=rows[:-1])
                if (hit["actual"] == job["criterion"]
                        and all(hit[k] == job[k] for k in ("object_ref", "page", "action") if k in job)):
                    found[key] = hit
                    old.add(hit["run_id"])
                    continue
        except (OSError, ValueError, KeyError, TypeError):
            rows = []
        stops.append(dict(code="probe_unverified", id=key, step_id=job["step_id"], observed=rows))
        return found, stops, captures, actions
    return found, stops, captures, actions



def _usable(hit):
    return (hit["status"] == "passed" and not hit["gaps"] and hit["actual"] not in (None, "")
            and all(it["verified"] for it in hit["artifacts"].values())
            and hit["screenshots"] and all(pic["verified"] for pic in hit["screenshots"]))


def _inventory(request):
    scope = {k: request[k] for k in ("project", "environment", "module")}
    if not all(scope.values()) or not request["version"] or request["strategy"] not in ("explore", "explore-chrome"):
        raise ValueError("Pin a module, reviewed version, environment and executor")
    history = query_history(request["sources"], dict(scope, level="P0"))
    rows = history["hits"]
    facts = {f["id"]: f for f in request["facts"]}
    if not facts or len(facts) != len(request["facts"]):
        raise ValueError("Expected unique facts")
    prior, available, differences = {}, set(), {}
    for key, fact in facts.items():
        allowed = {"id", "case_id", "version", "step_id", "kind", "criterion", "arrival",
                   "run_id", "attempt_id", "source_branch_id", "object_ref", "page", "action"}
        if (set(fact) - allowed or not key or fact.get("kind") not in {"entry", "option", "data", "read", "wait", "operation"}
                or not fact.get("version") or not fact.get("case_id") or not fact.get("step_id")
                or fact.get("criterion") in (None, "")):
            raise ValueError("Pin the required P0 case, step, version and fact")
        deps = [r for r in rows if r["case_id"] == fact["case_id"] and r["version"] == fact["version"]
                and all(r[k] == fact[k] for k in ("run_id", "attempt_id", "source_branch_id")
                        if k in fact) and _usable(r)]
        if deps:
            available.add(key)
        hits = [r for r in deps if r["step_id"] == fact["step_id"]
                and all(r[k] == fact[k] for k in ("object_ref", "page", "action") if k in fact)]
        if len(hits) > 1:
            available.discard(key)  # Never choose an attempt by whether the value happens to match.
        elif len(hits) == 1:
            if hits[0]["actual"] == fact["criterion"]:
                prior[key] = hits[0]
            else:
                differences[key] = hits[0]
    return facts, prior, available, history["stages"], differences


def collect_facts(request, *, executor=None, approval=None):
    if request.get("draft", {}).get("status") == "complete":
        raise ValueError("Use the selected executor's completed draft comparison and p1_handoff")
    facts, prior, available, stages, differences = _inventory(request)
    items = []
    if not request["items"] or len({i["case_id"] for i in request["items"]}) != len(request["items"]):
        raise ValueError("Identify each proposed case once")
    for item in request["items"]:
        needed = item["requires"]
        if not item["result_ids"] or not needed or not set(needed) <= facts.keys():
            raise ValueError("Need exact P1 results and direct facts")
        direct = sorted({facts[k]["case_id"] for k in needed if k not in available})
        missing = [k for k in needed if k not in prior]
        items.append(dict(item, facts=[k for k in needed if k in prior], missing_direct=direct,
                          missing_facts=missing, status="waiting" if missing else "evidenced"))
    stops = [dict(code="direct_report_required", case_id=i["case_id"], missing=i["missing_direct"])
             for i in items if i["missing_direct"]]
    plan = []
    for key, fact in facts.items():
        users = [i for i in items if key in i["missing_facts"] and not i["missing_direct"]]
        if not users:
            continue
        if key in differences:
            stops.append(dict(code="observed_difference", id=key, step_id=fact["step_id"]))
            continue
        job = {k: request[k] for k in ("project", "module", "environment", "strategy")}
        job.update(fact, reviewed_version=request["version"], steps=[*fact.get("arrival", []), fact["step_id"]],
                   selection=[{k: i[k] for k in ("case_id", "branch_id", "result_ids")} for i in users])
        if request["strategy"] == "explore" and not request.get("model_scope"):
            stops.append(dict(code="model_scope_required", step_id=fact["step_id"]))
            continue
        if request["strategy"] == "explore":
            job["model_scope"] = request["model_scope"]
        plan.append(job)
    results, halted, captures, calls = _probe(stages, plan, executor, approval)
    for item in items:
        item["facts"] = [k for k in item["requires"] if k in prior or k in results]
        item["missing_facts"] = [k for k in item["requires"] if k not in item["facts"]]
        if not item["missing_direct"] and not item["missing_facts"]:
            item["status"] = "evidenced"
    return dict(schema_version=1, items=items, prior=prior, stages=stages, probe_plan=plan, probe_results=results,
                differences=differences, captures=captures, stops=stops+halted, actions_taken=calls)
