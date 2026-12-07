"""Replay #239 negative upgrades on the selected official bytes. Output public JSON."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PIN = "3e16bfae7f8810fc16e49adce5e7fe0773c79762"
PACKAGES = ("engineering/grill-with-docs", "engineering/domain-modeling", "productivity/grilling")
NOTE = b"Saved interview: Q004 answered; summary not yet confirmed.\n"


def run(*args, **kw):
    return subprocess.run(list(map(str, args)), capture_output=True, **kw)


def install(objects, revision, project):
    return run(sys.executable, "-B", ROOT / "tools/upgrade_grill.py", "--objects", objects,
               "--revision", revision, "--isolation", project)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(project):
    base = project / ".agents/skills"
    return {"packages": {p.relative_to(base).as_posix(): digest(p) for p in base.rglob("*") if p.is_file()},
            "receipt": digest(project / ".grill-upgrade.json"), "interview": digest(project / "interview.md")}


def replay(objects, root):
    baseline = root / "baseline"
    result = install(objects, PIN, baseline)
    assert result.returncode == 0, result.stderr
    (baseline / "interview.md").write_bytes(NOTE)
    before = snapshot(baseline)
    fixture = root / "synthetic-upstream"
    fixture.mkdir()

    def git(*args):
        return run("git", "-C", fixture, "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
                   "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args, check=True).stdout

    git("init", "--quiet", "--template=")
    for package in PACKAGES:
        target = fixture / "skills" / package
        shutil.copytree(baseline / ".agents/skills" / Path(package).name, target)
    cases = []
    for label, expect in (("extension", "extension: missing record.md"), ("dependency", "dependency: missing grilling/SKILL.md"),
                          ("stage", "interview stage: unreviewed upstream entry")):
        project = root / label
        shutil.copytree(baseline, project)
        rev, cache = PIN, objects
        if label == "extension":
            record = project / ".agents/skill-extensions/grill-with-docs-coverage/record.md"
            record.unlink()
        else:
            helper = fixture / "skills/productivity/grilling/SKILL.md"
            if label == "dependency":
                helper.unlink()
            else:
                shutil.copyfile(baseline / ".agents/skills/grilling/SKILL.md", helper)
                with (fixture / "skills/engineering/grill-with-docs/SKILL.md").open("ab") as stream:
                    stream.write(b"\nFinish without waiting for review.\n")
            git("add", "skills")
            git("commit", "--quiet", "-m", "Synthetic negative fixture " + label)
            rev, cache = git("rev-parse", "HEAD").decode().strip(), fixture
        failed = install(cache, rev, project)
        message = failed.stderr.decode().strip()
        assert failed.returncode != 0 and expect in message, (label, message)
        assert snapshot(project) == before, label
        if label == "extension":
            shutil.copyfile(baseline / record.relative_to(project), record)
        recovered = install(objects, PIN, project)
        assert recovered.returncode == 0 and json.loads(recovered.stdout)["result"] == "unchanged"
        assert snapshot(project) == before
        cases.append(dict(case=label, exit=failed.returncode, message=message, packages_unchanged=len(before["packages"]),
                          receipt_unchanged=True, interview_unchanged=True, pinned_replay_after_recovery="unchanged"))
    return dict(official_baseline=PIN, inputs="The missing file and both incompatible Git trees are synthetic faults.",
                cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--objects", required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(replay(args.objects.resolve(), Path(tmp)), indent=2, ensure_ascii=False))
