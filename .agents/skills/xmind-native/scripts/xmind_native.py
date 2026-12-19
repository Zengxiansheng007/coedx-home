"""Native XMind reader and checker. Writing also requires xmind-cli-lite."""

import argparse
import hashlib
import html
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from uuid import uuid4


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "JSON 含重名字段")
        return obj

    return json.loads(
        raw.decode("utf-8-sig"),
        object_pairs_hook=unique,
        parse_constant=lambda x: require(False, "无效数字 " + x),
    )


def walk(root):
    stack = [(root, 0, "root")]
    while stack:
        node, level, kind = stack.pop()
        yield node, level, kind
        for typ, group in reversed(list(node.get("children", {}).items())):
            require(isinstance(group, list), "无法识别的子主题")
            stack.extend((ch, level + 1, typ) for ch in reversed(group))


def load_map(z):
    names = set(z.namelist())
    require(len(names) == len(z.infolist()), "压缩包含重名条目")
    require(not any(f.flag_bits & 1 for f in z.infolist()), "不支持加密导图")
    require("content.json" in names, "不支持纯 XML、加密或缺少 content.json 的文件")
    require(z.getinfo("content.json").file_size <= 256 * 1024**2, "正文超过 256 MiB")
    tree = decode(z.read("content.json"))
    require(isinstance(tree, list) and tree, "画布为空或格式不支持")
    for sheet in tree:
        require(isinstance(sheet.get("rootTopic"), dict), "缺少根主题")
    return tree


def title_of(topic):
    return (
        topic.get("title")
        or "".join(run.get("text", "") for run in topic.get("attributedTitle", []))
        or "〔无标题〕"
    )


def lines(tree, ids):
    names = {}
    if any(s.get("relationships") for s in tree):
        names = {t["id"]: title_of(t) for s in tree for t, _, _ in walk(s["rootTopic"])}

    def end(tid):
        if tid not in names:
            return f"〔端点缺失 {tid}〕"
        return names[tid] + (f" [{tid}]" if ids else "")

    for sheet in tree:
        yield "# " + sheet.get("title", "") + (f" [{sheet['id']}]" if ids else "")
        for t, level, kind in walk(sheet["rootTopic"]):
            pad = "  " * level
            label = "" if kind in ("root", "attached") else f"({kind}) "
            title = title_of(t)
            tag = f" [{t['id']}]" if ids else ""
            yield pad + "- " + label + title.replace("\n", "\n" + pad + "  ") + tag
            extra = pad + "  "
            notes = t.get("notes", {})
            note = next(
                (
                    notes[k].get("content")
                    for k in ("plain", "realHTML", "html")
                    if k in notes and notes[k].get("content")
                ),
                "",
            )
            if note:
                yield extra + "备注 " + note.replace("\n", "\n" + extra)
            if t.get("labels"):
                yield extra + "标签 " + "、".join(t["labels"])
            if t.get("markers"):
                yield extra + "标记 " + "、".join(m["markerId"] for m in t["markers"])
            if t.get("href"):
                yield extra + "链接 " + t["href"]
            if t.get("image"):
                yield extra + "图片 " + t["image"]["src"]
        for rel in sheet.get("relationships", []):
            yield f"关系 {end(rel['end1Id'])} → {end(rel['end2Id'])} {rel.get('title', '')}"


def encode(data):
    return json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def validate(z, tree):
    names = set(z.namelist())
    require({"metadata.json", "manifest.json"} <= names, "缺少元数据或清单")
    version = decode(z.read("metadata.json")).get("dataStructureVersion")
    require(str(version) in ("2", "3"), f"不支持的数据版本 {version}")
    entries = decode(z.read("manifest.json"))["file-entries"]
    require(
        isinstance(entries, dict)
        and "content.json" in entries
        and set(entries) <= names,
        "文件清单缺项或资源缺失",
    )
    topics = {}
    sheet_ids = set()
    for sheet in tree:
        sid = sheet["id"]
        require(
            isinstance(sid, str) and sid and sid not in sheet_ids, "画布 ID 缺失或重复"
        )
        sheet_ids.add(sid)
        for t, _, _ in walk(sheet["rootTopic"]):
            tid = t["id"]
            require(
                isinstance(tid, str) and tid and tid not in topics, "主题 ID 缺失或重复"
            )
            topics[tid] = t
            require(isinstance(t.get("title", ""), str), "主题标题类型异常")
            for ref in (t.get("image", {}).get("src", ""), t.get("href", "")):
                if ref.startswith("xap:"):
                    require(ref[4:] in names, "找不到资源 " + ref)
    for s in tree:
        for rel in s.get("relationships", []):
            require(
                all(rel[k] in topics for k in ("end1Id", "end2Id")), "找不到关系线端点"
            )
    require(z.testzip() is None, "压缩包校验失败")
    return topics


def inputs(path):
    return decode(sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes())


def apply_renames(topics, ops):
    require(isinstance(ops, list) and ops, "需要提供修改数组")
    changed = set()
    for op in ops:
        require(
            isinstance(op, dict) and set(op) == {"id", "title"}, "仅支持按 ID 修改标题"
        )
        tid = op["id"]
        require(tid in topics and tid not in changed, "目标不存在或重复")
        t = topics[tid]
        require(
            "attributedTitle" not in t and "title" in t, "暂不改写富文本或无标题主题"
        )
        require(isinstance(op["title"], str), "标题必须是字符串")
        t["title"] = op["title"]
        changed.add(tid)


def digest(src):
    h = hashlib.sha256()
    with src.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def other_entries(z):
    return {k: z.read(k) for k in z.namelist() if k != "content.json"}


def publish(out, tree, records, src=None, before=None):
    if out is not None:
        require(out.suffix.lower() == ".xmind", "输出须以 .xmind 结尾")
        require(not os.path.lexists(out), "输出已存在，拒绝覆盖")
    with tempfile.TemporaryDirectory(dir=out.parent if out else None) as temp:
        stage = Path(temp) / "checked.xmind"
        with zipfile.ZipFile(stage, "x", compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("content.json", encode(tree))
            for name, raw in records.items():
                z.writestr(name, raw)
        with zipfile.ZipFile(stage) as z:
            actual = load_map(z)
            topics = validate(z, actual)
            require(
                tree == actual and all(z.read(k) == v for k, v in records.items()),
                "回读不一致",
            )
        verify_lite(stage, [k for k, t in topics.items() if "title" not in t])
        if src:
            require(digest(src) == before, "源文件已变化，请重新定位")
        if out is None:
            return
        # Same filesystem, install only when the destination does not exist.
        if os.name == "nt":
            os.rename(stage, out)
        else:
            os.link(stage, out)
    print(f"{out}  {len(tree)} 画布  {len(topics)} 主题  SHA256 {digest(out)}")


def edit(args):
    before = digest(args.src)
    if args.expect:
        require(before == args.expect, "输入版本已变化")
    with zipfile.ZipFile(args.src) as z:
        tree = load_map(z)
        topics = validate(z, tree)
        ops = inputs(args.input)
        apply_renames(topics, ops)
        records = other_entries(z)
    missing = [k for k, t in topics.items() if "title" not in t]
    if missing:
        verify_lite(args.src, missing)
        print(
            f"兼容处理：原图有 {len(missing)} 个无标题主题，保留原样并核对差异。",
            file=sys.stderr,
        )
    else:
        tree = edit_batches(args.src, tree, ops)
    publish(args.out, tree, records, args.src, before)
    if args.dry_run:
        print(
            json.dumps(
                {"dry_run": True, "sha256": before, "changes": ops}, ensure_ascii=False
            )
        )


def write_engine():
    exe = Path(os.environ.get("XMIND_LITE_EXE", ""))
    expected = os.environ.get("XMIND_LITE_SHA256", "").lower()
    require(
        exe.is_absolute() and exe.is_file(),
        "请将 XMIND_LITE_EXE 设为已核实的可执行文件绝对路径",
    )
    require(
        expected and digest(exe) == expected,
        "XMIND_LITE_SHA256 缺失或不匹配，已停止写入",
    )
    return exe


def lite(*args, data=None, report=False):
    exe = write_engine()
    proc = subprocess.run([exe, *args], input=encode(data), capture_output=True)
    if proc.returncode and not report:
        raise ValueError(proc.stderr.decode("utf-8", errors="replace")[:1200])
    result = decode(proc.stdout)
    require(proc.returncode == 0 or (report and result.get("errors")), "第三方命令失败")
    return result


def verify_lite(path, missing):
    report = lite("validate", path, "--json", report=True)
    failures = report["errors"]
    if not missing:
        require(report["ok"] and not failures, str(failures))
        return
    # Only tolerate the specific existing missing-title diagnostics on unchanged nodes.
    remaining = set(missing)
    for error in failures:
        found = [
            tid for tid in remaining if error.endswith(f": 主题 `{tid}` 缺少 title")
        ]
        require(len(found) == 1, error)
        remaining.remove(found[0])
    require(not remaining, "无标题节点与校验结果不一致")


def edit_batches(src, tree, ops):
    with tempfile.TemporaryDirectory() as folder:
        current = src.resolve()
        for index, sheet in enumerate(tree):
            ids = {t["id"] for t, _, _ in walk(sheet["rootTopic"])}
            batch = [
                {"op": "update", "topic": {"id": op["id"]}, "title": op["title"]}
                for op in ops
                if op["id"] in ids
            ]
            if batch:
                target = Path(folder) / f"{index}.xmind"
                lite(
                    "batch",
                    current,
                    "--sheet",
                    sheet["id"],
                    "--out",
                    target,
                    data=batch,
                )
                current = target
        with zipfile.ZipFile(current) as z:
            edited = load_map(z)
        require(edited == tree, "第三方修改超出预期或丢失内容")
        return edited


def make_topic(spec, base=None):
    allowed = {"title", "children", "notes", "labels", "href"}
    require(isinstance(spec, dict) and set(spec) <= allowed, "主题含未知字段")
    require(isinstance(spec["title"], str), "标题须为字符串")
    topic = base if base is not None else {"id": str(uuid4()), "class": "topic"}
    topic["title"] = spec["title"]
    kids = spec.get("children", [])
    require(isinstance(kids, list), "children 应为数组")
    if kids:
        topic["children"] = {"attached": [make_topic(k) for k in kids]}
    if "notes" in spec:
        require(isinstance(spec["notes"], str), "备注须为纯文本")
        body = html.escape(spec["notes"]).replace("\n", "<br>")
        topic["notes"] = {
            "plain": {"content": spec["notes"]},
            "realHTML": {"content": f"<p>{body}</p>"},
        }
    if "labels" in spec:
        require(
            isinstance(spec["labels"], list)
            and all(isinstance(x, str) for x in spec["labels"]),
            "标签须为字符串数组",
        )
        topic["labels"] = spec["labels"]
    if "href" in spec:
        require(isinstance(spec["href"], str), "链接须为字符串")
        topic["href"] = spec["href"]
    return topic


def endpoint(root, route):
    require(isinstance(route, list), "关系端点须为序号数组")
    for index in route:
        group = root.get("children", {}).get("attached", [])
        require(type(index) is int and 0 <= index < len(group), "关系线端点不存在")
        root = group[index]
    return root["id"]


def create(args):
    spec = inputs(args.input)
    require(isinstance(spec, list) and spec, "请提供非空画布数组")
    tree = []
    with tempfile.TemporaryDirectory() as temp:
        for index, page in enumerate(spec):
            require(
                isinstance(page, dict)
                and set(page) <= {"sheet", "root", "relationships"},
                "画布含未知字段",
            )
            require(isinstance(page["sheet"], str), "画布标题须为字符串")
            path = Path(temp) / f"{index}.xmind"
            lite("new", path)
            with zipfile.ZipFile(path) as z:
                sheet = load_map(z)[0]
                if not tree:
                    records = other_entries(z)
            sheet["title"] = page["sheet"]
            root = make_topic(page["root"], sheet["rootTopic"])
            relations = page.get("relationships", [])
            require(isinstance(relations, list), "关系线须为数组")
            for edge in relations:
                require(
                    isinstance(edge, dict)
                    and set(edge) == {"from", "to", "title"}
                    and isinstance(edge["title"], str),
                    "关系线字段错误",
                )
                sheet.setdefault("relationships", []).append(
                    {
                        "id": str(uuid4()),
                        "title": edge["title"],
                        "end1Id": endpoint(root, edge["from"]),
                        "end2Id": endpoint(root, edge["to"]),
                    }
                )
            tree.append(sheet)
    publish(args.out, tree, records)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="cmd", required=True)
    read = sub.add_parser("read")
    read.add_argument("src", type=Path)
    read.add_argument("--ids", action="store_true")
    patch = sub.add_parser("edit")
    patch.add_argument("src", type=Path)
    dest = patch.add_mutually_exclusive_group(required=True)
    dest.add_argument("--out", type=Path)
    dest.add_argument("--dry-run", action="store_true")
    patch.add_argument("--input", default="-")
    patch.add_argument("--expect", help="SHA-256 of the source used to select IDs")
    check = sub.add_parser("check")
    check.add_argument("src", type=Path)
    new = sub.add_parser("create")
    new.add_argument("--input", default="-")
    new.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    if args.cmd == "create":
        return create(args)
    if args.cmd == "edit":
        return edit(args)
    with zipfile.ZipFile(args.src) as z:
        if args.cmd == "check":
            topics = validate(z, load_map(z))
            print(f"{len(topics)} 主题  SHA256 {digest(args.src)}")
            return
        for line in lines(load_map(z), args.ids):
            print(line)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", newline="\n")
    try:
        main()
    except BrokenPipeError:
        sys.stdout = None
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RuntimeError,
        zipfile.BadZipFile,
        EOFError,
    ) as exc:
        print(f"XMind 操作失败：{exc}", file=sys.stderr)
        sys.exit(1)
