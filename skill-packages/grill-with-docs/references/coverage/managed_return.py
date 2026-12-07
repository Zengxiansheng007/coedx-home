"""Prepare a managed Skill PRD delivery from the interviewer's own declaration."""
import argparse
import hashlib
import json
from pathlib import Path

from validate_appendix import read, require, resolve, unique_keys


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)


def evidence(value):
    item = {"path": value} if isinstance(value, str) else value
    require(isinstance(item, dict) and isinstance(item.get("path"), str) and item["path"].strip(), "artifact path required")
    path = Path(item["path"]).resolve(strict=True)
    require(path.is_file(), "expected an artifact file")
    if "sha256" in item:
        require(hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], "artifact digest changed")
    return path


def prepare(event, declaration, appendix):
    require(event.get("return_to") == "develop-system" and event.get("skill_id") == "grill-with-docs"
            and event.get("status") == "completed", "requires a completed managed interview")
    for key in ("run_id", "frame_id", "input_version"):
        require(event.get(key) and event[key] == declaration.get(key), f"declaration does not match {key}")
    delivery = declaration.get("grill_delivery")
    require(isinstance(delivery, dict), "missing interviewer's grill_delivery")
    require("grill_delivery" not in event or event["grill_delivery"] == delivery, "conflicting existing delivery")
    for key in ("confirmed", "core_questions_resolved", "helpers_resolved"):
        require(delivery.get(key) is True, f"specialist has not confirmed {key}")
    for key in ("version", "confirmation_reference"):
        require(isinstance(delivery.get(key), str) and delivery[key].strip(), f"missing {key}")
    require(isinstance(delivery.get("checklist"), list) and delivery["checklist"], "missing delivery checklist")
    require(not event.get("blockers"), "unresolved interview blockers")
    document = evidence(delivery.get("document"))
    artifacts = {evidence(item) for item in event["artifacts"]}
    require(document in artifacts and appendix.resolve() in artifacts, "return both the reviewed document and appendix")
    binding = load(appendix)["human_prd"]
    actual, fragment = resolve(appendix.parent, binding["path"], "human_prd.path")
    require(not fragment and actual == document, "appendix does not address the confirmed document")
    read(appendix, version=delivery["version"], status="已确认")
    return {**event, "grill_delivery": delivery}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("event","declaration","appendix","output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        result = prepare(load(args.event), load(args.declaration), args.appendix)
        data = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(data)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"Managed return not prepared: {exc}\n")


if __name__ == "__main__":
    main()
