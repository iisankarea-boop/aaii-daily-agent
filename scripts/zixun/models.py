from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SourceItem:
    source: str
    type: str
    title: str
    url: str
    summary: str
    topics: list[str]
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def id(self) -> str:
        return f"{self.source}:{self.url}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "type": self.type,
            "title": self.title,
            "url": self.url,
            "summary": self.summary,
            "topics": self.topics,
            "metadata": self.metadata,
        }


@dataclass(frozen=True)
class SourceRun:
    source: str
    status: str
    item_count: int = 0
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "source": self.source,
            "status": self.status,
            "item_count": self.item_count,
        }
        if self.error:
            data["error"] = self.error
        return data


@dataclass(frozen=True)
class CollectionResult:
    raw_path: str
    digest_path: str
    item_count: int


def dedupe_items(items: list[SourceItem]) -> list[SourceItem]:
    seen_urls: set[str] = set()
    unique: list[SourceItem] = []
    for item in items:
        key = _normalize_url(item.url)
        if key in seen_urls:
            continue
        seen_urls.add(key)
        unique.append(item)
    return unique


def _normalize_url(url: str) -> str:
    return url.strip().rstrip("/")
