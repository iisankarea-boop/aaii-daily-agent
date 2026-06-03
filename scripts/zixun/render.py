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

    for line in lines:
        if line.startswith("```"):
            if in_code:
                html_lines.append("<pre><code>" + escape("\n".join(code_lines)) + "</code></pre>")
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue

        if in_code:
            code_lines.append(line)
            continue

        if not line.strip():
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            continue

        if line.startswith("#"):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            level = len(line) - len(line.lstrip("#"))
            text = line[level:].strip()
            html_lines.append(f"<h{level}>{_inline(text)}</h{level}>")
            continue

        if line.startswith("- "):
            if not in_list:
                html_lines.append("<ul>")
                in_list = True
            html_lines.append(f"<li>{_inline(line[2:].strip())}</li>")
            continue

        if in_list:
            html_lines.append("</ul>")
            in_list = False
        html_lines.append(f"<p>{_inline(line.strip())}</p>")

    if in_code:
        html_lines.append("<pre><code>" + escape("\n".join(code_lines)) + "</code></pre>")
    if in_list:
        html_lines.append("</ul>")
    return "\n".join(html_lines)


def _inline(text: str) -> str:
    escaped = escape(text)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', escaped)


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
