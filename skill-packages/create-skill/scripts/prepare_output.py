#!/usr/bin/env python3
"""Prepare a portable fixed output workflow in a draft Skill."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path
import re
import sys

from fixed_output import Invalid, Unavailable, provider, read_rules, template, validate


def qualify(args, root, spec, raw):
    """Exercise explicitly selected, already reviewed adapters with disposable inputs."""
    if spec.get("providers"):
        raise Unavailable("select adapters explicitly when preparing a Skill")
    hashes, switches = {}, {}
    with tempfile.TemporaryDirectory(prefix="output-probe-") as temp:
        for role in ("generator", "validator"):
            program = getattr(args, role)
            if not program:
                continue
            if (program.resolve().parent != root / "scripts"
                    or not re.fullmatch(r"[A-Za-z0-9_-]+\.py", program.name)
                    or program.is_symlink()):
                raise Unavailable(f"{role}: use a reviewed local script in the Skill")
            digest = hashlib.sha256(program.read_bytes()).hexdigest()
            if role == "generator":
                sample = Path(temp) / args.contract.stem
                provider(program, sample, role, digest)
                validate(spec, sample.read_text(encoding="utf-8-sig"), draft=True)
            else:
                if not (args.good and args.bad):
                    raise Unavailable("validator requires --good and --bad examples")
                for source, expected in ((args.good, True), (args.bad, False)):
                    sample = Path(temp) / ("positive" if expected else "negative")
                    data = source.read_bytes()
                    sample.write_bytes(data)
                    try:
                        validate(spec, data.decode("utf-8-sig"))
                        valid = True
                    except Invalid:
                        valid = False
                    if valid != expected:
                        raise Unavailable(f"{source.name}: example disagrees with contract")
                    try:
                        provider(program, sample, role, digest)
                        valid = True
                    except Invalid:
                        valid = False
                    if valid != expected or sample.read_bytes() != data:
                        raise Unavailable("incompatible validator")
            hashes[role] = digest
            switches[role] = f" --{role} scripts/{program.name}"
    if hashes:
        rules = json.loads(raw.decode("utf-8-sig"))
        rules["providers"] = hashes
        raw = (json.dumps(rules, ensure_ascii=False, indent=2) + "\n").encode()
    return raw, switches


def prepare(args):
    spec, raw = read_rules(args.contract)
    name = args.contract.stem
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise Unavailable("use a lowercase hyphenated contract basename")
    root = args.skill.resolve(strict=True)
    brief = root / "SKILL.md"
    reader = root / "scripts/fixed_output.py"
    config = root / f"assets/{name}.json"
    for target in (brief, reader, config):
        if target.resolve() != target or target.is_symlink():
            raise Unavailable("linked paths are not supported")
    old = brief.read_text(encoding="utf8")
    program = Path(__file__).with_name("fixed_output.py").read_bytes()
    if reader.exists() and reader.read_bytes() != program:
        raise Unavailable("existing fixed_output.py differs, review before reuse")
    if config.exists() or f"## Fixed output · {name}\n" in old:
        raise Unavailable("output already defined, preserve the current Skill")
    validate(spec, template(spec), draft=True)
    raw, switches = qualify(args, root, spec, raw)
    init = f"python -X utf8 scripts/fixed_output.py init assets/{name}.json <draft>"
    action = "show" if spec["format"] == "chat" else "check"
    check = f"python -X utf8 scripts/fixed_output.py {action} assets/{name}.json <draft>"
    init += switches.get("generator", "")
    check += switches.get("validator", "")
    instructions = f"""
## Fixed output · {name}

Use this procedure for the agreed {name} output. Resolve commands from the Skill root.
Requires Python 3.11+ and markdown-it-py for Markdown.

1. Choose a fresh authorized absolute draft path. Run `{init}` before filling it.
2. Fill only the allowed positions with supported facts. Preserve the structure.
3. Run `{check}` on the actual final file. Deliver only that checked version on exit 0.
4. On exit 1 fix the indicated field. On exit 2 or missing information, report the
   blocked step and required input. Preserve the draft, resume without initialization,
   then recheck before delivery. Format checks do not establish business truth.
5. Keep each successful VALID stamp separately. Recheck changed files and blocks.
   To check freshness, use the same arguments with action compare and append
   `--stamp <digest>`. A stale or unknown result requires revalidation.
"""
    if action == "show":
        instructions += """
For a reply, keep only the agreed business block in the draft. If transformed
from a JSON working copy, append `--source <working-copy>` to show. Paste the
checked output verbatim. Keep additional comments and links outside the block.
"""
    reader.parent.mkdir(exist_ok=True)
    config.parent.mkdir(exist_ok=True)
    if not reader.exists():
        with reader.open("xb") as handle:
            handle.write(program)
    with config.open("xb") as handle:
        handle.write(raw)
    with brief.open("a", encoding="utf8", newline="\n") as handle:
        handle.write(instructions)
    print(f"PREPARED {name} ({spec['format']})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    parser.add_argument("skill", type=Path)
    for flag in ("generator", "validator", "good", "bad"):
        parser.add_argument("--" + flag, type=Path)
    args = parser.parse_args()
    try:
        prepare(args)
    except (Unavailable, OSError, ValueError) as exc:
        print(f"INCOMPLETE prepare: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
