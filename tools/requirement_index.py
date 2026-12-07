"""Maintain the reader index in a source checkout. Never contacts a remote service."""
from contextlib import ExitStack, contextmanager
import argparse
import html
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import quote

if __package__:
    from .local_paths import redirected, unredirected
else:
    from local_paths import redirected, unredirected


SOURCE_DIRS = {
    "test-point-discovery": "skills/test-point-discovery",
    "test-case-authoring": ".agents/skills/test-case-authoring",
}
STEM = "requirements-index"
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,119}\Z")
PUBLIC = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+/blob/[0-9a-f]{40}/[\w./%-]+\Z", re.ASCII)
ANCHOR = re.compile(r"""<a\s+(?:id|name)=["']([\w.-]+)["']\s*>\s*</a>""", re.I)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ident(value):
    require(isinstance(value, str) and ID.fullmatch(value), "invalid portable identifier")
    return value


# Stable history of the canonical source repository. No remote URL or credential lookup is needed.
SOURCE_ANCESTOR = "4c8851618e906eccfe61618e210c3543e830759b"


def _source_checkout(repo, skill):
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf8")
    root = git("rev-parse", "--show-toplevel")
    require(root.returncode == 0 and Path(root.stdout.strip()).resolve() == repo, "source worktree root required")
    owned = ["tools/requirement_index.py", SOURCE_DIRS[skill] + "/SKILL.md"]
    tree = git("ls-tree", "--name-only", "-r", "HEAD", "--", *owned)
    require(tree.returncode == 0 and set(tree.stdout.splitlines()) == set(owned), "repository-owned source required")
    # A shallow clone cannot prove old ancestry. Its own tracked maintainer may still target its own checkout.
    if git("merge-base", "--is-ancestor", SOURCE_ANCESTOR, "HEAD").returncode != 0:
        owner = Path(__file__).resolve().parents[1]
        trusted = subprocess.run(["git", "-C", str(owner), "rev-parse", "--verify", "HEAD"],
                                 capture_output=True, encoding="utf8")
        require(trusted.returncode == 0 and git("merge-base", "--is-ancestor", trusted.stdout.strip(), "HEAD").returncode == 0,
                "unverified source repository history")


def _root(repo, skill):
    repo = Path(repo).resolve(strict=True)
    require((repo / ".git").exists() and skill in SOURCE_DIRS, "a supported source checkout is required")
    _source_checkout(repo, skill)
    target = unredirected(repo / SOURCE_DIRS[skill])
    require(not redirected(target / "SKILL.md") and (target / "SKILL.md").is_file(), "missing or redirected source skill")
    refs = target / "references"
    require(not redirected(refs) and refs.is_dir(), "missing or redirected references")
    for ext in (".json", ".md"):
        doc = refs / (STEM + ext)
        require(not redirected(doc), "redirected index")
    return target


def load_index(repo, skill):
    file = _root(repo, skill) / "references" / (STEM + ".json")
    index = json.loads(file.read_text(encoding="utf8"))
    require(index["schema_version"] == 1 and index["skill"] == skill and isinstance(index["versions"], list),
            "wrong index identity or format")
    return index


def delivery_link(record):
    title = re.sub(r"([\\\[\]*_\x60~])", r"\\\1", html.escape(record["title"], quote=False))
    link = f"[{title}]({record['url']})"
    if "repository" in record and "kind" in record:
        kind = "议题" if record["kind"] == "issue" else "PR"
        return f"{link}　{record['repository']} {kind} #{record['number']}"
    return link


@contextmanager
def _lock(path):
    # A stable OS advisory lock is released on process death. Keep its inode across users of the lock.
    key = hashlib.sha256(os.fsencode(os.path.normcase(str(path.resolve())))).hexdigest()
    lock = Path(tempfile.gettempdir()) / ("coedx-requirement-" + key + ".lock")
    with lock.open("a+b") as handle:
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def safe_public_link(url):
    return isinstance(url, str) and bool(re.fullmatch(
        r"https://github\.com/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+/(?:blob/[0-9a-f]{40}/[a-zA-Z0-9./_%~-]+|(?:issues|pull)/[1-9]\d*|releases/tag/[a-zA-Z0-9_.-]+)",
        url)) and ".." not in url.split("/") and not re.search(r"%2[ef]|%5c|%25", url, re.I)


def package_revision(folder, index_data=None):
    """Hash relative names and content; the derived page cannot hash itself."""
    folder = Path(folder).resolve(strict=True)
    result = hashlib.sha256()
    payload = sorted(folder.rglob("*"), key=lambda p: p.relative_to(folder).as_posix())
    for path in payload:
        rel = path.relative_to(folder)
        if "__pycache__" in rel.parts or path.suffix == ".pyc" or rel.as_posix() == f"references/{STEM}.md":
            continue
        require(not redirected(path), "redirected package entry")
        if not path.is_file():
            continue
        data = index_data if index_data is not None and rel.as_posix() == f"references/{STEM}.json" else path.read_bytes()
        if path.suffix.lower() in {".md", ".py", ".json", ".yaml", ".yml", ".txt"}:
            data = data.replace(b"\r\n", b"\n")
        result.update(rel.as_posix().encode("utf8") + b"\0" + hashlib.sha256(data).digest())
    return result.hexdigest()


def check_package(folder, skill):
    folder = Path(folder)
    idx = json.loads((folder / "references" / (STEM + ".json")).read_text(encoding="utf8"))
    require(idx["schema_version"] == 1 and idx["skill"] == skill, "wrong installed index")
    page = (folder / "references" / (STEM + ".md")).read_text(encoding="utf8")
    require(render_index(idx, package_revision(folder)) == page, "stale installed requirement index")


def render_index(index, revision):
    lines = ["# 需求索引", "", "本页由同目录 JSON 生成，随技能版本交付。需求确认与交付证据分别列示。", ""]
    source_path = SOURCE_DIRS[index["skill"]]
    lines += [f"技能包版本（内容 SHA-256）　`{revision}`", "",
              f"[公开源码入口](https://github.com/Zengxiansheng007/coedx-home/tree/main/{source_path})（主分支入口，内容可能随后更新）。", ""]
    if not index["versions"]:
        lines.append("尚无已登记的确认版本。")
    for item in index["versions"]:
        src = item["source"]
        lines += [f"## {item['topic_id']} · {item['version']}", "", "需求状态　已确认", ""]
        if src["visibility"] == "restricted":
            require(set(src) == {"id", "visibility", "sha256"}, "restricted source contains undisclosable fields")
        if src["visibility"] == "public":
            lines.append(f"固定原稿　[{src['id']}]({src['url']})")
        else:
            lines.append(f"受限原稿　{src['id']}。请向资料所属项目维护者出示此标识、版本及下列摘要，申请查阅原归档。")
        lines += ["", f"原稿 SHA-256　`{src['sha256']}`", "", "### 适用需求与验收", ""]
        for c in item["clauses"]:
            where = c["anchor"]
            if src["visibility"] == "public":
                where = f"[{where}]({src['url']}#{quote(where)})"
            status = "有效"
            if c["status"] == "superseded":
                new = c["superseded_by"]
                status = f"已替代 → {new['version']} / {new['id']}"
            lines.append(f"- {c['id']}　{status}　原版位置 {where}")
        lines += ["", "### 现有变更依据", ""]
        lines.extend([f"- [{r['id']}]({r['path']})" for r in item["change_records"]] or ["尚无已登记的变更依据。"])
        lines += ["", "### 实施规格与交付证据", ""]
        pulls = [r for r in item["deliveries"] if r.get("kind") == "pull"]
        labels = {"draft":"草稿", "open":"已打开", "closed":"已关闭", "merged":"已合并"}
        def pr_ref(r):
            return f"{r['repository']}#{r['number']}"
        lines += ["PR　" + ("、".join(pr_ref(r) + " " + labels[r["state"]] for r in pulls) or "尚无已登记依据。"),
                  "","合并　" + ("、".join(pr_ref(r) for r in pulls if r["state"] == "merged") or "尚无已登记依据。"), ""]
        receipts = item.get("milestones", [])
        for receipt in receipts:
            require(set(receipt) == {"stage", "id", "url"} and receipt["stage"] in ("release", "install")
                    and safe_public_link(receipt["url"]),
                    "invalid disclosure-safe milestone receipt")
            ident(receipt["id"])
        for stage, label in (("release", "发布"), ("install", "安装")):
            evidence = [f"[{r['id']}]({r['url']})" for r in receipts if r["stage"] == stage]
            lines += [label + "　" + ("、".join(evidence) or "尚无已登记依据。"), ""]
        lines.extend([f"- {delivery_link(r)}　{r['state']}" for r in item["deliveries"]]
                     or ["尚无已登记的远端规格或 PR。"])
        lines.append("")
    if index.get("link_checks"):
        lines += ["", "### 已检查的历史链接", "",
                  "匿名访问结果只说明当次能否打开地址。原交付记录及当时的状态仍保留。", ""]
        for url, check in sorted(index["link_checks"].items()):
            require(safe_public_link(url), "unsafe recorded link")
            status = "可打开" if check["status"] == "reachable" else "未核实"
            lines.append(f"- <{url}>　{status}（{check['checked_at']}，HTTP {check['http_status'] or '无响应'}）")
    return "\n".join(lines).rstrip() + "\n"


def _write(path, data):
    data = data.encode("utf8")
    if path.is_file() and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        pending = Path(tmp.name)
        try:
            tmp.write(data)
        except BaseException:
            tmp.close()
            pending.unlink(missing_ok=True)
            raise
    try:
        os.replace(pending, path)
    finally:
        pending.unlink(missing_ok=True)


def save_index(repo, skill, index):
    root = _root(repo, skill) / "references"
    require(index["skill"] == skill and index["schema_version"] == 1, "invalid destination")
    data = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    markdown = render_index(index, package_revision(root.parent, data.encode("utf8")))
    _write(root / (STEM + ".json"), data)
    _write(root / (STEM + ".md"), markdown)


def _resolve(private, path):
    return (private / path).resolve(strict=True)


def _checked_confirmation(packet, private):
    require(packet["event"] == "document_version_confirmed", "concrete document confirmation required")
    version, evidence = ident(packet["version"]), packet["confirmation"]
    require(evidence["stage"] == "document_review" and evidence["version"] == version,
            "confirmation does not cover this document version")
    original = _resolve(private, packet["human_path"]).read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    require(digest == evidence["sha256"], "confirmed original digest mismatch")
    reply = _resolve(private, evidence["evidence_path"]).read_text(encoding="utf-8-sig")
    anchors = list(ANCHOR.finditer(reply))
    matches = [i for i, match in enumerate(anchors) if match[1] == ident(evidence["anchor"])]
    require(len(matches) == 1, "specific confirmation evidence anchor missing or ambiguous")
    i = matches[0]
    section = reply[anchors[i].end():anchors[i+1].start() if i+1 < len(anchors) else None]
    actual = evidence["quote"].strip()
    require(actual and actual in section and re.search(r"(?<![\w.-])" + re.escape(version) + r"(?![\w-]|\.\w)", section, re.ASCII),
            "reply or document version absent from confirmation evidence")
    src = packet["source"]
    require(src["visibility"] in ("restricted", "public"), "invalid source visibility")
    source = {"visibility": src["visibility"], "id": ident(src["id"]), "sha256": digest}
    if src["visibility"] == "public":
        require(PUBLIC.fullmatch(src["url"]) and ".." not in src["url"].split("/"), "expected public immutable GitHub blob")
        source["url"] = src["url"]
    anchors = [m[1] for m in ANCHOR.finditer(original.decode("utf-8-sig"))]
    return source, anchors


def _changes(folder, records):
    out = []
    for record in records:
        rid = ident(record)
        require(re.fullmatch(r"CR-\d{8}-\d{3}", rid), "invalid change record ID")
        base = folder / "change-records/entries"
        hits = [p for p in base.rglob(rid + "*.md") if p.stem == rid or p.stem.startswith(rid + "-")]
        require(len(hits) == 1 and hits[0].resolve().is_relative_to(base.resolve()), "existing change record unavailable")
        out.append({"id": rid, "path": "../" + hits[0].relative_to(folder).as_posix()})
    return out


def confirm(repo, packet, private):
    topic, version = ident(packet["topic_id"]), ident(packet["version"])
    source, anchors = _checked_confirmation(packet, Path(private))
    bindings = packet["skills"]
    require(isinstance(bindings, dict) and bindings and set(bindings) <= SOURCE_DIRS.keys(), "explicit skill scope required")
    with ExitStack() as locks:
        for skill in sorted(bindings):
            locks.enter_context(index_lock(repo, skill))
        return _confirm_locked(repo, topic, version, source, anchors, bindings)


def index_lock(repo, skill):
    return _lock(_root(repo, skill) / "references" / (STEM + ".json"))


def _confirm_locked(repo, topic, version, source, anchors, bindings):
    writes = {}
    for skill, binding in bindings.items():
        entries = binding["clauses"]
        require(isinstance(entries, dict) and entries, "explicit clause scope required")
        clauses = []
        for cid, anchor in entries.items():
            require(anchors.count(ident(anchor)) == 1, f"missing or ambiguous original anchor for {ident(cid)}")
            clauses.append({"id": ident(cid), "anchor": anchor, "status": "active"})
        idx = load_index(repo, skill)
        versions = {v["version"]: v for v in idx["versions"] if v["topic_id"] == topic}
        existing = versions.get(version)
        changes = _changes(_root(repo, skill), binding.get("change_records", []))
        if existing:
            require(existing["source"] == source and {c["id"]:c["anchor"] for c in existing["clauses"]} == entries,
                    "conflicting replay of immutable edition or applicability")
            require(all(change in existing["change_records"] for change in changes), "conflicting change record binding")
        else:
            idx["versions"].append({"topic_id": topic, "version": version, "source": source, "clauses": clauses,
                                    "change_records": changes, "deliveries": []})
        for r in binding.get("replaces", []):
            prior, old, new = ident(r["version"]), ident(r["id"]), ident(r["with"])
            require(prior != version and prior in versions and new in entries, "replacement has no matching edition/clause")
            candidates = [c for c in versions[prior]["clauses"] if c["id"] == old]
            require(len(candidates) == 1, "replacement has no matching original clause")
            c = candidates[0]
            successor = {"version": version, "id": new}
            require(not existing or c.get("superseded_by") == successor, "a replay cannot add a replacement")
            require(c["status"] == "active" or c.get("superseded_by") == successor, "original already replaced differently")
            c.update(status="superseded", superseded_by=successor)
        writes[skill] = idx
    for skill, index in writes.items():
        save_index(repo, skill, index)
    return list(writes)


def bind_change(repo, skill, topic, version, record):
    topic, version = ident(topic), ident(version)
    with index_lock(repo, skill):
        index = load_index(repo, skill)
        matches = [v for v in index["versions"] if (v["topic_id"], v["version"]) == (topic, version)]
        require(len(matches) == 1, "confirmed edition required")
        change, = _changes(_root(repo, skill), [record])
        records = matches[0]["change_records"]
        require(all(r == change for r in records if r["id"] == change["id"]), "conflicting change record binding")
        if change not in records:
            records.append(change)
        save_index(repo, skill, index)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    refresh = sub.add_parser("refresh", help="regenerate the reader page from the current package and source index")
    refresh.add_argument("--repo", type=Path, required=True)
    refresh.add_argument("--skill", choices=SOURCE_DIRS, required=True)
    bind = sub.add_parser("bind-change", help="attach an existing change record to a confirmed edition")
    bind.add_argument("--repo", type=Path, required=True)
    bind.add_argument("--skill", choices=SOURCE_DIRS, required=True)
    for name in ("topic", "version", "record"):
        bind.add_argument("--" + name, required=True)
    cmd = sub.add_parser("confirm")
    cmd.add_argument("--repo", type=Path, required=True)
    cmd.add_argument("--packet", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "refresh":
            with index_lock(args.repo, args.skill):
                save_index(args.repo, args.skill, load_index(args.repo, args.skill))
            skills = [args.skill]
        elif args.action == "bind-change":
            bind_change(args.repo, args.skill, args.topic, args.version, args.record)
            skills = [args.skill]
        else:
            skills = confirm(args.repo, json.loads(args.packet.read_text(encoding="utf-8-sig")), args.packet.resolve().parent)
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        # Paths, quotes and bodies may be private. Do not echo OS filenames.
        print(str(exc) if isinstance(exc, (ValueError, KeyError)) else type(exc).__name__, file=sys.stderr)
        return 1
    print(json.dumps({"indexed": skills}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
