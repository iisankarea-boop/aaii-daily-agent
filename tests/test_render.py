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

    def test_render_markdown_uses_report_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            md = root / "report.md"
            html = root / "report.html"
            md.write_text(
                "# AI 工程日报 2026-06-05\n\n"
                "## 今日结论\n\n"
                "1. Agent workflow matters.\n\n"
                "## 项目雷达评分\n\n"
                "| Project | Score |\n"
                "|---|---:|\n"
                "| headroom | 5 |\n",
                encoding="utf-8",
            )

            render_markdown_to_html(md, html)

            content = html.read_text(encoding="utf-8")

        self.assertIn('class="report-shell"', content)
        self.assertIn('class="report-nav"', content)
        self.assertIn('class="report-content"', content)
        self.assertIn('class="section-card"', content)
        self.assertIn('class="table-scroll"', content)
        self.assertIn('href="#', content)

    def test_render_markdown_uses_research_briefing_design(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            md = root / "weekly.md"
            html = root / "weekly.html"
            md.write_text(
                "# AI 工程周报 2026-06-01 至 2026-06-07\n\n"
                "## Agent 发展方向雷达\n\n"
                "1. **Harness / runtime** matters for `Agent` work.\n\n"
                "| Signal | Score |\n"
                "|---|---:|\n"
                "| MCP | 5 |\n",
                encoding="utf-8",
            )

            render_markdown_to_html(md, html)

            content = html.read_text(encoding="utf-8")

        self.assertIn('class="report-masthead"', content)
        self.assertIn('class="report-kicker"', content)
        self.assertIn('class="report-meta"', content)
        self.assertIn('class="section-index"', content)
        self.assertIn('class="briefing-rule"', content)
        self.assertIn("<strong>Harness / runtime</strong>", content)
        self.assertIn("<code>Agent</code>", content)
        self.assertNotIn("**Harness / runtime**", content)
