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
        other = dict(self.rule, id="returns", path=["归还"], outcomes=[{"text":"已归还","sources":[1]}], title="归还确认")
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
        self.assertIn("第四本提示超限", module)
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
        self.shown = self.shown.replace("第四本提示超限", "其他版本")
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
        self.rule["outcomes"][0]["text"] = "新会员限借一本"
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

    def test_replaying_old_approval_after_revision_preserves_current_version(self):
        self.prepare_review()
        self.assertEqual(self.publish().returncode, 0)
        old_version = self.review["version"]
        evidence = {p: (self.root / p).read_bytes() for p in ["review-decision.json", "conversation.json"]}
        self.out = self.root / "v2"
        self.rule["outcomes"][0]["text"] = "第四本提示请先还书"
        self.assertEqual(self.build().returncode, 0)
        self.review["version"] = json.loads((self.out / "review.json").read_text(encoding="utf-8"))["version"]
        self.shown = self.run_publish("show", self.out).stdout.strip()
        self.record_evidence()
        unbound = self.publish()
        self.assertNotEqual(unbound.returncode, 0)
        self.assertIn("limit", unbound.stderr)
        self.review["items"][0]["replaces_version"] = old_version
        self.record_evidence()
        self.assertEqual(self.publish().returncode, 0)
        module = self.nav.parent / "模块/借阅.md"
        state = self.nav.parent.parent / ".point-publication.json"
        snapshot = {p: p.read_bytes() for p in (module, state, self.nav)}
        self.out = self.root / "v1"
        for path, content in evidence.items():
            (self.root / path).write_bytes(content)
        self.assertEqual(self.publish().returncode, 0)
        self.assertEqual(module.read_bytes(), snapshot[module])
        self.assertEqual(self.nav.read_bytes(), snapshot[self.nav])
        self.assertEqual(state.read_bytes(), snapshot[state])
        # A different decision on the old version can approve another shown branch.
        self.review["version"] = old_version
        self.reply = "登记和归还分别可以独立通过"
        self.review["items"] = [dict(id=k, status="approved", independent=True, basis=self.reply)
                                for k in ["limit", "returns"]]
        self.shown = self.run_publish("show", self.out).stdout.strip()
        self.record_evidence()
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stderr)
        text = module.read_text(encoding="utf-8")
        self.assertIn("第四本提示请先还书", text)
        self.assertIn("已归还", text)
        self.assertIn("借阅数量上限", self.nav.read_text(encoding="utf-8"))
        self.assertEqual(list(module.parent.iterdir()), [module])

    def test_historical_evidence_gap_names_affected_scope_and_preserves_other_approval(self):
        self.prepare_review()
        self.review["shown"] = ["limit"]
        self.review["items"] = self.review["items"][:1]
        self.shown = self.run_publish("show", self.out, "--id", "limit").stdout.strip()
        self.record_evidence()
        (self.root / "conversation.json").unlink()
        failed = self.publish()
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("limit", failed.stderr)
        self.assertFalse(self.nav.exists())
        self.record_evidence()
        self.assertEqual(self.publish().returncode, 0)
        old = self.nav.read_bytes()
        # Missing evidence for the unapproved branch has no effect on existing formal links.
        self.review["shown"] = ["returns"]
        self.review["items"] = [dict(id="returns", status="approved", independent=True, basis="归还可以通过")]
        self.shown = self.run_publish("show", self.out, "--id", "returns").stdout.strip()
        self.record_evidence()
        failed = self.publish()
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("returns", failed.stderr)
        self.assertEqual(self.nav.read_bytes(), old)

    def test_verified_history_can_resume_with_an_unrelated_missing_source(self):
        self.prepare_review()
        separate = self.root / "return-rule.md"
        separate.write_text("归还后状态为已归还", encoding="utf-8")
        self.request["rules"][1]["sources"] = [dict(
            path=separate.name, locator="归还", sha256=hashlib.sha256(separate.read_bytes()).hexdigest())]
        self.out = self.root / "historical"
        self.assertEqual(self.build().returncode, 0)
        self.review["version"] = json.loads((self.out / "review.json").read_text(encoding="utf-8"))["version"]
        self.review["shown"] = ["limit"]
        self.review["items"] = self.review["items"][:1]
        self.shown = self.run_publish("show", self.out, "--id", "limit").stdout.strip()
        self.record_evidence()
        separate.unlink()
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["statuses"], {"limit": "approved", "returns": "pending"})
        missing = self.run_publish("show", self.out, "--id", "returns")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("returns", missing.stderr)

    def test_later_return_on_same_version_is_preserved_when_old_decision_replays(self):
        self.prepare_review()
        self.assertEqual(self.publish().returncode, 0)
        original = {p: (self.root / p).read_bytes() for p in ["review-decision.json", "conversation.json"]}
        self.reply = "登记和归还都退回修改"
        self.review["items"] = [dict(id=k, status="returned", basis=self.reply) for k in self.review["shown"]]
        self.record_evidence()
        self.assertEqual(self.publish().returncode, 0)
        self.assertNotIn("借阅数量上限", self.nav.read_text(encoding="utf-8"))
        self.assertNotIn("第四本", (self.nav.parent / "模块/借阅.md").read_text(encoding="utf-8"))
        for path, content in original.items():
            (self.root / path).write_bytes(content)
        backup = self.root / "backup.json"
        backup.write_bytes(original["conversation.json"])
        decision = json.loads(original["review-decision.json"])
        for role in ("display", "reply"):
            decision[role]["path"] = backup.name
        decision["items"].reverse()
        self.dump("review-decision.json", decision)
        replay = self.publish()
        self.assertEqual(replay.returncode, 0, replay.stderr)
        self.assertEqual(json.loads(replay.stdout)["statuses"]["limit"], "returned")
        ledger = self.nav.parent.parent / ".point-publication.json"
        legacy = json.loads(ledger.read_bytes())
        decisions = legacy["modules"]["借阅"]["reviews"][decision["version"]]["decisions"]
        for record in decisions.values():
            record.pop("message_id")
        ledger.write_text(json.dumps(legacy, ensure_ascii=False), encoding="utf-8")
        legacy_replay = self.publish()
        self.assertEqual(legacy_replay.returncode, 0, legacy_replay.stderr)
        self.assertEqual(json.loads(legacy_replay.stdout)["statuses"]["limit"], "returned")
        self.assertNotIn("借阅数量上限", self.nav.read_text(encoding="utf-8"))

    def test_returning_new_revision_preserves_previous_approved_expectation(self):
        self.prepare_review()
        self.assertEqual(self.publish().returncode, 0)
        module = self.nav.parent / "模块/借阅.md"
        formal = module.read_bytes()
        nav = self.nav.read_bytes()
        self.out = self.root / "v2"
        self.rule["outcomes"][0]["text"] = "第四本提示请先还书"
        self.assertEqual(self.build().returncode, 0)
        self.review["version"] = json.loads((self.out / "review.json").read_text(encoding="utf-8"))["version"]
        self.review["shown"] = ["limit"]
        self.shown = self.run_publish("show", self.out, "--id", "limit").stdout.strip()
        self.reply = "新版提示退回核对"
        self.review["items"] = [dict(id="limit", status="returned", basis=self.reply)]
        self.record_evidence()
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["statuses"], {"limit": "returned", "returns": "pending"})
        self.assertEqual(module.read_bytes(), formal)
        self.assertEqual(self.nav.read_bytes(), nav)

    def test_delivery_entry_locates_original_scope_and_live_version_record(self):
        self.prepare_review()
        entry = self.out / "Agent入口.md"
        original = entry.read_bytes()
        self.assertEqual(self.publish().returncode, 0)
        current = entry.read_text(encoding="utf-8")
        self.assertIn("[首次待评快照](首次待评快照.md)", current)
        self.assertEqual((self.out / "首次待评快照.md").read_bytes(), original)
        ledger = self.nav.parent.parent / ".point-publication.json"
        self.assertIn(ledger.resolve().as_uri(), current)
        self.assertIn(self.review["version"], current)
        module = json.loads(ledger.read_bytes())["modules"]["借阅"]
        version = self.review["version"]
        self.assertEqual(module["reviews"][version]["statuses"], {"limit":"approved", "returns":"returned"})
        self.assertEqual(set(module["rules"]), {"limit"})
        self.assertEqual(self.cli("verify", self.out).returncode, 0)

    def test_conflicting_snapshot_blocks_publication_and_keeps_entry_unchanged(self):
        self.prepare_review()
        original = (self.out / "Agent入口.md").read_bytes()
        snapshot = self.out / "首次待评快照.md"
        snapshot.write_text("其他用途", encoding="utf-8")
        result = self.publish()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.nav.exists())
        self.assertFalse((self.nav.parent.parent / ".point-publication.json").exists())
        self.assertFalse((self.out / "评审记录位置.json").exists())
        self.assertEqual(snapshot.read_text(encoding="utf-8"), "其他用途")
        self.assertEqual((self.out / "Agent入口.md").read_bytes(), original)

    def test_wrong_verdict_wrong_scope_and_negative_context_cannot_publish(self):
        self.prepare_review()
        item = self.review["items"][1]
        item.update(status="approved", independent=True)
        for reply, basis in [(self.reply, "归还退回修改"), (self.reply, "登记可以独立通过"),
                             ("登记可以独立通过，归还不能独立通过。", "独立通过"),
                             ("登记可以独立通过，归还独立通过，但前面的批准暂不生效。", "归还独立通过")]:
            with self.subTest(reply=reply, basis=basis):
                self.reply, item["basis"] = reply, basis
                self.record_evidence()
                self.assertNotEqual(self.publish().returncode, 0)
                self.assertFalse(self.nav.exists())

    def test_hard_process_exit_then_same_public_command_recovers_files(self):
        self.prepare_review()
        script = fixtures.SCRIPT.with_name("publish_points.py")
        # Terminate the process immediately after the agent-location file has
        # switched but before the agent entry switches. No Python cleanup runs.
        driver = """
import os, runpy, sys
from pathlib import Path
real = os.replace
def interrupt(source, target):
    real(source, target)
    if Path(target).name == "评审记录位置.json":
        os._exit(71)
os.replace = interrupt
sys.argv = sys.argv[1:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0], run_name="__main__")
"""
        interrupted = subprocess.run([sys.executable, "-X", "utf8", "-c", driver,
                                      str(script), "apply", str(self.out),
                                      str(self.root / "review-decision.json"),
                                      "--project-root", str(self.root), "--group", "演练", "--product", "甲"])
        self.assertEqual(interrupted.returncode, 71)
        incomplete = self.cli("verify", self.out)
        self.assertNotEqual(incomplete.returncode, 0)
        self.assertIn("重试原发布命令", incomplete.stderr)
        repo = fixtures.SCRIPT.parents[3]
        self.dump("cases.json", dict(active_branches=[], navigation=[]))
        case_command = [sys.executable, "-X", "utf8",
                        str(repo / "skill-packages/test-case-authoring/scripts/product_case_map.py"),
                        "--project-root", str(self.root), "--group", "演练", "--product", "甲",
                        "--ui-test", str(repo / "skills/ui-test"), "--input", str(self.root / "cases.json")]
        case_result = subprocess.run(case_command, capture_output=True, encoding="utf-8")
        self.assertNotEqual(case_result.returncode, 0)
        self.assertIn("上次测试点发布中断", case_result.stderr)
        self.assertFalse((self.nav.parent.parent / "test-case/总功能测试用例.md").exists())
        # A later edit to one of the guarded files must survive retry.
        before = self.nav.read_bytes()
        self.nav.write_bytes(b"edited concurrently")
        self.assertNotEqual(self.publish().returncode, 0)
        self.assertEqual(self.nav.read_bytes(), b"edited concurrently")
        self.nav.write_bytes(before)
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stderr)
        case_result = subprocess.run(case_command, capture_output=True, encoding="utf-8")
        self.assertEqual(case_result.returncode, 0, case_result.stderr)
        self.assertEqual(self.cli("verify", self.out).returncode, 0)
        self.assertIn("借阅数量上限", self.nav.read_text(encoding="utf-8"))
        self.assertEqual(json.loads(result.stdout)["statuses"]["returns"], "returned")

    def test_reply_excerpt_cannot_omit_a_qualification(self):
        self.prepare_review()
        self.reply += "但前述内容还需负责人批准。"
        self.record_evidence()
        self.review["reply"]["quote"] = self.reply.split("。")[0]
        self.dump("review-decision.json", self.review)
        self.assertNotEqual(self.publish().returncode, 0)
        self.assertFalse(self.nav.exists())

    def test_named_whole_branch_can_be_approved_in_both_word_orders(self):
        self.prepare_review()
        self.request["rules"] = [
            dict(self.rule, id=key, path=[branch, leaf], title=branch + "确认")
            for key, branch, leaf in (("a1", "柜台登记", "普通"), ("a2", "柜台登记", "加急"),
                                      ("b1", "线上归还", "普通"), ("b2", "线上归还", "加急"))]
        self.gate["scope"] = self.gate["outline"]["branches"] = [r["path"] for r in self.request["rules"]]
        outline = json.loads((self.root / "decision.json").read_bytes())
        outline["outline"] = self.gate["outline"]
        quote = "采用借阅大纲：柜台登记及线上归还，各分普通和加急"
        source = self.root / "范围.txt"
        source.write_text("用户回复“" + quote + "”", encoding="utf-8")
        citation = dict(path=source.name, quote=quote, sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        outline["evidence"] = [dict(basis=citation, reply=citation)]
        self.dump("decision.json", outline)
        self.dump("gate.json", self.gate)
        self.out = self.root / "more"
        build = self.build()
        self.assertEqual(build.returncode, 0, build.stderr)
        self.review["version"] = json.loads((self.out / "review.json").read_bytes())["version"]
        self.review["shown"] = ["a1", "a2", "b1", "b2"]
        self.shown = self.run_publish("show", self.out).stdout.strip()
        for yes, no, punctuation in [("柜台通过", "线上退回", "，"), ("只通过柜台", "退回线上", "、")]:
            self.reply = yes + punctuation + no
            self.review["items"] = [dict(id=key, status="approved" if key.startswith("a") else "returned",
                                         independent=True, basis=yes if key.startswith("a") else no)
                                    for key in self.review["shown"]]
            self.record_evidence()
            result = self.publish()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["statuses"],
                             dict(a1="approved", a2="approved", b1="returned", b2="returned"))
        self.reply = "普通通过"
        self.review["items"] = [dict(id="a1", status="approved", independent=True, basis=self.reply)]
        self.record_evidence()
        self.assertNotEqual(self.publish().returncode, 0)

    def test_verbatim_basis_with_period_preserves_the_full_decision(self):
        self.prepare_review()
        self.review["shown"] = ["limit"]
        self.shown = self.run_publish("show", self.out, "--id", "limit").stdout.strip()
        self.review["items"] = [dict(id="limit", status="returned", basis="登记退回修改。")]
        self.reply = "登记退回修改。"
        self.record_evidence()
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["statuses"]["limit"], "returned")
        for reply, basis in [("登记退回修改", "登记退回修改。"), ("登记通过？", "登记通过"),
                             ("登记不通过。", "通过。"), ("登记通过。如果补齐材料。", "登记通过。")]:
            with self.subTest(reply=reply):
                self.reply = reply
                self.review["items"] = [dict(id="limit", status="returned" if "退回" in reply else "approved",
                                             basis=basis, independent=True)]
                self.record_evidence()
                self.assertNotEqual(self.publish().returncode, 0)
