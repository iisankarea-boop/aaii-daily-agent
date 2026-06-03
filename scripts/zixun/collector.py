from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Callable, Any

from scripts.zixun.config import load_config
from scripts.zixun.models import CollectionResult, SourceItem, SourceRun, dedupe_items

SourceFunction = Callable[[dict[str, Any], list[dict[str, Any]]], list[SourceItem]]


def collect_daily(
    root: Path,
    date_string: str,
    topics: list[dict[str, Any]] | None = None,
    source_configs: dict[str, dict[str, Any]] | None = None,
    source_functions: dict[str, SourceFunction] | None = None,
) -> CollectionResult:
    if topics is None or source_configs is None:
        app_config = load_config(root)
        topics = app_config.topics
        source_configs = app_config.sources
    if source_functions is None:
        from scripts.zixun.sources import default_source_functions

        source_functions = default_source_functions()

    raw_dir = root / "data" / "raw"
    digest_dir = root / "data" / "digests"
    seen_dir = root / "data" / "seen"
    raw_dir.mkdir(parents=True, exist_ok=True)
    digest_dir.mkdir(parents=True, exist_ok=True)
    seen_dir.mkdir(parents=True, exist_ok=True)

    runs: list[SourceRun] = []
    items: list[SourceItem] = []

    for source_name, config in source_configs.items():
        if not config.get("enabled", False):
            runs.append(SourceRun(source_name, "skipped", 0))
            continue

        source_function = source_functions.get(source_name)
        if source_function is None:
            runs.append(SourceRun(source_name, "missing", 0, "No source function registered"))
            continue

        try:
            source_items = source_function(config, topics)
        except Exception as exc:  # noqa: BLE001 - source isolation is the point here.
            runs.append(SourceRun(source_name, "failed", 0, str(exc)))
            continue

        items.extend(source_items)
        runs.append(SourceRun(source_name, "ok", len(source_items)))

    unique_items = dedupe_items(items)
    raw_path = raw_dir / f"{date_string}.json"
    digest_path = digest_dir / f"{date_string}-brief.md"
    payload = {
        "date": date_string,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "topics": [topic["id"] for topic in topics],
        "source_runs": [run.to_dict() for run in runs],
        "items": [item.to_dict() for item in unique_items],
    }
    raw_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    digest_path.write_text(_build_digest(date_string, runs, unique_items), encoding="utf-8")
    _update_seen_links(seen_dir / "links.json", unique_items)

    return CollectionResult(str(raw_path), str(digest_path), len(unique_items))


def _build_digest(date_string: str, runs: list[SourceRun], items: list[SourceItem]) -> str:
    lines = [f"# AI Daily Brief {date_string}", "", "## Source Status"]
    for run in runs:
        suffix = f" - {run.error}" if run.error else ""
        lines.append(f"- {run.source}: {run.status} ({run.item_count}){suffix}")

    lines.extend(["", "## Collected Items"])
    if not items:
        lines.append("- No items collected.")
    for item in items:
        lines.append(f"- [{item.title}]({item.url}) [{', '.join(item.topics)}] {item.summary}")
    lines.append("")
    return "\n".join(lines)


def _update_seen_links(path: Path, items: list[SourceItem]) -> None:
    if path.exists():
        seen = json.loads(path.read_text(encoding="utf-8"))
    else:
        seen = {}

    for item in items:
        seen.setdefault(item.url, {"first_source": item.source, "title": item.title})

    path.write_text(json.dumps(seen, ensure_ascii=False, indent=2), encoding="utf-8")
