"""Publish or verify a versioned, two-reader test-point review directory."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from check_outline import digest, evaluate, paths, read_json


HUMAN = "人工稿.md"
AGENT = "Agent入口.md"
PACKET = "review.json"
ORIGINAL_AGENT = "首次待评快照.md"
PRODUCT_RECORDS = "评审记录位置.json"
RESERVATION = ".point-transaction-owner.json"
NOTES = {"existing_ids": "已有编号", "samples": "样本", "methods": "取证", "review_notes": "评审记录"}


def line(value, field):
    if not isinstance(value, str) or not value.strip() or len(value.splitlines()) != 1 or value != value.strip():
        raise ValueError(f"{field} 需要单行非空文本")
    return value


def fingerprint(data):
    return digest(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())


def expected_lines(rule):
    if "outcomes" in rule:
        return [outcome["text"] for outcome in rule["outcomes"]]
    return [rule["expected"]]


def body_context(rule):
    return rule.get("context", rule["path"])


def append_branch(lines, rule, previous):
    context = body_context(rule)
    for depth, name in enumerate(context):
        if previous[:depth + 1] != context[:depth + 1]:
            lines.append("  " * depth + "- " + name)
    indent = "  " * len(context)
    lines.append(indent + "- " + rule["condition"])
    lines.extend(indent + "  - " + value for value in expected_lines(rule))
    if rule.get("unknown"):
        lines.append(indent + "  - 待确认：" + rule["unknown"])
    return context


def normalize_outcomes(raw, rule):
    outcomes = raw.get("outcomes")
    if not isinstance(outcomes, list) or not outcomes or "expected" in raw:
        raise ValueError("v0.2 每个动作需要非空 outcomes，各项分别引用依据")
    result = []
    for outcome in outcomes:
        refs = outcome["sources"]
        if (not isinstance(refs, list) or not refs or
                any(type(i) is not int or not 1 <= i <= len(rule["sources"]) for i in refs)):
            raise ValueError("预期来源必须指向本分支实际来源序号（从 1 开始）")
        result.append({"text": line(outcome["text"], "outcome"), "sources": refs})
    texts = [item["text"] for item in result]
    if len(texts) != len(set(texts)):
        raise ValueError("同一分支预期重复")
    rule["outcomes"] = result
    rule["expected"] = "；".join(texts)  # Searchable summary used by existing decision matching.


def check_sources(rules):
    errors = []
    hashes = {}
    for rule in rules:
        if not rule["sources"]:
            errors.append(f'{rule["id"]} 缺少依据')
        for source in rule["sources"]:
            path = Path(source["path"])
            if path not in hashes:
                try:
                    with path.open("rb") as stream:
                        hasher = hashlib.sha256()
                        for chunk in iter(lambda: stream.read(65536), b""):
                            hasher.update(chunk)
                    hashes[path] = hasher.hexdigest()
                except OSError as exc:
                    hashes[path] = str(exc)
            if hashes[path] != source["sha256"]:
                errors.append(f'{rule["id"]}（{source["locator"]}）来源缺失或版本不符：{path}')
    if errors:
        raise ValueError("\n".join(errors))


def prepare(request_file):
    request = read_json(request_file)
    if request.get("format_version") != "v0.2":
        raise ValueError("新建首稿和修订稿需要 format_version v0.2")
    gate_file = request_file.parent / request["outline_request"]
    gate = {}
    evaluate(read_json(gate_file), gate_file.parent, gate)
    owner = {k: line(request["owner"][k], k) for k in ("group", "product", "system", "category", "module")}
    if owner["module"] != gate["module"]:
        raise ValueError("归属模块与已确认的大纲不符")
    rules = []
    ids = set()
    for raw in request["rules"]:
        rule = {k: line(raw[k], k) for k in ("id", "title", "condition")}
        if rule["id"] in ids:
            raise ValueError("重复规则编号：" + rule["id"])
        ids.add(rule["id"])
        paths([raw["path"]], "规则缺少业务路径")
        rule["path"] = [line(item, "path") for item in raw["path"]]
        if raw.get("unknown"):
            rule["unknown"] = line(raw["unknown"], "unknown")
        if "relations" in raw:
            if not isinstance(raw["relations"], list):
                raise ValueError("relations 需要列出关联动作、目标模块和关系")
            rule["relations"] = [{key: line(item[key], key) for key in ("action", "module", "relation")}
                                 for item in raw["relations"]]
        for key in NOTES:
            items = raw.get(key, [])
            if not isinstance(items, list):
                raise ValueError(f'{rule["id"]} {key} 需要列表')
            rule[key] = [line(item, key) for item in items]
        rule["sources"] = []
        for ref in raw.get("sources", []):
            source = {k: line(ref[k], f'{rule["id"]} {k}') for k in ("locator", "sha256", "path")}
            source["path"] = str((request_file.parent / source["path"]).resolve())
            rule["sources"].append(source)
        normalize_outcomes(raw, rule)
        if "context" in raw:
            if not isinstance(raw["context"], list):
                raise ValueError("context 需要有序的共用业务条件")
            rule["context"] = [line(part, "context") for part in raw["context"]]
        rules.append(rule)
    covered = {tuple(r["path"]) for r in rules}
    if not covered or covered != {tuple(branch) for branch in gate["scope"]}:
        raise ValueError("规则业务路径与本轮大纲校验范围不一致")
    check_sources(rules)
    payload = dict(owner=owner, task=gate["task"], module=gate["module"], scope=gate["scope"],
                   outline_version=gate["version"], outline_decision=gate["decision_sha256"], rules=rules)
    if request.get("module_heading"):
        heading = line(request["module_heading"], "module_heading")
        if owner["module"] not in heading:
            raise ValueError("模块标题标记必须保留模块名称")
        payload["module_heading"] = heading
    payload["review_evidence"] = "review-evidence/index.json"
    payload["draft_context"] = 1
    payload["format_version"] = request["format_version"]
    payload["review_lookup"] = 2
    return dict(payload, version=fingerprint(payload))


def views(packet):
    heading = f'{packet.get("module_heading", packet["module"])} · 待评审'
    version = f'版本 `{packet["version"]}`'
    human = ["# " + heading, "", version, ""]
    agent = ["# " + heading + " · Agent 入口", "", version, "",
             "[人工稿](人工稿.md) · [同版规则及完整归属](review.json)", "", "## 本轮待评范围", ""]
    if packet.get("review_evidence"):
        agent.extend(["", "交稿前按模块、分支回查[两轴实审记录](review-evidence/index.json)。"])
    if packet.get("draft_context") == 1:
        agent.extend(["", "首次交稿状态：本版待人工评审，准确 MD 尚未更新，尚未正式交接。",
                      "下游在收到正式交接及手动启动后核对 P0 前提并编写完整功能用例。",
                      "同轴接手与更正按本目录的 review-events.sqlite 回查；有事件时用 review_events.py 读取。"])
    previous = []
    if packet.get("format_version") == "v0.2":
        agent += ["", f'格式 v0.2 · 全部 {len(packet["rules"])} 条测试点 / '
                  f'{sum(len(r["outcomes"]) for r in packet["rules"])} 项预期。',
                  "按版号和分支 ID 运行 review_bundle.py select 本目录 版号 分支ID… 回读所选完整分支、数量和逐项回报。"]
    by_path = {}
    if packet.get("review_lookup") == 2:
        agent.append("选区回读的 missing 列出需求轴指出的缺失项。用相同 select 命令传缺失项 ID 可独立取回原条款、应落位置与回报。")
    for rule in packet["rules"]:
        by_path.setdefault(tuple(rule["path"]), []).append(rule)
    for branch in packet["scope"]:
        agent.append("- " + " / ".join(branch))
        for rule in by_path[tuple(branch)]:
            previous = append_branch(human, rule, previous)
    for rule in packet["rules"]:
        agent.extend(["", "## " + " / ".join([*rule["path"], rule["title"]]), "",
                      f'- 规则 {rule["id"]} · {rule["condition"]} → {rule["expected"]}'])
        if "unknown" in rule:
            agent.append("- 待确认：" + rule["unknown"])
        for related in rule.get("relations", []):
            agent.append(f'- 关联 {related["action"]} → {related["module"]}（{related["relation"]}）')
        for source in rule["sources"]:
            agent.append(f'- 依据 [{source["locator"]}](<{Path(source["path"]).as_uri()}>) · SHA-256 `{source["sha256"]}`')
        for index, outcome in enumerate(rule.get("outcomes", []), 1):
            agent.append(f'- {rule["id"]}/{index} · {outcome["text"]} · 依据序号 {outcome["sources"]}')
        for key, name in NOTES.items():
            if rule[key]:
                agent.append(f'- {name}：' + "、".join(rule[key]))
    return {HUMAN: "\n".join(human) + "\n", AGENT: "\n".join(agent) + "\n"}


def build(input_file, output):
    packet = prepare(input_file)
    if output.exists():
        raise ValueError("该版交付目录已存在；修订请使用新目录")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "bundle"
        staged.mkdir()
        files = views(packet)
        files[PACKET] = json.dumps(packet, ensure_ascii=False, indent=2) + "\n"
        for name, contents in files.items():
            (staged / name).write_bytes(contents.encode())
        staged.rename(output)
    return packet


def publication_entry(original, packet, ledgers):
    owner = packet["owner"]
    lines = [original.rstrip(), "", "## 后续评审与当前生效范围", "",
             "[首次待评快照](首次待评快照.md)", "",
             f'按完整归属核对模块 {owner["module"]}。打开下列产品记录，在 modules 下找到该模块。',
             f'本版具体决定与条目状态见 reviews → {packet["version"]} → decisions / statuses。',
             '当前生效范围见 rules；每个规则的 version 记录其实际获准版本。', ""]
    if not isinstance(ledgers, list) or not ledgers or any(not isinstance(item, str) for item in ledgers):
        raise ValueError("产品记录位置格式不符")
    for item in ledgers:
        path = Path(item)
        if not path.is_absolute() or path.name != ".point-publication.json":
            raise ValueError("请核对产品评审记录位置")
        lines.append(f'- [产品评审记录](<{path.as_uri()}>) · {path.parent}')
    return "\n".join(lines) + "\n"


def verify(directory, source_ids=None):
    if (directory / RESERVATION).exists():
        raise ValueError("该双读者目录正在发布或上次发布中断，请重试原发布命令")
    packet = read_json(directory / PACKET)
    version = packet["version"]
    if fingerprint({k: v for k, v in packet.items() if k != "version"}) != version:
        raise ValueError("交付数据与展示版本不符，请重新核对本轮范围：" + str(packet["scope"]))
    expected = views(packet)
    bindings = directory / PRODUCT_RECORDS
    if bindings.exists():
        ledgers = read_json(bindings)
        expected[ORIGINAL_AGENT] = expected[AGENT]
        expected[AGENT] = publication_entry(expected[AGENT], packet, ledgers)
    for name, contents in expected.items():
        if (directory / name).read_bytes() != contents.encode():
            raise ValueError(f'{name} 与 {version} 不一致；受影响范围：{packet["scope"]}')
    check_sources([r for r in packet["rules"] if source_ids is None or r["id"] in source_ids])
    return packet


def selection(directory, version, ids):
    from review_record import missing_findings, snapshot_path, verify_archive
    folder = directory / "review-evidence"
    record = None
    if folder.exists():
        record = verify_archive(folder)
        packet = read_json(snapshot_path(folder, record["files"][PACKET]))
        ordered = [rule["id"] for rule in packet["rules"]]
        reviewed = record["scope"]
        if (record["version"] != packet["version"] or not reviewed or
                reviewed != [key for key in ordered if key in reviewed]):
            raise ValueError("封存回报与原稿的版号或选区不符")
    else:
        packet = verify(directory, ids)
    if (packet["version"] != version or
            fingerprint({k: v for k, v in packet.items() if k != "version"}) != version):
        raise ValueError("选区版号与原稿不符")
    rules = {rule["id"]: rule for rule in packet["rules"]}
    missing = []
    archived_sources = {}
    if record and packet.get("format_version") == "v0.2":
        archived_sources = {ref["sha256"]: snapshot_path(folder, ref) for ref in record["files"].values()}
        report = record["axes"]["requirements"]
        for entry in missing_findings(report, rules, record["scope"], record["files"]):
            missing.append(dict(entry, task=report["task"], axis="requirements",
                                source_snapshot=str(snapshot_path(folder, record["files"][entry["source"]])),
                                reply=str(snapshot_path(folder, record["files"][report["reply"]]))))
    if not ids or len(set(ids)) != len(ids) or not set(ids) <= rules.keys() | {m["id"] for m in missing}:
        raise ValueError("需要选择本版内不重复的完整分支或缺失项")
    selected_rules = [key for key in ids if key in rules]
    result = {"version": version, "format_version": packet.get("format_version", "历史送审格式"),
              "owner": packet["owner"], "scope": ids, "points": len(selected_rules), "branches": []}
    if packet.get("format_version") == "v0.2":
        result["missing"] = [m for m in missing if m["id"] in ids or m["anchor"] in ids]
    for key in selected_rules:
        rule = rules[key]
        branch = {"id": key, "path": rule["path"], "condition": rule["condition"]}
        if "relations" in rule:
            branch["relations"] = rule["relations"]
        result["branches"].append(branch)
        if "outcomes" not in rule:
            branch["original_expected"] = rule["expected"]
            if record:
                branch["historical_reviews"] = {
                    axis: [item for item in report["items"] if item["item"] == key]
                    for axis, report in record["axes"].items()}
            continue
        branch["outcomes"] = []
        for n, value in enumerate(rule["outcomes"], 1):
            sources = [dict(rule["sources"][i - 1]) for i in value["sources"]]
            outcome = {"node": [*body_context(rule), rule["condition"], value["text"]], "sources": sources,
                       "reviews": {}}
            if record:
                for source in sources:
                    archived = archived_sources.get(source["sha256"])
                    if archived:
                        source["snapshot"] = str(archived)
                    elif key in record["scope"]:
                        raise ValueError("缺少已评预期的来源快照：" + source["locator"])
            if record and key in record["scope"]:
                for axis, report in record["axes"].items():
                    items = [
                        dict(item, source_snapshot=str(snapshot_path(folder, record["files"][item["source"]])))
                        for item in report["items"] if item["item"] == key and item.get("outcome") == n
                    ]
                    if not items:
                        raise ValueError(f"缺少 {axis} 对 {key}/{n} 的回报")
                    outcome["reviews"][axis] = {"task": report["task"], "items": items,
                        "reply": str(snapshot_path(folder, record["files"][report["reply"]]))}
            branch["outcomes"].append(outcome)
    if packet.get("format_version") == "v0.2":
        result["expectations"] = sum(len(branch["outcomes"]) for branch in result["branches"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    writer = commands.add_parser("build")
    writer.add_argument("input", type=Path)
    writer.add_argument("directory", type=Path)
    commands.add_parser("verify").add_argument("directory", type=Path)
    select = commands.add_parser("select")
    select.add_argument("directory", type=Path)
    select.add_argument("version")
    select.add_argument("ids", nargs="+")
    args = parser.parse_args()
    try:
        if args.action == "select":
            print(json.dumps(selection(args.directory, args.version, args.ids), ensure_ascii=False, indent=2))
            return 0
        packet = build(args.input, args.directory) if args.action == "build" else verify(args.directory)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps({"version": packet["version"], "scope": packet["scope"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
