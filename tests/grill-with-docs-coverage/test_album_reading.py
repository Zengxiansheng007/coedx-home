"""Read the fixed #276 examples without relying on rendered images or diagrams."""
from pathlib import Path
import unittest

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / 'evidence/prd-reading-273/276'
ALBUM = SAMPLE / 'album.md'
NOTES = SAMPLE / 'open-question.md'
RUN = SAMPLE / 'RUN.md'
GUIDE = ROOT / '.agents/skills/grill-with-docs/references/examples-and-figures.md'


def visible_blocks(path):
    """Plain Markdown reader. Keep table lines, verbatim text and visible labels."""
    for token in MarkdownIt().parse(path.read_text('utf8')):
        if token.type == 'inline':
            yield ''.join('\n' if child.type == 'softbreak' else child.content
                          for child in token.children if child.type in ('text', 'code_inline', 'softbreak'))
        elif token.type == 'fence' and token.info == 'text':
            yield token.content.strip()


def table(path, header):
    for block in visible_blocks(path):
        if block.startswith('| ' + header):
            return [tuple(cell.strip() for cell in line.strip('|').split('|'))
                    for line in block.splitlines()[2:]]
    raise AssertionError(f'Missing table in {path.name}: {header}')


class AlbumReadingTests(unittest.TestCase):
    def test_explicit_limit_and_first_disallowed_selection_are_one_rule(self):
        self.assertIn('相册选图\n  maxSelectNum = 9\n    最多可选 9 张图，选第 10 张提示「至多可支持 9 个文件」',
                      list(visible_blocks(ALBUM)))

    def test_prompt_only_brief_stops_for_a_decision_without_borrowing_values(self):
        blocks = list(visible_blocks(NOTES))
        self.assertNotRegex('\n'.join(blocks), r'[\d九十]+\s*(?:张|个文件)|至多可支持|maxSelectNum')
        notes = '\n'.join(block for block in blocks if not block.startswith('假设示例'))
        self.assertIn('超过上限时显示数量超限提示', notes)
        self.assertIn('最多允许选择多少张', notes)
        self.assertIn('是否需要逐字核对', notes)
        self.assertIn('未回复', notes)

    def test_both_modes_are_readable_without_diagrams(self):
        for page in (ALBUM, GUIDE):
            with self.subTest(page=page.name):
                self.assertIn('url 未传或传空字符串', '\n'.join(visible_blocks(page)))
                self.assertCountEqual(table(page, '调用方式 | 两种输入各自应得到的结果 |'), [
                    ('方式 0', '回参报错，且无本次上传请求'),
                    ('方式 1', '正常返回可解码的 Base64 图片'),
                ])

    def test_separate_coverage_for_omission_and_empty_string(self):
        self.assertCountEqual(table(RUN, '调用方式 | url 未传 | url 传空字符串 |'), [
            ('方式 0', 'HM-UP-055', 'HM-UP-056'),
            ('方式 1', 'HM-UP-066', 'HM-UP-067'),
        ])

    def test_format_list_and_integrity_belong_in_the_output_itself(self):
        body = list(visible_blocks(ALBUM))
        self.assertIn('相册选图\n  单图格式\n    支持 GIF、BMP、JPG、PNG、JPEG，上传或回传后的文件内容与原图一致', body)
        self.assertNotRegex('\n'.join(body), r'SHA-256|HM-UP-')

    def test_optional_figure_agrees_with_the_reader_table(self):
        figures = [t.content for t in MarkdownIt().parse(RUN.read_text('utf8'))
                   if t.type == 'fence' and t.info == 'mermaid']
        self.assertEqual(len(figures), 1)
        zero, one = table(ALBUM, '调用方式 |')
        self.assertEqual(figures[0].split(), f"""
            flowchart LR
            A[ url 未传或传空字符串 ] -->|{zero[0]}| B[{zero[1]}]
            A -->|{one[0]}| C[{one[1]}]
        """.split())
