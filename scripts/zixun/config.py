from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AppConfig:
    topics: list[dict[str, Any]]
    sources: dict[str, dict[str, Any]]


def load_config(root: Path) -> AppConfig:
    config_dir = root / "config"
    topics_data = _parse_simple_yaml(config_dir / "topics.yaml")
    sources_data = _parse_simple_yaml(config_dir / "sources.yaml")
    return AppConfig(
        topics=topics_data.get("topics", []),
        sources=sources_data.get("sources", {}),
    )


def _parse_simple_yaml(path: Path) -> dict[str, Any]:
    lines = [
        line.rstrip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    if not lines:
        return {}

    root_key = lines[0].rstrip(":")
    if len(lines) == 1:
        return {root_key: {}}

    if lines[1].startswith("  - "):
        return {root_key: _parse_list(lines[1:])}
    return {root_key: _parse_mapping(lines[1:])}


def _parse_list(lines: list[str]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    active_list_key: str | None = None

    for line in lines:
        stripped = line.strip()
        if line.startswith("  - "):
            current = {}
            items.append(current)
            active_list_key = None
            key, value = stripped[2:].split(":", 1)
            current[key.strip()] = _coerce(value.strip())
        elif line.startswith("    ") and stripped.endswith(":"):
            if current is None:
                raise ValueError(f"List child without parent in {line!r}")
            active_list_key = stripped[:-1]
            current[active_list_key] = []
        elif line.startswith("      - "):
            if current is None or active_list_key is None:
                raise ValueError(f"Nested list item without key in {line!r}")
            current[active_list_key].append(_coerce(stripped[2:].strip()))
        elif line.startswith("    "):
            if current is None:
                raise ValueError(f"List field without parent in {line!r}")
            key, value = stripped.split(":", 1)
            current[key.strip()] = _coerce(value.strip())
            active_list_key = None
        else:
            raise ValueError(f"Unsupported YAML line: {line!r}")

    return items


def _parse_mapping(lines: list[str]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    current_key: str | None = None

    for line in lines:
        stripped = line.strip()
        if line.startswith("  ") and not line.startswith("    "):
            current_key = stripped.rstrip(":")
            result[current_key] = {}
        elif line.startswith("    "):
            if current_key is None:
                raise ValueError(f"Mapping field without parent in {line!r}")
            key, value = stripped.split(":", 1)
            result[current_key][key.strip()] = _coerce(value.strip())
        else:
            raise ValueError(f"Unsupported YAML line: {line!r}")

    return result


def _coerce(value: str) -> Any:
    if value == "true":
        return True
    if value == "false":
        return False
    if value.isdigit():
        return int(value)
    return value
