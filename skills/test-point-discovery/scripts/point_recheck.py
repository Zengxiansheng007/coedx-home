"""Read the complete approved module, including branches not touched during P0."""
from pathlib import Path

import review_bundle
from ui_test_core.p1_probe import read_receipt


def reviewed_outline(request):
    source = request["points"]
    root = Path(source["directory"])
    packet = review_bundle.verify(root)
    version = request["version"]
    if packet["module"] != request["module"] or source["version"] != version or packet["version"] != version:
        raise ValueError("Expected the exact reviewed module and version")
    keys = [r["id"] for r in packet["rules"]]
    outline = review_bundle.selection(root, version, keys)
    approval = read_receipt(source.get("approval"))
    approved = []
    if (approval.get("action") == "approve" and approval.get("version") == version
            and approval.get("module") == request["module"] and approval.get("reply", "").strip()):
        approved = approval["scope"]
        if approved != [key for key in keys if key in approved]:
            raise ValueError("Approval outside the displayed scope")
    return outline, approved


def recheck(request, evidence):
    outline, approved = reviewed_outline(request)
    facts = {**evidence["prior"], **evidence["probe_results"], **evidence["differences"]}
    branches = []
    for branch in outline["branches"]:
        key = branch["id"]
        results, blockers = [], []
        if key not in approved:
            blockers.append("manual_review_required")
        if any(entry["anchor"] == key for entry in outline.get("missing", [])):
            blockers.append("missing_requirement")
        for number, outcome in enumerate(branch["outcomes"], 1):
            reviews = outcome["reviews"]
            if (set(reviews) != {"format", "requirements"}
                    or len({r["task"] for r in reviews.values()}) != 2
                    or any(it["result"] != "通过" for r in reviews.values() for it in r["items"])):
                blockers.append("dual_review_required")
            fact = request.get("comparisons", {}).get(key, {}).get(str(number))
            hit = facts.get(fact)
            expected = outcome["node"][-1]
            state = "untouched" if not hit else "confirmed" if hit["actual"] == expected else "different"
            if state == "different":
                blockers.append("business_decision_required")
            results.append(dict(result_id=number, expected=expected, state=state,
                                observation=hit, sources=outcome["sources"], reviews=reviews))
        states = {r["state"] for r in results}
        state = "different" if "different" in states else "untouched" if "untouched" in states else "confirmed"
        branches.append(dict(branch_id=key, state=state, condition=branch["condition"],
                             results=results, blockers=list(dict.fromkeys(blockers))))
    return branches
