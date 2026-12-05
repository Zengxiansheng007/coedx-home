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


def binding(bundle):
    if (bundle / "review.json").is_file():
        from review_bundle import verify
        draft = verify(bundle)
        return draft["version"], [r["id"] for r in draft["rules"]], ["review.json", "人工稿.md", "Agent入口.md"]
    from single_case import get_agent_case
    index = read(bundle / "agent.json")
    for cid in index["case_ids"]:
        get_agent_case(bundle / "agent.json", index["content_version"], cid)
    names = ["agent.json", "candidate.json", "xmind.md"]
    if "source_catalog" in index:
        names.append(index["source_catalog"])
    return index["content_version"], index["case_ids"], names


def verify_archive(folder, *, allow_missing=False):
    record = read(folder / "index.json")
    for key, ref in list(record["files"].items()):
        name = ref["sha256"]
        if len(name) != 64 or any(c not in "0123456789abcdef" for c in name):
            raise ValueError("Invalid snapshot digest")
        path = folder / "objects" / name
        if not path.is_file() or digest(path.read_bytes()) != name:
            if allow_missing:
                del record["files"][key]
                continue
            raise ValueError("Snapshot changed: " + ref["original"])
    return record


def seal(bundle, request_path):
    request = read(request_path)
    version, scope, names = binding(bundle)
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
            if set(scope) != {i["item"] for i in items}:
                raise ValueError("Incomplete review selection: " + axis)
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
