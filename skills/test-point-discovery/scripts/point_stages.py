"""Point-stage decisions. The caller checks the outline, review and dependencies."""
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
for parent in (HERE.parents[1], HERE.parents[2] / ".agents/skills"):
    shared = parent / "test-grill-me/scripts"
    if (shared / "stage_records.py").is_file():
        sys.path.insert(0, str(shared))
        break

import guided
from stage_records import POINT, locate, save


def _events(loc):
    c = loc["candidate"]
    return [e for e in loc["record"].get("point_events", [])
            if e["scope"] == c["scope"] and e["version"] == c["version"]]


def _append(loc, kind, message, **details):
    updated = deepcopy(loc)
    c = loc["candidate"]
    event = dict(kind=kind, message=message, scope=c["scope"], version=c["version"],
                 materials=loc["materials"], **details)
    updated["record"].setdefault("point_events", []).append(event)
    result = save(updated)
    return dict(result, dialogue=f"[阶段问答](<{loc['path']}>)\n\n{message}")


def enter(root, candidates, request=None, topics=(), approved=()):
    loc = locate(root, [c for c in candidates if c["owner"] == POINT], request)
    if loc["status"] != "ready":
        return loc
    c = loc["candidate"]
    if any(e["materials"] != loc["materials"] for e in _events(loc)):
        raise ValueError("成果发生变化，请核对版本")
    if c["stage"] == 5:
        loc = _references(loc, approved)
    return guided.start(loc, topics)


def present(location, selection, changes, impact):
    c = location["candidate"]
    if not c.get("draft") or not selection or len(set(selection)) != len(selection) or not changes or not impact:
        raise ValueError("请提供成果、唯一选区、变化及未决影响")
    if location.get("shown"):
        raise ValueError("请先处置当前范围的待答问题")
    stage = c["stage"]
    if stage == 5 and not set(selection) <= set(location["approved"]):
        raise ValueError("交接范围超出已收尾分支")
    path = (Path(location["root"]) / c["draft"]).resolve().as_posix()
    prompt = "请直接评审这版具体稿。" if stage == 4 else "请确认该成果及所列范围。"
    msg = (f"阶段 {stage} · {c['scope']} · [{c['version']}](<{path}>) · {'、'.join(selection)}\n\n"
           f"变化为{changes}。未决影响为{impact}。{prompt}")
    loc = deepcopy(location)
    if stage == 3:
        rows = loc["record"].setdefault("point_coverage", [])
        for item in selection:
            row = dict(scope=c["scope"], version=c["version"], item=item)
            if row not in rows:
                rows.append(row)
    return _append(loc, "display", msg, selection=list(selection), impact=impact)


def _display(loc):
    events = _events(loc)
    idx = max((i for i, e in enumerate(events) if e["kind"] == "display"), default=-1)
    if idx < 0:
        raise ValueError("请先展示本版成果")
    return events[idx:]


def decide(location, raw, *, missing):
    c = location["candidate"]
    stage = c["stage"]
    events = _display(location)
    confirm = raw in (("评审通过", "评审通过并继续") if stage == 4 else ("确认", "确认并继续"))
    proceed = raw.endswith("继续")
    if not confirm and (raw != "继续" or not any(e.get("confirm") for e in events)):
        raise ValueError("请明确本版范围的决定")
    if stage == 4 and not any(e["kind"] == "closed" for e in events):
        missing = [*missing, "准确稿保存回读"]
    next_step = {1: "阶段 2 划分模块", 2: "阶段 3 澄清", 3: "阶段 4 核验大纲并编写",
                 4: "下一模块阶段 3 或阶段 5 交接", 5: "另行启动用例编写"}[stage]
    advance = proceed and not missing and stage != 5
    stop = "进入" if advance else "等待，建议"
    gap = "。待核对" + "、".join(missing) if missing else ""
    msg = f"{c['scope']} · {c['version']} · {'、'.join(events[0]['selection'])} · 原话「{raw}」。{stop}{next_step}{gap}。"
    loc = _append(location, "decision", msg, raw=raw, confirm=confirm, proceed=proceed,
                  missing=list(missing), advance=advance)
    return dict(loc, advance=advance)


def draft_request(loc):
    """Feed the existing dispatch gate using exact lines in the current stage MD."""
    c = loc["candidate"]
    events = _display(loc)
    if c["stage"] != 3:
        raise ValueError("请核对阶段 3 选区")
    current = locate(loc["root"], [c])
    if current.get("revision") != loc["revision"]:
        raise ValueError("请重新接续")
    subject = dict(task=c["task"], version=c["version"], scope=events[0]["selection"])
    lines = Path(loc["path"]).read_text(encoding="utf8").splitlines()
    decisions = []
    for e in events[1:]:
        if e["kind"] == "decision":
            number = len(lines) - lines[::-1].index(e["message"])
            actions = ["confirm_scope"] if e["confirm"] else []
            if e["advance"] and e == events[-1]:
                actions.append("continue")
            decisions.append(dict(subject, lines=[number, number], quote=e["message"], actions=actions))
    return dict(subject, decisions=decisions, qa=loc["path"])


def _readback(path, excerpts):
    raw = Path(path).read_bytes()
    text = raw.decode("utf-8-sig")
    if not excerpts or any(not quote.strip() or quote not in text for quote in excerpts.values()):
        raise ValueError("准确稿缺少已通过的原文")
    return sha256(raw).hexdigest()


def _verify(loc, target, stage):
    c = loc["candidate"]
    if (c["owner"] != POINT or c["stage"] != stage or loc["root"] != target["root"]
            or c["task"] != target["candidate"]["task"]):
        raise ValueError("请核对任务和阶段")
    current = locate(loc["root"], [c])
    if current.get("revision") != loc["revision"] or current.get("record") != loc["record"]:
        raise ValueError("请重新定位并核对实际稿件")


def close(review, clarification, accurate, excerpts):
    """After publication, verify the passed excerpt and persist before cleanup."""
    _verify(review, review, 4)
    _verify(clarification, review, 3)
    c = review["candidate"]
    base = clarification["candidate"]
    events = _display(review)
    source = _display(clarification)
    if (base["scope"] != c["scope"] or not source[-1].get("advance")
            or not set(excerpts) <= set(source[0]["selection"])
            or not set(excerpts) <= set(events[0]["selection"])
            or not any(e.get("confirm") for e in events)):
        raise ValueError("请核对模块、可写范围及实际评审")
    _readback(Path(review["root"]) / c["draft"], excerpts)
    path = Path(accurate).resolve().as_posix()
    digest = _readback(path, excerpts)
    msg = (f"{c['scope']} · {c['version']} · [准确稿](<{path}>)已回读，范围为{'、'.join(excerpts)}。"
           f"[可写范围](<{clarification['path']}>) {base['version']}。未决影响为{events[0]['impact']}。")
    closed = review
    existing = [e for e in events if e["kind"] == "closed" and e["excerpts"] == excerpts]
    if not existing:
        closed = _append(review, "closed", msg, accurate=path, digest=digest,
                         excerpts=dict(excerpts), clarification=clarification["path"])
    elif existing[-1]["message"] != msg or existing[-1]["digest"] != digest:
        raise ValueError("收尾依据变化，请先核对")
    if digest != _readback(path, excerpts):
        raise ValueError("准确稿变化，暂停清理")
    updated = deepcopy(clarification)
    rows = updated["record"].get("point_coverage", [])
    updated["record"]["point_coverage"] = [
        r for r in rows if r["scope"] != base["scope"] or r["version"] != base["version"]
        or r["item"] not in excerpts]
    if updated != clarification:
        save(updated)
    return closed


def _references(loc, approved):
    items = []
    refs = []
    for review in approved:
        _verify(review, loc, 4)
        c = review["candidate"]
        for e in _display(review):
            if e["kind"] != "closed":
                continue
            if _readback(e["accurate"], e["excerpts"]) != e["digest"]:
                raise ValueError("准确稿已变化，请复核后再交接")
            items.extend(e["excerpts"])
            refs.append(f"[{c['scope']} {c['version']}评审](<{review['path']}>) · {e['message']}")
    if not items or len(items) != len(set(items)):
        raise ValueError("请定位已收尾且分支明确的评审范围")
    message = "\n\n".join(refs)
    if not any(e["message"] == message for e in _events(loc)):
        result = _append(loc, "references", message)
        result["dialogue"] = loc["dialogue"] + "\n\n" + message
        loc = result
    return dict(loc, approved=items)
