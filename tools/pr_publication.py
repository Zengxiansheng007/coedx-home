"""Consume an authorized PR creator's response or an identity-specific GitHub readback on stdin."""
import argparse
import json
from pathlib import Path
import sys

from tools.delivery_receipt import reconcile
from tools.requirement_index import require


def observation(raw):
    pr = raw.get("pull_request", raw)
    state, draft = pr["state"], pr["draft"]
    require(state in ("open", "closed") and type(draft) is bool, "verified PR state and draft flag required")
    # A REST list/create response may omit merged; a detail read supplies merged_at or merged.
    require("merged" in pr or "merged_at" in pr or state == "open", "read back closed PR before classifying")
    merged_at = pr.get("merged_at")
    require(merged_at is None or isinstance(merged_at, str) and merged_at.strip(), "invalid merge timestamp")
    merged = pr.get("merged", merged_at is not None)
    require(type(merged) is bool and ("merged_at" not in pr or merged == (merged_at is not None))
            and (not merged or state == "closed" and not draft), "contradictory merge evidence")
    return dict(id=pr["id"], number=pr["number"], url=pr.get("html_url", pr.get("url")), title=pr["title"],
                state="merged" if merged else "draft" if draft and state == "open" else state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "journal", "binding"):
        parser.add_argument("--" + name, type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    for phase in ("created", "readback", "readback-unavailable", "resume"):
        mode.add_argument("--" + phase, action="store_true")
    args = parser.parse_args()
    try:
        binding = json.loads(args.binding.read_text(encoding="utf-8-sig"))
        require(binding["kind"] == "pull", "PR handoff requires a pull request")
        if args.resume:
            require(args.journal.is_file(), "existing receipt required for resume")
        obj = observation(json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))) if args.created or args.readback else None
        result = reconcile(args.repo, args.journal, binding, obj, creation=args.created)
        print(json.dumps({key: result[key] for key in ("status", "object", "targets")}, ensure_ascii=True))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print("Invalid or unavailable PR handoff: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
