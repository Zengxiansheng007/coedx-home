"""Show a concrete review and publish its approved rules to one product."""
import argparse
from contextlib import contextmanager, nullcontext
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

from check_outline import check_citation, read_json
from point_module_links import bind_nodes, linked_line, read_modules
from product_target import _part, add_location_arguments, record_target, resolve_target
from review_bundle import AGENT, ORIGINAL_AGENT, PRODUCT_RECORDS, fingerprint, publication_entry, verify, views


def show(packet, ids):
    rules = {r["id"]: r for r in packet["rules"]}
    if not isinstance(ids, list) or not ids or len(set(ids)) != len(ids) or not set(ids) <= rules.keys():
        raise ValueError("请指定同版且不重复的待展示条目")
    lines = [f'{packet["module"]} · 具体测试点评审 · {packet["version"]}']
    for key in ids:
        rule = rules[key]
        lines += ["- " + " / ".join([*rule["path"], rule["title"]]),
                  "  - " + rule["condition"], "    - " + rule["expected"]]
        if rule.get("unknown"):
            lines.append("    - 待确认：" + rule["unknown"])
    return "\n".join(lines)


def review(packet, decision, filename):
    if decision.get("version") != packet["version"]:
        raise ValueError("评审决定版本与本次具体稿不符")
    if show(packet, decision["shown"]) not in decision["display"]["quote"]:
        raise ValueError("缺少本版具体条目的实际展示")
    shown_file, shown_at = check_citation(decision["display"], filename.parent, "assistant")
    reply_file, reply_at = check_citation(decision["reply"], filename.parent, "user")
    if shown_file != reply_file or shown_at is None or reply_at is None or shown_at >= reply_at:
        raise ValueError("请定位同一会话中先展示、后回复的实际消息")
    statuses = {}
    for item in decision["items"]:
        key, status = item["id"], item["status"]
        if key in statuses or key not in decision["shown"] or status not in ("approved", "returned", "pending"):
            raise ValueError("评审状态重复、无效或越出实际展示范围：" + str(key))
        if not item.get("basis") or item["basis"] not in decision["reply"]["quote"]:
            raise ValueError("请为该项定位原答复中的决定依据：" + key)
        if status == "approved" and item.get("independent") is not True:
            raise ValueError("尚未确认可以独立合入：" + key)
        statuses[key] = status
    if not statuses:
        raise ValueError("缺少具体评审范围")
    return decision, statuses


def stable(value):
    return hashlib.sha256(value.encode()).hexdigest()


def label(text):
    return text.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def module_url(name):
    # Keep readable Unicode paths while escaping Markdown/URL delimiters.
    for char in "% #?()[]`":
        name = name.replace(char, "%" + format(ord(char), "02X"))
    return "模块/" + name + ".md"


def render_module(module):
    owner = module["owner"]
    name = owner["module"]
    url = module_url(name)
    formal = ["# " + name, ""]
    nav = ["- " + owner["system"], "  - " + owner["category"], f"    - [{label(name)}]({url})"]
    previous = []
    for r in sorted(module["rules"].values(), key=lambda r: (r["path"], r["title"], r["id"])):
        branch = r["path"]
        for depth, part in enumerate(branch):
            if previous[:depth + 1] != branch[:depth + 1]:
                formal.append("  " * depth + "- " + part)
                nav.append("  " * (3 + depth) + "- " + part)
        previous = branch
        anchor = "tp-" + stable(r["id"])
        indent = "  " * len(branch)
        formal.extend([f'{indent}- <a id="{anchor}"></a>{r["condition"]}', indent + "  - " + r["expected"]])
        if r.get("unknown"):
            formal.append(indent + "  - 待确认：" + r["unknown"])
        nav.append(f'      {indent}- [{label(r["title"])}]({url}#{anchor})')
    marker = stable(name)
    block = "\n".join([f"<!-- points:{marker} -->", *nav, f"<!-- /points:{marker} -->"])
    return "\n".join(formal) + "\n", block


def safe_file(path):
    if path.resolve() != path or (path.exists() and not path.is_file()):
        raise ValueError("目标被重定向或不是文件：" + str(path))
    return path


@contextmanager
def exclusive(product):
    product.mkdir(parents=True, exist_ok=True)
    with safe_file(product / ".points.lock").open("a+b") as stream:
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def replace(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
    try:
        tmp.write_bytes(contents)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def changes(location, packet, decision, statuses, decision_path, bundle):
    product = Path(location["product_dir"])
    state_file = safe_file(product / ".point-publication.json")
    state = read_json(state_file) if state_file.exists() else {"modules": {}}
    owner = packet["owner"]
    name = _part(owner["module"], "模块名")
    nav_file = Path(location["target"])
    formal_file = safe_file(nav_file.parent / "模块" / (name + ".md"))
    occupied = next((key for key in state["modules"] if key.casefold() == name.casefold()), name)
    existing = state["modules"].get(occupied)
    if existing and existing["owner"] != owner:
        raise ValueError("模块文件归属冲突：" + str(existing["owner"]) + " / " + str(owner))
    published = bool(existing and (existing.get("published") or existing["rules"]))
    if formal_file.exists() and not published:
        raise ValueError("既有模块文件的归属未知，请先核实：" + str(formal_file))
    module = state["modules"].setdefault(name, {"owner": owner, "rules": {}, "reviews": {}})
    old_formal, old_block = render_module(module) if published else ("", "")
    if old_formal and (not formal_file.is_file() or formal_file.read_text(encoding="utf-8") != old_formal):
        raise ValueError("正式模块稿与既有绑定不符：" + str(formal_file))
    nav = nav_file.read_text(encoding="utf-8-sig") if nav_file.exists() else "# 总测试点\n"
    if old_block and nav.count(old_block) != 1:
        raise ValueError("总测试点中的既有模块导航无法唯一回查：" + name)
    rules = {r["id"]: r for r in packet["rules"]}
    record = module["reviews"].setdefault(packet["version"], {
        "statuses": {key: "pending" for key in rules}, "decisions": {}})
    decision_id = fingerprint(decision)
    if decision_id in record["decisions"]:
        return {}, record["statuses"]
    items = {item["id"]: item for item in decision["items"]}
    for key, status in statuses.items():
        current = module["rules"].get(key)
        if status != "approved":
            if current and current["version"] == packet["version"]:
                module.setdefault("withdrawn_versions", {})[key] = packet["version"]
                del module["rules"][key]
            continue
        current_version = current["version"] if current else module.get("withdrawn_versions", {}).get(key)
        if current_version and current_version != packet["version"]:
            if record["statuses"][key] == "approved":
                # This rule was already published from this version and later superseded.
                continue
            if items[key].get("replaces_version") != current_version:
                raise ValueError(f'{key} 最近生效版本为 {current_version}，请核实本次修订的替换依据')
        module["rules"][key] = dict(rules[key], version=packet["version"])
        module.get("withdrawn_versions", {}).pop(key, None)
    record["decisions"][decision_id] = {
        "path": str(decision_path.resolve()), "bundle": str(bundle.resolve()), "decision": decision}
    record["statuses"].update(statuses)
    writes = {}
    if published or module["rules"]:
        module["published"] = True
        formal, block = render_module(module)
        nav = nav.replace(old_block, block, 1) if old_block else nav.rstrip("\n") + "\n\n" + block + "\n"
        writes.update({formal_file: formal.encode(), nav_file: nav.encode()})
        writes.update(case_link_changes(product, state["modules"]))
    writes[state_file] = json_bytes(state)
    return writes, record["statuses"]


def case_link_changes(product, modules):
    total = safe_file(product / "test-case" / "总功能测试用例.md")
    if not total.exists():
        return {}
    before = total.read_bytes()
    digest = hashlib.sha256(before).hexdigest()
    directory = total.parent / ".case-map-index"
    index_file = safe_file(directory / (digest + ".json"))
    if not index_file.is_file():
        raise ValueError("请先从用例入口刷新已有总图，核对模块归属。")
    index = json.loads(index_file.read_bytes())
    if index.get("total_sha256") != digest or "point_nodes" not in index:
        raise ValueError("请先从用例入口刷新已有总图，核对同版模块归属。")
    lines = before.decode("utf-8").splitlines()
    previous = read_modules(product)
    for node in index["point_nodes"]:
        row = node["line"]
        if (type(row) is not int or not 0 <= row < len(lines)
                or lines[row] != linked_line(node, previous)):
            raise ValueError("既有用例总图的模块节点与归属索引不符，请核实。")
    bind_nodes(lines, index["point_nodes"], modules)
    after = ("\n".join(lines) + "\n").encode()
    if after == before:
        return {}
    digest = hashlib.sha256(after).hexdigest()
    index["total_sha256"] = digest
    sidecar = safe_file(directory / (digest + ".json"))
    return {sidecar: (json.dumps(index, ensure_ascii=False, sort_keys=True) + "\n").encode(), total: after}


def apply(args):
    location = resolve_target(args.project_root, args.group, args.product, "points", args.target)
    decision = read_json(args.decision)
    if not isinstance(decision, dict) or not isinstance(decision.get("items", []), list):
        raise ValueError("缺少具体条目的评审记录")
    if not all(isinstance(item, dict) for item in decision.get("items", [])):
        raise ValueError("请逐项核对评审决定")
    approved = [item["id"] for item in decision.get("items", []) if item.get("status") == "approved"]
    packet = verify(args.bundle, source_ids=approved)
    if (args.group, args.product) != (packet["owner"]["group"], packet["owner"]["product"]):
        raise ValueError("具体稿与实际目标产品归属不符")
    try:
        decision, statuses = review(packet, decision, args.decision)
    except (OSError, KeyError, TypeError, ValueError) as error:
        scope = decision.get("shown", [r["id"] for r in packet["rules"]])
        raise ValueError(f"具体评审依据待核实（{scope}）：{error}") from error
    product = Path(location["product_dir"])
    bundle = args.bundle.resolve()
    bundle_lock = exclusive(bundle) if bundle != product else nullcontext()
    with exclusive(product), bundle_lock:
        # Another product may have attached its own local record while this review was read.
        if verify(bundle, source_ids=approved)["version"] != packet["version"]:
            raise ValueError("评审期间具体稿发生变化，请重新核对版本")
        writes, statuses = changes(location, packet, decision, statuses, args.decision, args.bundle)
        binding = safe_file(bundle / PRODUCT_RECORDS)
        ledgers = read_json(binding) if binding.is_file() else []
        ledger = str(product / ".point-publication.json")
        if ledger not in ledgers:
            ledgers.append(ledger)
        original = views(packet)[AGENT]
        snapshot = safe_file(bundle / ORIGINAL_AGENT)
        if snapshot.exists() and snapshot.read_bytes() != original.encode():
            raise ValueError("首次待评快照路径已被其他内容占用")
        writes.update({snapshot: original.encode(), binding: json_bytes(ledgers),
                       safe_file(bundle / AGENT): publication_entry(original, packet, ledgers).encode()})
        record_target(location)
        originals = {}
        try:
            for path, data in writes.items():
                previous = path.read_bytes() if path.exists() else None
                if data != previous:
                    replace(path, data)
                    originals[path] = previous
        except OSError:
            for path, data in reversed(originals.items()):
                if data is None:
                    path.unlink()
                else:
                    replace(path, data)
            raise
    return {"version":packet["version"], "statuses":statuses, "target":location["target"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    display = commands.add_parser("show")
    display.add_argument("bundle", type=Path)
    display.add_argument("--id", dest="ids", action="append")
    publish = commands.add_parser("apply")
    publish.add_argument("bundle", type=Path)
    publish.add_argument("decision", type=Path)
    add_location_arguments(publish)
    args = parser.parse_args()
    try:
        if args.command == "show":
            packet = verify(args.bundle, source_ids=args.ids)
            print(show(packet, args.ids or [r["id"] for r in packet["rules"]]))
        else:
            print(json.dumps(apply(args), ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
