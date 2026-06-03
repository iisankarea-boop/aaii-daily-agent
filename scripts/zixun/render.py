from __future__ import annotations

from html import escape
from pathlib import Path
import re


def render_markdown_to_html(markdown_path: Path, html_path: Path) -> None:
    markdown = markdown_path.read_text(encoding="utf-8")
    body = _render_markdown(markdown)
    html = _html_document(markdown_path.stem, body)
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html, encoding="utf-8")


def _render_markdown(markdown: str) -> str:
    lines = markdown.splitlines()
    html_lines: list[str] = []
    in_list = False
    in_code = False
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
            html_lines.append(_render_table(table_lines))
            continue

        if line.startswith("#"):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            level = len(line) - len(line.lstrip("#"))
            text = line[level:].strip()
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
    return "\n".join(html_lines)


def _inline(text: str) -> str:
    escaped = escape(text)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', escaped)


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


def _html_document(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.65;
      margin: 0 auto;
      max-width: 920px;
      padding: 32px 20px 64px;
      color: #202124;
      background: #fafafa;
    }}
    h1, h2, h3 {{ line-height: 1.25; color: #111827; }}
    a {{ color: #0b57d0; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    li {{ margin: 6px 0; }}
    table {{
      border-collapse: collapse;
      width: 100%;
      margin: 16px 0 24px;
      background: #ffffff;
      border: 1px solid #dfe3e8;
    }}
    th, td {{
      border: 1px solid #dfe3e8;
      padding: 8px 10px;
      text-align: left;
      vertical-align: top;
    }}
    th {{
      background: #f1f3f4;
      font-weight: 650;
    }}
    pre {{
      overflow-x: auto;
      background: #f1f3f4;
      border: 1px solid #dfe3e8;
      padding: 12px;
      border-radius: 6px;
    }}
  </style>
</head>
<body>
{body}
</body>
</html>
"""
