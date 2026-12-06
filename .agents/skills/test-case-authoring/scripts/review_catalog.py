"""Build one companion to the total case catalog from sealed case deliveries."""
import argparse
import json
import os
from pathlib import Path
import tempfile

from review_record import verify_archive


def collect(bundles):
    cases = {}
    for bundle in bundles:
        folder = bundle.resolve() / "review-evidence"
        record = verify_archive(folder)
        index_ref = record["files"]["agent.json"]
        index = json.loads((folder / index_ref["path"]).read_text(encoding="utf-8-sig"))
        if (record["scope"], record["version"]) != (index["case_ids"], index["content_version"]):
            raise ValueError("Sealed Agent version or scope mismatch")
        for cid in record["scope"]:
            items = {axis: [dict(i, task=report["task"], reply=report["reply"]) for i in report["items"]
                            if i["item"] == cid] for axis, report in record["axes"].items()}
            version = record["version"]
            entry = dict(scope=record["scope"], steps=index["cases"][cid]["steps"], axes=items,
                         record=str(folder / "index.json"))
            versions = cases.setdefault(cid, {})
            if version in versions and entry != versions[version]:
                raise ValueError("Conflicting delivery records: " + cid + " " + version)
            versions[version] = entry
    return {"format":"tca.review-catalog.v1","cases":cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("bundles", type=Path, nargs="+")
    args = parser.parse_args()
    payload = json.dumps(collect(args.bundles), ensure_ascii=False, indent=2)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.output.parent, delete=False) as out:
        out.write(payload)
    try:
        os.replace(out.name,args.output)
    finally:
        Path(out.name).unlink(missing_ok=True)
