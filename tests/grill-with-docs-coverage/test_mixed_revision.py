"""Check the two saved reviews of the synthetic mixed case through the shipped readers."""
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "evidence/prd-reading-273/278/docs"


def clauses(path):
    text = path.read_text(encoding="utf8")
    sections = re.split(r"(?=^#{2,3} )", text, flags=re.M)
    return {anchor: section for section in sections
            for anchor in re.findall(r'<a id="(req-\d+)">', section)}


class MixedReview(unittest.TestCase):
    def test_both_consumers_can_apply_the_shared_rule_in_isolation(self):
        before = clauses(DOCS / "v0.1/returns.md")
        after = clauses(DOCS / "requirements/returns.md")
        for key, subject in (("req-001", "页面"), ("req-003", "两处都"), ("req-004", "组名")):
            with self.subTest(clause=key):
                self.assertNotIn("全称", before[key])
                self.assertIn(f"全称和简称并存时，{subject}用全称。", after[key])
                self.assertIn("](../interviews/returns.md#q001)", after[key])
        self.assertIn("即便两处显示同一简称，也不符合要求", after["req-003"])
        for key in ("req-002", "req-005"):
            self.assertEqual(before[key], after[key], key)
        self.assertIn("> 试读提示", after["req-002"])

    def test_each_entry_delivers_only_the_weekly_skill_and_its_dependency(self):
        for entry, folder, version, status in (
            (".agents/skills", "v0.1", "v0.1", "待确认"),
            ("skill-packages", "requirements", "v0.2", "已确认"),
        ):
            with self.subTest(entry=entry):
                companion = DOCS / folder / "agent/returns.json"
                cli = ROOT / entry / "grill-with-docs/references/coverage/validate_appendix.py"
                result = subprocess.run([
                    sys.executable, "-X", "utf8", "-B", str(cli), str(companion),
                    "--document-id", "counter-returns-and-weekly-report",
                    "--content-version", version, "--status", status,
                ], capture_output=True, encoding="utf8")
                self.assertEqual(result.returncode, 0, result.stderr)
                checks = {c["check_id"]: c for c in json.loads(result.stdout)["checks"]}
                self.assertEqual(set(checks), {"weekly-summary", "shared-status-name", "single-inquiry"})
                for key, ids, ac in (("weekly-summary", ["004"], "004"),
                                     ("shared-status-name", ["003", "004"], "003"),
                                     ("single-inquiry", ["005"], "005")):
                    self.assertCountEqual(checks[key]["requirement_refs"],
                                          [f"../returns.md#req-{n}" for n in ids])
                    self.assertEqual(checks[key]["acceptance_refs"], [f"../returns.md#ac-{ac}"])
                if version == "v0.2":
                    shared, = [c for c in json.loads(companion.read_text("utf8"))["checks"]
                               if c["check_id"] == "shared-status-name"]
                    self.assertIn("同一状态的全称和简称", shared["inputs"])
                    self.assertIn("原记录的两个名称", shared["capture"])
