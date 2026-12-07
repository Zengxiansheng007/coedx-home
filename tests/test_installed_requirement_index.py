"""Check the reader entry in each complete, standalone project installation."""
from pathlib import Path
import hashlib
import http.server
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import requirement_index as ri
import requirement_links as links


class InstalledIndex(unittest.TestCase):
    def test_standalone_packages_match_source_and_detect_changed_payload(self):
        for skill, source in ri.SOURCE_DIRS.items():
            dist = ROOT / ("skill-packages/test-case-authoring" if skill == "test-case-authoring" else source)
            with self.subTest(skill=skill), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / ".agents/skills" / skill
                shutil.copytree(dist, root)
                self.assertEqual([root], list(root.parent.iterdir()))
                self.assertIn("[需求索引](references/requirements-index.md)", (root/"SKILL.md").read_text("utf8"))
                page = (root/"references/requirements-index.md").read_text("utf8")
                ri.check_package(root, skill)
                self.assertIn(ri.package_revision(ROOT/source), page)
                self.assertIn("https://github.com/Zengxiansheng007/coedx-home/tree/main/" + source, page)
                with (root/"SKILL.md").open("a", encoding="utf8") as f:
                    f.write("\nChanged package\n")
                with self.assertRaisesRegex(ValueError, "stale"):
                    ri.check_package(root, skill)

    @unittest.skipUnless(sys.platform == "win32", "Windows short filename alias")
    def test_version_check_on_short_install_path(self):
        from ctypes import create_unicode_buffer, windll
        with tempfile.TemporaryDirectory() as tmp:
            skill = "test-case-authoring"
            installed = Path(tmp) / "Installed package with long name"
            shutil.copytree(ROOT/"skill-packages"/skill, installed)
            short = create_unicode_buffer(32768)
            self.assertGreater(windll.kernel32.GetShortPathNameW(str(installed), short, len(short)), 0)
            if Path(short.value) == installed.resolve():
                self.skipTest("8.3 aliases disabled on this volume")
            ri.check_package(Path(short.value), skill)

    def test_unavailable_old_pr_and_restricted_source_after_install(self):
        class Missing(http.server.BaseHTTPRequestHandler):
            def do_HEAD(self):
                self.send_error(404)
            def log_message(self, *args):
                pass
        server = http.server.HTTPServer(("127.0.0.1", 0), Missing)
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        url = "https://github.com/example/project/pull/5"
        def open_old_link(request, timeout):
            self.assertEqual(request.full_url, url)
            return urlopen(Request(f"http://127.0.0.1:{server.server_port}/missing", method=request.method), timeout=timeout)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)/"checkout"
            subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(Path(__file__).resolve().parents[1]),
                            str(repo)], check=True)
            for skill, folder in ri.SOURCE_DIRS.items():
                src = repo/folder
                shutil.copytree(ROOT/folder, src)
                original = b'<a id="one"></a> original-private-content'
                (repo/"original.md").write_bytes(original)
                (repo/"reply.md").write_text('<a id="reply"></a> Approved v1.', encoding="utf8")
                ri.confirm(repo, {
                    "event":"document_version_confirmed","topic_id":"example","version":"v1",
                    "human_path":"original.md","source":{"id":"public-archive-id","visibility":"restricted",
                        "url":"file:///private/undisclosable","credential":"private-value-sentinel"},
                    "confirmation":{"stage":"document_review","version":"v1","anchor":"reply",
                        "evidence_path":"reply.md","quote":"Approved v1.","sha256":hashlib.sha256(original).hexdigest()},
                    "skills":{skill:{"clauses":{"REQ-001":"one"}}}}, repo)
                idx = ri.load_index(repo, skill)
                row = {"kind":"pull","repository":"example/project","service":"github","id":1,"number":5,
                       "url":url,"title":"Example draft","state":"draft","clauses":["REQ-001"]}
                idx["versions"][-1]["deliveries"].append(row)
                ri.save_index(repo, skill, idx)
                self.assertEqual(links.check_link(repo, skill, url, opener=open_old_link), "unverified")
                installed = Path(tmp)/skill/".agents/skills"/skill
                shutil.copytree(src, installed)
                ri.check_package(installed, skill)
                refs = installed/"references"
                page = (refs/"requirements-index.md").read_text("utf8")
                for token in ["需求状态　已确认", "草稿", "合并　尚无", "发布　尚无", "安装　尚无", "未核实", url, "public-archive-id", "申请查阅"]:
                    self.assertIn(token, page)
                for file in installed.rglob("*"):
                    if file.is_file():
                        data = file.read_bytes()
                        for marker in [b"original-private-content", b"file:///private/undisclosable", b"private-value-sentinel",
                                       str(repo).encode("utf8")]:
                            self.assertNotIn(marker, data, file.name)
                self.assertFalse((installed/"original.md").exists())
                stored = json.loads((refs/"requirements-index.json").read_text("utf8"))
                self.assertEqual(row, stored["versions"][-1]["deliveries"][0])
                item = stored["versions"][-1]
                item["deliveries"][0]["state"] = "merged"
                item["milestones"] = [{"stage":"release","id":"edition-release",
                                       "url":"https://github.com/example/project/releases/tag/1.0"}]
                ri.save_index(repo, skill, stored)
                updated = (src/"references/requirements-index.md").read_text("utf8")
                self.assertIn("合并　example/project#5", updated)
                self.assertIn("发布　[edition-release]", updated)
                self.assertIn("安装　尚无", updated)
                self.assertIn("草稿", (refs/"requirements-index.md").read_text("utf8"))
