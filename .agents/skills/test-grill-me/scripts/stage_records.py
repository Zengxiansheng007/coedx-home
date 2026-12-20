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


def question_label(q):
    label = f"第 {q['number']} 题"
    if q.get("legacy") and any(part not in q.get("decisions", {}) for part in q.get("parts", ["结论"])):
        label += f"（原第 {q['legacy']['number']} 题）"
    return label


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
                header = f"### {question_label(q)} · {q['version']}"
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
        tmp.flush()
        os.fsync(tmp.fileno())
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _digest(data):
    return sha256(data).hexdigest() if data is not None else None


def _encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2).encode()


def _bytes(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def _revision(raw, state):
    return None if raw is None and state is None else _digest(_encode([_digest(raw), _digest(state)]))


def _journal(path):
    return path.with_suffix(".pending")


def _recover(path, root):
    marker = _journal(path)
    raw = _bytes(marker)
    if raw is None:
        return ""
    packet = json.loads(raw)
    digest = packet.pop("digest")
    if _digest(_encode(packet)) != digest or packet["path"] != path.as_posix():
        raise ValueError(f"恢复材料不一致，保留双方，请核对 {marker}")
    c = packet["candidate"]
    if _path(root, c) != path or _materials(root, c) != packet["materials"]:
        raise ValueError(f"请补回{c['scope']} {c['version']}的原依据或准确稿，从{c['resume']}恢复")
    files = (path, path.with_suffix(".json"))
    targets = [value.encode() for value in packet["after"]]
    current = [_bytes(f) for f in files]
    for f, data, expected, target in zip(files, current, packet["before"], targets, strict=True):
        if data != target and _digest(data) != expected:
            raise ValueError(f"{f} 已变化，保留双方，决定未决。核对{marker}及原话后再接续")
    for f, data, target in zip(files, current, targets):
        if data != target:
            if _bytes(f) != data:
                raise ValueError(f"{f} 在恢复时变化，请核对双方")
            _write(f, target)
    if [f.read_bytes() for f in files] != targets or _materials(root, c) != packet["materials"]:
        raise ValueError("回读不一致，保留原话待核实")
    checked, _ = _read(path, c)
    if _render(checked).encode() != targets[0]:
        raise ValueError("人工问答与程序记录不一致")
    marker.unlink()
    return f"已核实{c['scope']} {c['version']}的正文、程序记录和来源。{packet['summary']}已保存。"


def _read(path, c):
    meta = path.with_suffix(".json")
    if not path.exists() and not meta.exists():
        return dict(task=c["task"], title=c.get("title", c["task"]), owner=c["owner"],
                    stage=c["stage"], questions=[]), None
    raw = path.read_bytes()
    state = meta.read_bytes()
    record = json.loads(state)
    binding = record.pop("record_digest", None)
    if binding is not None and binding != _digest(_encode(record)):
        raise ValueError(f"程序状态变更，保留原答复，决定未决。请核对 {meta}")
    if any(c[k] != record[k] for k in ("task", "stage", "owner")):
        raise ValueError("原记录与当前归属不符")
    edited = raw.decode("utf-8-sig").replace("\r\n", "\n")
    if edited != _render(record) and edited != _render(record, edited=edited):
        raise ValueError("先核对原问答变更")
    return record, _revision(raw, state)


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
        restored = _recover(path, root)
        record, revision = _read(path, c)
        for q in record["questions"]:
            if q["scope"] == c["scope"] and q["version"] == c["version"] and q.get("materials", materials) != materials:
                raise ValueError(f"第 {q['number']} 题的来源或稿件发生变化，请核对后另定适用版本")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        return dict(status="blocked", pending=pending, path=path.as_posix(),
                    dialogue=f"暂停{c['scope']}的{label}。暂不可核实。请从{c['resume']}核对资料或记录 {path}。{error}")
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
                revision=revision, dialogue=dialogue + restored)


def save(location):
    if location["status"] != "ready":
        raise ValueError("尚未定位阶段")
    path = Path(location["path"])
    c = location["candidate"]
    if path != _path(location["root"], c) or _materials(location["root"], c) != location["materials"]:
        raise ValueError("原资料或阶段已变化，请先核对")
    visible, revision = _read(path, c)
    if revision != location["revision"]:
        raise ValueError("问答已变化，请重新接续")
    record = location["record"]
    files = (path, path.with_suffix(".json"))
    previous = [_bytes(f) for f in files]
    if _revision(*previous) != revision:
        raise ValueError("问答已变化，请重新接续")
    original = json.loads(previous[1]) if previous[1] else {"questions": []}
    # The Markdown view includes every batch's unprocessed handwritten replies.
    # A metadata or different-batch save must leave those edits pending for merge.
    snapshot = deepcopy(record)
    seen = {q["number"]: q for q in visible["questions"]}
    stored = {q["number"]: q for q in original["questions"]}
    for q in snapshot["questions"]:
        if q == seen.get(q["number"]):
            q["reply"] = stored[q["number"]]["reply"]
    changed = [f"第{q['number']}题「{q['reply']}」" for q in snapshot["questions"]
               if q["reply"] and q not in original["questions"]]
    summary = "、".join(changed) or "本轮记录"
    marker = _journal(path)
    packet = dict(candidate=c, materials=location["materials"], path=path.as_posix(),
                  before=list(map(_digest, previous)), summary=summary,
                  after=[_render(record), _encode(dict(snapshot, record_digest=_digest(_encode(snapshot)))).decode()])
    packet["digest"] = _digest(_encode(packet))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with marker.open("xb") as stream:
            stream.write(_encode(packet))
            stream.flush()
            os.fsync(stream.fileno())
        _recover(path, location["root"])
    except OSError as error:
        raise OSError(f"已核实{c['scope']} {c['version']}的保存前记录和来源。待保存或待回读核实"
                      f"{summary}。请从{c['resume']}核对 {path} 和 {marker}。{error}") from error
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
