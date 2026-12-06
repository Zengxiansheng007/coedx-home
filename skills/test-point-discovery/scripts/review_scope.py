"""Plan independent delivery and item-level re-review after reading actual sources."""
import argparse
from collections import Counter
import json
from pathlib import Path
from review_record import verify_archive


def partition(items, together=False):
    indexed = {i["id"]: i for i in items}
    if len(indexed) != len(items):
        raise ValueError("Duplicate item identity")
    waiting = {k: list(v.get("missing", [])) for k, v in indexed.items()}
    for item in items:
        if any(dep not in indexed for dep in item["requires"]):
            raise ValueError("Describe the missing common prerequisite")
    changed = True
    while changed:
        changed = False
        for key, item in indexed.items():
            for dep in item["requires"]:
                for reason in waiting[dep]:
                    if reason not in waiting[key]:
                        waiting[key].append(reason)
                        changed = True
    ready = [k for k in indexed if not waiting[k]]
    return dict(total=len(items), ready=[] if together and len(ready) != len(items) else ready,
                waiting={k: v for k, v in waiting.items() if v}, independently_complete=ready)


def recheck(previous, current, old_record):
    """Fingerprints identify the inspected item/source/dependency bytes or semantic projections."""
    fields = ("identity", "hierarchy", "business", "source", "norm", "dependencies")
    result = {}
    for key, new in current.items():
        old = previous.get(key, {})
        same = all(new.get(f) is not None and old.get(f) == new[f] for f in fields)
        plans = {}
        for axis in ("format", "requirements"):
            records = old_record.get("axes", {}).get(axis, {})
            items = [i for i in records.get("items", []) if i["item"] == key]
            def check_ids(entries):
                keys = ("source", "locator", "draft_locator", "reply_locator")
                return Counter(tuple(e.get(k) for k in keys) for e in entries if isinstance(e, dict))
            required = check_ids(old.get("checks", {}).get(axis, []))
            reusable = (same and required and old.get("version") == old_record.get("version")
                        and key in old_record.get("scope", []) and required == check_ids(items)
                        and required == check_ids(new.get("checks", {}).get(axis, []))
                        and items and records.get("task") and records.get("reply") in old_record.get("files", {})
                        and all(i.get("result") in ("通过", "需修改", "依据不足") for i in items)
                        and all(i.get("reply_locator") and i.get("draft_locator") and i.get("source") in old_record["files"]
                                for i in items))
            if axis == "format" and (not new.get("presentation") or old.get("presentation") != new["presentation"]):
                reusable = False
            if any(finding["anchor"] == key for finding in records.get("missing", [])):
                reusable = False
            plans[axis] = (dict(action="沿用", version=old_record["version"], reply=records["reply"], items=items)
                           if reusable else dict(action="本轮实审"))
        result[key] = plans
    return dict(selection=list(current), removed=[k for k in previous if k not in current], items=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("partition", "recheck"))
    parser.add_argument("request", type=Path)
    args = parser.parse_args()
    data = json.loads(args.request.read_text(encoding="utf-8-sig"))
    if args.action == "recheck":
        archive = data.pop("old_archive", None)
        try:
            data["old_record"] = verify_archive((args.request.parent / archive).resolve(), allow_missing=True) if archive else {}
            files = data["old_record"].get("files", {})
            if not ({"review.json", "人工稿.md"} <= files.keys() or {"candidate.json", "xmind.md"} <= files.keys()):
                data["old_record"] = {}
        except (OSError, KeyError, ValueError):
            data["old_record"] = {}
    function = partition if args.action == "partition" else recheck
    print(json.dumps(function(**data), ensure_ascii=False, indent=2))
