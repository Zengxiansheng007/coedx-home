"""Maintain the reader index in a source checkout. Never contacts a remote service."""
import argparse
import html
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import quote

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


def _root(repo, skill):
    repo = Path(repo).resolve(strict=True)
    require((repo / ".git").exists() and skill in SOURCE_DIRS, "a supported source checkout is required")
    target = repo / SOURCE_DIRS[skill]
    require(target.resolve() == target and (target / "SKILL.md").is_file(), "missing or redirected source skill")
    refs = target / "references"
    require(refs.resolve() == refs and refs.is_dir(), "missing or redirected references")
    for ext in (".json", ".md"):
        doc = refs / (STEM + ext)
        require(doc.resolve() == doc, "redirected index")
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


def render_index(index):
    lines = ["# 需求索引", "", "本页由同目录 JSON 生成，随技能版本交付。需求确认与交付证据分别列示。", ""]
    if not index["versions"]:
        lines.append("尚无已登记的确认版本。")
    for item in index["versions"]:
        src = item["source"]
        lines += [f"## {item['topic_id']} · {item['version']}", "", "需求状态　已确认", ""]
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
        lines.extend([f"- {delivery_link(r)}　{r['state']}" for r in item["deliveries"]]
                     or ["尚无已登记的远端规格或 PR。"])
        lines.append("")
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
    markdown = render_index(index)
    _write(root / (STEM + ".json"), json.dumps(index, ensure_ascii=False, indent=2) + "\n")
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
            require(changes == existing["change_records"] or not changes, "conflicting change record binding")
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True).add_parser("confirm")
    cmd.add_argument("--repo", type=Path, required=True)
    cmd.add_argument("--packet", type=Path, required=True)
    args = parser.parse_args()
    try:
        skills = confirm(args.repo, json.loads(args.packet.read_text(encoding="utf-8-sig")), args.packet.resolve().parent)
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        # Paths, quotes and bodies may be private. Do not echo OS filenames.
        print(str(exc) if isinstance(exc, (ValueError, KeyError)) else type(exc).__name__, file=sys.stderr)
        return 1
    print(json.dumps({"indexed": skills}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
