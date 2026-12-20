"""A replacement is local to the asking stage. Other stages retain only links."""
from copy import deepcopy
from pathlib import Path

import guided
import stage_records as stages


def _verify(source, loc):
    c = loc["candidate"]
    if loc["root"] != source["root"] or c["task"] != source["candidate"]["task"]:
        raise ValueError("变更引用必须属于同一任务")
    fresh = stages.locate(loc["root"], [c])
    if fresh["status"] != "ready" or any(loc[k] != fresh[k] for k in ("path", "revision", "materials", "record")):
        raise ValueError("请重新核对实际稿件及问答")
    return c


def _label(loc):
    c = loc["candidate"]
    stage = stages.STAGES[c["owner"]][c["stage"] - 1]
    return f"{stage} · {c['scope']} · {c['version']}"


def _old_answer(old, key):
    q = guided._local(old, "questions").get(key)
    if q and q.get("case_question"):
        from manual_entry import _load_parent
        state = _load_parent(stages.CASE, "qa_record").resume_record(old)
        item = next((row for row in state["state"]["questions"] if row["id"] == key), None)
        if not state["conflicts"] and item and not item.get("stale") and item["history"]:
            latest = item["history"][-1]
            if latest["decision"] == "formal" and not latest.get("conflict"):
                return q["number"], latest["interpretation"]
    elif q and key in guided.audit(old)["formal"]:
        values = q["decisions"]
        return q["number"], "，".join(d["value"] if p == "结论" else f"{p}为{d['value']}"
                                    for p, d in values.items())
    raise ValueError("请先定位原题及正式决定")


def change(location, *, old, old_id, raw, replaces, effects):
    """Interpret scope and dependencies from the actual conversation before calling."""
    c = _verify(location, location)
    _verify(location, old)
    number, answer = _old_answer(old, old_id)
    if not raw.strip() or not replaces.strip() or not effects:
        raise ValueError("请明确新决定、替代范围和直接影响")
    basis = (f"[原决定 · {_label(old)} · 第 {number} 题](<{old['path']}>)为{answer}。"
             f"本轮原话「{raw}」。替代范围为{replaces}。")
    updated = deepcopy(location)
    record = updated["record"]
    local = dict(scope=c["scope"], version=c["version"])
    entry = dict(local, basis=basis, rows=[])
    topics = []
    targets = [old]
    for effect in effects:
        target, excerpt, state = (effect[k] for k in ("target", "excerpt", "state"))
        other = _verify(location, target)
        path = Path(target["root"]) / other["draft"]
        if not excerpt.strip() or excerpt not in path.read_text(encoding="utf-8-sig"):
            raise ValueError("请核对直接依赖的实际稿件原文")
        if state not in ("已同步", "需另行修订", "待裁决") or (state == "待裁决") != bool(effect.get("topic")):
            raise ValueError("每个待裁决项都需要当轮提问")
        row = dict(state=state, text=f"[{_label(target)}](<{path.resolve().as_posix()}>) · {excerpt}")
        if state == "待裁决":
            topic = effect["topic"]
            row["id"] = topic["id"]
            topics.append(topic)
        entry["rows"].append(row)
        targets.append(target)
    if len(set(q["id"] for q in topics)) != len(topics):
        raise ValueError("请分别标识独立影响")
    records = record.setdefault("changes", [])
    if entry not in records:
        if any(q["id"] in guided._local(location, "topics") for q in topics):
            raise ValueError("请用独立题号记录新变更")
        records.append(entry)
    # Save the authority first. A retry after interruption completes missing references.
    links = {}
    for target in targets:
        ref = target["candidate"]
        if target["path"] == location["path"] and all(ref[k] == v for k, v in local.items()):
            continue
        dest = updated if target["path"] == location["path"] else links.setdefault(target["path"], deepcopy(target))
        link = dict(scope=ref["scope"], version=ref["version"],
                    text=f"[变更依据 · {_label(location)} · 第 {records.index(entry)+1} 次变更](<{location['path']}>)")
        refs = dest["record"].setdefault("change_refs", [])
        if link not in refs:
            refs.append(link)
    result = guided.start(updated, topics, _changed=updated["record"] != location["record"])
    if result["status"] != "ready":
        return result
    for dest in links.values():
        if dest["record"] != stages.locate(dest["root"], [dest["candidate"]]).get("record"):
            stages.save(dest)
    return result


def summary(record, candidate=None):
    def matches(item):
        return candidate is None or all(item[k] == candidate[k] for k in ("scope", "version"))

    lines = []
    for index, event in enumerate(record.get("changes", []), 1):
        if not matches(event):
            continue
        lines.append(f"第 {index} 次变更 · {event['scope']} · {event['version']} · {event['basis']}")
        loc = dict(record=record, candidate=event)
        questions = guided._local(loc, "questions")
        review = guided.audit(loc)
        for row in event["rows"]:
            status = row["state"]
            key = row.get("id")
            if key in review["blocked"]:
                status = "等待前提"
            elif key in questions:
                q = questions[key]
                status = ("已裁决" if key in review["formal"] else "待裁决") + f" · 第 {q['number']} 题"
            lines.append(f"- {status} · {row['text']}")
    lines.extend(f"{r['scope']} · {r['version']} · {r['text']}" for r in record.get("change_refs", []) if matches(r))
    return "\n".join(lines)
