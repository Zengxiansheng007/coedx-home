"""Exercise the confirmed-document handoff at the source checkout and reader entry."""
import hashlib
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
POINTS = "test-point-discovery"
CASES = "test-case-authoring"
DIRS = {POINTS: "skills/test-point-discovery", CASES: ".agents/skills/test-case-authoring"}


class Confirmation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.private = Path(temp.name)
        self.repo = self.private / "source"
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(Path(__file__).resolve().parents[1]),
                        str(self.repo)], check=True)
        for folder in DIRS.values():
            for rel in ("SKILL.md", "references/requirements-index.json", "references/requirements-index.md"):
                src = ROOT / folder / rel
                if src.is_file():
                    dst = self.repo / folder / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dst)
                    if rel.endswith(".json"):
                        skill = next(k for k, v in DIRS.items() if v == folder)
                        dst.write_text(json.dumps({"skill": skill, "versions": [], "schema_version": 1}), encoding="utf8")
        self.human = self.private / "private-original.md"
        self.reply = self.private / "private-interview.md"
        self.packet = {
            "event": "document_version_confirmed", "topic_id": "shared-topic", "version": "v1",
            "human_path": str(self.human), "source": {"id": "archive-edition-one", "visibility": "restricted"},
            "confirmation": {"stage": "document_review", "version": "v1", "evidence_path": str(self.reply),
                             "anchor": "answer-one", "quote": "I confirm document v1."},
            "skills": {POINTS: {"clauses": {"REQ-001":"req-001", "AC-001":"ac-001"}},
                       CASES: {"clauses": {"AC-001":"ac-001"}}}
        }
        self.edition("v1")

    def edition(self, version):
        self.human.write_text(f'# Fixed original {version}\n<a name="req-001"></a>\nPrivate rule\n<a id="ac-001"></a>\nPrivate check\n', encoding="utf8")
        self.reply.write_text(f'<a name="answer-one"></a>\n> I confirm document {version}.\n', encoding="utf8")
        self.packet["version"] = self.packet["confirmation"]["version"] = version
        self.packet["confirmation"]["quote"] = f"I confirm document {version}."
        self.packet["confirmation"]["sha256"] = hashlib.sha256(self.human.read_bytes()).hexdigest()

    def run_packet(self, ok=True):
        path = self.private / "handoff.json"
        path.write_text(json.dumps(self.packet), encoding="utf8")
        run = subprocess.run([sys.executable, str(ROOT / "tools/requirement_index.py"), "confirm",
                              "--repo", str(self.repo), "--packet", str(path)], capture_output=True, text=True, encoding="utf8")
        self.assertEqual(run.returncode == 0, ok, run.stdout + run.stderr)
        return run

    def reader(self, skill):
        folder = self.repo / DIRS[skill]
        self.assertIn("[需求索引](references/requirements-index.md)", (folder/"SKILL.md").read_text(encoding="utf8"))
        return (folder/"references/requirements-index.md").read_text(encoding="utf8")

    def test_shared_confirmed_edition_before_any_remote_delivery(self):
        self.run_packet()
        for skill in DIRS:
            page = self.reader(skill)
            self.assertIn("archive-edition-one", page)
            self.assertIn("AC-001", page)
            self.assertNotIn("private-original", page)
            self.assertNotIn("Private rule", page)
            self.assertIn("尚无", page)
        self.assertIn("REQ-001", self.reader(POINTS))
        self.assertNotIn("REQ-001", self.reader(CASES))
        self.assertFalse(any(self.repo.rglob("CR-*.md")))

    def test_concurrent_delivery_and_confirmation_both_survive_replay(self):
        from unittest.mock import patch
        from tools import requirement_index as ri
        from tools.delivery_receipt import reconcile
        self.run_packet()
        self.edition("v2")
        self.packet["source"]["id"] = "edition-two"
        journal = self.private / "delivery.json"
        binding = dict(topic_id="shared-topic", version="v1", repository="example/product", kind="issue",
                       number=2, skills={CASES:["AC-001"]})
        obj = dict(id=111, number=2, url="https://github.com/example/product/issues/2",
                   title="Concurrent publication", state="open")
        load = ri.load_index
        def publish_after_read(repo, skill):
            snapshot = load(repo, skill)
            if skill == CASES:
                reconcile(repo, journal, binding, obj)
            return snapshot
        with patch.object(ri, "load_index", publish_after_read):
            ri.confirm(self.repo, self.packet, self.private)
        self.assertEqual(reconcile(self.repo, journal, binding)["status"], "complete")
        for text in ("edition-two", "Concurrent publication"):
            self.assertIn(text, self.reader(CASES))

    def test_tracked_install_in_other_git_project_is_never_a_source(self):
        install = self.private / "consumer"
        subprocess.run(["git", "init", "-q", str(install)], check=True)
        shutil.copytree(self.repo / DIRS[CASES], install / DIRS[CASES])
        subprocess.run(["git", "-C", str(install), "add", "-f", DIRS[CASES]], check=True)
        subprocess.run(["git", "-C", str(install), "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "-c", "commit.gpgsign=false", "commit", "-qm", "project installation"], check=True)
        self.repo = install
        self.packet["skills"].pop(POINTS)
        before = self.reader(CASES)
        self.run_packet(False)
        self.assertEqual(self.reader(CASES), before)

    def test_later_change_record_binding_requires_a_real_record_and_is_idempotent(self):
        self.run_packet()
        rid = "CR-20261207-901"
        args = [sys.executable, str(ROOT/"tools/requirement_index.py"), "bind-change",
                "--repo", str(self.repo), "--skill", CASES, "--topic", "shared-topic", "--version", "v1",
                "--record", rid]
        def bind():
            return subprocess.run(args, capture_output=True)
        original = self.reader(CASES)
        self.assertNotEqual(bind().returncode, 0)
        self.assertEqual(self.reader(CASES), original)
        path = self.repo / DIRS[CASES] / "change-records/entries/2026/2026-12" / (rid+"-added.md")
        path.parent.mkdir(parents=True)
        path.write_text("Verified change after the confirmation.", encoding="utf8")
        self.assertEqual(bind().returncode, 0)
        after = self.reader(CASES)
        self.assertEqual(after.count(path.name), 1)
        self.assertEqual(bind().returncode, 0)
        self.run_packet()
        self.assertEqual(after, self.reader(CASES))
        self.assertNotIn(path.name, self.reader(POINTS))

    def test_incomplete_or_wrong_evidence_never_registers_even_first_skill(self):
        original = copy.deepcopy(self.packet)
        before = self.reader(POINTS)
        for field, changes in [("event", "summary_confirmed"), ("event", "draft"), ("skills", {}),
                               ("skills", {POINTS: original["skills"][POINTS], CASES: {"clauses":{"AC-001":"absent"}}}),
                               ("confirmation", dict(original["confirmation"], version="v2")),
                               ("confirmation", dict(original["confirmation"], sha256="0"*64)),
                               ("confirmation", dict(original["confirmation"], quote="An unobserved reply"))]:
            with self.subTest(field=field, value=changes):
                self.packet = dict(original, **{field:changes})
                self.run_packet(False)
                self.assertEqual(self.reader(POINTS), before)

    def test_old_acceptance_and_implementation_reason_survive_partial_replacement(self):
        cr = "CR-20260101-001"
        old = self.repo / DIRS[POINTS] / "change-records/entries/2026/2026-01" / (cr+"-existing.md")
        old.parent.mkdir(parents=True)
        old.write_text("Existing change, reason, implementation and check.", encoding="utf8")
        source = {"id":"fixed-old","visibility":"public",
                  "url":"https://github.com/example/product/blob/"+"a"*40+"/requirements/v1.md"}
        self.packet["source"] = source
        self.packet["skills"][POINTS]["change_records"] = [cr]
        self.run_packet()
        old_url = source["url"]+"#ac-001"
        self.edition("v2")
        self.packet["source"] = {"id":"edition-two","visibility":"restricted"}
        self.packet["skills"] = {POINTS:{"clauses":{"REQ-002":"req-001"},
            "replaces":[{"version":"v1","id":"REQ-001","with":"REQ-002"}]}}
        self.run_packet()
        after = self.reader(POINTS)
        self.assertIn(old_url, after)
        self.assertIn("REQ-001　已替代 → v2 / REQ-002", after)
        self.assertIn("AC-001　有效", after)
        self.assertIn("REQ-002　有效", after)
        self.assertIn(old.name, after)
        self.run_packet()
        self.assertEqual(self.reader(POINTS), after)
        self.assertNotIn("edition-two", self.reader(CASES))

    def test_replaying_an_old_confirmation_cannot_replace_a_later_edition(self):
        self.packet["skills"].pop(CASES)
        self.run_packet()
        self.edition("v2")
        self.packet["source"]["id"] = "edition-two"
        self.packet["skills"][POINTS]["replaces"] = [{"version":"v1","id":"REQ-001","with":"REQ-001"}]
        self.run_packet()
        self.edition("v1")
        self.packet["source"]["id"] = "archive-edition-one"
        self.packet["skills"][POINTS]["replaces"][0]["version"] = "v2"
        self.run_packet(False)
