import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[2] / "skills/test-point-discovery/scripts/review_bundle.py"


class ReviewBundleTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "v1"
        tree = {"module": "借阅", "branches": [["登记"]]}
        utterance = "按这个大纲写：借阅 → 登记"
        source = self.root / "决定.md"
        source.write_text("用户回复“" + utterance + "”\n借阅上限为三本。", encoding="utf-8")
        self.source = {"path": source.name, "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                       "locator": "借阅上限"}
        cite = dict(self.source, quote=utterance)
        self.dump("decision.json", {"task": "样例", "outline": tree, "kind": "adopt",
                                    "evidence": [{"basis": cite, "reply": cite}]})
        self.gate = {"task": "样例", "module": "借阅", "outline": tree, "scope": [["登记"]],
                     "decision": "decision.json"}
        self.dump("gate.json", self.gate)
        self.rule = {"id": "limit", "path": ["登记"], "condition": "上限为三本",
                     "outcomes": [{"text": "第四本提示超限", "sources": [1]}], "title": "借阅数量上限",
                     "sources": [self.source], "existing_ids": ["CASE-17"],
                     "unknown": "续借是否占用名额待确认"}
        self.request = {"format_version": "v0.2", "outline_request": "gate.json",
                        "owner": dict(group="演练", product="甲", system="借阅端", category="业务", module="借阅"),
                        "rules": [self.rule]}

    def dump(self, name, data):
        (self.root / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def cli(self, *args):
        return subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), *map(str, args)],
                              capture_output=True, encoding="utf-8")

    def build(self):
        self.dump("input.json", self.request)
        return self.cli("build", self.root / "input.json", self.out)

    def test_trigger_module_and_related_action_survive_handoff(self):
        self.rule["relations"] = [dict(action="登记第四本", module="读者清单", relation="核对已借数量")]
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        packet = json.loads((self.out / "review.json").read_text(encoding="utf-8"))
        read = self.cli("select", self.out, packet["version"], "limit")
        self.assertEqual(read.returncode, 0, read.stderr)
        selected = json.loads(read.stdout)
        self.assertEqual(selected["owner"]["module"], "借阅")
        self.assertEqual(selected["branches"][0]["relations"], self.rule["relations"])
        agent = (self.out / "Agent入口.md").read_text(encoding="utf-8")
        self.assertIn("登记第四本 → 读者清单（核对已借数量）", agent)

    def test_first_review_exposes_same_version_and_local_source(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        human = (self.out / "人工稿.md").read_text(encoding="utf-8")
        agent = (self.out / "Agent入口.md").read_text(encoding="utf-8")
        packet = json.loads((self.out / "review.json").read_text(encoding="utf-8"))
        self.assertIn("- 登记\n  - 上限为三本\n    - 第四本提示超限", human)
        self.assertNotIn("CASE-17", human)
        self.assertIn("续借是否占用名额待确认", human)
        for view in [agent, human]:
            self.assertIn(packet["version"], view)
        for item in ["CASE-17", "登记", "借阅上限", (self.root / "决定.md").resolve().as_uri()]:
            self.assertIn(item, agent)
        self.assertEqual(self.cli("verify", self.out).returncode, 0)

    def test_new_bundle_rejects_unversioned_scalar_input(self):
        self.request.pop("format_version", None)
        self.rule.pop("outcomes", None)
        self.rule["expected"] = "弹窗关闭，选项仍未选中"
        failure = self.build()
        self.assertNotEqual(failure.returncode, 0)
        self.assertIn("v0.2", failure.stderr)
        self.assertFalse(self.out.exists())

    def test_revision_is_separate_and_missing_or_changed_sources_name_affected_rule(self):
        self.assertEqual(self.build().returncode, 0)
        original = (self.out / "人工稿.md").read_bytes()
        revised = self.root / "规则补充.txt"
        revised.write_text("第四本提示请先还书", encoding="utf-8")
        self.rule["sources"].append({"path": revised.name, "locator": "第四本",
                                     "sha256": hashlib.sha256(revised.read_bytes()).hexdigest()})
        self.rule["outcomes"] = [{"text": "第四本提示请先还书", "sources": [2]}]
        self.assertNotEqual(self.build().returncode, 0)
        self.assertEqual((self.out / "人工稿.md").read_bytes(), original)
        self.out = self.root / "v2"
        self.assertEqual(self.build().returncode, 0)
        packet = json.loads((self.out / "review.json").read_text(encoding="utf-8"))
        for name in ["人工稿.md", "Agent入口.md"]:
            text = (self.out / name).read_text(encoding="utf-8")
            self.assertIn(packet["version"], text)
            self.assertIn(self.rule["outcomes"][0]["text"], text)
        revised.write_text("另一版", encoding="utf-8")
        for _ in range(2):
            failure = self.cli("verify", self.out)
            self.assertEqual(failure.returncode, 1)
            self.assertIn("limit", failure.stderr)
            revised.unlink(missing_ok=True)

    def test_wrong_gate_and_outside_scope_leave_no_review_directory(self):
        self.gate["decision"] = "missing.json"
        self.dump("gate.json", self.gate)
        self.assertNotEqual(self.build().returncode, 0)
        self.assertFalse(self.out.exists())
        self.gate["decision"] = "decision.json"
        self.dump("gate.json", self.gate)
        self.rule["path"] = ["归还"]
        self.assertNotEqual(self.build().returncode, 0)
        self.assertFalse(self.out.exists())

    def test_mixed_reader_versions_are_rejected(self):
        self.assertEqual(self.build().returncode, 0)
        (self.out / "人工稿.md").write_text("旧稿", encoding="utf-8")
        result = self.cli("verify", self.out)
        self.assertEqual(result.returncode, 1)
        self.assertIn("登记", result.stderr)

    def test_human_writing_examples_show_conditions_with_direct_expected_children(self):
        guide = (SCRIPT.parents[1] / "references/writing-review.md").read_text(encoding="utf-8")
        self.assertNotIn("一行“条件或动作 → 可观察结果”", guide)
        self.assertIn("  - 无匹配记录\n    - 显示“暂无数据”", guide)
        self.assertIn("  - 短信标题超过 10 字\n    - 拒绝保存", guide)

    def test_structured_selection_and_source_binding(self):
        self.rule["outcomes"] = [{"text": text, "sources": [1]} for text in ("显示超限提示", "登记数量不变")]
        self.rule["outcomes"][1]["sources"] = [2]
        self.assertNotEqual(self.build().returncode, 0)
        self.rule["outcomes"][1]["sources"] = [1]
        self.rule["context"] = ["【借阅】"]
        self.request["rules"].append(dict(self.rule, id="within", condition="尚有借阅名额",
                                          outcomes=[{"text": "登记成功", "sources": [1]}]))
        built = self.build()
        self.assertEqual(built.returncode, 0, built.stderr)
        version = json.loads(built.stdout)["version"]
        selected = json.loads(self.cli("select", self.out, version, "limit").stdout)
        self.assertEqual((selected["points"], selected["expectations"]), (1, 2))
        self.assertEqual(selected["branches"][0]["outcomes"][1]["sources"][0]["locator"], "借阅上限")
        self.assertEqual(selected["branches"][0]["outcomes"][1]["node"], ["【借阅】", "上限为三本", "登记数量不变"])
        self.assertEqual(selected["branches"][0]["path"], ["登记"])
        self.assertIn("    - 显示超限提示\n    - 登记数量不变", (self.out / "人工稿.md").read_text("utf-8"))
        self.assertNotEqual(self.cli("select", self.out, version, "missing").returncode, 0)
        self.assertNotEqual(self.cli("select", self.out, "old", "limit").returncode, 0)

        display = subprocess.check_output([sys.executable, "-X", "utf8", str(SCRIPT.with_name("publish_points.py")),
                                           "show", str(self.out), "--id", "limit"], encoding="utf-8")
        self.assertIn("1 条测试点 / 2 项预期", display)
        self.assertIn("    - 显示超限提示\n    - 登记数量不变", display)
        self.assertNotIn("登记成功", display)
        # Each reviewer must identify every selected outcome before sealing.
        axes = {}
        for axis in ("format", "requirements"):
            axes[axis] = {"task": axis, "reply": axis, "items": [
                {"item": "limit", "outcome": n, "source": "decision", "locator": "借阅上限",
                 "draft_locator": f"limit/{n}", "reply_locator": str(n), "result": "通过"}
                for n in (1, 2)]}
        request = {"scope": ["limit"], "version": version, "writer": "writer", "axes": axes,
                   "attachments": {"decision": "决定.md", "format": "format.txt", "requirements": "requirements.txt"}}
        for axis in axes:
            (self.root / (axis + ".txt")).write_text(f"{axis}\n1: 通过\n2: 通过", encoding="utf-8")
        seal_args = [sys.executable, "-X", "utf8", str(SCRIPT.with_name("review_record.py")),
                     str(self.out), "--seal", str(self.root / "seal.json")]
        missing = axes["requirements"]["items"].pop()
        self.dump("seal.json", request)
        self.assertNotEqual(subprocess.run(seal_args, capture_output=True).returncode, 0)
        axes["requirements"]["items"].append(missing)
        self.dump("seal.json", request)
        sealed = subprocess.run(seal_args, capture_output=True)
        self.assertEqual(sealed.returncode, 0, sealed.stderr)
        (self.root / "决定.md").write_text("后续修订", encoding="utf-8")
        saved = json.loads(self.cli("select", self.out, version, "limit").stdout)
        outside = json.loads(self.cli("select", self.out, version, "within").stdout)
        self.assertEqual(outside["branches"][0]["outcomes"][0]["reviews"], {})
        item = saved["branches"][0]["outcomes"][1]
        self.assertIn("借阅上限", Path(item["sources"][0]["snapshot"]).read_text("utf-8"))
        for axis in axes:
            self.assertEqual(item["reviews"][axis]["items"][0]["outcome"], 2)
            self.assertIn("2: 通过", Path(item["reviews"][axis]["reply"]).read_text("utf-8"))
