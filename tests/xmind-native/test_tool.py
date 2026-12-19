import json
import os
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

CLI = (
    Path(__file__).resolve().parents[2]
    / ".agents/skills/xmind-native/scripts/xmind_native.py"
)
requires_engine = unittest.skipUnless(
    os.environ.get("XMIND_LITE_EXE") or os.environ.get("XMIND_LITE_SHA256"),
    "需要已核实的 xmind-cli-lite 构建",
)


class Native(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.src = self.folder / "源 文件.xmind"
        self.out = self.folder / "另存.xmind"

    def cli(self, *args, data=None, fail=False):
        p = subprocess.run(
            [sys.executable, "-B", CLI, *args],
            capture_output=True,
            encoding="utf-8",
            input=json.dumps(data, ensure_ascii=False),
        )
        self.assertEqual(p.returncode, 1 if fail else 0, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p.stderr if fail else p.stdout

    def fixture(self):
        tree = [
            {
                "id": "s",
                "title": "主图",
                "rootTopic": {
                    "id": "r",
                    "title": "根",
                    "branch": "folded",
                    "children": {
                        "attached": [
                            {
                                "id": "a",
                                "title": "同名",
                                "notes": {
                                    "plain": {"content": "另一行"},
                                    "realHTML": {"content": "<p>另一行</p>"},
                                },
                            },
                            {
                                "id": "b",
                                "title": "同名",
                                "markers": [{"markerId": "priority-1"}],
                            },
                            {"id": "c", "image": {"src": "xap:resources/a.png"}},
                        ],
                        "detached": [
                            {"id": "d", "title": "自由", "href": "https://example.org"}
                        ],
                    },
                },
                "relationships": [
                    {"id": "k", "title": "联系", "end1Id": "a", "end2Id": "d"}
                ],
            },
            {"id": "two", "title": "第二页", "rootTopic": {"id": "z", "title": "尾"}},
        ]
        with zipfile.ZipFile(self.src, "w") as z:
            z.writestr("content.json", json.dumps(tree))
            z.writestr("metadata.json", '{"dataStructureVersion":"3"}')
            z.writestr(
                "manifest.json",
                '{"file-entries":{"content.json":{},"metadata.json":{},"resources/a.png":{}}}',
            )
            z.writestr("resources/a.png", b"fixture")
            z.writestr("extra.bin", b"untouched")

    def test_missing_or_mismatched_engine(self):
        spec = [{"sheet": "行程", "root": {"title": "出发"}}]
        for path, diagnostic in [
            ("", "XMIND_LITE_EXE"),
            (sys.executable, "XMIND_LITE_SHA256"),
        ]:
            with patch.dict(
                os.environ, XMIND_LITE_EXE=path, XMIND_LITE_SHA256="0" * 64
            ):
                error = self.cli("create", "--out", self.out, data=spec, fail=True)
                self.assertIn(diagnostic, error)
                self.assertFalse(self.out.exists())

    @requires_engine
    def test_dry_run(self):
        self.fixture()
        before = self.src.read_bytes()
        report = self.cli(
            "edit", self.src, "--dry-run", data=[{"id": "a", "title": "新名字"}]
        )
        self.assertIn("新名字", report)
        self.assertEqual(before, self.src.read_bytes())
        self.assertEqual(list(self.folder.iterdir()), [self.src])

    def test_rich_endpoint(self):
        self.fixture()
        with zipfile.ZipFile(self.src) as z:
            doc = json.loads(z.read("content.json"))
        node = doc[0]["rootTopic"]["children"]["attached"][0]
        node.pop("title")
        node["attributedTitle"] = [{"text": "富"}, {"text": "文本"}]
        with zipfile.ZipFile(self.out, "w") as z:
            z.writestr("content.json", json.dumps(doc))
        self.assertIn("关系 富文本 → 自由 联系", self.cli("read", self.out))

    def test_read(self):
        self.fixture()
        txt = self.cli("read", self.src)
        self.assertEqual(txt.splitlines().count("  - 同名"), 2)
        for token in (
            "主图",
            "另一行",
            "priority-1",
            "resources/a.png",
            "自由",
            "https://example.org",
            "联系",
            "第二页",
            "尾",
        ):
            self.assertIn(token, txt)
        self.assertLess(txt.index("自由"), txt.index("第二页"))
        self.assertEqual(list(self.folder.iterdir()), [self.src])
        self.assertIn("[b]", self.cli("read", self.src, "--ids"))

    @requires_engine
    def test_copy(self):
        self.fixture()
        original = self.src.read_bytes()
        ops = [{"id": "b", "title": "  新\n名字  "}]
        self.cli("edit", self.src, "--out", self.out, data=ops)
        self.assertEqual(original, self.src.read_bytes())
        with zipfile.ZipFile(self.src) as a, zipfile.ZipFile(self.out) as b:
            expected = json.loads(a.read("content.json"))
            expected[0]["rootTopic"]["children"]["attached"][1]["title"] = ops[0][
                "title"
            ]
            self.assertEqual(json.loads(b.read("content.json")), expected)
            for name in set(a.namelist()) - {"content.json"}:
                self.assertEqual(a.read(name), b.read(name))
        after = self.out.read_bytes()
        self.cli("edit", self.src, "--out", self.out, data=ops, fail=True)
        self.assertEqual(after, self.out.read_bytes())

    def test_refuse(self):
        self.fixture()
        before = self.src.read_bytes()
        ops = [{"id": "b", "title": "ok"}]
        self.cli("edit", self.src, "--out", self.src, data=ops, fail=True)
        self.cli(
            "edit",
            self.src,
            "--out",
            self.out,
            data=ops + [{"id": "missing", "title": "x"}],
            fail=True,
        )
        self.assertFalse(self.out.exists())
        self.assertEqual(before, self.src.read_bytes())

    @requires_engine
    def test_new(self):
        spec = [
            {
                "sheet": "第一张",
                "root": {
                    "title": "路线图",
                    "children": [
                        {
                            "title": "  空白\n第二行  ",
                            "notes": "核对",
                            "labels": ["示例"],
                            "href": "https://example.org",
                        },
                        {"title": "完成"},
                    ],
                },
                "relationships": [{"from": [0], "to": [1], "title": "跟进"}],
            },
            {"sheet": "第二张", "root": {"title": "补充材料"}},
        ]
        self.cli("create", "--out", self.out, data=spec)
        with zipfile.ZipFile(self.out) as z:
            tree = json.loads(z.read("content.json"))
            kids = tree[0]["rootTopic"]["children"]["attached"]
            self.assertEqual(kids[0]["title"], "  空白\n第二行  ")
            self.assertEqual(tree[0]["relationships"][0]["end2Id"], kids[1]["id"])
        txt = self.cli("read", self.out)
        for s in (
            "第一张",
            "第二张",
            "核对",
            "标签 示例",
            "跟进",
            "https://example.org",
        ):
            self.assertIn(s, txt)
        self.assertIn("4 主题", self.cli("check", self.out))
        copy = self.folder / "改后.xmind"
        self.cli(
            "edit",
            self.out,
            "--out",
            copy,
            data=[{"id": kids[0]["id"], "title": "更新"}],
        )
        self.assertIn("更新", self.cli("read", copy))
        self.cli(
            "create",
            "--out",
            self.src,
            data=[{"sheet": "x", "root": {"title": "t", "typo": []}}],
            fail=True,
        )
        self.assertFalse(self.src.exists())

    def test_corrupt_and_legacy(self):
        self.src.write_bytes(b"broken")
        self.cli("check", self.src, fail=True)
        with zipfile.ZipFile(self.src, "w") as z:
            z.writestr("content.xml", "<map/>")
        self.assertIn("XML", self.cli("read", self.src, fail=True))

    def test_stale_and_rich(self):
        self.fixture()
        ops = [{"id": "a", "title": "new"}]
        self.cli(
            "edit",
            self.src,
            "--out",
            self.out,
            "--expect",
            "0" * 64,
            data=ops,
            fail=True,
        )
        with zipfile.ZipFile(self.src) as original:
            entries = {k: original.read(k) for k in original.namelist()}
        doc = json.loads(entries["content.json"])
        doc[0]["rootTopic"]["children"]["attached"][0]["attributedTitle"] = [
            {"text": "同名"}
        ]
        entries["content.json"] = json.dumps(doc)
        with zipfile.ZipFile(self.src, "w") as z:
            for name, raw in entries.items():
                z.writestr(name, raw)
        self.assertIn(
            "富文本", self.cli("edit", self.src, "--out", self.out, data=ops, fail=True)
        )
        self.assertFalse(self.out.exists())

    def test_relation_and_missing_asset(self):
        self.fixture()
        self.assertIn("关系 同名 → 自由 联系", self.cli("read", self.src))
        with zipfile.ZipFile(self.src) as src, zipfile.ZipFile(self.out, "w") as z:
            for k in src.namelist():
                if not k.endswith(".png"):
                    z.writestr(k, src.read(k))
        self.cli("check", self.out, fail=True)
        self.cli(
            "edit",
            self.out,
            "--out",
            self.folder / "bad.xmind",
            data=[{"id": "b", "title": "x"}],
            fail=True,
        )
        self.assertFalse((self.folder / "bad.xmind").exists())
