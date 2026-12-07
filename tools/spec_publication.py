"""Consume an issue creation response or identity-specific readback already obtained by to-spec."""
import argparse
import json
from pathlib import Path
import sys

from tools.delivery_receipt import reconcile
from tools.requirement_index import require


def issue_observation(response):
    # Connector wraps the issue; REST returns it directly, with html_url separate from its API URL.
    issue = response.get("issue", response)
    require(isinstance(issue, dict) and "pull_request" not in issue and "pull" not in response, "issue response required")
    return {"id": issue["id"], "number": issue.get("issue_number", issue.get("number")),
            "url": issue.get("html_url", issue.get("url")), "title": issue["title"], "state": issue["state"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("repo", "journal", "binding"):
        parser.add_argument("--" + arg, required=True, type=Path)
    phase = parser.add_mutually_exclusive_group(required=True)
    phase.add_argument("--created", type=Path)
    phase.add_argument("--readback", type=Path)
    phase.add_argument("--readback-unavailable", action="store_true")
    phase.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    try:
        binding = json.loads(args.binding.read_text(encoding="utf-8-sig"))
        require(binding["kind"] == "issue", "spec handoff requires an issue")
        if args.resume:
            require(args.journal.is_file(), "existing receipt required for resume")
        src = args.created or args.readback
        obj = issue_observation(json.loads(src.read_text(encoding="utf-8-sig"))) if src else None
        result = reconcile(args.repo, args.journal, binding, obj, creation=args.created is not None)
        print(json.dumps({"status": result["status"], "object": result["object"], "targets": result["targets"]},
                         ensure_ascii=True))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print("Invalid or unavailable handoff: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
