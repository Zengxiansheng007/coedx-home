#!/usr/bin/env python3
"""Generate and validate one fixed-format object. Does not publish or install."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys


class Invalid(ValueError):
    """A completed check found a content error."""


class Unavailable(Exception):
    """The rules or a required tool could not be used."""


def unique(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError(f"duplicate key {key!r}")
        values[key] = value
    return values


def parse_json(data):
    def reject(value):
        raise ValueError(f"invalid number {value}")
    return json.loads(data, object_pairs_hook=unique, parse_constant=reject)


def read_rules(path):
    raw = path.read_bytes()
    try:
        spec = parse_json(raw.decode("utf-8-sig"))
        if not isinstance(spec, dict) or set(spec) - {"format", "fields", "marker", "allow_extra", "ordered", "providers"}:
            raise ValueError("unknown contract option")
        if spec.get("format") not in ("markdown", "json", "chat"):
            raise ValueError("unsupported format")
        if not isinstance(spec.get("fields"), list) or not spec["fields"]:
            raise ValueError("fields must be a nonempty list")
        for key in ("ordered", "allow_extra"):
            if key in spec and type(spec[key]) is not bool:
                raise ValueError(f"{key} must be boolean")
        marker = spec.setdefault("marker", "{{TODO}}")
        if not isinstance(marker, str) or not marker.strip() or marker.strip() != marker or len(marker.splitlines()) != 1:
            raise ValueError("invalid marker")
        providers = spec.get("providers", {})
        if not isinstance(providers, dict) or set(providers) - {"generator", "validator"}:
            raise ValueError("unknown provider")
        for value in providers.values():
            if not isinstance(value, str) or len(value) != 64:
                raise ValueError("expected provider digest")
        fields = {}
        for item in spec["fields"]:
            field = {"name": item} if isinstance(item, str) else item
            if not isinstance(field, dict) or set(field) - {"name", "required", "type"}:
                raise ValueError("unknown field option")
            name = field.get("name")
            if not isinstance(name, str) or not name or name.strip() != name or len(name.splitlines()) != 1:
                raise ValueError("invalid field name")
            if name in fields or type(field.get("required", True)) is not bool:
                raise ValueError(f"duplicate field or invalid required flag {name!r}")
            if not isinstance(field.get("type", "string"), str) or field.get("type", "string") not in TYPES:
                raise ValueError(f"{name}: unsupported type")
            if spec["format"] != "json" and "type" in field:
                raise ValueError("types apply to JSON only")
            if spec["format"] == "chat" and ("*" in name or spec.get("allow_extra")):
                raise ValueError("chat requires named columns without asterisks")
            fields[name] = field
        spec["fields"] = fields
        return spec, raw
    except ValueError as exc:
        raise Unavailable(f"contract {path}: {exc}") from exc


def template(spec):
    names = [k for k, field in spec["fields"].items() if field.get("required", True)]
    marker = spec["marker"]
    if spec["format"] == "chat":
        return "".join(f"**{key}**　{marker}\n" for key in names)
    if spec["format"] == "json":
        return json.dumps(dict.fromkeys(names, marker), ensure_ascii=False, indent=2) + "\n"
    return "\n\n".join(f"## {key}\n\n{marker}" for key in names) + "\n"


def without_comments(blocks, lines):
    # Limit comment handling to HTML recognized by CommonMark. Preserve line
    # offsets and leave fenced, indented and inline code examples visible.
    def comment(part):
        return part.type == "html_inline" and part.content.startswith("<!--")

    body = lines.copy()
    for block in blocks:
        if block.type == "html_block" and block.content.lstrip().startswith("<!--"):
            visible = re.sub(r"<!--.*?(?:-->|\Z)", "", block.content, flags=re.S)
        elif block.type == "inline" and any(map(comment, block.children)):
            visible = "".join(part.content for part in block.children if not comment(part))
        else:
            continue
        start, end = block.map
        body[start:end] = [visible] + [""] * (end - start - 1)
    return body


def markdown_fields(text, *, draft=False):
    # Use real block boundaries. Fenced examples and quoted headings are content.
    try:
        from markdown_it import MarkdownIt
    except ImportError as exc:
        raise Unavailable("Markdown checks need markdown-it-py") from exc
    blocks = MarkdownIt("commonmark").parse(text)
    headers = [b for b in blocks if b.type == "heading_open" and b.level == 0]
    lines = text.split("\n")
    body = lines if draft or "<!--" not in text else without_comments(blocks, lines)
    values = {}
    for i, h in enumerate(headers):
        start, end = h.map
        line = lines[start]
        if h.tag != "h2" or not line.startswith("## "):
            raise Invalid(f"line {start+1}: expected a level-two ATX heading")
        key = line[3:]
        if key in values:
            raise Invalid(f"{key}: duplicate heading")
        stop = headers[i+1].map[0] if i+1 < len(headers) else len(lines)
        values[key] = "\n".join(body[end:stop]).strip()
    if any(s.strip() for s in lines[:headers[0].map[0] if headers else len(lines)]):
        raise Invalid("content outside report sections")
    return values


TYPES = {"string": (str,), "integer": (int,), "number": (int, float),
         "boolean": (bool,), "object": (dict,), "array": (list,), "null": (type(None),)}


def json_fields(text):
    try:
        value = parse_json(text)
    except ValueError as exc:
        raise Invalid(f"invalid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise Invalid("expected a JSON object")
    return value


def chat_fields(text):
    values = {}
    for number, line in enumerate(text.splitlines(), 1):
        match = re.fullmatch(r"\*\*([^*]+)\*\*　(.*)", line)
        if not match:
            raise Invalid(f"line {number}: expected one labelled column")
        name, value = match.groups()
        if name in values:
            raise Invalid(f"{name}: duplicate column")
        values[name] = value
    return values


def validate(spec, text, draft=False):
    fields = spec["fields"]
    if spec["format"] == "markdown":
        values = markdown_fields(text, draft=draft)
    elif spec["format"] == "json":
        values = json_fields(text)
    else:
        values = chat_fields(text)
    for name, field in fields.items():
        if name not in values and field.get("required", True):
            raise Invalid(f"{name}: missing required field")
    for name, value in values.items():
        if name not in fields and not spec.get("allow_extra", False):
            raise Invalid(f"{name}: unexpected field")
        if draft:
            if value != spec["marker"]:
                raise Invalid(f"{name}: expected a fresh placeholder")
            continue
        if isinstance(value, str) and (not value.strip() or spec["marker"] in value):
            raise Invalid(f"{name}: empty or unfilled")
        if name in fields:
            expected_type = fields[name].get("type", "string")
            if type(value) not in TYPES[expected_type]:
                raise Invalid(f"{name}: expected {expected_type}")
    if spec.get("ordered", spec["format"] != "json"):
        expected = [k for k in fields if k in values]
        actual = [k for k in values if k in fields]
        for want, got in zip(expected, actual):
            if want != got:
                raise Invalid(f"{got}: expected {want} here")
    return values


def require_program(program, role, expected):
    # Only the caller can select executable code. A contract holds a digest, never a command.
    if not program or program.suffix != ".py" or not program.is_file():
        raise Unavailable(f"{role}: supply the reviewed Python program")
    if hashlib.sha256(program.read_bytes()).hexdigest() != expected:
        raise Unavailable(f"{role}: program changed, review compatibility again")


def provider(program, path, role, expected):
    require_program(program, role, expected)
    stream = subprocess.PIPE if role == "validator" else subprocess.DEVNULL
    try:
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", str(program.resolve()),
                                 str(path.absolute())], stdin=subprocess.DEVNULL,
                                stdout=stream, stderr=stream, timeout=15)
    except subprocess.TimeoutExpired as exc:
        raise Unavailable(f"{role}: timed out") from exc
    if result.returncode == 1 and role == "validator":
        # Keep the adapter's first diagnostic private to the CLI error stream.
        detail = result.stderr.strip() or result.stdout.strip()
        if detail:
            line = detail.decode("utf-8", errors="replace").splitlines()[0]
            reason = "".join(c if c.isprintable() else " " for c in line[:512])
            raise Invalid(f"validator: {reason}")
        raise Invalid("validator rejected the artifact without a diagnostic")
    if result.returncode:
        raise Unavailable(f"{role}: exit {result.returncode}")


def version(args, rules, data, source):
    # Names and bytes distinguish different deliveries with identical text.
    digest = hashlib.sha256()
    for item in (str(args.contract.resolve()).encode(), rules, str(args.file.resolve()).encode(),
                 data, str(args.source.resolve()).encode() if args.source else b"", source,
                 Path(__file__).read_bytes()):
        digest.update(len(item).to_bytes(8, "big"))
        digest.update(item)
    return digest.hexdigest()


def run(args):
    spec, rules = read_rules(args.contract)
    providers = spec.get("providers", {})
    if (args.action == "show" or args.source) and spec["format"] != "chat":
        raise Unavailable("show and --source require a chat contract")
    if args.missing:
        if args.missing not in spec["fields"]:
            raise Unavailable("unknown missing field")
        raise Unavailable(f"{args.missing}: missing information, keep draft and resume")
    if args.action == "init":
        if "generator" in providers:
            if args.file.exists() or args.file.is_symlink():
                raise Unavailable("draft already exists")
            provider(args.generator, args.file, "generator", providers["generator"])
            validate(spec, args.file.read_text(encoding="utf-8-sig"), draft=True)
        else:
            draft = template(spec)
            validate(spec, draft, draft=True)
            with args.file.open("xb") as output:
                output.write(draft.encode())
        print(f"DRAFT {args.file}")
        return
    data = args.file.read_bytes()
    source = args.source.read_bytes() if args.source else b""
    digest = version(args, rules, data, source)
    if args.action == "compare":
        if not args.stamp:
            raise Unavailable("supply a previous successful check with --stamp")
        if "validator" in providers:
            require_program(args.validator, "validator", providers["validator"])
        if args.stamp != digest:
            raise Invalid("STALE: validate the current object")
        print(f"UNCHANGED {args.file}")
        return
    try:
        text = data.decode("utf-8-sig").replace("\r\n", "\n")
        values = validate(spec, text)
        if args.source:
            original = json_fields(source.decode("utf-8-sig"))
            for name in dict.fromkeys([*original, *values]):
                if name not in original or name not in values or original[name] != values[name]:
                    raise Invalid(f"{name}: reply differs from working data")
    except UnicodeError as exc:
        raise Invalid("expected UTF-8") from exc
    if "validator" in providers:
        provider(args.validator, args.file, "validator", providers["validator"])
    if (args.file.read_bytes() != data or args.contract.read_bytes() != rules
            or (args.source and args.source.read_bytes() != source)):
        raise Unavailable("input changed during validation")
    if args.action == "show":
        print(f"VALID {digest} {args.file}", file=sys.stderr)
        sys.stdout.buffer.write(text.encode("utf8"))
    else:
        print(f"VALID {digest} {args.file}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "check", "show", "compare"))
    parser.add_argument("contract", type=Path)
    parser.add_argument("file", type=Path)
    parser.add_argument("--stamp")
    parser.add_argument("--missing", metavar="FIELD")
    parser.add_argument("--source", type=Path)
    parser.add_argument("--generator", type=Path)
    parser.add_argument("--validator", type=Path)
    args = parser.parse_args()
    try:
        run(args)
    except Invalid as exc:
        print(f"INVALID {args.file}: {exc}", file=sys.stderr)
        return 1
    except (OSError, Unavailable, RecursionError, UnicodeError) as exc:
        print(f"INCOMPLETE {args.action} {args.file}: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
