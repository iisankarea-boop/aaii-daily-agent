from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class WeeklyContextResult:
    context_path: str
    start_date: str
    end_date: str
    day_count: int


def weekly_date_range(end_date: str, days: int = 7) -> tuple[str, str]:
    if days < 1:
        raise ValueError("days must be at least 1")
    end = date.fromisoformat(end_date)
    start = end - timedelta(days=days - 1)
    return start.isoformat(), end.isoformat()


def completed_week_date_range(anchor_date: str) -> tuple[str, str]:
    anchor = date.fromisoformat(anchor_date)
    current_week_start = anchor - timedelta(days=anchor.weekday())
    end = current_week_start - timedelta(days=1)
    start = end - timedelta(days=6)
    return start.isoformat(), end.isoformat()


def build_weekly_context(root: Path, end_date: str, days: int | None = None) -> WeeklyContextResult:
    if days is None:
        start_date, range_end = completed_week_date_range(end_date)
    else:
        start_date, range_end = weekly_date_range(end_date, days)
    dates = _date_strings(start_date, range_end)
    output_dir = root / "data" / "weekly"
    output_dir.mkdir(parents=True, exist_ok=True)
    context_path = output_dir / f"{start_date}_to_{range_end}-context.md"
    context_path.write_text(_build_context(root, start_date, range_end, dates), encoding="utf-8")
    return WeeklyContextResult(str(context_path), start_date, range_end, len(dates))


def _date_strings(start_date: str, end_date: str) -> list[str]:
    current = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    values: list[str] = []
    while current <= end:
        values.append(current.isoformat())
        current += timedelta(days=1)
    return values


def _build_context(root: Path, start_date: str, end_date: str, dates: list[str]) -> str:
    lines = [
        f"# AI Weekly Context {start_date} to {end_date}",
        "",
        "## Purpose",
        "- Summarize one week of local AI daily materials.",
        "- Highlight early Agent engineering signals: prompts, skills, MCP, harness, runtime, sandbox, memory, eval, security, observability, and cost.",
        "",
        "## Days",
    ]
    missing: list[str] = []

    for day in dates:
        raw_path = root / "data" / "raw" / f"{day}.json"
        report_path = root / "reports" / f"{day}.md"
        if not raw_path.exists() and not report_path.exists():
            missing.append(day)
            continue

        lines.extend(["", f"### {day}"])
        if raw_path.exists():
            raw = json.loads(raw_path.read_text(encoding="utf-8"))
            lines.extend(_render_raw_summary(raw))
        else:
            lines.append("- Raw JSON: missing")

        if report_path.exists():
            lines.extend(["", "#### Daily Report Excerpt", _excerpt_report(report_path)])
        else:
            lines.append("- Daily report: missing")

    lines.extend(["", "## Missing Days"])
    if missing:
        lines.extend(f"- {day}" for day in missing)
    else:
        lines.append("- None")
    lines.append("")
    return "\n".join(lines)


def _render_raw_summary(raw: dict[str, Any]) -> list[str]:
    lines = ["#### Source Runs"]
    for run in raw.get("source_runs", []):
        lines.append(f"- {run.get('source')}: {run.get('status')} ({run.get('item_count', 0)})")

    lines.extend(["", "#### Collected Items"])
    items = raw.get("items", [])
    if not items:
        lines.append("- No items collected.")
    for item in items[:40]:
        metadata = item.get("metadata") or {}
        stars = _format_stars(metadata)
        suffix = f" {stars}" if stars else ""
        lines.append(
            f"- [{item.get('title', 'Untitled')}]({item.get('url', '')}) "
            f"[{item.get('source', 'unknown')}] {item.get('summary', '')}{suffix}"
        )
    if len(items) > 40:
        lines.append(f"- ... {len(items) - 40} more items omitted from context.")
    return lines


def _format_stars(metadata: dict[str, Any]) -> str:
    parts = []
    if "stars" in metadata:
        parts.append(f"stars={metadata['stars']}")
    if "stars_today" in metadata:
        parts.append(f"stars_today={metadata['stars_today']}")
    return "(" + ", ".join(parts) + ")" if parts else ""


def _excerpt_report(report_path: Path) -> str:
    text = report_path.read_text(encoding="utf-8").strip()
    if len(text) <= 6000:
        return text
    return text[:6000].rstrip() + "\n\n... excerpt truncated ..."
