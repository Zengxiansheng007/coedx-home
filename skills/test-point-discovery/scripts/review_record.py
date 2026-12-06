"""Seal a versioned, scoped review and its actual source and reply bytes."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def binding(bundle, selected):
    if (bundle / "review.json").is_file():
        from review_bundle import verify
        draft = verify(bundle, selected)
        return draft["version"], [r["id"] for r in draft["rules"]], ["review.json", "人工稿.md", "Agent入口.md"], draft
    from single_case import get_agent_case
    index = read(bundle / "agent.json")
    for cid in index["case_ids"]:
        get_agent_case(bundle / "agent.json", index["content_version"], cid)
    names = ["agent.json", "candidate.json", "xmind.md"]
    if "source_catalog" in index:
        names.append(index["source_catalog"])
    return index["content_version"], index["case_ids"], names, {}


def snapshot_path(folder, ref):
    name = ref["sha256"]
    if not isinstance(name, str) or len(name) != 64 or any(c not in "0123456789abcdef" for c in name):
        raise ValueError("Invalid snapshot digest")
    if ref.get("path") != "objects/" + name:
        raise ValueError("归档快照路径与摘要不符")
    return folder / "objects" / name


def verify_archive(folder, *, allow_missing=False):
    record = read(folder / "index.json")
    for key, ref in list(record["files"].items()):
        path = snapshot_path(folder, ref)
        if not path.is_file() or digest(path.read_bytes()) != ref["sha256"]:
            if allow_missing:
                del record["files"][key]
                continue
            raise ValueError("Snapshot changed: " + ref["original"])
    return record


def missing_findings(report, rule_ids, scope, files):
    """Bind each absent requirement to its own identity and a reviewed location."""
    entries = report.get("missing", [])
    if not isinstance(entries, list):
        raise ValueError("缺失项应为列表")
    identities = set(rule_ids)
    for entry in entries:
        for key in ("id", "text", "source", "locator", "draft_locator", "reply_locator"):
            if not isinstance(entry.get(key), str) or not entry[key].strip():
                raise ValueError("缺失项需要独立编号、内容、来源及稿件和回报定位：" + key)
        if (entry["id"] in identities or entry.get("anchor") not in scope or
                entry.get("kind") not in ("branch", "outcome") or entry["source"] not in files or
                entry.get("result") != "需修改"):
            raise ValueError("缺失项身份、送审锚点、依据或判定不符")
        identities.add(entry["id"])
    return entries


def seal(bundle, request_path):
    request = read(request_path)
    version, scope, names, draft = binding(bundle, request["scope"])
    if draft.get("format_version") == "v0.2":
        selected = request["scope"]
        if not isinstance(selected, list) or not selected or selected != [key for key in scope if key in selected]:
            raise ValueError("请按本版顺序选择实际送审的完整分支")
        scope = selected
    if (version, scope) != (request["version"], request["scope"]):
        raise ValueError("Review version or ordered selection differs from delivered draft")
    target = bundle / "review-evidence"
    if target.exists():
        raise ValueError("Evidence already sealed; recover the existing record")
    with tempfile.TemporaryDirectory(dir=bundle) as work:
        stage = Path(work) / "record"
        objects = stage / "objects"
        objects.mkdir(parents=True)
        files = {}

        def snapshot(key, path):
            if key in files:
                raise ValueError("Duplicate attachment: " + key)
            data = path.read_bytes()
            sha = digest(data)
            (objects / sha).write_bytes(data)
            files[key] = {"original": str(path.resolve()), "sha256": sha, "path": "objects/" + sha}

        for name in names:
            snapshot(name, bundle / name)
        for key, path in request["attachments"].items():
            snapshot(key, request_path.parent / path)
        nodes = set()
        if draft.get("format_version") == "v0.2":
            for rule in draft["rules"]:
                if rule["id"] not in scope:
                    continue
                nodes.update((rule["id"], n) for n in range(1, len(rule["outcomes"]) + 1))
                for source in rule["sources"]:
                    name = source["sha256"]
                    if not (objects / name).exists():
                        snapshot("source/" + name, Path(source["path"]))
                    if not (objects / name).exists():
                        raise ValueError("归档时来源版本已改变")
        if not request["writer"]:
            raise ValueError("Original writer task required")
        tasks = {request["writer"]}
        history = None
        if (bundle / "review-events.sqlite").exists():
            from review_events import journal
            history = journal(bundle)
        for axis in ("format", "requirements"):
            report = request["axes"][axis]
            if history and (not history[axis]["formal"] or history[axis]["owner"] != report["task"]):
                raise ValueError("Use the current formal reviewer's completed report: " + axis)
            if not report["task"] or report["task"] in tasks or report["reply"] not in files:
                raise ValueError("Independent reviewer and original reply required: " + axis)
            tasks.add(report["task"])
            items = report["items"]
            if "missing" in report:
                if not nodes or axis != "requirements":
                    raise ValueError("仅 v0.2 需求轴登记缺失项")
                missing_findings(report, [rule["id"] for rule in draft["rules"]], scope, files)
            if set(scope) != {i["item"] for i in items}:
                raise ValueError("Incomplete review selection: " + axis)
            if nodes and (any(type(i.get("outcome")) is not int for i in items) or
                          nodes != {(i["item"], i["outcome"]) for i in items}):
                raise ValueError("每个预期节点均需同版逐项回报：" + axis)
            for item in items:
                if (item["source"] not in files or not item["locator"].strip()
                        or not item["draft_locator"].strip() or not item["reply_locator"].strip()
                        or item["result"] not in ("通过", "需修改", "依据不足")):
                    raise ValueError("Missing item attachment, locator or conclusion: " + axis)
        record = dict(request)
        record.pop("attachments")
        record["files"] = files
        (stage / "index.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
        verify_archive(stage)
        stage.rename(target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--seal", type=Path, metavar="REQUEST")
    args = parser.parse_args()
    if args.seal:
        print(seal(args.bundle, args.seal))
    else:
        record = verify_archive(args.bundle / "review-evidence")
        print(record["version"], record["scope"])


if __name__ == "__main__":
    main()
