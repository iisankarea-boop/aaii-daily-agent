from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.zixun.weekly import build_weekly_context


def main() -> None:
    parser = argparse.ArgumentParser(description="Build weekly context for the AI weekly report.")
    parser.add_argument(
        "--end-date",
        default=date.today().isoformat(),
        help="Inclusive week end date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--days",
        type=int,
        help="Use a rolling window with this many days ending at --end-date.",
    )
    args = parser.parse_args()

    result = build_weekly_context(Path.cwd(), args.end_date, args.days)
    print(f"context: {result.context_path}")
    print(f"range: {result.start_date} to {result.end_date}")
    print(f"days: {result.day_count}")


if __name__ == "__main__":
    main()
