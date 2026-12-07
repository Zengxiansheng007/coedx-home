"""Public spec publication handoff and skill reader checks. All remote fixtures are simulated."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.requirement_index import SOURCE_DIRS
from tools.delivery_receipt import reconcile

ROOT = Path(__file__).resolve().parents[1]


class Publication(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.local = Path(tmp.name)
        self.repo = self.local / "source"
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(Path(__file__).resolve().parents[1]),
                        str(self.repo)], check=True)
        self.journal = self.local / "receipt.json"
        self.binding = {"topic_id": "trial", "version": "v1", "skills": {},
                        "repository": "example/product", "kind": "issue", "number": 9}
        self.seen = {"id": 111, "number": 9, "url": "https://github.com/example/product/issues/9",
                     "title": "[Spec] agreed result", "state": "open"}
        for skill, src in SOURCE_DIRS.items():
            folder = self.repo / src
            (folder / "references").mkdir(parents=True)
            (folder / "SKILL.md").write_text("[需求索引](references/requirements-index.md)", encoding="utf8")
            self.binding["skills"][skill] = ["AC-001"]
            version = {"topic_id": "trial", "version": "v1", "source": {"id": "confirmed", "visibility": "restricted",
                       "sha256": "f" * 64}, "clauses": [{"id": "AC-001", "status": "active", "anchor": "ac1"}],
                       "change_records": [], "deliveries": []}
            self.path(skill, "json").write_text(json.dumps({"schema_version": 1, "skill": skill, "versions": [version]}),
                                                encoding="utf8")

    def path(self, skill, ext):
        return self.repo / SOURCE_DIRS[skill] / "references" / ("requirements-index." + ext)

    def test_interrupted_second_reader_resumes_without_new_object(self):
        first, second = self.binding["skills"]
        blocked = self.path(second, "md")
        blocked.mkdir()  # Second source cannot replace its Markdown destination.
        result = reconcile(self.repo, self.journal, self.binding, self.seen)
        self.assertEqual(result["targets"], {first: "indexed", second: "pending"})
        self.assertEqual(json.loads(self.journal.read_text(encoding="utf8"))["object"]["id"], 111)
        before = self.path(first, "md").stat().st_mtime_ns
        blocked.rmdir()
        self.assertEqual(reconcile(self.repo, self.journal, self.binding)["status"], "complete")
        self.assertEqual(self.path(first, "md").stat().st_mtime_ns, before)
        for skill in self.binding["skills"]:
            page = self.path(skill, "md").read_text(encoding="utf8")
            self.assertIn(self.seen["url"], page)
            self.assertIn("agreed result", page)
            self.assertEqual(page.count(self.seen["url"]), 1)
            self.assertIn("confirmed", page)

    def publish(self, args, ok=True):
        binding = self.local / "binding.json"
        binding.write_text(json.dumps(self.binding), encoding="utf8")
        result = subprocess.run([sys.executable, "-B", "-m", "tools.spec_publication", "--repo", str(self.repo),
                                 "--binding", str(binding), "--journal", str(self.journal), *args],
                                cwd=ROOT, capture_output=True, encoding="utf8")
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return json.loads(result.stdout) if ok else result

    def test_readback_after_unknown_result_is_bound_to_real_issue_identity(self):
        self.assertEqual(self.publish(["--readback-unavailable"])["status"], "unverified")
        src = self.local / "observed.json"
        raw = {"id": 111, "issue_number": 9, "url": self.seen["url"], "title": "Spec ](bad)[ X",
               "state": "open", "body": "private response must not survive"}
        for other in ({"url": self.seen["url"].replace("example/", "other/")}, {"pull_request": {}},
                      {"url": self.seen["url"].replace("/issues/", "/pull/")}, {"issue_number": 10}):
            src.write_text(json.dumps({"issue": dict(raw, **other)}), encoding="utf8")
            self.publish(["--readback", str(src)], ok=False)
            self.assertIsNone(json.loads(self.journal.read_text(encoding="utf8"))["object"])
        src.write_text(json.dumps({"issue": raw}), encoding="utf8")
        self.assertEqual(self.publish(["--readback", str(src)])["status"], "complete")
        self.assertNotIn("private response", self.journal.read_text(encoding="utf8"))
        for skill in self.binding["skills"]:
            page = self.path(skill, "md").read_text(encoding="utf8")
            self.assertIn(r"[Spec \](bad)\[ X](https://github.com/example/product/issues/9)", page)
            self.assertIn("example/product", page)

    def test_replayed_creation_preserves_newer_issue_title_and_closed_state(self):
        original = self.local / "created.json"
        original.write_text(json.dumps(self.seen), encoding="utf8")
        latest = self.local / "closed.json"
        latest.write_text(json.dumps(dict(self.seen, title="Verified later", state="closed")), encoding="utf8")
        self.publish(["--created", str(original)])
        self.publish(["--readback", str(latest)])
        replay = self.publish(["--created", str(original)])
        self.assertEqual((replay["object"]["title"], replay["object"]["state"]), ("Verified later", "closed"))
        for skill in self.binding["skills"]:
            self.assertIn("Verified later", self.path(skill, "md").read_text("utf8"))

    def test_no_source_permission_leaves_every_target_and_installed_copy_intact(self):
        from shutil import copytree
        install = self.local / "installed"
        skill = next(iter(SOURCE_DIRS))
        copytree(self.repo / SOURCE_DIRS[skill], install)
        before = {p.relative_to(install): p.read_bytes() for p in install.rglob("*") if p.is_file()}
        missing = self.local / "inaccessible-source"
        result = reconcile(missing, self.journal, self.binding, self.seen)
        self.assertEqual(set(result["targets"].values()), {"pending"})
        self.assertEqual(json.loads(self.journal.read_text(encoding="utf8"))["object"]["id"], 111)
        self.assertEqual(before, {p.relative_to(install): p.read_bytes() for p in install.rglob("*") if p.is_file()})
        self.assertFalse(missing.exists())

    @unittest.skipUnless(sys.platform == "win32", "Windows short filename alias")
    def test_short_private_directory_alias_can_store_receipt(self):
        from ctypes import create_unicode_buffer, windll
        parent = self.local / "Private receipt folder with spaces"
        parent.mkdir()
        short = create_unicode_buffer(32768)
        size = windll.kernel32.GetShortPathNameW(str(parent), short, len(short))
        self.assertGreater(size, 0)
        if Path(short.value) == parent.resolve():
            self.skipTest("8.3 aliases disabled on this volume")
        result = reconcile(self.repo, Path(short.value) / "out.json", self.binding, self.seen)
        self.assertEqual(result["status"], "complete")
        self.assertTrue((parent / "out.json").is_file())

    def test_redirected_private_directory_cannot_write_into_source(self):
        import os
        private = self.local / "redirect"
        if os.name == "nt":
            cmd = subprocess.run(["cmd", "/c", "mklink", "/J", str(private), str(self.repo)], capture_output=True)
            self.assertEqual(cmd.returncode, 0)
        else:
            private.symlink_to(self.repo, target_is_directory=True)
        try:
            with self.assertRaises(ValueError):
                reconcile(self.repo, private / "unexpected.json", self.binding, self.seen)
            self.assertFalse((self.repo / "unexpected.json").exists())
        finally:
            if os.name == "nt":
                private.rmdir()
            else:
                private.unlink()

    def test_overlapping_receipts_keep_both_same_number_different_repositories(self):
        from concurrent.futures import ThreadPoolExecutor
        binding2 = dict(self.binding, repository="other/product")
        obs2 = dict(self.seen, url=self.seen["url"].replace("/example/", "/other/"), id=222)
        jobs = [(self.journal, self.binding, self.seen), (self.local / "other.json", binding2, obs2)]
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda job: reconcile(self.repo, *job), jobs))
        for journal, binding, obj in jobs:
            self.assertEqual(reconcile(self.repo, journal, binding)["status"], "complete")
        for skill in self.binding["skills"]:
            page = self.path(skill, "md").read_text(encoding="utf8")
            self.assertEqual(page.count(self.seen["url"]), 1)
            self.assertEqual(page.count(obs2["url"]), 1)

    def test_journal_cannot_mark_a_different_source_checkout_as_complete(self):
        reconcile(self.repo, self.journal, self.binding, self.seen)
        with self.assertRaises(ValueError):
            reconcile(self.local / "another", self.journal, self.binding)
