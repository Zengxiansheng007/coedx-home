"""Build or update an isolated workspace for the original $grill-with-docs command."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile

import yaml

if __package__ in (None, "") and __name__ == "__main__":
    from local_paths import unredirected
else:
    from tools.local_paths import unredirected

REPO = "https://github.com/mattpocock/skills.git"
PACKAGES = ("engineering/grill-with-docs", "engineering/domain-modeling", "productivity/grilling")
NAMES = tuple(PurePosixPath(p).name for p in PACKAGES)
ENTRY = "grill-with-docs/SKILL.md"
TARGET = "../../skill-extensions/grill-with-docs-coverage/extension.md"
CALL = 'Call the Skill tool twice, for "grilling" and "domain-modeling".'
BLOCK = r"<!-- grill-coverage:integration:start -->.*?<!-- grill-coverage:integration:end -->"
RECEIPT = ".grill-upgrade.json"


def need(value, problem):
    if not value:
        raise ValueError(problem)


def git(*args):
    return subprocess.run(["git", *map(str, args)], check=True, stdout=subprocess.PIPE).stdout


def official(revision, cache):
    """Resolve a commit, never HEAD or a similarly named local branch."""
    need(re.fullmatch("[0-9a-f]{40}", revision), "source: supply the full official commit SHA")
    with tempfile.TemporaryDirectory() as tmp:
        if cache is None:
            cache = Path(tmp) / "objects"
            git("init", "-q", "--bare", cache)
            git("-C", cache, "fetch", "--quiet", "--no-tags", "--depth=1", REPO, revision)
        need(git("-C", cache, "rev-parse", revision + "^{commit}").decode().strip() == revision,
             "source: the cached object is not the requested commit")
        files = {}
        for package in PACKAGES:
            prefix = f"skills/{package}/"
            listing = git("-C", cache, "ls-tree", "-rz", revision, "--", prefix)
            for line in listing.split(b"\0"):
                if not line:
                    continue
                meta, rawpath = line.decode().split("\t", 1)
                mode, kind, oid = meta.split()
                rel = rawpath.removeprefix(prefix)
                need(rawpath.startswith(prefix) and mode in ("100644", "100755") and kind == "blob"
                     and not re.search(r"[:\\]", rel) and ".." not in PurePosixPath(rel).parts,
                     f"source: unsupported tree entry {rawpath}")
                key = package.split("/")[1] + "/" + rel
                files[key] = git("-C", cache, "cat-file", "blob", oid)
        return files


def snapshot(folder):
    data = {}
    for p in folder.rglob("*"):
        need(p.resolve() == p.absolute(), f"isolation: redirected file {p.name}")
        if p.is_file():
            data[p.relative_to(folder).as_posix()] = p.read_bytes()
    return data


def hashes(files):
    return {k: hashlib.sha256(v).hexdigest() for k, v in sorted(files.items())}


def write(folder, files):
    for name, value in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value)


def validate_helper(files, name):
    path = name + "/SKILL.md"
    try:
        text = files[path].decode("utf-8-sig").replace("\r\n", "\n")
        match = re.fullmatch(r"---\n(.*?)\n---[ \t]*\n(.*)", text, re.S)
        need(match, f"dependency: malformed frontmatter in {path}")
        meta = yaml.safe_load(match[1])
        need(isinstance(meta, dict) and meta.get("name") == name and isinstance(meta.get("description"), str)
             and meta["description"].strip(), f"dependency: invalid skill identity or description in {path}")
        body = re.sub(r"<!--.*?(?:-->|$)", "", match[2], flags=re.S)
        need(re.search(r"\w", body), f"dependency: no instructions in {path}")
    except (UnicodeError, yaml.YAMLError) as exc:
        raise ValueError(f"dependency: unreadable skill entry {path}") from exc


def candidate(files, ext):
    for package in PACKAGES:
        name = package.split("/")[1] + "/SKILL.md"
        need(name in files, f"dependency: missing {name}; retain the previous workspace")
    for helper in ("grilling", "domain-modeling"):
        validate_helper(files, helper)
    for name in ("extension.md", "record.md", "skill-prd.md", "reintegrate.md"):
        need((ext / name).is_file(), f"extension: missing {name}; restore the sidecar and retry")
    for name in ("extension.md", "record.md", "skill-prd.md"):
        doc = (ext / name).read_text(encoding="utf-8")
        for linked in re.findall(r"\]\(([^\s()/#:]+\.(?:md|py|json))\)", doc):
            need((ext / linked).is_file(), f"extension: {name} cannot open {linked}; restore the sidecar and retry")
    text = files[ENTRY].decode("utf-8")
    match = re.fullmatch(r"(---\r?\n.*?\r?\n---\r?\n(?:\r?\n)?)(.*)", text, re.S)
    need(match, "entry: malformed frontmatter; retain the previous workspace")
    head, body = match.groups()
    link = "](" + TARGET + ")"
    # Do not inject a second route when a helper gains an extension or other loader.
    for name in ("grilling/SKILL.md", "domain-modeling/SKILL.md"):
        need(b"skill-extensions" not in files[name], f"dependency: inspect new extension route in {name} before updating")
    blocks = re.findall(BLOCK, (ext / "reintegrate.md").read_text(encoding="utf-8"), re.S)
    need(len(blocks) == 1 and blocks[0].count(link) == blocks[0].count(TARGET) == 1,
         "extension: cannot recover the single documented integration block")
    # Reuse a recognized upstream route only when the *remaining* stages match.
    # Seeing one good link somewhere in a revised workflow does not validate it.
    normalized = body.replace("\r\n", "\n").strip()
    instruction = r"(?:Read|Load|Apply)\s+\[[^\]\n]+\]\(" + re.escape(TARGET) + r"\)\.?"
    route = re.escape(blocks[0]) + "|" + instruction
    if re.fullmatch(r"(?:" + route + r")\s+" + re.escape(CALL), normalized):
        return dict(files), "official-link"
    need(normalized == CALL, "interview stage: unreviewed upstream entry or duplicate route; retain previous version and review its stages")
    eol = "\r\n" if "\r\n" in head else "\n"
    update = dict(files)
    update[ENTRY] = (head + blocks[0].replace("\n", eol) + eol * 2 + body).encode()
    return update, "restore-existing-block"


def adopt(area, revision, source, extension):
    area = unredirected(area)
    existing = area.exists()
    home = area / ".agents"
    receipt = area / RECEIPT
    skills = home / "skills"
    sidecar = home / "skill-extensions/grill-with-docs-coverage"
    if existing:
        need(receipt.is_file() and all(p.resolve() == p for p in (receipt, home, skills, sidecar)), "isolation: use a new directory or an existing upgrade workspace")
        old = json.loads(receipt.read_text(encoding="utf-8"))
        installed_files = {}
        for name in NAMES:
            need((skills / name).resolve() == skills / name, f"isolation: redirected package {name}")
            installed_files.update({name + "/" + k: v for k, v in snapshot(skills / name).items()})
        need(old.get("schema") == 1 and hashes(installed_files) == old.get("installed_sha256"),
             "isolation: installed skills changed; preserve this workspace and use a fresh one")
    ext = sidecar if existing else extension
    installed, mode = candidate(source, ext)
    differences = sorted(k for k in source if source[k] != installed[k])
    result = {"schema": 1, "repository": REPO, "revision": revision,
              "entry": ".agents/skills/" + ENTRY, "route": mode, "package_differences": differences,
              "official_sha256": hashes(source), "installed_sha256": hashes(installed)}
    if existing and old == result:
        return {**result, "result": "unchanged"}
    area.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=area.parent) as tmp:
        stage = Path(tmp)
        next_area = stage / "next"
        next_skills = next_area / ".agents/skills"
        write(next_skills, installed)
        need(hashes(snapshot(next_skills)) == result["installed_sha256"], "staging: read-back mismatch")
        next_receipt = next_area / RECEIPT
        next_receipt.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if not existing:
            write(next_area / ".agents/skill-extensions/grill-with-docs-coverage", snapshot(ext))
            next_area.rename(area)
        else:
            replaced = []
            try:
                for name in NAMES:
                    (skills / name).rename(stage / name)
                    replaced.append(name)
                    (next_skills / name).rename(skills / name)
                os.replace(next_receipt, receipt)
            except OSError:
                for name in reversed(replaced):
                    if (skills / name).exists():
                        (skills / name).rename(next_skills / name)
                    (stage / name).rename(skills / name)
                raise
    return {**result, "result": "upgraded" if existing else "created"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True, help="full user-selected official commit SHA")
    parser.add_argument("--isolation", type=Path, required=True, help="new workspace or one previously created by this command")
    parser.add_argument("--extension", type=Path, default=Path(__file__).resolve().parents[1] / "skill-extensions/grill-with-docs-coverage", help="initial external rules; existing workspaces keep their own")
    parser.add_argument("--objects", type=Path, help="offline Git object cache of the official commit; verify the SHA with GitHub separately")
    args = parser.parse_args()
    try:
        result = adopt(args.isolation, args.revision, official(args.revision, args.objects), args.extension)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Upgrade interrupted: {exc}\n")


if __name__ == "__main__":
    main()
