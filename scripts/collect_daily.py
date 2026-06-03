from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.zixun.collector import collect_daily


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect raw signals for the AI daily report.")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date in YYYY-MM-DD format.")
    args = parser.parse_args()

    result = collect_daily(Path.cwd(), args.date)
    print(f"raw: {result.raw_path}")
    print(f"brief: {result.digest_path}")
    print(f"items: {result.item_count}")


if __name__ == "__main__":
    main()
