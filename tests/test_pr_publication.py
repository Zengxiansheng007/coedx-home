"""Run the PR publisher's local handoff against two isolated source indexes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.requirement_index import SOURCE_DIRS


class PullRequests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.local = Path(tmp.name)
        self.src = self.local / "source"
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(Path(__file__).resolve().parents[1]),
                        str(self.src)], check=True)
        self.binding = dict(topic_id="trial", version="v1", skills={}, repository="sample/project", kind="pull", number=17)
        self.journal = self.local / "first.json"
        self.pr = dict(id=1234, number=17, html_url="https://github.com/sample/project/pull/17",
                       title="Draft change", draft=True, state="open", merged=False, merged_at=None)
        for skill, path in SOURCE_DIRS.items():
            folder = self.src / path
            (folder / "references").mkdir(parents=True)
            (folder / "SKILL.md").write_text("[需求索引](references/requirements-index.md)", encoding="utf8")
            self.binding["skills"][skill] = ["AC-001"]
            row = dict(topic_id="trial", version="v1", clauses=[dict(id="AC-001", status="active", anchor="ac1")],
                       source=dict(id="confirmed-source", sha256="a"*64, visibility="restricted"),
                       change_records=[], deliveries=[])
            self.index(skill, "json").write_text(json.dumps(dict(schema_version=1, skill=skill, versions=[row])), encoding="utf8")

    def index(self, skill, ext):
        return self.src / SOURCE_DIRS[skill] / "references" / ("requirements-index." + ext)

    def invoke(self, mode, payload=None, ok=True):
        binding = self.local / "bind.json"
        binding.write_text(json.dumps(self.binding), encoding="utf8")
        args = ["--repo", str(self.src), "--journal", str(self.journal), "--binding", str(binding), mode]
        out = subprocess.run([sys.executable, "-B", "-m", "tools.pr_publication", *args],
                             input=json.dumps(payload), capture_output=True, encoding="utf8",
                             cwd=Path(__file__).resolve().parents[1])
        self.assertEqual(out.returncode == 0, ok, out.stderr)
        return json.loads(out.stdout) if ok else None

    def test_draft_create_updates_both_readers_then_verified_merge_updates_same_link(self):
        self.assertEqual(self.invoke("--created", self.pr)["status"], "complete")
        created = dict(self.pr)
        for skill in SOURCE_DIRS:
            self.assertIn("draft", self.index(skill, "md").read_text(encoding="utf8"))
        self.pr.update(draft=False, state="closed", merged=True, merged_at="2026-12-05T00:01:00Z")
        self.assertEqual(self.invoke("--readback", self.pr)["object"]["state"], "merged")
        self.assertEqual(self.invoke("--created", created)["object"]["state"], "merged")
        for skill in SOURCE_DIRS:
            page = self.index(skill, "md").read_text(encoding="utf8")
            self.assertEqual(page.count(self.pr["html_url"]), 1)
            self.assertIn("merged", page)
            self.assertIn("已确认", page)

    def test_multiple_prs_for_edition_and_same_number_other_repository(self):
        spec_url = "https://github.com/sample/project/issues/8"
        for skill in SOURCE_DIRS:
            path = self.index(skill, "json")
            index = json.loads(path.read_text(encoding="utf8"))
            index["versions"][0]["deliveries"].append(
                dict(service="github", repository="sample/project", kind="issue", number=8, id=109,
                     url=spec_url, title="One published spec", state="open", clauses=["AC-001"]))
            path.write_text(json.dumps(index), encoding="utf8")
        urls = []
        for journal, repo, number, oid in (("a", "sample/project", 17, 100), ("b", "sample/project", 18, 101),
                                          ("c", "another/project", 17, 102)):
            self.journal = self.local / (journal + ".json")
            self.binding.update(repository=repo, number=number)
            url = f"https://github.com/{repo}/pull/{number}"
            self.invoke("--readback", dict(self.pr, html_url=url, number=number, id=oid))
            urls.append(url)
        for skill in SOURCE_DIRS:
            page = self.index(skill, "md").read_text(encoding="utf8")
            self.assertEqual(page.count(spec_url), 1)
            for url in urls:
                self.assertEqual(page.count(url), 1)

    def test_body_branch_and_missing_or_conflicting_identity_do_not_add_pr(self):
        self.invoke("--body", ok=False)
        self.invoke("--branch", ok=False)
        self.assertFalse(self.journal.exists())
        self.assertEqual(self.invoke("--readback-unavailable")["status"], "unverified")
        missing_id = dict(self.pr)
        del missing_id["id"]
        for payload in (dict(self.pr, html_url=self.pr["html_url"].replace("/sample/", "/other/")),
                        dict(self.pr, html_url=self.pr["html_url"].replace("/pull/", "/issues/")),
                        dict(self.pr, number=18), dict(self.pr, draft="false"), dict(self.pr, merged=True),
                        dict(self.pr, state="closed", merged=False, merged_at="2026-12-01T00:00:00Z"), missing_id):
            self.invoke("--readback", payload, ok=False)
        self.assertIsNone(json.loads(self.journal.read_text(encoding="utf8"))["object"])
        self.assertEqual(self.invoke("--readback", dict(self.pr, body="not-for-distribution"))["status"], "complete")
        self.assertNotIn("not-for-distribution", self.journal.read_text(encoding="utf8"))
        self.invoke("--readback", dict(self.pr, id=999), ok=False)

    def test_second_source_failure_retries_only_pending_and_never_updates_install(self):
        from shutil import copytree
        first, second = SOURCE_DIRS
        install = self.local / "installed"
        copytree(self.src / SOURCE_DIRS[second], install)
        before = {p.relative_to(install):p.read_bytes() for p in install.rglob("*") if p.is_file()}
        self.index(second, "md").mkdir()
        self.assertEqual(self.invoke("--created", self.pr)["targets"], {first:"indexed", second:"pending"})
        stamp = self.index(first, "md").stat().st_mtime_ns
        self.index(second, "md").rmdir()
        self.assertEqual(self.invoke("--resume")["status"], "complete")
        self.assertEqual(self.index(first, "md").stat().st_mtime_ns, stamp)
        for skill in SOURCE_DIRS:
            self.assertEqual(self.index(skill, "md").read_text(encoding="utf8").count(self.pr["html_url"]), 1)
        self.assertEqual(before, {p.relative_to(install):p.read_bytes() for p in install.rglob("*") if p.is_file()})

    def test_unavailable_source_returns_verified_receipt_and_all_pending_targets(self):
        source = self.src
        self.src = self.local / "unavailable-checkout"
        result = self.invoke("--created", self.pr)
        self.assertFalse(self.src.exists())
        self.assertEqual(result["status"], "pending")
        self.assertEqual(result["targets"], dict.fromkeys(SOURCE_DIRS, "pending"))
        self.assertEqual(json.loads(self.journal.read_text(encoding="utf8"))["object"]["id"], 1234)
        self.assertFalse(any(source.rglob("requirements-index.md")))
