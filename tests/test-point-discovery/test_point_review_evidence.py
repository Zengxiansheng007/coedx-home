import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

import test_review_bundle as fixtures


class ScopedReviewTest(unittest.TestCase):
    dump = fixtures.ReviewBundleTest.dump
    build = fixtures.ReviewBundleTest.build
    cli = fixtures.ReviewBundleTest.cli

    def setUp(self):
        fixtures.ReviewBundleTest.setUp(self)
        (self.root / "business.txt").write_text(
            "确定后关闭弹窗并保持未选中。甲区域、乙区域分别切换到上级频道。", encoding="utf-8")
        source = {"path": "business.txt", "locator": "选项规则",
                  "sha256": hashlib.sha256((self.root / "business.txt").read_bytes()).hexdigest()}
        self.rule.update(id="confirm", condition="点击确定", title="关闭提示", sources=[source],
                         outcomes=[{"text": "弹窗关闭", "sources": [1]}])
        self.other = dict(self.rule, id="area-a", condition="选择甲区域", title="甲区域",
                          outcomes=[{"text": "切换到上级频道", "sources": [1]}])
        self.request["rules"] = [self.rule, self.other]

    def prepare(self, scope):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.version = json.loads(result.stdout)["version"]
        self.record = {"version": self.version, "scope": scope, "writer": "writer",
                       "axes": {}, "attachments": {"business": "business.txt"}}
        for axis in ("format", "requirements"):
            items = [dict(item=key, outcome=1, source="business", locator="选项规则",
                          draft_locator=key + "/1", reply_locator=key, result="通过") for key in scope]
            self.record["axes"][axis] = dict(task=axis, reply=axis, items=items)
            self.record["attachments"][axis] = axis + ".txt"
            (self.root / (axis + ".txt")).write_text(axis + " 已写项：" + "、".join(scope), encoding="utf-8")

    def seal(self):
        self.dump("seal.json", self.record)
        return subprocess.run([sys.executable, "-B", "-X", "utf8", str(fixtures.SCRIPT.with_name("review_record.py")),
                               str(self.out), "--seal", str(self.root / "seal.json")], capture_output=True, encoding="utf-8")

    def select(self, *ids):
        result = self.cli("select", self.out, self.version, *ids)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_missing_results_and_values_keep_independent_identities(self):
        self.prepare(["confirm", "area-a"])
        findings = [
            dict(id="unchecked", kind="outcome", anchor="confirm", text="选项仍未选中"),
            dict(id="area-b", kind="branch", anchor="area-a", text="选择乙区域后切换到上级频道")]
        for finding in findings:
            finding.update(source="business", locator="选项规则", draft_locator="登记 / " + finding["anchor"],
                           reply_locator=finding["id"], result="需修改")
        self.record["axes"]["requirements"]["missing"] = findings
        reply = self.root / "requirements.txt"
        with reply.open("a", encoding="utf-8") as stream:
            for finding in findings:
                stream.write("\n" + finding["id"] + " 漏写 " + finding["text"])
        result = self.seal()
        self.assertEqual(result.returncode, 0, result.stderr)
        for finding in findings:
            with self.subTest(finding=finding["id"]):
                only = self.select(finding["id"])
                self.assertEqual((only["points"], only["expectations"], only["branches"]), (0, 0, []))
                row, = only["missing"]
                self.assertEqual((row["id"], row["kind"], row["result"]),
                                 (finding["id"], finding["kind"], "需修改"))
                self.assertIn(finding["text"], Path(row["reply"]).read_text("utf-8"))
                self.assertIn("保持未选中", Path(row["source_snapshot"]).read_text("utf-8"))
                existing = self.select(finding["anchor"])
                self.assertEqual((existing["points"], existing["expectations"]), (1, 1))
                self.assertEqual([row["id"] for row in existing["missing"]], [finding["id"]])
                report = existing["branches"][0]["outcomes"][0]["reviews"]["requirements"]
                self.assertEqual(report["items"][0]["result"], "通过")

    def test_archive_rejects_reply_path_disagreeing_with_digest(self):
        self.prepare(["confirm"])
        self.assertEqual(self.seal().returncode, 0)
        index = self.out / "review-evidence/index.json"
        record = json.loads(index.read_bytes())
        record["files"]["requirements"]["path"] = record["files"]["format"]["path"]
        index.write_text(json.dumps(record), encoding="utf-8")
        read = self.cli("select", self.out, self.version, "confirm")
        self.assertNotEqual(read.returncode, 0)
        self.assertIn("快照路径", read.stderr)

    def test_unselected_only_source_can_move_before_seal(self):
        outside = self.root / "outside.txt"
        outside.write_bytes(b"only for area A")
        self.other["sources"] = [dict(self.source, path=outside.name, sha256=hashlib.sha256(outside.read_bytes()).hexdigest())]
        self.prepare(["confirm"])
        outside.rename(self.root / "outside-moved.txt")
        sealed = self.seal()
        self.assertEqual(sealed.returncode, 0, sealed.stderr)
        selected = self.select("confirm")["branches"][0]["outcomes"][0]
        self.assertTrue(Path(selected["sources"][0]["snapshot"]).is_file())
        unselected = self.select("area-a")["branches"][0]["outcomes"][0]
        self.assertNotIn("snapshot", unselected["sources"][0])
        self.assertEqual(unselected["reviews"], {})

    def test_default_context_matches_human_selection_and_display(self):
        self.prepare(["confirm"])
        node = self.select("confirm")["branches"][0]["outcomes"][0]["node"]
        self.assertEqual(node, ["登记", "点击确定", "弹窗关闭"])
        tree = "- 登记\n  - 点击确定\n    - 弹窗关闭"
        self.assertIn(tree, (self.out / "人工稿.md").read_text("utf-8"))
        shown = subprocess.check_output([sys.executable, "-B", "-X", "utf8", str(fixtures.SCRIPT.with_name("publish_points.py")),
                                         "show", str(self.out), "--id", "confirm"], encoding="utf-8")
        self.assertIn(tree, shown)

    def test_reopen_original_v02_display_uses_its_historical_title(self):
        self.prepare(["confirm"])
        # Reconstruct an original v0.2 delivery with its original lookup instructions.
        packet_path = self.out / "review.json"
        packet = json.loads(packet_path.read_bytes())
        del packet["review_lookup"]
        new_version = packet.pop("version")
        content = json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        old_version = hashlib.sha256(content).hexdigest()
        packet["version"] = old_version
        packet_path.write_text(json.dumps(packet), encoding="utf-8")
        for name in ("人工稿.md", "Agent入口.md"):
            view = self.out / name
            lines = view.read_text("utf-8").replace(new_version, old_version).splitlines(keepends=True)
            view.write_bytes("".join(line for line in lines if not line.startswith("选区回读的 missing")).encode())
        shown = subprocess.check_output([sys.executable, "-B", "-X", "utf8", str(fixtures.SCRIPT.with_name("publish_points.py")),
                                         "show", str(self.out), "--id", "confirm"], encoding="utf-8")
        self.assertIn("- 登记 / 关闭提示\n  - 点击确定\n    - 弹窗关闭", shown)
