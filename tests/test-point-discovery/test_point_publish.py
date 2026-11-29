import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

import test_review_bundle as fixtures


class PointPublicationTest(unittest.TestCase):
    setUp = fixtures.ReviewBundleTest.setUp
    dump = fixtures.ReviewBundleTest.dump
    cli = fixtures.ReviewBundleTest.cli
    build = fixtures.ReviewBundleTest.build

    def run_publish(self, *args):
        script = fixtures.SCRIPT.with_name("publish_points.py")
        return subprocess.run([sys.executable, "-X", "utf8", str(script), *map(str, args)],
                              capture_output=True, encoding="utf-8")

    def prepare_review(self):
        other = dict(self.rule, id="returns", path=["归还"], expected="已归还", title="归还确认")
        self.request["rules"].append(other)
        self.gate["scope"].append(["归还"])
        self.gate["outline"]["branches"] = self.gate["scope"]
        source = self.root / "大纲.txt"
        quote = "采用借阅大纲：登记和归还"
        source.write_text("用户回复“" + quote + "”", encoding="utf-8")
        cite = dict(path=source.name, quote=quote, sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        self.dump("decision.json", dict(task="样例", outline=self.gate["outline"], kind="adopt",
                                        evidence=[dict(basis=cite, reply=cite)]))
        self.dump("gate.json", self.gate)
        self.assertEqual(self.build().returncode, 0)
        show = self.run_publish("show", self.out)
        self.assertEqual(show.returncode, 0, show.stderr)
        self.shown = show.stdout.strip()
        self.reply = "登记可以独立通过，归还退回修改。"
        self.review = dict(version=json.loads((self.out / "review.json").read_text(encoding="utf-8"))["version"],
                           shown=["limit", "returns"], items=[
                               dict(id="limit", status="approved", independent=True, basis="登记可以独立通过"),
                               dict(id="returns", status="returned", basis="归还退回修改")])
        self.record_evidence()
        self.nav = self.root / "演练/甲/test-points/总测试点.md"

    def record_evidence(self):
        path = self.root / "conversation.json"
        self.dump(path.name, [{"role":"assistant","content":self.shown}, {"role":"user","content":self.reply}])
        cite = dict(path=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        self.review.update(display=dict(cite, quote=self.shown), reply=dict(cite, quote=self.reply))
        self.dump("review-decision.json", self.review)

    def publish(self):
        return self.run_publish("apply", self.out, self.root / "review-decision.json",
                                "--project-root", self.root, "--group", "演练", "--product", "甲")

    def test_partial_approval_preserves_existing_navigation_and_links_to_expected(self):
        self.prepare_review()
        self.nav.parent.mkdir(parents=True)
        legacy = self.nav.parent / "存量.md"
        legacy.write_text("现有业务", encoding="utf-8")
        self.nav.write_text("# 总测试点\n\n[存量](存量.md)\n", encoding="utf-8")
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stderr)
        module = (self.nav.parent / "模块/借阅.md").read_text(encoding="utf-8")
        nav = self.nav.read_text(encoding="utf-8")
        self.assertIn("可借三本，第四本提示超限", module)
        self.assertIn("续借是否占用名额待确认", module)
        self.assertNotIn("已归还", module)
        self.assertIn("[存量](存量.md)", nav)
        self.assertIn("[借阅](模块/借阅.md)", nav)
        self.assertIn("借阅数量上限", nav)
        self.assertNotIn("第四本", nav)
        states = json.loads(result.stdout)["statuses"]
        self.assertEqual(states, {"limit":"approved", "returns":"returned"})

    def test_wrong_version_incomplete_display_and_unbound_file_block_writes(self):
        self.prepare_review()
        version = self.review["version"]
        self.review["version"] = "old"
        self.record_evidence()
        self.assertNotEqual(self.publish().returncode, 0)
        self.review["version"] = version
        self.shown = self.shown.replace("可借三本，第四本提示超限", "其他版本")
        self.record_evidence()
        self.assertNotEqual(self.publish().returncode, 0)
        self.assertFalse(self.nav.exists())
        self.shown = self.run_publish("show", self.out).stdout.strip()
        self.record_evidence()
        occupied = self.nav.parent / "模块/借阅.md"
        occupied.parent.mkdir(parents=True)
        occupied.write_text("归属未知", encoding="utf-8")
        self.assertNotEqual(self.publish().returncode, 0)
        self.assertEqual(occupied.read_text(encoding="utf-8"), "归属未知")
        self.assertFalse(self.nav.exists())


    def test_separate_products_keep_their_own_rule_and_detail_anchor(self):
        self.prepare_review()
        first = self.publish()
        self.assertEqual(first.returncode, 0, first.stderr)
        first_nav = self.nav.read_bytes()
        self.request["owner"]["product"] = "乙"
        self.rule["title"] = "新会员数量"
        self.rule["expected"] = "新会员限借一本"
        self.out = self.root / "product-b"
        self.assertEqual(self.build().returncode, 0)
        self.review["version"] = json.loads((self.out / "review.json").read_text(encoding="utf-8"))["version"]
        self.shown = self.run_publish("show", self.out).stdout.strip()
        self.record_evidence()
        self.assertNotEqual(self.publish().returncode, 0)
        result = self.run_publish("apply", self.out, self.root / "review-decision.json",
                                  "--project-root", self.root, "--group", "演练", "--product", "乙")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.nav.read_bytes(), first_nav)
        nav = Path(json.loads(result.stdout)["target"])
        navigation = nav.read_text(encoding="utf-8")
        self.assertNotIn("借阅数量上限", navigation)
        target = navigation.split("[新会员数量](", 1)[1].split(")", 1)[0]
        file, anchor = target.split("#")
        module = (nav.parent / file).read_text(encoding="utf-8")
        self.assertIn(f'id="{anchor}"', module)
        self.assertIn("新会员限借一本", module)

    def test_dependent_and_undisplayed_items_cannot_enter_formal_outputs(self):
        self.prepare_review()
        self.review["items"][0]["independent"] = False
        self.record_evidence()
        self.assertNotEqual(self.publish().returncode, 0)
        self.review["items"][0]["independent"] = True
        self.shown = self.run_publish("show", self.out, "--id", "returns").stdout.strip()
        self.review["shown"] = ["returns"]
        self.record_evidence()
        self.assertNotEqual(self.publish().returncode, 0)
        self.assertFalse(self.nav.exists())
