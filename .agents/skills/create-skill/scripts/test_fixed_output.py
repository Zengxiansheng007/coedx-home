"""Issue 252. Exercise generated packages and the independent reply CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
VALID = "## 结论\n\n一项失败\n\n## 证据\n\n导出失败\n\n## 待处理项\n\n复核\n"
NAMES = ["结论", "证据", "待处理项"]


class OutputTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        self.skill = self.work / "export-results"
        self.skill.mkdir()
        self.brief = self.skill / "SKILL.md"
        self.brief.write_text(
            "---\nname: export-results\ndescription: Use when asked to report export results "
            "from verified observations and a supplied business format.\n---\n"
            "# Export results\n\nUse the supplied facts.\n\n## Validation\n\n"
            "Check the report.\n\n## Safety\n\nUse authorized files only.\n", encoding="utf8")
        self.spec = self.work / "report.json"
        self.tool = self.skill / "scripts/fixed_output.py"
        self.rules = self.skill / "assets/report.json"
        self.file = self.work / "成稿.md"

    def rules_for(self, fmt, names=NAMES, **options):
        self.spec.write_text(json.dumps(dict(format=fmt, fields=names, **options)),
                             encoding="utf8")

    def call(self, script, *args, code=0):
        r = subprocess.run([sys.executable, "-B", "-X", "utf8", str(script), *map(str, args)],
                           cwd=self.work, capture_output=True, encoding="utf8", timeout=20)
        self.assertEqual(r.returncode, code, (r.stdout, r.stderr))
        return r.stderr if code else r.stdout

    def prepare(self, *opts, code=0):
        return self.call(SCRIPTS / "prepare_output.py", self.spec, self.skill, *opts, code=code)

    def test_markdown_delivery(self):
        self.rules_for("markdown")
        self.prepare()
        self.assertIn("scripts/fixed_output.py", self.brief.read_text(encoding="utf8"))
        self.call(SCRIPTS / "validate_create_skill.py", self.skill)
        self.call(self.tool, "init", self.rules, self.file)
        draft = self.file.read_text(encoding="utf8")
        self.assertEqual(draft, "## 结论\n\n{{TODO}}\n\n## 证据\n\n{{TODO}}\n\n## 待处理项\n\n{{TODO}}\n")
        missing = VALID.replace("## 证据\n\n导出失败\n\n", "")
        self.file.write_text(missing, encoding="utf8")
        error = self.call(self.tool, "check", self.rules, self.file, code=1)
        self.assertIn("证据", error)
        self.assertIn("成稿.md", error)
        self.assertEqual(self.file.read_text(encoding="utf8"), missing)
        self.file.write_text(VALID, encoding="utf8")
        self.assertIn("VALID", self.call(self.tool, "check", self.rules, self.file))
        other = self.work / "下一份.md"
        self.call(self.tool, "init", self.rules, other)
        self.assertEqual(other.read_text(encoding="utf8"), draft)
        self.assertEqual(self.file.read_text(encoding="utf8"), VALID)

    def test_json_reuse(self):
        self.rules_for("json", [{"name": "failed_count", "type": "integer"}, "description"])
        scripts = self.skill / "scripts"
        scripts.mkdir()
        provider = scripts / "existing.py"
        provider.write_text(
            "import json, sys\nfrom pathlib import Path\np=Path(sys.argv[1])\n"
            "v=json.loads(p.read_text(encoding='utf8'))\n"
            "p.with_suffix('.called').touch()\n"
            "sys.exit(0 if type(v.get('failed_count')) is int else 1)\n", encoding="utf8")
        good = self.work / "good.json"
        bad = self.work / "bad.json"
        good.write_text('{"description":"export","failed_count":1}', encoding="utf8")
        bad.write_text('{"description":"export","failed_count":"1"}', encoding="utf8")
        self.prepare("--validator", provider, "--good", good, "--bad", bad)
        self.call(self.tool, "init", self.rules, self.file)
        draft = json.loads(self.file.read_text(encoding="utf8"))
        self.assertEqual(draft, {"failed_count": "{{TODO}}", "description": "{{TODO}}"})
        for value in ('"1"', 'true', '1.0', 'NaN', 'null'):
            self.file.write_text('{"failed_count":'+value+',"description":"export"}', encoding="utf8")
            error = self.call(self.tool, "check", self.rules, self.file, "--validator", provider, code=1)
            if value != 'NaN':
                self.assertIn("failed_count", error)
        self.file.write_bytes(good.read_bytes())
        self.call(self.tool, "check", self.rules, self.file, "--validator", provider)
        self.assertTrue(self.file.with_suffix(".called").exists())
        self.file.write_bytes(bad.read_bytes())
        self.assertIn("failed_count", self.call(self.tool, "check", self.rules, self.file,
                                                "--validator", provider, code=1))

    def test_actual_reply(self):
        self.rules_for("chat")
        tool = SCRIPTS / "fixed_output.py"
        self.call(tool, "init", self.spec, self.file)
        self.assertEqual(self.file.read_text(encoding="utf8"),
                         "**结论**　{{TODO}}\n**证据**　{{TODO}}\n**待处理项**　{{TODO}}\n")
        source = self.work / "data.json"
        source.write_text('{"结论":"1 条失败","证据":"导出失败","待处理项":"复核 T-03"}', encoding="utf8")
        block = "**结论**　1 条失败\n**证据**　导出失败\n**待处理项**　复核 T-03\n"
        for bad in (block.replace("**证据**　导出失败\n", ""), block.replace("导出失败", "已通过"),
                    block + "**证据**　另一项\n", block.replace("复核 T-03", "{{TODO}}")):
            self.file.write_text(bad, encoding="utf8")
            error = self.call(tool, "show", self.spec, self.file, "--source", source, code=1)
            self.assertIn("INVALID", error)
            self.assertNotIn("1 条失败", error)
        self.file.write_text(block, encoding="utf8")
        self.assertEqual(self.call(tool, "show", self.spec, self.file, "--source", source), block)
        self.prepare()
        self.assertIn("show assets/report.json", self.brief.read_text(encoding="utf8"))
        self.assertEqual(self.call(self.tool, "show", self.rules, self.file), block)

    def test_resume(self):
        for fmt, correct in (("markdown", "## 复现步骤\n\n点导出\n\n## 实际结果\n\n失败\n"),
                             ("chat", "**复现步骤**　点导出\n**实际结果**　失败\n")):
            self.rules_for(fmt, ["复现步骤", "实际结果"])
            draft = self.work / fmt
            tool = SCRIPTS / "fixed_output.py"
            self.call(tool, "init", self.spec, draft)
            partial = correct.replace("失败", "{{TODO}}")
            draft.write_text(partial, encoding="utf8")
            action = "show" if fmt == "chat" else "check"
            error = self.call(tool, action, self.spec, draft, "--missing", "实际结果", code=2)
            self.assertIn("INCOMPLETE", error)
            self.assertIn("实际结果", error)
            self.assertIn("实际结果", self.call(tool, action, self.spec, draft, code=1))
            self.call(tool, "init", self.spec, draft, code=2)
            self.assertEqual(draft.read_text(encoding="utf8"), partial)
            draft.write_text(partial.replace("{{TODO}}", "失败"), encoding="utf8")
            rules = json.loads(self.spec.read_text(encoding="utf8"))
            rules["providers"] = {"validator": "0"*64}
            self.spec.write_text(json.dumps(rules), encoding="utf8")
            error = self.call(tool, action, self.spec, draft, code=2)
            self.assertIn("validator", error)
            self.assertEqual(draft.read_text(encoding="utf8"), correct)
            self.rules_for(fmt, ["复现步骤", "实际结果"])
            self.call(tool, action, self.spec, draft)

    def test_object_freshness(self):
        self.rules_for("markdown")
        tool = SCRIPTS / "fixed_output.py"
        self.file.write_text(VALID, encoding="utf8")
        md = self.call(tool, "check", self.spec, self.file).split()[1]
        chat = self.work / "chat.json"
        block = self.work / "reply.txt"
        chat.write_text('{"format":"chat","fields":["结论","证据"]}', encoding="utf8")
        block.write_text("**结论**　失败\n**证据**　E23\n", encoding="utf8")
        current = self.call(tool, "check", chat, block).split()[1]
        (self.work / "link.txt").write_text("说明及链接", encoding="utf8")
        self.assertIn("UNCHANGED", self.call(tool, "compare", chat, block, "--stamp", current))
        self.file.write_text("## 结论\n\n失败\n", encoding="utf8")
        self.assertIn("STALE", self.call(tool, "compare", self.spec, self.file, "--stamp", md, code=1))
        self.assertIn("证据", self.call(tool, "check", self.spec, self.file, code=1))
        self.assertIn("UNCHANGED", self.call(tool, "compare", chat, block, "--stamp", current))
        self.file.write_text(VALID, encoding="utf8")
        self.call(tool, "check", self.spec, self.file)
        block.write_text("**证据**　E23\n**结论**　失败\n", encoding="utf8")
        self.call(tool, "compare", chat, block, "--stamp", current, code=1)
        self.assertIn("expected", self.call(tool, "show", chat, block, code=1))
        block.write_text("**结论**　失败\n**证据**　E24\n", encoding="utf8")
        self.call(tool, "compare", chat, block, "--stamp", current, code=1)
        self.assertEqual(self.call(tool, "show", chat, block), "**结论**　失败\n**证据**　E24\n")
        other = self.work / "other.md"
        other.write_bytes(self.file.read_bytes())
        self.call(tool, "compare", self.spec, other, "--stamp", md, code=1)

    def test_generator_and_negative_probes(self):
        self.rules_for("json", [{"name":"failed_count", "type":"integer"}])
        scripts = self.skill / "scripts"
        scripts.mkdir()
        generator = scripts / "generator.py"
        generator.write_text(
            "import sys\nfrom pathlib import Path\n"
            "Path(sys.argv[1]).write_text('{\"failed_count\":1}')\n", encoding="utf8")
        before = self.brief.read_bytes()
        self.prepare("--generator", generator, code=2)
        self.assertEqual(before, self.brief.read_bytes())
        generator.write_text(
            "import sys\nfrom pathlib import Path\n"
            "Path(sys.argv[1]).write_text('{\"failed_count\":\"{{TODO}}\"}')\n", encoding="utf8")
        self.prepare("--generator", generator)
        self.call(self.tool, "init", self.rules, self.file, "--generator", generator)
        self.assertEqual(self.file.read_text(encoding="utf8"), '{"failed_count":"{{TODO}}"}')
        self.file.write_text('{"failed_count":1}', encoding="utf8")
        self.call(self.tool, "check", self.rules, self.file)
        generator.write_text("raise RuntimeError()", encoding="utf8")
        self.assertIn("changed", self.call(self.tool, "init", self.rules,
                                          self.work / "next", "--generator", generator, code=2))

    def test_markdown_structure(self):
        self.rules_for("markdown", ["复现步骤", "实际结果"])
        runner = SCRIPTS / "fixed_output.py"
        self.prepare()
        before = self.brief.read_bytes()
        self.prepare(code=2)
        self.assertEqual(before, self.brief.read_bytes())
        for wrong in ("## 复现步骤\n\n~~~\n## 实际结果\n~~~",
                      "## 复现步骤\n\n测试\n\n## 实际结果\n\n<!-- hidden -->",
                      "## 实际结果\n\n失败\n\n## 复现步骤\n\n导出",
                      "## 复现步骤\n\n导出\n\n## 实际结果\n\n{{TODO}}"):
            self.file.write_text(wrong, encoding="utf8")
            self.call(runner, "check", self.spec, self.file, code=1)
            self.assertEqual(self.file.read_text(encoding="utf8"), wrong)

    def test_markdown_comment_boundaries(self):
        self.rules_for("markdown", ["证据"])
        self.prepare()
        def check(body, code):
            self.file.write_text("## 证据\n\n" + body, encoding="utf8")
            return self.call(self.tool, "check", self.rules, self.file, code=code)

        for body in ("~~~html\n<!-- {{TODO}} -->\n~~~",
                     "~~~html\n<!--\n~~~\n\n{{TODO}}",
                     "    <!-- {{TODO}} -->",
                     "示例 `<!-- {{TODO}} -->`",
                     "<!-- hidden -->\n\n<!-- hidden -->"):
            with self.subTest(body=body):
                self.assertIn("证据", check(body, 1))
        for body in ("~~~html\n<!-- example -->\n~~~", "    <!-- example -->",
                     "完成 <!-- {{TODO}} -->", "<!-- {{TODO}} -->\n\n可见结果"):
            with self.subTest(body=body):
                self.assertIn("VALID", check(body, 0))

    def test_reviewed_validator_diagnostics(self):
        self.rules_for("json", [{"name": "count", "type": "integer"}])
        scripts = self.skill / "scripts"
        scripts.mkdir()
        checker = scripts / "limit.py"
        checker.write_text(
            "import json, sys\nfrom pathlib import Path\n"
            "v = json.loads(Path(sys.argv[1]).read_bytes())['count']\n"
            "if type(v) is not int or v > 5:\n"
            "    print('count: must be an integer at most 5', "
            "file=sys.stdout if v == 11 else sys.stderr)\n"
            "    raise SystemExit(1)\n"
            "print('private success message')\n", encoding="utf8")
        good, bad = self.work / "ok.json", self.work / "bad.json"
        good.write_text('{"count":1}', encoding="utf8")
        bad.write_text('{"count":"1"}', encoding="utf8")
        self.prepare("--validator", checker, "--good", good, "--bad", bad)
        for count in (10, 11):
            with self.subTest(count=count):
                self.file.write_text(json.dumps({"count": count}), encoding="utf8")
                error = self.call(self.tool, "check", self.rules, self.file,
                                  "--validator", checker, code=1)
                self.assertIn("count: must be an integer at most 5", error)
        result = self.call(self.tool, "check", self.rules, good, "--validator", checker)
        self.assertNotIn("private success message", result)

    def test_invalid_and_optional_fields(self):
        self.rules_for("json", [{"name":"count", "type":"integer"},
                                {"name":"note", "required":False}])
        self.prepare()
        self.call(self.tool,"init",self.rules,self.file)
        self.assertEqual(json.loads(self.file.read_bytes()), {"count": "{{TODO}}"})
        for wrong in ('{}', '{"count":null}', '{"count":0,"count":1}', '{"count":1,"extra":1}'):
            self.file.write_text(wrong, encoding="utf8")
            self.call(self.tool, "check", self.rules, self.file, code=1)
        self.file.write_text('{"count":0}', encoding="utf8")
        self.call(self.tool, "check", self.rules, self.file)
        self.rules_for("json", ["count", "count"])
        self.assertIn("INCOMPLETE", self.call(self.tool, "check", self.spec, self.file, code=2))

    def test_incompatible_validator(self):
        self.rules_for("json", [{"name": "count", "type":"integer"}])
        scripts = self.skill / "scripts"
        scripts.mkdir()
        checker = scripts / "check.py"
        checker.write_text("raise SystemExit(0)", encoding="utf8")
        good, bad = self.work / "ok.json", self.work / "bad.json"
        good.write_text('{"count":0}', encoding="utf8")
        bad.write_text('{"count":"0"}', encoding="utf8")
        self.assertIn("incompatible", self.prepare("--validator", checker, "--good", good,
                                                   "--bad", bad, code=2))
        self.assertFalse(self.rules.exists())
