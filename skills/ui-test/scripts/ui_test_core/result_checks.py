"""Independent business results for either observation producer. No browser access."""
from copy import deepcopy
from operator import eq, ge, le

COMPARISONS = {"equal": eq, "at-least": ge, "at-most": le, "contains": lambda a, b: b in a}


def _judge(check, facts):
    result = dict(result_id=check["id"], expected=check["expected"],
                  source=check.get("source"), wait=check["wait"])
    def finish(status, reason):
        return dict(result, status=status, reason=reason)
    if not facts:
        return finish("not-run", "没有对应观察")
    if len(facts) != 1:
        return finish("unreadable", "同一结果有多个候选")
    fact, = facts
    result["evidence"] = fact.get("evidence")
    if fact.get("ready") is False:
        return finish("not-ready", "等待条件未满足")
    if fact.get("ready") is not True or not result["evidence"]:
        return finish("unreadable", "缺就绪状态或回读依据")
    if not check.get("area") or check["area"] != fact.get("area") or fact.get("controls") != 1:
        return finish("unreadable", "区域或唯一控件无法核实")
    target = check.get("target")
    if not target or (fact.get("label") and fact["label"] != target):
        return finish("unreadable", "目标标签不符")
    if fact.get("label") == target:
        result["ownership"] = "label"
    elif fact.get("text_selector") == target and target.startswith((".", "#")):
        result["ownership"] = "selector"
    elif (fact.get("field") == target and fact.get("row")
          and fact["row"] == fact.get("field_row")):
        result["ownership"] = "same-row"
    else:
        return finish("unreadable", "缺少可证实的同行关系")
    if "value" not in fact or fact["value"] is None:
        return finish("unreadable", "没有读到值")
    result["actual"] = fact["value"]
    compare = check.get("compare", "equal")
    if compare not in COMPARISONS:
        raise ValueError("Unknown comparator: " + compare)
    try:
        matched = (type(fact["value"]) is type(check["expected"])
                   and COMPARISONS[compare](fact["value"], check["expected"]))
    except TypeError:
        return finish("unreadable", "值无法比较")
    return finish("passed","实际值符合判据") if matched else finish("mismatch","已读到不符的业务值")


def verify_step(strategy, checks, observations):
    if strategy not in {"explore", "explore-chrome"}:
        raise ValueError("Unknown strategy")
    ids = [c["id"] for c in checks]
    if not ids or not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("Require unique results")
    if any(f.get("strategy", strategy) != strategy or f.get("id") not in ids for f in observations):
        raise ValueError("Observation outside selected strategy or step")
    rows = [_judge(c, [f for f in observations if f["id"] == c["id"]]) for c in checks]
    status = next(s for s in ("mismatch", "unreadable", "not-ready", "not-run", "passed")
                  if any(r["status"] == s for r in rows))
    return dict(strategy=strategy, status=status, results=rows)


def sample(items, selected, read):
    """The host supplies an authorized read-only probe, never a submission callback."""
    ids = [row["id"] for row in items]
    if len(set(ids)) != len(ids) or len(set(selected)) != len(selected) or set(selected) - set(ids):
        raise ValueError("Ambiguous sample selection")
    report = []
    for item in items:
        row = dict(deepcopy(item), attempts=[], execution="not-selected", stability="unproven")
        report.append(row)
        if item["id"] not in selected:
            continue
        row["execution"] = "not-run"
        if item["written"] != "ready" or item["mode"] != "read" or not item.get("start") or not item.get("target"):
            row["stop"] = item["step"]
            continue
        repeat = item["risk"] in ("async", "shared", "volatile")
        for _ in range(2 if repeat else 1):
            try:
                attempt = deepcopy(read(deepcopy(item)))
            except (OSError, ValueError, PermissionError) as error:
                row.update(execution="interrupted", stop=item["step"], reason=type(error).__name__)
                break
            row["attempts"].append(attempt)
            if (not attempt.get("attempt") or not attempt.get("wait")
                    or any(attempt.get(k) != item[k] for k in ("start","target"))
                    or attempt["attempt"] in [r["attempt"] for r in row["attempts"][:-1]]):
                row.update(execution="interrupted", stop=item["step"], reason="起点、对象或尝试不独立")
                break
            row["execution"] = attempt["status"]
            if attempt["status"] not in ("passed","mismatch") or attempt.get("actual") is None or not attempt.get("evidence"):
                row["stop"] = item["step"]
                if attempt["status"] in ("passed","mismatch"):
                    row.update(execution="unreadable",reason="缺实际读值或原始证据")
                break
        else:
            if repeat:
                a, b = row["attempts"]
                if a["evidence"] == b["evidence"]:
                    row.update(reason="两次尝试引用同一证据",stop=item["step"])
                    continue
                row["differences"] = {k:[a[k],b[k]] for k in ("actual","status","wait") if a[k]!=b[k]}
                row["stability"] = "different" if row["differences"] else "consistent"
                if "mismatch" in (a["status"], b["status"]):
                    row["execution"] = "mismatch"
            else:
                row["stability"] = "not-requested"
    return report
