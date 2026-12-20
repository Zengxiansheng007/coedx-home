"""Trace selected upstream outcomes forward and actual case claims back to their sources."""
import argparse
import json
from pathlib import Path

from scoped_review import GROUPS
from single_case import get_agent_case, read_json


def _claims(cases):
    ids = [case["id"] for case in cases]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Expected a nonempty selection of unique cases")
    claims = {}
    for case in cases:
        for group in GROUPS:
            for step in case.get(group, []):
                for field in ("expected", "verification"):
                    for number, value in enumerate(step.get(field, []), 1):
                        key = case["id"], group, step["id"], field, value["text"]
                        if key in claims:
                            raise ValueError(f"Ambiguous claim: {key}")
                        claims[key] = dict(case=case["id"], group=group, step=step["id"], field=field,
                                           number=number, text=value["text"], operation=step["operation"],
                                           matches=[])
    return claims


def _reviewed_rows(selected):
    """Consume review_bundle.py select, preserving the handed-off order and per-node authority."""
    branches = selected["branches"]
    if (selected.get("format_version") != "v0.2" or not selected["version"]
            or selected["scope"] != [row["id"] for row in branches] or selected.get("missing")
            or len(branches) != selected["points"]
            or sum(len(row["outcomes"]) for row in branches) != selected["expectations"]):
        raise ValueError("Expected the complete selected v0.2 handoff without open omissions")
    for branch in branches:
        source = dict(owner=selected["owner"], version=selected["version"], path=branch["path"],
                      condition=branch["condition"], relations=branch.get("relations", []))
        refs = {}
        for outcome in branch["outcomes"]:
            for axis in ("format", "requirements"):
                items = outcome["reviews"].get(axis, {}).get("items", [])
                if not items or any(item["result"] != "通过" for item in items):
                    raise ValueError(f'{branch["id"]}: missing or unresolved {axis} review')
            text = outcome["node"][-1]
            if not outcome["sources"] or text in refs:
                raise ValueError(f'{branch["id"]}: ambiguous or unsourced expected result')
            refs[text] = dict(source, node=outcome["node"], sources=outcome["sources"])
        yield dict(id=branch["id"], source=source, outcomes=list(refs), outcome_sources=refs)


def audit_selection(cases, upstream, links):
    """Inspect all claims in a materialized selection, including cases with no links."""
    if isinstance(upstream, dict):
        upstream = list(_reviewed_rows(upstream))
    claims = _claims(cases)
    identities = [row["id"] for row in upstream]
    if not identities or len(set(identities)) != len(identities) or set(links) - set(identities):
        raise ValueError("Expected unique upstream branches and links within their scope")
    results = []
    for row in upstream:
        required = row["outcomes"]
        if not row["source"] or not required or len(set(required)) != len(required):
            raise ValueError("Missing source or missing or repeated upstream outcome")
        found = {}
        for link in links.get(row["id"], []):
            key = tuple(link[k] for k in ("case", "group", "step", "field", "text"))
            outcome = link["outcome"]
            if key not in claims or outcome not in required:
                raise ValueError(f"Unknown outcome or claim differs from selected step: {key}")
            excerpt = link.get("excerpt", link["text"])
            if not excerpt.strip() or excerpt not in link["text"]:
                raise ValueError(f"Missing independent assertion in {key}")
            for match in claims[key]["matches"]:
                if (match["branch"] == row["id"] and match["outcome"] != outcome and
                        (excerpt in match["excerpt"] or match["excerpt"] in excerpt)):
                    raise ValueError(f"Provide separate excerpts for independent outcomes: {key}")
            source = row.get("outcome_sources", {}).get(outcome, row["source"])
            claims[key]["matches"].append(dict(branch=row["id"], outcome=outcome,
                                                excerpt=excerpt, source=source))
            found.setdefault(outcome, []).append(link)
        missing = [outcome for outcome in required if outcome not in found]
        results.append(dict(row, links=found, missing=missing,
                            status="未覆盖" if not found else "部分覆盖" if missing else "完整覆盖"))
    return dict(branches=results, claims=list(claims.values()),
                unlinked=[claim for claim in claims.values() if not claim["matches"]])


def audit(agent_path, upstream, links):
    index = read_json(agent_path)
    version = index["content_version"]
    cases = [get_agent_case(agent_path, version, cid)["case"] for cid in index["case_ids"]]
    return dict(content_version=version, case_ids=index["case_ids"], **audit_selection(cases, upstream, links))


def coverage(agent_path, upstream, links):
    return audit(agent_path, upstream, links)["branches"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("agent", "upstream", "links"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--audit", action="store_true", help="Include a reverse index of all case claims")
    args = parser.parse_args()
    check = audit if args.audit else coverage
    print(json.dumps(check(args.agent, read_json(args.upstream), read_json(args.links)), ensure_ascii=False, indent=2))
