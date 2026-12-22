"""Project an approved selection onto a sealed stage, never onto a page."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .case_intake import fingerprint
from .case_session import _bound


def _snapshot(root, binding, digest, route):
    relative = Path(binding["plan_file"])
    source = (root / relative).resolve()
    if relative.anchor or not source.is_relative_to(root) or source.suffix != ".json":
        raise ValueError("E_CASE_PLAN_PATH")
    data = json.loads(source.read_bytes())
    plan = data.get("plan", data)
    if (plan.get("gaps") != [] or plan.get("schema_version") != "case-plan.v1"
            or plan.get("strategy") != route or plan.get("plan_sha256") != digest
            or fingerprint({k: v for k, v in plan.items() if k != "plan_sha256"}) != digest):
        raise ValueError("E_CASE_PLAN_DIGEST")
    return plan, source


def _write(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf8") as output:
        json.dump(data, output, ensure_ascii=False, indent=2)
    os.replace(output.name, path)


def project_bindings(source, batch):
    source = Path(source).resolve(strict=True)
    stage = source.parent
    if source.name != "observations.json" or stage.parent.name != "运行":
        raise ValueError("E_CASE_STAGE_PATH")
    route = {"midscene": "explore", "explore-chrome": "explore-chrome"}[batch["stage"]]
    bindings = []
    meta = {"path": str(stage)}
    snapshot = None
    for case in batch["cases"]:
        for step in case.get("planned_steps", []):
            link = step.get("case_binding")
            if link is None:
                continue
            identity = (link["plan_file"], step["case_plan_sha256"])
            if snapshot is None:
                snapshot = identity
                plan, path = _snapshot(stage.parent.parent, link, identity[1], route)
                meta.update(project=plan["project"], environment=plan["environment"],
                            module=plan["module"], context_ref=str(path),
                            case_version=plan["version"], case_plan_sha256=identity[1])
            cid, sid = case["case_id"], step["step_id"]
            if snapshot != identity or link["case_id"] != cid or cid not in plan["selection"]:
                raise ValueError("E_CASE_PLAN_IDENTITY")
            selected, = [row for row in plan["cases"] if row["id"] == cid]
            original, = [s for s in selected["steps"] if s["id"] == sid]
            checks = _bound(original["checks"], link.get("values", {}))
            if fingerprint(checks) != fingerprint(step["result_checks"]):
                raise ValueError("E_CASE_PLAN_CHECKS")
            for check in checks:
                key = dict(run_id=batch["run_id"], attempt_id=case["attempt_ref"], case_id=cid,
                           source_branch_id=case["branch_id"], step_id=sid,
                           branch_id=check.get("branch_id", link["branch_id"]),
                           result_id=check["id"], expected=check["expected"], clause_ref=check["source"])
                if "object_id" in link:
                    key["object_id"] = link["object_id"]
                bindings.append(key)
    if not bindings:
        raise ValueError("E_CASE_PLAN_BINDINGS")
    return meta, bindings


def deliver(source):
    from .evidence_query import index_stage, query_history
    source = Path(source).resolve(strict=True)
    stage = source.parent
    meta, bindings = project_bindings(source, json.loads(source.read_bytes()))
    index = index_stage(meta, bindings=bindings)
    history = query_history([index], {})
    index_path, history_path = stage / "case-index.json", stage / "case-history.json"
    _write(index_path, index)
    _write(history_path, history)
    return dict(case_index=str(index_path), case_history=str(history_path),
                case_gaps=history["gaps"], case_results=len(bindings))
