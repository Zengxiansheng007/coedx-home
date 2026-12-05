"""Map the actual upstream handoff to observable claims in one case candidate."""
import argparse
import json
from pathlib import Path

from single_case import get_agent_case


def coverage(agent_path, upstream, links):
    index = json.loads(agent_path.read_text(encoding="utf-8-sig"))
    identities = [row["id"] for row in upstream]
    if not identities or len(set(identities)) != len(identities) or set(links) - set(identities):
        raise ValueError("Expected unique upstream branches and links within their scope")
    results = []
    for row in upstream:
        required = row["outcomes"]
        if not required or len(set(required)) != len(required):
            raise ValueError("Missing or repeated upstream outcome")
        found = {}
        for link in links.get(row["id"], []):
            case = get_agent_case(agent_path, index["content_version"], link["case"])["case"]
            steps = [s for s in case[link["group"]] if s["id"] == link["step"]]
            if len(steps) != 1 or link["outcome"] not in required:
                raise ValueError("Unknown step or upstream outcome")
            claims = steps[0][link["field"]]
            if link["field"] not in ("expected", "verification") or link["text"] not in [c["text"] for c in claims]:
                raise ValueError("Claim differs from selected step")
            found.setdefault(link["outcome"], []).append(link)
        missing = [outcome for outcome in required if outcome not in found]
        results.append(dict(id=row["id"], source=row["source"], links=found, missing=missing,
                            status="未覆盖" if not found else "部分覆盖" if missing else "完整覆盖"))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("agent", "upstream", "links"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    read = lambda path: json.loads(path.read_text(encoding="utf-8-sig"))
    print(json.dumps(coverage(args.agent, read(args.upstream), read(args.links)), ensure_ascii=False, indent=2))
