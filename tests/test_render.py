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
            md.write_text("# Today\n\n- Agent <tool>\n", encoding="utf-8")

            render_markdown_to_html(md, html)

            content = html.read_text(encoding="utf-8")

        self.assertIn("<h1>Today</h1>", content)
        self.assertIn("Agent &lt;tool&gt;", content)

    def test_render_markdown_table_as_html_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            md = root / "report.md"
            html = root / "report.html"
            md.write_text(
                "| Project | Score | Verdict |\n"
                "|---|---:|---|\n"
                "| Lite Harness | 4 | Try today |\n",
                encoding="utf-8",
            )

            render_markdown_to_html(md, html)

            content = html.read_text(encoding="utf-8")

        self.assertIn("<table>", content)
        self.assertIn("<th>Project</th>", content)
        self.assertIn("<td>Lite Harness</td>", content)
        self.assertNotIn("<p>| Project | Score | Verdict |</p>", content)
