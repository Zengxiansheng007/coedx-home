"""Rendered navigation from the public writing template and its reading exercises."""
from pathlib import Path
import unittest
from xml.etree import ElementTree

from markdown_it import MarkdownIt


ROOT = Path(__file__).resolve().parents[2]
MD = MarkdownIt("commonmark")


def rendered(markdown):
    return ElementTree.fromstring("<article>" + MD.render(markdown) + "</article>")


class ChapterNavigation(unittest.TestCase):
    def check_long_document(self, markdown):
        doc = rendered(markdown)
        self.assertEqual([doc[0]], doc.findall("h1"))
        chapters = doc.findall("h2")
        self.assertGreaterEqual(len(chapters), 3)
        blocks = list(doc)
        # The first local links after the overview must land immediately before
        # the corresponding chapter headings, even when the author moves a chapter.
        toc = next(p for p in doc if any(a.get("href", "").startswith("#") for a in p.iter("a")))
        self.assertGreater(blocks.index(toc), blocks.index(chapters[0]) + 1)
        self.assertLess(blocks.index(toc), blocks.index(chapters[1]))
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
                self.check_long_document(templates[0])
