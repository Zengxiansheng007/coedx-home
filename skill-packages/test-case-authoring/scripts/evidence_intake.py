"""Query the selected UI-Test suite without entering an executor or editing a draft."""
from copy import deepcopy


def history_reader(sources, *, filters=None, links=(), bindings=()):
    """Adapt EX-05/08 to task_scope.open_task(query=...). Query before authoring or review."""
    from ui_test_core.evidence_query import query_history

    roots, edges, selected = tuple(sources), tuple(links), tuple(bindings)

    def query(scope):
        if not scope.get("module"):
            raise ValueError("An explicit authoring module is required")
        actual = {"module": scope["module"], **(filters or {})}
        if actual["module"] != scope["module"]:
            raise ValueError("Search must begin with the requested module")
        result = query_history(roots, actual, links=edges, bindings=selected)
        result["requested_scope"] = deepcopy(scope)
        return result

    return query


def resolve_rule(rule, observations=(), decisions=()):
    """Keep versioned expectations, observations and human decisions on separate tracks."""
    base = deepcopy(rule)
    required = ("id", "version", "trigger", "expected", "locator")
    if not all(base.get(k) for k in required):
        raise ValueError("A complete rule, trigger, version and original locator are required")
    result = {"rule": base, "history": deepcopy(list(observations)), "coverage": [], "changes": [],
              "human": [], "disputes": [], "inapplicable": [], "expected": base["expected"],
              "status": "resolved", "effective_rule": base["id"]}
    for item in deepcopy(list(decisions)):
        kind = item["kind"]
        if (item.get("version") != base["version"]
                or item.get("trigger", base["trigger"]) != base["trigger"]
                or item.get("effective") is False):
            result["inapplicable"].append(item)
            continue
        if kind == "coverage" or str(item.get("answer", "")).strip(" 。！") in {
                "纳入场景", "仅纳入场景", "只纳入场景", "纳入测试场景"}:
            result["coverage"].append(item)
            continue
        if kind == "human":
            result["human"].append(item)
        explicit = (kind == "change" and item.get("effective") is True
                    or kind == "human" and item.get("explicit") is True and item.get("answer"))
        if (not explicit or item.get("replaces") != result["effective_rule"]
                or item.get("trigger") != base["trigger"] or not item.get("source_ref")
                or not item.get("id") or not item.get("expected")):
            result["disputes"].append(item)
            continue
        result["changes"].append(item)
        result.update(effective_rule=item["id"], expected=item["expected"])
    if result["disputes"]:
        result.update(status="decision_required", expected=None, effective_rule=None)
    return result


def _recorded_action(history, source, step):
    if not step.get("run_id") or not step.get("attempt_id"):
        return None
    matches = [h for h in history["hits"]
               if all(h.get(k) == step.get(k) for k in ("run_id", "attempt_id", "step_id"))
               and all(h.get(k) == source.get(k) for k in ("case_id", "version"))]
    if len(matches) == 1:
        row = matches[0]
        if (row["status"] == "passed" and row.get("action") and not row["gaps"]
                and row["screenshots"] and all(pic["verified"] for pic in row["screenshots"])
                and row["artifacts"]["observations.json"]["verified"]):
            return row
    return None


def p0_basis(history, source, answers=()):
    """Supplement missing recording fields only. The existing P0 source gate still applies."""
    scope = history["requested_scope"]
    fields = {"action": "具体执行什么操作", "data": "使用什么数据，如何取得", "expected": "应看到什么结果"}
    result = {"status": "source_required", "candidate": [], "field_verified": False,
              "ready_steps": [], "questions": [], "agent_material": {"answers": []}}
    if scope.get("kind") != "case":
        raise ValueError("Case search required")
    if scope.get("read_only"):
        return {**result, "status": "review_only"}
    source = source or {}
    kind = source.get("kind")
    steps = source.get("steps", [])
    case = source.get("case_id")
    if (kind not in {"recording", "handwritten"} or not case or not steps
            or not source.get("source_ref") or source.get("version") != scope.get("version")
            or not all(s.get("step_id") for s in steps)
            or len({s["step_id"] for s in steps}) != len(steps)
            or kind == "handwritten" and any(not str(s.get(k) or "").strip()
                                             for s in steps for k in fields)):
        return result
    result["agent_material"].update(case_id=case, version=source["version"], source=kind,
                                    source_ref=source["source_ref"])
    for step in deepcopy(steps):
        sid = step["step_id"]
        step["sources"] = {}
        for key, prompt in fields.items():
            if str(step.get(key) or "").strip():
                step["sources"][key] = kind
                continue
            recorded = _recorded_action(history, source, step) if key == "action" else None
            if recorded:
                step[key] = recorded["action"]
                step["sources"][key] = "observation"
                step["action_ref"] = {"pointer": recorded["pointer"],
                                      "original": recorded["artifacts"]["observations.json"]}
                continue
            identity = dict(case_id=case, version=source["version"], step_id=sid, field=key)
            replies = [a for a in answers if all(a.get(k) == v for k, v in identity.items())
                       and str(a.get("value") or "").strip() and a.get("source_ref")]
            if len(replies) == 1:
                answer = replies[0]
                step[key] = answer["value"]
                step["sources"][key] = "human"
                result["agent_material"]["answers"].append({**answer, "source": "human"})
            else:
                result["questions"].append({**identity, "question": f"{case} {sid} {prompt}？"})
        if len(step["sources"]) == len(fields):
            result["ready_steps"].append(sid)
        result["candidate"].append(step)
    result["status"] = "needs_answer" if result["questions"] else "basis_complete"
    return result
