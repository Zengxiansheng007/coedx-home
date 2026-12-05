"""Track real review dispatches, replies and delivered decisions for one draft."""
import argparse
import json
from pathlib import Path
import sqlite3


def identity(bundle):
    point = bundle / "review.json"
    if point.exists():
        data = json.loads(point.read_text("utf-8-sig"))
        return data["version"], [r["id"] for r in data["rules"]]
    index = json.loads((bundle / "agent.json").read_text("utf-8-sig"))
    return index["content_version"], index["case_ids"]


def summarize(events):
    axes = {}
    for axis in ("format", "requirements"):
        rows = [e for e in events if e["axis"] == axis]
        tasks = [e["task"] for e in rows if e["kind"] == "dispatch"]
        owner = tasks[-1] if tasks else None
        replies = [e for e in rows if e["kind"] == "reply"]
        formal = next((e for e in replies if e["task"] == owner), None)
        status = formal["result"] if formal else "未完成" if owner else "未执行"
        decisions = [e for e in rows if e["kind"] in ("decision", "correction")]
        effective = status
        if decisions:
            last = decisions[-1]
            effective = last.get("result", "见已发更正" if last["kind"] == "correction" else status)
        axes[axis] = dict(owner=owner, status=status, effective_result=effective,
                          formal=formal, supplements=[e for e in replies if e is not formal],
                          decisions=decisions)
    return axes


def journal(bundle, event=None):
    version, scope = identity(bundle)
    path = bundle / "review-events.sqlite"
    if event is None and not path.exists():
        return summarize([])
    connection = sqlite3.connect(path)
    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, id TEXT UNIQUE, body TEXT)")
            events = [json.loads(row[0]) for row in connection.execute("SELECT body FROM events ORDER BY seq")]
            if any(e["version"] != version or e["scope"] != scope for e in events):
                raise ValueError("Journal differs from actual version and scope")
            if event is None or event in events:
                return summarize(events)
            if event["version"] != version or event["scope"] != scope:
                raise ValueError("Wrong reviewed version or scope")
            axis = event["axis"]
            state = summarize(events)[axis]
            kind, task = event["kind"], event["task"]
            known = {e["task"] for e in events if e["kind"] == "dispatch" and e["axis"] == axis}
            if not event["id"] or not task or not event["basis"].strip():
                raise ValueError("Actual event id, task and basis required")
            if kind == "dispatch":
                if any(e["task"] == task for e in events) or event.get("replaces") != state["owner"]:
                    raise ValueError("Dispatch must identify a fresh reviewer and current predecessor")
            elif kind == "reply":
                if task not in known or not event["text"].strip() or event["result"] not in ("通过", "需修改", "依据不足"):
                    raise ValueError("Original returned report and judgement required")
            elif kind == "stop":
                if task not in known:
                    raise ValueError("Unknown stopped reviewer")
            elif kind in ("decision", "correction"):
                if task != state["owner"] or not event["message"].strip() or not event["finding"].strip():
                    raise ValueError("Record the formal owner, checked finding and delivered message")
                if any(e["finding"] == event["finding"] for e in state["decisions"]):
                    raise ValueError("Decision already delivered for this finding")
                if "result" in event and event["result"] not in ("通过", "需修改", "依据不足"):
                    raise ValueError("Unrecognized effective judgement")
            else:
                raise ValueError("Unknown review event")
            connection.execute("INSERT INTO events(id,body) VALUES(?,?)",
                               (event["id"], json.dumps(event, ensure_ascii=False)))
            return summarize([*events, event])
    finally:
        connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--event", type=Path)
    args = parser.parse_args()
    event = json.loads(args.event.read_text("utf-8-sig")) if args.event else None
    print(json.dumps(journal(args.bundle, event), ensure_ascii=False, indent=2))
