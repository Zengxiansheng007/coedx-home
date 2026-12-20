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


def point_basis(history, branch_id, resolved):
    """Supply a rule basis for the existing writing gate, without granting a phase change."""
    scope = history["requested_scope"]
    if scope.get("kind") != "point" or not branch_id:
        raise ValueError("A selected point and its search are required")
    if scope.get("read_only"):
        status = "review_only"
    elif resolved["status"] != "resolved" or resolved["rule"]["version"] != scope["version"]:
        status = "decision_required"
    else:
        status = "rule_only"
    return {"status": status, "branch_id": branch_id, "basis": deepcopy(resolved),
            "draft_allowed": False, "field_verified": False,
            "pending_p0": [branch_id] if status == "rule_only" else []}
