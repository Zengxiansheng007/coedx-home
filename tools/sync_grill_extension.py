"""Build the runtime copies used by the repository entry and individually distributed skill."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skill-extensions/grill-with-docs-coverage"
ENTRIES = (ROOT / ".agents/skills/grill-with-docs", ROOT / "skill-packages/grill-with-docs")


def runtime_files():
    # Ship only referenced sibling resources, and their tracked change records, excluding local inputs.
    found, pending = set(), ["extension.md"]
    while pending:
        name = pending.pop()
        if name in found:
            continue
        found.add(name)
        path = SOURCE / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("missing or redirected runtime resource: " + name)
        if path.suffix == ".md":
            pending.extend(re.findall(r"\]\(([\w.-]+\.(?:md|py|json))\)", path.read_text("utf8")))
    found.update(p.relative_to(SOURCE).as_posix() for p in (SOURCE / "change-records").rglob("*.md"))
    return sorted(found)


def main():
    names = runtime_files()
    for entry in ENTRIES:
        target = entry / "references/coverage"
        target.mkdir(parents=True, exist_ok=True)
        for name in names:
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(SOURCE / name, target / name)
    print("Updated both package copies: " + ", ".join(names))


if __name__ == "__main__":
    main()
