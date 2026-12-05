"""Recover a P0 chat display from an exact delivery and ordered selection."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys

from presentation import render_chat
from single_case import get_agent_case


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inputs(bundle, ids):
    index = json.loads((bundle / "agent.json").read_text(encoding="utf-8-sig"))
    for cid in ids:
        get_agent_case(bundle / "agent.json", index["content_version"], cid)
    names = ["candidate.json", "agent.json"]
    parent = None
    if index.get("source_catalog"):
        names.append(index["source_catalog"])
        parent = json.loads((bundle / names[-1]).read_text(encoding="utf-8-sig"))
    batch = json.loads((bundle / "candidate.json").read_text(encoding="utf-8-sig"))
    result = render_chat(batch, ids, source_catalog=parent)
    scripts = Path(__file__).resolve().parent
    rule = hashlib.sha256()
    pending = {"presentation", "single_case"}
    modules = {}
    while pending:
        name = pending.pop()
        script = scripts / (name + ".py")
        if name in modules or not script.is_file():
            continue
        data = script.read_bytes()
        modules[name] = sha(data)
        for node in ast.walk(ast.parse(data)):
            if isinstance(node, ast.ImportFrom) and node.module:
                pending.add(node.module.split(".")[0])
            elif isinstance(node, ast.Import):
                pending.update(alias.name.split(".")[0] for alias in node.names)
    for name, fingerprint in sorted(modules.items()):
        rule.update(name.encode() + b"\0" + bytes.fromhex(fingerprint))
    return result["human_view"], dict(version=index["content_version"], selection=ids,
        files={n: sha((bundle / n).read_bytes()) for n in names}, renderer=rule.hexdigest())


def table_text(view):
    # A delivery may show just the four-column tables within separately labelled groups.
    blocks = []
    block = []
    for line in view.splitlines():
        if line.startswith("|"):
            block.append(line)
        elif block:
            blocks.append("\n".join(block))
            block = []
    if block:
        blocks.append("\n".join(block))
    return "\n\n".join(blocks)


def record(bundle, ids, shown, *, tables=False):
    view, receipt = inputs(bundle, ids)
    projection = table_text if tables else lambda text: text
    if projection(view) != shown:
        raise ValueError("Displayed text differs from selected projection")
    return dict(receipt, display="tables" if tables else "full", shown_sha256=sha(shown.encode()))


def recover(bundle, receipt):
    if not receipt.get("shown_sha256"):
        raise ValueError("依据不足：缺少交付时展示文本校验值")
    view, current = inputs(bundle, receipt["selection"])
    if any(receipt.get(key) != value for key, value in current.items()):
        raise ValueError("依据不足：候选、父目录、选区或渲染规则不符")
    shown = table_text(view) if receipt["display"] == "tables" else view
    if sha(shown.encode()) != receipt["shown_sha256"]:
        raise ValueError("依据不足：与原展示文本校验值不符")
    return shown


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--record-case", action="append", dest="ids")
    parser.add_argument("--tables", action="store_true", help="Record only the displayed four-column table blocks")
    args = parser.parse_args()
    if args.ids:
        shown = sys.stdin.read().replace("\r\n", "\n")
        if args.tables:
            shown = table_text(shown)
        receipt = record(args.bundle, args.ids, shown, tables=args.tables)
        with args.receipt.open("x", encoding="utf-8") as stream:
            json.dump(receipt, stream, ensure_ascii=False, indent=2)
    else:
        print(recover(args.bundle, json.loads(args.receipt.read_text(encoding="utf-8-sig"))))
