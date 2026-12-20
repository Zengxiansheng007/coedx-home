"""Task-scoped stage interviews. The caller establishes professional eligibility."""
import json
import os
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

POINT = "test-point-discovery"
CASE = "test-case-authoring"
MANUAL = "test-grill-me"
STAGES = {
    POINT: ("资料核对与整体业务澄清", "模块划分与顺序", "当前模块澄清与覆盖复核",
            "编写、具体评审与模块收尾", "交接范围与用途"),
    CASE: ("P0 输入与候选转译", "批次澄清与覆盖复核", "编写及具体评审",
           "P0 报告核对与漏项裁决", "P1/P2 编写", "反馈、产品结论及上下游影响", "已授权合并与交接"),
    MANUAL: ("执行结果复核",),
}


def _stage(c):
    stage = c["stage"]
    if type(stage) is not int or not 1 <= stage <= len(STAGES[c["owner"]]):
        raise ValueError("请按实际工作核定阶段")
    return STAGES[c["owner"]][stage - 1]


def _path(root, c):
    task = sha256(c["task"].encode()).hexdigest()[:20]
    return Path(root).resolve() / "docs/interviews" / task / f"{c['owner']}-{c['stage']}.md"


def _render(record, *, edited=None):
    """Only reply slots are editable. Reject structural edits before any save."""

    text = [f"# {record['title']} · {_stage(record)}"]
    sections = record["questions"] + record.get("case_sessions", [])
    for scope in dict.fromkeys(q["scope"] for q in sections):
        text.append(f"## {scope}")
        for session in record.get("case_sessions", []):
            if session["scope"] == scope:
                text.append(f"**{session['version']}** · 依据 {session['source']}")
                text.extend(session['notes'])
        for q in record["questions"]:
            if q["scope"] == scope:
                header = f"### 第 {q['number']} 题 · {q['version']}"
                text.extend([header, q["body"], "**我的答复**"])
                if edited is not None:
                    prefix = "\n\n".join(text)
                    if not edited.startswith(prefix):
                        raise ValueError("先核对原问答变更")
                    reply, end, _ = edited[len(prefix):].partition("\n\n---")
                    if not end:
                        raise ValueError("答复区边界缺失")
                    q["reply"] = reply.strip()
                    text[-1] += reply
                else:
                    text.append(q["reply"])
                text.append("---")
    for event in record.get("point_events", []):
        text.append(event["message"])
    for row in record.get("point_coverage", []):
        text.append(f"临时覆盖 · {row['scope']} · {row['version']} · {row['item']}")
    if record.get("changes") or record.get("change_refs"):
        from impact import summary
        text.append(summary(record))
    return "\n\n".join(text) + "\n"


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _read(path, c):
    meta = path.with_suffix(".json")
    if not path.exists() and not meta.exists():
        return dict(task=c["task"], title=c.get("title", c["task"]), owner=c["owner"],
                    stage=c["stage"], questions=[]), None
    raw = path.read_bytes()
    state = meta.read_bytes()
    record = json.loads(state)
    if any(c[k] != record[k] for k in ("task", "stage", "owner")):
        raise ValueError("原记录与当前归属不符")
    edited = raw.decode("utf-8-sig").replace("\r\n", "\n")
    if edited != _render(record) and edited != _render(record, edited=edited):
        raise ValueError("先核对原问答变更")
    return record, sha256(raw + state).hexdigest()


def _materials(root, c):
    checks = {}
    for key in ("source", "draft"):
        if key == "draft" and not c.get(key):
            continue
        path = (Path(root) / c[key]).resolve()
        data = path.read_bytes()
        if not data:
            raise ValueError(f"资料为空 {path}")
        checks[key] = sha256(data).hexdigest()
    return checks


def locate(root, candidates, request=None, pending=""):
    """Match only evidence-backed attributes of the request, never file recency."""
    root = Path(root).resolve()
    matches = [c for c in candidates
               if all(c.get(k) == v for k, v in (request or {}).items())]
    if not matches:
        return dict(status="blocked", pending=pending, dialogue="未找到匹配的工作，请核对任务和稿件。")
    if len(matches) > 1:
        choices = [f"{c['task']} · {c['owner']} · {_stage(c)} · {c['scope']} · "
                   f"{c['version']} · {c.get('draft') or c['source']} · {c['resume']}" for c in matches]
        return dict(status="ambiguous", pending=pending, candidates=matches,
                    dialogue="要接续哪项工作？\n- " + "\n- ".join(choices))
    c = matches[0]
    label = _stage(c)
    path = _path(root, c)
    try:
        materials = _materials(root, c)
        record, revision = _read(path, c)
        for q in record["questions"]:
            if q["scope"] == c["scope"] and q["version"] == c["version"] and q.get("materials", materials) != materials:
                raise ValueError(f"第 {q['number']} 题的来源或稿件发生变化，请核对后另定适用版本")
    except (OSError, ValueError, KeyError) as error:
        return dict(status="blocked", pending=pending, path=path.as_posix(),
                    dialogue=f"暂停{c['scope']}的{label}。请从{c['resume']}核对资料或记录。{error}")
    basis = "、".join(str(c[k]) for k in materials)
    dialogue = (f"当前为{c.get('title', c['task'])}的{label}，范围为{c['scope']}。"
                f"请求与{basis}（{c['version']}）相符，从{c['resume']}接续。"
                f"[阶段问答](<{path.as_posix()}>)")
    if record.get("changes") or record.get("change_refs"):
        from impact import summary
        if message := summary(record, c):
            dialogue += "\n\n" + message
    return dict(status="ready", path=path.as_posix(), candidate=c, record=record,
                root=root.as_posix(), materials=materials, pending=pending,
                revision=revision, dialogue=dialogue)


def save(location):
    if location["status"] != "ready":
        raise ValueError("尚未定位阶段")
    path = Path(location["path"])
    c = location["candidate"]
    if path != _path(location["root"], c) or _materials(location["root"], c) != location["materials"]:
        raise ValueError("原资料或阶段已变化，请先核对")
    _, revision = _read(path, c)
    if revision != location["revision"]:
        raise ValueError("问答已变化，请重新接续")
    record = location["record"]
    _write(path, _render(record).encode())
    _write(path.with_suffix(".json"), json.dumps(record, ensure_ascii=False, indent=2).encode())
    checked, revision = _read(path, c)
    if checked != record:
        raise ValueError("回读不一致")
    return dict(location, record=checked, revision=revision)


def ask(location, questions):
    if location["status"] != "ready":
        raise ValueError("尚未定位阶段")
    updated = deepcopy(location)
    c = location["candidate"]
    items = updated["record"]["questions"]
    for q in questions:
        prior = next((item for item in items if item["id"] == q["id"]
                      and item["scope"] == c["scope"] and item["version"] == c["version"]), None)
        if prior:
            if prior["body"] != q["body"] or prior["materials"] != location["materials"]:
                raise ValueError("原题或依据已变化，请核对原题后更新")
            continue
        items.append(dict(q, number=len(items) + 1, scope=c["scope"], version=c["version"],
                          reply=q.get("reply", ""), materials=location["materials"], material_source=str(c["source"]),
                          material_draft=str(c.get("draft") or "")))
    return save(updated) if updated["record"] != location["record"] else location
