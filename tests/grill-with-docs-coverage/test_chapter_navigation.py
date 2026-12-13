"""Rendered navigation from the public writing template and its reading exercises."""
from pathlib import Path
import unittest
from xml.etree import ElementTree

from markdown_it import MarkdownIt


ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "evidence/prd-reading-273/274"
MD = MarkdownIt("commonmark")


def rendered(markdown):
    return ElementTree.fromstring("<article>" + MD.render(markdown) + "</article>")


class ChapterNavigation(unittest.TestCase):
    def check_long_document(self, doc):
        self.assertEqual([doc[0]], doc.findall("h1"))
        chapters = doc.findall("h2")
        self.assertGreaterEqual(len(chapters), 3)
        blocks = list(doc)
        # Include all overview links, so a second copy of the TOC fails too.
        overview = blocks[blocks.index(chapters[0]) + 1:blocks.index(chapters[1])]
        contents = [p for p in overview if any(a.get("href", "").startswith("#") for a in p.iter("a"))]
        self.assertEqual(len(contents), 1, "Expected a single chapter list after the overview")
        toc = contents[0]
        self.assertGreater(overview.index(toc), 0)
        links = list(toc.iter("a"))
        self.assertEqual([h.text for h in chapters], [a.text for a in links])
        for n, (link, chapter) in enumerate(zip(links, chapters), 1):
            self.assertRegex(chapter.text, rf"^{n} .+")
            targets = [i for i, block in enumerate(doc)
                       for a in block.iter("a") if "#" + a.get("id", "") == link.get("href")]
            self.assertEqual(targets, [blocks.index(chapter) - 1], link.text)

    def test_both_entries_reach_a_usable_markdown_template(self):
        for folder in (".agents/skills", "skill-packages"):
            with self.subTest(entry=folder):
                skill = ROOT / folder / "grill-with-docs"
                entry = MD.parse((skill / "SKILL.md").read_text("utf8"))
                delivery, = [skill / a.attrGet("href") for t in entry for a in t.children or []
                             if a.type == "link_open" and a.attrGet("href").endswith("requirements-delivery.md")]
                templates = [t.content for t in MD.parse(delivery.read_text("utf8"))
                             if t.type == "fence" and t.info == "markdown" and t.content.startswith("# ")]
                self.assertTrue(templates, "No copyable PRD in the writing reference")
                self.check_long_document(rendered(templates[0]))

    def test_snooze_uses_a_toc_only_after_the_second_scenario(self):
        for project, version in (("project", "v0.1"), ("package", "v0.2")):
            with self.subTest(project=project):
                folder = EXAMPLES / project / "docs/requirements"
                self.assertEqual(list(folder.rglob("*.json")), [])
                markdown = (folder / "later.md").read_text("utf8")
                doc = rendered(markdown)
                self.assertEqual(doc[0].text, "这条讨论稍后再看")
                self.assertEqual(doc[1].tag, "blockquote")
                self.assertEqual(doc[1].findtext("p"), f"讨论待办 · 2026-12-13 · {version} · 待确认")
                self.assertNotRegex(markdown, r"REQ-002|AC-002|\{[^}]+\}")
                self.assertEqual([h.text for h in doc.findall("h2")],
                                 ["1 改动概览", "2 稍后提醒", "3 交付记录"])
                if project == "project":
                    self.assertFalse(doc.findall("h3"))
                    self.assertFalse([a for a in doc.iter("a") if a.get("href", "").startswith("#")])
                else:
                    self.check_long_document(doc)
                    self.assertEqual([e.text.split(" · ")[:2] for e in doc.iter("em")],
                                     [["REQ-001", "AC-001"], ["REQ-003", "AC-003"]])
                    self.assertEqual([h.text for h in doc.findall("h3")],
                                     ["2.1 首次设置", "2.2 推迟提醒"])
                    self.assertIn("> 编辑提示　评审时可用一条自己熟悉的讨论来对照。", markdown)

    def test_moving_a_chapter_updates_references_but_keeps_clause_identity(self):
        for filename, position in (("before.md", 3), ("after.md", 4)):
            with self.subTest(draft=filename):
                markdown = (EXAMPLES / filename).read_text("utf8")
                doc = rendered(markdown)
                self.check_long_document(doc)
                self.assertEqual(doc.findall("h2")[position - 1].text, f"{position} 接续与修改")
                self.assertEqual([h.text for h in doc.findall("h3")],
                                 [f"{position}.1 从阶段 6 继续", f"{position}.2 增删分支或细化预期"])
                self.assertEqual(doc.find("h4").text, f"{position}.2.1 只细化原分支")
                links = doc.findall(".//a[@href='#resume']")
                self.assertEqual([a.text for a in links],
                                 [f"{position} 接续与修改", f"第 {position} 章的 {position}.1 节"])
                # Check the source inside the task, bounded by the next chapter.
                section = list(doc).index(doc.findall("h3")[1])
                end = next((i for i, h in enumerate(doc) if i > section and h.tag == "h2"), len(doc))
                tags = [e.text for block in doc[section + 1:end] for e in block.iter("em")]
                self.assertEqual(tags, ["REQ-004 · AC-006 · 原访谈 Q004"])
