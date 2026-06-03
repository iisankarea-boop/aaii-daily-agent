from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.zixun.render import render_markdown_to_html


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a local Markdown report to HTML.")
    parser.add_argument("markdown", type=Path, help="Path to a Markdown report.")
    parser.add_argument("html", type=Path, nargs="?", help="Output HTML path.")
    args = parser.parse_args()

    output = args.html or args.markdown.with_suffix(".html")
    render_markdown_to_html(args.markdown, output)
    print(f"html: {output}")


if __name__ == "__main__":
    main()
