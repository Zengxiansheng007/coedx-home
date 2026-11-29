"""Bind a case-map module node to the approved point file for its full owner."""
import json
from pathlib import Path
from urllib.parse import quote


def checked(path):
    if path.resolve() != path or (path.exists() and not path.is_file()):
        raise ValueError("产品图目标被重定向或不是文件：" + str(path))
    return path


def linked_line(node, modules):
    ids, labels = node["ids"], node["labels"]
    candidates = []
    for name, module in modules.items():
        if not (module["rules"] or module.get("published")) or name.casefold() not in {ids[-1].casefold(), labels[-1].casefold()}:
            continue
        owner = module["owner"]
        match = (list(ids[:2]) == [owner["group"], owner["product"]]
                 and owner["system"] in (ids[2], labels[2])
                 and owner["category"] in ("/".join(ids[3:-1]), "/".join(labels[3:-1]))
                 and name in (ids[-1], labels[-1]))
        if not match:
            raise ValueError("同名模块归属冲突，请澄清：" + " / ".join(owner[k] for k in
                             ("group", "product", "system", "category", "module")) + " ↔ "
                             + " / ".join(labels) + " [" + " / ".join(ids) + "]")
        if Path(name).name != name or "\\" in name or "/" in name:
            raise ValueError("无效的测试点模块文件名")
        candidates.append(module["owner"])
    if not candidates:
        return node["plain"]
    if len(candidates) != 1:
        raise ValueError("同一用例节点对应多份正式分图，请澄清：" + str(candidates))
    name = candidates[0]["module"]
    caption = labels[-1].replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
    prefix = node["plain"].split("- ", 1)[0]
    return f"{prefix}- [{caption}](../test-points/模块/{quote(name, safe='')}.md)"


def bind_nodes(lines, nodes, modules):
    seen = {}
    for node in nodes:
        line = linked_line(node, modules)
        if line != node["plain"]:
            url = line.rsplit("](", 1)[1]
            if url in seen and seen[url]["ids"] != node["ids"]:
                raise ValueError("同名模块归属冲突，请澄清：" + " / ".join(seen[url]["ids"])
                                 + " ↔ " + " / ".join(node["ids"]))
            seen[url] = node
        lines[node["line"]] = line


def read_modules(product):
    state = checked(product / ".point-publication.json")
    modules = json.loads(state.read_bytes())["modules"] if state.is_file() else {}
    for name, module in modules.items():
        if (module["rules"] or module.get("published")) and (Path(name).name != name or not checked(
                product / "test-points" / "模块" / (name + ".md")).is_file()):
            raise ValueError("正式模块文件无法核对：" + name)
    return modules
