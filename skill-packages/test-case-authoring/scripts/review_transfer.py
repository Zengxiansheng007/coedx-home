"""Track scoped findings and retire the temporary page only after verified readback."""
import hashlib
import json
from html import escape
from pathlib import Path

from task_scope import decisions, reopen


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def _bytes(value):
    return json.dumps(value, ensure_ascii=False, indent=2).encode()


def _render(task, rows, status):
    def table(headers, data):
        return ("<table><thead><tr>" + "".join(f"<th>{h}</th>" for h in headers)
                + "</tr></thead><tbody>" + "".join(
                    "<tr>" + "".join(f"<td>{escape(str(cell))}</td>" for cell in row) + "</tr>"
                    for row in data) + "</tbody></table>")
    inventory = [r for r in task["inventory"] if r["id"] in task["selection"]]
    return ("<!doctype html><html lang=zh><meta charset=utf-8><title>本轮评审</title>"
            "<style>body{font:16px/1.6 system-ui;margin:3%}th,td{padding:.5em;text-align:left;"
            "vertical-align:top;border:1px solid #bbb;overflow-wrap:anywhere}th{background:#e4eee9}"
            "table{width:100%;border-collapse:collapse}h1{color:#064e46}</style>"
            f"<h1>{escape(task['object'])} · {escape(task['version'])} · {escape(status)}</h1>"
            f"<p>{escape(task['request'])} · {'只读' if task['read_only'] else '写回需单独批准'}</p>"
            + table(["选区", "稿件位置", "差异", "直接影响或待确认"],
                    [(r["id"], r["locator"], r["status"], r["gap"] or r["impact"] or r["reason"] or "")
                     for r in inventory])
            + "<h2>来源冲突、覆盖、风险、未决项与独立结果</h2>"
            + table(["编号", "条目", "类别", "发现", "原文", "稿件位置", "处置"],
                    [(r["id"], r["item"], r["category"], r["detail"], r["source"], r["locator"],
                      r.get("disposition") or "未决") for r in rows]) + "</html>")


def record(directory, findings):
    root = Path(directory)
    task = reopen(root)
    path = root / "findings.json"
    rows = {r["id"]: r for r in _read(path)} if path.exists() else {}
    for row in findings:
        if (row["item"] not in task["selection"] or not all(row[k].strip() for k in
                ("id", "category", "detail", "source", "locator"))):
            raise ValueError("发现超出选区或缺少定位")
        if row["id"] in rows and rows[row["id"]]["item"] != row["item"]:
            raise ValueError("发现编号不可跨条目复用")
        rows[row["id"]] = row
    path.write_bytes(_bytes(list(rows.values())))
    (root / "review.html").write_text(_render(task, rows.values(), "跟踪中"), encoding="utf-8")


def _ref(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def _original(ref):
    path = Path(ref["path"])
    text = path.read_text(encoding="utf-8-sig")
    if not ref["quote"].strip() or ref["quote"] not in text:
        raise ValueError(f"依据原文无法定位 {path}")
    return {**ref, **_ref(path)}


def _case_ids(text):
    import re
    return re.findall(r"(?m)^\s*-\s*用例编号[：:]\s*(\S+)\s*$", text)


def read_delivery(bundle, version, selection):
    """Verify a native delivery against its exact catalog, including unpublished local copies."""
    from review_record import binding, verify_archive

    bundle = Path(bundle)
    affected = "、".join(selection)
    if (bundle / "agent.json").is_file():
        from single_case import get_agent_case
        index = _read(bundle / "agent.json")
        for key in selection:
            if key not in index["case_ids"]:
                raise ValueError(f"选区外 {key}")
        if index.get("source_catalog") and not (bundle / "source-catalog.json").is_file():
            raise ValueError(f"父目录缺失，依据不足，影响 {affected}")
        try:
            actual, shown, names = binding(bundle)
            items = {key: get_agent_case(bundle / "agent.json", version, key) for key in selection}
        except (KeyError, OSError, ValueError) as error:
            raise ValueError(f"父目录或交付内容校验失败，影响 {affected}，{error}") from error
        if _case_ids((bundle / "xmind.md").read_text(encoding="utf-8-sig")) != shown:
            raise ValueError(f"人工稿与 Agent 清单不同，影响 {affected}")
    else:
        actual, shown, names, packet = binding(bundle, selection)
        items = {r["id"]: r for r in packet["rules"] if r["id"] in selection}
    if (version != actual or not selection or selection != [k for k in shown if k in selection]):
        raise ValueError(f"版本、选区或顺序不符，影响 {affected}")
    files = {name: _ref(bundle / name) for name in names}
    archive = bundle / "review-evidence"
    if archive.exists():
        sealed = verify_archive(archive)
        if (sealed["version"] != version or sealed["scope"] != selection
                or any(sealed["files"][k]["sha256"] != ref["sha256"] for k, ref in files.items())):
            raise ValueError(f"实际交付与封存评审不符，影响 {affected}")
        files["review-evidence"] = _ref(archive / "index.json")
    return dict(files=files, items=items, version=actual, selection=selection)


def _delivery(task, draft, locations, trace, lines):
    draft = Path(draft)
    if trace:
        # Historical hand-written P0s carry the actual steps in a sibling tracing JSON.
        data = _read(trace)
        rows = data["cases"]
        if (task["version"] != data["version"] or task["selection"] != [r["id"] for r in rows]
                or _case_ids("\n".join(lines)) != task["selection"]):
            raise ValueError("历史选区或版号不符")
        for item in rows:
            start, end = locations[item["id"]]
            text = "\n".join(lines[start-1:end])
            if _case_ids(text) != [item["id"]] or not item["steps"]:
                raise ValueError("用例步骤定位不符 " + item["id"])
            for step in item["steps"]:
                for field in ("id", "action", "data", "expected"):
                    _, found, text = text.partition(step[field])
                    if not found:
                        raise ValueError("步骤原文或顺序不符 " + step["id"])
        return dict(trace=_ref(trace), items={r["id"]: r for r in rows}, shared=data.get("shared", []))
    if draft.name in ("人工稿.md", "xmind.md"):
        native = read_delivery(draft.parent, task["version"], task["selection"])
        for key, (start, end) in locations.items():
            body = "\n".join(lines[start-1:end])
            if task["kind"] == "case":
                if _case_ids(body) != [key]:
                    raise ValueError(f"用例原文定位不符 {key}")
            else:
                item = native["items"][key]
                for value in [item["condition"], *(r["text"] for r in item.get("outcomes", []))]:
                    if value not in body:
                        raise ValueError(f"测试点原文定位不符 {key}")
        return native
    for item in task["current"]["items"]:
        if item["id"] in locations:
            start, end = locations[item["id"]]
            if item.get("rule") not in "\n".join(lines[start-1:end]):
                raise ValueError("业务原文与提交稿件不符 " + item["id"])
    return {}


def _receipt(root, draft, locations, trace):
    task = reopen(root)
    rows = _read(root / "findings.json")
    if not task["selection"] or list(locations) != task["selection"]:
        raise ValueError("草稿定位和本版有序选区不符")
    if not rows or {r["item"] for r in rows} != set(task["selection"]):
        raise ValueError("未逐项处置完整选区")
    lines = Path(draft).read_text(encoding="utf-8-sig").splitlines()
    last = 0
    for key, (start, end) in locations.items():
        if not last < start <= end <= len(lines):
            raise ValueError(f"稿件行越界、交叠或顺序不符 {key}")
        last = end
        for row in rows:
            if row["item"] != key:
                continue
            if not row.get("quote", "").strip() or row["quote"] not in "\n".join(lines[start-1:end]):
                raise ValueError(f"同版条目内未定位稿件原句 {key}")
            row["original"] = _original(row["original"])
            _check_evidence(row)
    return dict(draft=_ref(draft), locations=locations, rows=rows,
                delivery=_delivery(task, draft, locations, trace, lines),
                task=_ref(root / "task.json"), version=task["version"], selection=task["selection"])


def bind(directory, draft, locations, *, trace=None):
    """Capture the exact business text, source evidence and disposition shown to the user."""
    root = Path(directory)
    receipt = _bytes(_receipt(root, draft, locations, trace))
    (root / "shown.json").write_bytes(receipt)
    return hashlib.sha256(receipt).hexdigest()


def _approved(root, dialogue):
    task = reopen(root)
    if task["read_only"]:
        raise ValueError("只读评审禁止写回")
    receipt = _read(root / "shown.json")
    trace = receipt["delivery"].get("trace", {}).get("path")
    bound = _receipt(root, receipt["draft"]["path"], receipt["locations"], trace)
    if receipt != bound:
        raise ValueError("展示后原稿、来源、选区或处置已变动")
    rows = receipt["rows"]
    if task["questions"] or any(not row.get("disposition", "").strip() for row in rows):
        raise ValueError("仍有未处置事项")
    for item in task["current"]["items"]:
        key = item["id"]
        if key not in task["selection"]:
            continue
        covered = [r for r in rows if r["item"] == key and r["category"] == "独立结果" and r.get("coverage")]
        missing = [value for value in item.get("outcomes", []) if value not in
                   {r.get("outcome", r["id"]) for r in covered}]
        if not covered or missing:
            raise ValueError(f"独立结果缺少覆盖定位 {key} {missing}")
        native = receipt["delivery"].get("items", {}).get(key, {})
        for outcome in native.get("outcomes", []):
            if not any(outcome["text"] == r["quote"] for r in covered):
                raise ValueError(f"未逐项处置 {key} {outcome['text']}")
        if "trace" in receipt["delivery"]:
            for step in native["steps"]:
                if not any(step["id"] in r["locator"] and step["expected"] == r["quote"] for r in covered):
                    raise ValueError(f"未逐步处置 {key} {step['id']}")
    valid = [decision for decision in decisions(task, dialogue)
             if decision.get("receipt") == hashlib.sha256(_bytes(bound)).hexdigest()]
    if (not any("write_back" in decision["actions"] for decision in valid)
            or [r["id"] for r in rows] != [i for decision in valid if "approve_review" in decision["actions"]
                                          for i in decision["approved"]]):
        raise ValueError("缺同版有序选区的逐项批准或独立写回授权")
    return task, receipt, valid


def _check_evidence(row):
    for ref in row.get("evidence", []):
        if not ref["locator"].strip() or _ref(ref["path"])["sha256"] != ref["sha256"]:
            raise ValueError(f"证据缺失或不符 {row['item']} {row['locator']}")


def _title(kind):
    return "总功能测试用例" if kind == "case" else "总测试点"


def _human(agent):
    # Reproduce from the one companion. The temporary page is not part of this pair.
    lines = ["# " + _title(agent["kind"]), "", "<!-- agent.json " + hashlib.sha256(_bytes(agent)).hexdigest() + " -->"]
    for key, item in agent["entries"].items():
        lines.append(f"- {key} · {item['version']}")
        lines.extend("  " + text for text in item["business"].splitlines())
    return "\n".join(lines) + "\n"


def _catalog(target):
    agent = _read(target / "agent.json")
    human = target / (_title(agent["kind"]) + ".md")
    if agent["format"] != "reviewed-authoring.v1" or human.read_bytes() != _human(agent).encode():
        raise ValueError("同版人工稿与 Agent 材料不一致")
    return agent


def readback(target, version, selection):
    """Locate complete entries and independently verify the sources without a session file."""
    agent = _catalog(Path(target))
    entries = agent["entries"]
    for key in selection:
        if key not in entries:
            raise ValueError(f"选区外 {key}")
        if entries[key]["version"] != version:
            raise ValueError(f"版本不符 {key}")
    if not selection or selection != [i for i in entries[selection[0]]["selection"] if i in selection]:
        raise ValueError("回读顺序或选区不符")
    results = {}
    for key in selection:
        if entries[key]["selection"] != entries[selection[0]]["selection"]:
            raise ValueError(f"来自不同的评审选区 {key}")
        for ref in [*entries[key]["files"].values(), entries[key].get("trace")]:
            if ref and _ref(ref["path"]) != ref:
                raise ValueError(f"封存原件或父目录变化 {key}")
        item = entries[key]
        results[key] = item["results"]
        for row in item["results"]:
            try:
                _check_evidence(row)
                if (row["item"] != key or row["quote"] not in item["business"]
                        or row["original"] != _original(row["original"])):
                    raise ValueError("原文与稿件定位不符")
            except (OSError, ValueError) as error:
                raise ValueError(f"{key} {row['locator']} 回读失败 {error}") from error
    return dict(version=version, selection=selection, results=results,
                entries={k: entries[k] for k in selection})


def publish(directory, target, *, dialogue, previous=None):
    """Publish a new reviewed catalog, never mutate an active product or the submitted draft."""
    import textwrap
    root, target = Path(directory), Path(target)
    task, receipt, valid = _approved(root, dialogue)
    identity = {k: task[k] for k in ("kind", "object")}
    agent = dict(identity, format="reviewed-authoring.v1", entries={})
    if previous:
        agent = _catalog(Path(previous))
        if any(agent[k] != v for k, v in identity.items()):
            raise ValueError("原总稿产品或类型不符")
    text = Path(receipt["draft"]["path"]).read_text(encoding="utf-8-sig")
    for key, (start, end) in receipt["locations"].items():
        business = textwrap.dedent("\n".join(text.splitlines()[start-1:end]))
        results = [r for r in receipt["rows"] if r["item"] == key]
        agent["entries"][key] = dict(module=task["module"], version=task["version"], selection=task["selection"],
                                     business=business, results=results, draft=receipt["draft"],
                                     entry=receipt["delivery"].get("items", {}).get(key),
                                     shared=receipt["delivery"].get("shared", []),
                                     files=receipt["delivery"].get("files", {}),
                                     trace=receipt["delivery"].get("trace"),
                                     lines=[start, end], approvals=valid, qa=str(Path(dialogue["qa"]).resolve()))
    target.mkdir(parents=True)
    (target / (_title(task["kind"]) + ".md")).write_bytes(_human(agent).encode())
    (target / "agent.json").write_bytes(_bytes(agent))
    result = readback(target, task["version"], task["selection"])
    if _catalog(target) != agent:
        raise ValueError("总稿写回后内容不符")
    (root / "review.html").write_text(_render(task, receipt["rows"], "已废弃 · 已回读 " + str(target)),
                                      encoding="utf-8")
    return result
