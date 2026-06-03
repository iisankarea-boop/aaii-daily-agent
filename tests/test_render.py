from pathlib import Path
import tempfile
import unittest

from scripts.zixun.render import render_markdown_to_html


class RenderTests(unittest.TestCase):
    def test_render_markdown_to_html_escapes_text_and_keeps_headings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            md = root / "report.md"
            html = root / "report.html"
            md.write_text("# 今日结论\n\n- Agent <tool>\n", encoding="utf-8")

            render_markdown_to_html(md, html)

            content = html.read_text(encoding="utf-8")

        self.assertIn("<h1>今日结论</h1>", content)
        self.assertIn("Agent &lt;tool&gt;", content)
