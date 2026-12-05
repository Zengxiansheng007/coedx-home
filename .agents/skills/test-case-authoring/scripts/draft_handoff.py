"""Resolve a draft handoff against actual Q&A quotes and the selected version."""
import argparse
import hashlib
import json
from pathlib import Path


def authorize(request, directory):
    qa = (directory / request["qa"]).read_text(encoding="utf-8-sig")
    subject = {k: request[k] for k in ("task", "version", "scope")}
    if not all(subject.values()) or len(set(subject["scope"])) != len(subject["scope"]):
        raise ValueError("Expected a named task, version and ordered unique scope")
    decisions = set()
    for decision in request["decisions"]:
        if not all(decision.get(k) == v for k, v in subject.items()):
            continue
        lines = qa.splitlines()
        first, last = decision["lines"]
        if not 1 <= first <= last <= len(lines):
            raise ValueError("Decision locator outside Q&A")
        if "\n".join(lines[first-1:last]) != decision["quote"] or not decision["quote"].strip():
            raise ValueError("Original reply differs from recorded decision")
        # The host interprets the original exchange; one answer may carry both actions.
        decisions.update(decision["actions"])
    if not {"confirm_scope", "continue"} <= decisions:
        return "等待同版选区确认或继续决定"
    identity = hashlib.sha256(json.dumps(subject, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    receipt = directory / ("draft-" + identity + ".json")
    try:
        with receipt.open("x", encoding="utf-8") as stream:
            json.dump(subject, stream, ensure_ascii=False)
    except FileExistsError:
        return "恢复既有派写记录 " + str(receipt)
    return "可以派写一次 " + str(receipt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    args = parser.parse_args()
    print(authorize(json.loads(args.request.read_text(encoding="utf-8-sig")), args.request.parent))
