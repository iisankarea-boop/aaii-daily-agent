from __future__ import annotations

from html import escape
from pathlib import Path
import re


def render_markdown_to_html(markdown_path: Path, html_path: Path) -> None:
    markdown = markdown_path.read_text(encoding="utf-8")
    title = _extract_title(markdown) or markdown_path.stem
    body = _render_markdown(markdown)
    nav = _render_nav(markdown)
    html = _html_document(title, body, nav)
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html, encoding="utf-8")


def _render_markdown(markdown: str) -> str:
    lines = markdown.splitlines()
    html_lines: list[str] = []
    in_list = False
    in_code = False
    in_section = False
    section_count = 0
    code_lines: list[str] = []
    i = 0

    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            if in_code:
                html_lines.append("<pre><code>" + escape("\n".join(code_lines)) + "</code></pre>")
                code_lines = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if not line.strip():
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            i += 1
            continue

        if _is_table_start(lines, i):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            table_lines = [line, lines[i + 1]]
            i += 2
            while i < len(lines) and _is_table_row(lines[i]):
                table_lines.append(lines[i])
                i += 1
            html_lines.append('<div class="table-scroll">')
            html_lines.append(_render_table(table_lines))
            html_lines.append("</div>")
            continue

        if line.startswith("#"):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            level = len(line) - len(line.lstrip("#"))
            text = line[level:].strip()
            if level == 1:
                i += 1
                continue
            if level == 1 and in_section:
                html_lines.append("</section>")
                in_section = False
            if level == 2:
                if in_section:
                    html_lines.append("</section>")
                section_count += 1
                html_lines.append(f'<section class="section-card" id="{_section_id(section_count)}">')
                in_section = True
            html_lines.append(f"<h{level}>{_inline(text)}</h{level}>")
            i += 1
            continue

        if line.startswith("- "):
            if not in_list:
                html_lines.append("<ul>")
                in_list = True
            html_lines.append(f"<li>{_inline(line[2:].strip())}</li>")
            i += 1
            continue

        if in_list:
            html_lines.append("</ul>")
            in_list = False
        html_lines.append(f"<p>{_inline(line.strip())}</p>")
        i += 1

    if in_code:
        html_lines.append("<pre><code>" + escape("\n".join(code_lines)) + "</code></pre>")
    if in_list:
        html_lines.append("</ul>")
    if in_section:
        html_lines.append("</section>")
    return "\n".join(html_lines)


def _inline(text: str) -> str:
    escaped = escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    return re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',
        escaped,
    )


def _extract_title(markdown: str) -> str | None:
    for line in markdown.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def _render_nav(markdown: str) -> str:
    headings = []
    for line in markdown.splitlines():
        if line.startswith("## ") and not line.startswith("### "):
            headings.append(line[3:].strip())
    if not headings:
        return ""
    lines = [
        '<nav class="report-nav" aria-label="报告目录">',
        '<div class="section-index">',
        "<strong>目录</strong>",
        "<ol>",
    ]
    for index, heading in enumerate(headings, start=1):
        lines.append(f'<li><a href="#{_section_id(index)}">{_inline(heading)}</a></li>')
    lines.extend(["</ol>", "</div>", "</nav>"])
    return "\n".join(lines)


def _section_id(index: int) -> str:
    return f"section-{index}"


def _is_table_start(lines: list[str], index: int) -> bool:
    if index + 1 >= len(lines):
        return False
    return _is_table_row(lines[index]) and _is_table_separator(lines[index + 1])


def _is_table_row(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith("|") and stripped.endswith("|") and stripped.count("|") >= 2


def _is_table_separator(line: str) -> bool:
    if not _is_table_row(line):
        return False
    cells = _split_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells)


def _split_table_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _render_table(table_lines: list[str]) -> str:
    headers = _split_table_row(table_lines[0])
    body_rows = [_split_table_row(line) for line in table_lines[2:]]
    lines = ["<table>", "<thead>", "<tr>"]
    lines.extend(f"<th>{_inline(cell)}</th>" for cell in headers)
    lines.extend(["</tr>", "</thead>", "<tbody>"])
    for row in body_rows:
        lines.append("<tr>")
        lines.extend(f"<td>{_inline(cell)}</td>" for cell in row)
        lines.append("</tr>")
    lines.extend(["</tbody>", "</table>"])
    return "\n".join(lines)


def _html_document(title: str, body: str, nav: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #eef1f4;
      --panel: #ffffff;
      --paper: #fbfcfd;
      --panel-soft: #f4f7fa;
      --ink: #111827;
      --text: #1f2937;
      --muted: #64748b;
      --faint: #94a3b8;
      --line: #d6dde6;
      --line-strong: #9aa8ba;
      --accent: #0f62fe;
      --accent-soft: #e7f0ff;
      --good: #047857;
      --warning: #b45309;
      --shadow: 0 18px 45px rgba(15, 23, 42, 0.07);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Aptos", "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
      line-height: 1.65;
      margin: 0;
      color: var(--text);
      background:
        linear-gradient(180deg, #f8fafc 0, rgba(248, 250, 252, 0) 320px),
        linear-gradient(90deg, rgba(15, 23, 42, 0.035) 1px, transparent 1px),
        var(--bg);
      background-size: auto, 44px 44px, auto;
    }}
    .report-shell {{
      display: grid;
      grid-template-columns: minmax(190px, 248px) minmax(0, 1020px);
      gap: 30px;
      max-width: 1340px;
      margin: 0 auto;
      padding: 26px 24px 76px;
    }}
    .report-nav {{
      position: sticky;
      top: 20px;
      align-self: start;
      max-height: calc(100vh - 40px);
      overflow: auto;
      padding: 16px;
      background: rgba(251, 252, 253, 0.88);
      border: 1px solid var(--line);
      border-radius: 12px;
      box-shadow: 0 12px 30px rgba(15, 23, 42, 0.06);
      backdrop-filter: blur(14px);
    }}
    .section-index {{
      border-top: 3px solid var(--ink);
      padding-top: 12px;
    }}
    .report-nav strong {{
      display: block;
      margin-bottom: 12px;
      font-family: "Cascadia Code", Consolas, monospace;
      font-size: 12px;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: var(--muted);
    }}
    .report-nav ol {{
      list-style: none;
      margin: 0;
      padding: 0;
    }}
    .report-nav li {{ margin: 0; }}
    .report-nav a {{
      display: block;
      padding: 8px 0;
      border-top: 1px solid rgba(148, 163, 184, 0.28);
      color: var(--ink);
      font-size: 13px;
      line-height: 1.35;
    }}
    .report-nav a:hover {{ color: var(--accent); text-decoration: none; }}
    .report-content {{
      min-width: 0;
    }}
    .report-masthead {{
      position: relative;
      margin: 0 0 20px;
      padding: 30px 34px 28px;
      background: var(--paper);
      border: 1px solid var(--line);
      border-top: 5px solid var(--ink);
      border-radius: 12px;
      box-shadow: var(--shadow);
    }}
    .report-masthead::after {{
      content: "";
      position: absolute;
      inset: 0;
      pointer-events: none;
      border-radius: 12px;
      background: linear-gradient(135deg, rgba(15, 98, 254, 0.08), transparent 42%);
    }}
    .report-kicker {{
      position: relative;
      z-index: 1;
      margin-bottom: 12px;
      font-family: "Cascadia Code", Consolas, monospace;
      font-size: 12px;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--accent);
    }}
    .report-meta {{
      position: relative;
      z-index: 1;
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 18px;
    }}
    .report-meta span {{
      display: inline-flex;
      align-items: center;
      min-height: 28px;
      padding: 4px 10px;
      border: 1px solid var(--line);
      border-radius: 999px;
      background: #ffffff;
      color: var(--muted);
      font-size: 12px;
      font-weight: 650;
    }}
    .briefing-rule {{
      width: 100%;
      height: 1px;
      margin: 18px 0 0;
      background: linear-gradient(90deg, var(--ink), var(--line), transparent);
    }}
    h1 {{
      position: relative;
      z-index: 1;
      margin: 0;
      max-width: 900px;
      color: var(--ink);
      font-size: clamp(30px, 4.6vw, 56px);
      letter-spacing: 0;
      line-height: 1.05;
    }}
    h2, h3 {{ line-height: 1.25; color: var(--ink); }}
    h2 {{
      margin: 0 0 18px;
      font-size: 23px;
    }}
    h3 {{
      margin: 28px 0 10px;
      font-size: 18px;
    }}
    p {{ margin: 10px 0; }}
    strong {{ color: var(--ink); font-weight: 750; }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    ul {{
      margin: 10px 0 14px;
      padding-left: 22px;
    }}
    li {{ margin: 6px 0; }}
    .section-card {{
      margin: 14px 0;
      padding: 24px 30px 26px;
      background: rgba(255, 255, 255, 0.92);
      border: 1px solid var(--line);
      border-radius: 12px;
      box-shadow: 0 8px 24px rgba(15, 23, 42, 0.045);
      scroll-margin-top: 24px;
    }}
    .section-card > h2:first-child {{
      display: flex;
      align-items: center;
      gap: 10px;
    }}
    .section-card > h2:first-child::before {{
      content: "";
      width: 24px;
      height: 2px;
      border-radius: 0;
      background: var(--accent);
      flex: 0 0 auto;
    }}
    .table-scroll {{
      width: 100%;
      overflow-x: auto;
      margin: 16px 0 24px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: var(--panel);
    }}
    table {{
      border-collapse: collapse;
      width: 100%;
      min-width: 680px;
      margin: 0;
      background: #ffffff;
    }}
    th, td {{
      border-bottom: 1px solid var(--line);
      padding: 11px 13px;
      text-align: left;
      vertical-align: top;
    }}
    tbody tr:hover {{ background: #f8fbff; }}
    tr:last-child td {{ border-bottom: 0; }}
    th {{
      background: #eef3f8;
      font-weight: 650;
      color: #334155;
      font-family: "Cascadia Code", Consolas, monospace;
      font-size: 12px;
      letter-spacing: 0.04em;
    }}
    pre {{
      overflow-x: auto;
      background: #0f172a;
      color: #f2f4f7;
      border: 1px solid #1d2939;
      padding: 14px 16px;
      border-radius: 10px;
    }}
    code {{
      font-family: "Cascadia Code", Consolas, monospace;
      font-size: 0.92em;
      padding: 0.1em 0.35em;
      border: 1px solid rgba(15, 98, 254, 0.18);
      border-radius: 6px;
      background: var(--accent-soft);
      color: #0f3d91;
    }}
    pre code {{
      padding: 0;
      border: 0;
      background: transparent;
      color: inherit;
    }}
    @media (max-width: 880px) {{
      .report-shell {{
        display: block;
        padding: 18px 14px 48px;
      }}
      .report-nav {{
        position: static;
        margin-bottom: 16px;
        max-height: none;
      }}
      .report-masthead {{
        padding: 22px;
      }}
      h1 {{
        font-size: 30px;
      }}
      .section-card {{
        padding: 20px;
      }}
    }}
  </style>
</head>
<body>
<div class="report-shell">
{nav}
<main class="report-content">
<header class="report-masthead">
<div class="report-kicker">AI Intelligence Briefing</div>
<h1>{escape(title)}</h1>
<div class="report-meta">
<span>Agent Radar</span>
<span>GitHub Trending</span>
<span>News + Open Source</span>
<span>Action Notes</span>
</div>
<div class="briefing-rule"></div>
</header>
{body}
</main>
</div>
</body>
</html>
"""
