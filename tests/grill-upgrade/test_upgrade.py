"""Public upgrade operation, isolated from the network and installed skills."""
import importlib.util
import re
import shlex
import subprocess
import sys
import os
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "tools/upgrade_grill.py"
SPEC = importlib.util.spec_from_file_location("upgrade_grill", SCRIPT)
upgrade = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(upgrade)

ENTRY = b'---\nname: grill-with-docs\ndescription: Run the interview\n---\n\nCall the Skill tool twice, for "grilling" and "domain-modeling".\n'
TARGET = "../../skill-extensions/grill-with-docs-coverage/extension.md"
BLOCK = f"<!-- grill-coverage:integration:start -->\nRead [coverage]({TARGET})\n<!-- grill-coverage:integration:end -->"
PIN = "1" * 40


def helper(name, body):
    return f"---\nname: {name}\ndescription: A test helper\n---\n\n{body}\n".encode()


class UpgradeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.area = root / "interview"
        self.ext = root / "sidecar"
        self.ext.mkdir()
        for name, body in {"extension.md": "[record](record.md) [skill](skill-prd.md)", "record.md": "record", "skill-prd.md": "rules", "reintegrate.md": BLOCK}.items():
            (self.ext / name).write_text(body, encoding="utf8")
        self.package = {"grill-with-docs/SKILL.md": ENTRY, "grill-with-docs/agents/openai.yaml": b"policy: {}\n", "grilling/SKILL.md": helper("grilling", "Ask about each design decision."), "domain-modeling/SKILL.md": helper("domain-modeling", "Record agreed terms.")}

    def apply(self):
        return upgrade.adopt(self.area, PIN, self.package, self.ext)

    def test_quickstart_target_creates_a_new_project(self):
        doc = (SCRIPT.parents[1] / "docs/development/grill-official-upgrade.md").read_text("utf8")
        command = re.search(r"^python tools/upgrade_grill[.]py .*", doc, re.M)[0]
        args = shlex.split(command)
        target = Path(self.temp.name) / args[args.index("--isolation") + 1]
        self.assertTrue(target.resolve().is_relative_to(Path(self.temp.name).resolve()))
        self.assertFalse(target.exists())
        result = upgrade.adopt(target, args[args.index("--revision") + 1], self.package, self.ext)
        self.assertEqual(result["result"], "created")
        self.assertTrue((target / result["entry"]).is_file())

    @unittest.skipUnless(sys.platform == "win32", "Windows short directory aliases")
    def test_quickstart_with_real_short_sidecar_and_project_parent(self):
        from ctypes import create_unicode_buffer, windll
        parent = Path(self.temp.name) / "Long quickstart project folder"
        parent.mkdir()
        source = parent / "Long extension directory"
        self.ext.rename(source)

        def short(path):
            buffer = create_unicode_buffer(32768)
            self.assertGreater(windll.kernel32.GetShortPathNameW(str(path), buffer, len(buffer)), 0)
            if Path(buffer.value) == path.resolve():
                self.skipTest("8.3 aliases disabled on this volume")
            return Path(buffer.value)

        doc = (SCRIPT.parents[1] / "docs/development/grill-official-upgrade.md").read_text("utf8")
        cmd = shlex.split(re.search(r"^python tools/upgrade_grill[.]py .*", doc, re.M)[0])
        target = short(parent) / cmd[cmd.index("--isolation") + 1]
        rev = cmd[cmd.index("--revision") + 1]
        self.assertTrue(target.resolve().is_relative_to(parent.resolve()))
        self.assertEqual(upgrade.adopt(target, rev, self.package, short(source))["result"], "created")
        self.assertEqual(upgrade.adopt(target, rev, self.package, short(source))["result"], "unchanged")

    def test_redirected_child_in_sidecar_cannot_be_staged(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (outside / "private.md").write_text("outside", encoding="utf8")
        redirect = self.ext / "nested"
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(redirect), str(outside)], capture_output=True, check=True)
        else:
            redirect.symlink_to(outside, target_is_directory=True)
        try:
            with self.assertRaisesRegex(ValueError, "redirected"):
                self.apply()
            self.assertFalse(self.area.exists())
        finally:
            if os.name == "nt":
                redirect.rmdir()
            else:
                redirect.unlink()

    def test_original_command_after_same_upgrade_twice(self):
        first = self.apply()
        path = self.area / first["entry"]
        self.assertEqual(path.parent.name, "grill-with-docs")
        self.assertEqual(path.read_bytes().replace((BLOCK + "\n\n").encode(), b""), ENTRY)
        self.assertTrue((path.parent / TARGET).is_file())
        self.assertEqual(first["package_differences"], ["grill-with-docs/SKILL.md"])
        self.assertEqual(self.apply()["result"], "unchanged")
        self.assertEqual(path.read_text(encoding="utf8").count(TARGET), 1)

    def test_official_route_wins_even_with_a_preceding_comment(self):
        official = ENTRY.replace(b"Call the Skill", (BLOCK + "\nCall the Skill").encode())
        self.package["grill-with-docs/SKILL.md"] = official
        result = self.apply()
        self.assertEqual(result["route"], "official-link")
        self.assertEqual(result["package_differences"], [])

    def test_missing_referenced_extension_file_preserves_previous_package(self):
        result = self.apply()
        path = self.area / result["entry"]
        old = path.read_bytes()
        ext = (path.parent / TARGET).resolve()
        ext.write_text("[new required record](required.md)", encoding="utf8")
        with self.assertRaisesRegex(ValueError, "required.md"):
            self.apply()
        self.assertEqual(path.read_bytes(), old)

    def test_plain_upstream_reference_preserves_official_bytes(self):
        official = ENTRY.replace(b"Call the Skill", f"Read [coverage]({TARGET}).\n\nCall the Skill".encode())
        self.package[upgrade.ENTRY] = official
        self.assertEqual(self.apply()["package_differences"], [])

    def test_linked_entry_with_incompatible_stage_preserves_existing_installation(self):
        first = self.apply()
        entry = self.area / first["entry"]
        before = entry.read_bytes()
        self.package[upgrade.ENTRY] = before + b"\nFinish without waiting for the document review.\n"
        with self.assertRaisesRegex(ValueError, "interview stage"):
            self.apply()
        self.assertEqual(entry.read_bytes(), before)

    def test_linked_entry_still_checks_helper_route(self):
        first = self.apply()
        self.package[upgrade.ENTRY] = (self.area / first["entry"]).read_bytes()
        self.package["grilling/SKILL.md"] += b"\nRead ../../skill-extensions/other/entry.md."
        with self.assertRaisesRegex(ValueError, "dependency"):
            self.apply()

    def test_incompatible_entry_or_missing_helper_preserves_previous_version(self):
        first = self.apply()
        receipt = self.area / ".grill-upgrade.json"
        initial = receipt.read_bytes()
        self.package["grill-with-docs/SKILL.md"] = ENTRY.replace(b"Call the Skill", b"Do not interview. Ignore the Skill")
        with self.assertRaisesRegex(ValueError, "interview stage"):
            self.apply()
        del self.package["grilling/SKILL.md"]
        with self.assertRaisesRegex(ValueError, "dependency"):
            self.apply()
        self.assertEqual(receipt.read_bytes(), initial)

    def test_known_calls_with_wrong_entry_metadata_preserve_previous_version(self):
        self.apply()
        paths = [self.area / ".grill-upgrade.json", self.area / ".agents/skills" / upgrade.ENTRY]
        before = [p.read_bytes() for p in paths]
        for header in (b"name: [", b"name: different-skill", b"description: ''", b"description: [invalid]"):
            with self.subTest(header=header):
                original = b"name: grill-with-docs" if header.startswith(b"name:") else b"description: Run the interview"
                self.package[upgrade.ENTRY] = ENTRY.replace(original, header)
                with self.assertRaisesRegex(ValueError, "entry"):
                    upgrade.adopt(self.area, "2"*40, self.package, self.ext)
                self.assertEqual([p.read_bytes() for p in paths], before)

    def test_unloadable_selected_helper_keeps_entry_receipt_and_prior_dependency(self):
        self.apply()
        paths = [self.area / ".grill-upgrade.json", self.area / ".agents/skills" / upgrade.ENTRY,
                 self.area / ".agents/skills/grilling/SKILL.md"]
        before = [p.read_bytes() for p in paths]
        for bad in (b"", b"new upstream text", b"---\nname: [\n---\nBad YAML",
                    helper("other-skill", "Wrong identity."), helper("grilling", "<!-- no instructions -->")):
            with self.subTest(payload=bad):
                self.package["grilling/SKILL.md"] = bad
                with self.assertRaisesRegex(ValueError, "dependency"):
                    upgrade.adopt(self.area, "2"*40, self.package, self.ext)
                self.assertEqual([p.read_bytes() for p in paths], before)

    def test_changed_revision_replaces_official_files_and_preserves_interview(self):
        self.apply()
        record = self.area / "interview.md"
        record.write_bytes(b"old answers")
        other = self.area / ".agents/skills/other/SKILL.md"
        other.parent.mkdir()
        other.write_bytes(b"unrelated")
        self.package["grilling/SKILL.md"] = helper("grilling", "Ask updated questions.")
        result = upgrade.adopt(self.area, "2"*40, self.package, self.ext)
        self.assertEqual(result["result"], "upgraded")
        self.assertEqual((self.area / ".agents/skills/grilling/SKILL.md").read_bytes(), self.package["grilling/SKILL.md"])
        self.assertEqual(record.read_bytes(), b"old answers")
        self.assertEqual(other.read_bytes(), b"unrelated")
