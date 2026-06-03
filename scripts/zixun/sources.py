from __future__ import annotations

from email.utils import parsedate_to_datetime
import json
from typing import Any
from urllib.parse import quote_plus, urlencode
import xml.etree.ElementTree as ET

from scripts.zixun.http import fetch_json, fetch_text
from scripts.zixun.models import SourceItem


def default_source_functions():
    return {
        "github": collect_github,
        "hacker_news": collect_hacker_news,
        "arxiv": collect_arxiv,
        "hugging_face": collect_hugging_face,
        "official_feeds": collect_official_feeds,
        "experimental_aggregators": collect_experimental_aggregators,
    }


def collect_github(config: dict[str, Any], topics: list[dict[str, Any]]) -> list[SourceItem]:
    limit = int(config.get("limit", 20))
    timeout = int(config.get("timeout_seconds", 12))
    topic_ids = [topic["id"] for topic in topics]
    items: list[SourceItem] = []
    keywords = _topic_keywords(topics)[: min(limit, 4)]
    per_page = max(1, min(10, limit // max(1, len(keywords))))
    for keyword in keywords:
        if len(items) >= limit:
            break
        query = f'"{keyword}" in:name,description,readme'
        params = urlencode({"q": query, "sort": "updated", "order": "desc", "per_page": per_page})
        data = fetch_json(f"https://api.github.com/search/repositories?{params}", timeout)
        items.extend(parse_github_repositories(data, topic_ids))
    return items[:limit]


def collect_hacker_news(config: dict[str, Any], topics: list[dict[str, Any]]) -> list[SourceItem]:
    limit = int(config.get("limit", 20))
    timeout = int(config.get("timeout_seconds", 12))
    topic_ids = [topic["id"] for topic in topics]
    items: list[SourceItem] = []
    keywords = _topic_keywords(topics)[: min(limit, 4)]
    per_page = max(1, min(10, limit // max(1, len(keywords))))
    for keyword in keywords:
        if len(items) >= limit:
            break
        query = quote_plus(keyword)
        data = fetch_json(
            f"https://hn.algolia.com/api/v1/search_by_date?query={query}&tags=story&hitsPerPage={per_page}",
            timeout,
        )
        items.extend(parse_hn_hits(data, topic_ids))
    return items[:limit]


def collect_arxiv(config: dict[str, Any], topics: list[dict[str, Any]]) -> list[SourceItem]:
    limit = int(config.get("limit", 20))
    timeout = int(config.get("timeout_seconds", 12))
    query = " OR ".join(f'all:"{keyword}"' for keyword in _topic_keywords(topics)[:8])
    params = urlencode(
        {
            "search_query": query,
            "start": 0,
            "max_results": limit,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
    )
    text = fetch_text(f"http://export.arxiv.org/api/query?{params}", timeout, verify_tls=False)
    return parse_arxiv_feed(text, [topic["id"] for topic in topics])[:limit]


def collect_hugging_face(config: dict[str, Any], topics: list[dict[str, Any]]) -> list[SourceItem]:
    limit = int(config.get("limit", 20))
    timeout = int(config.get("timeout_seconds", 12))
    topic_ids = [topic["id"] for topic in topics]
    items: list[SourceItem] = []
    keywords = _topic_keywords(topics)[: min(limit, 4)]
    per_page = max(1, min(10, limit // max(1, len(keywords))))
    for keyword in keywords:
        if len(items) >= limit:
            break
        query = quote_plus(keyword)
        data = fetch_json(f"https://huggingface.co/api/models?search={query}&sort=lastModified&limit={per_page}", timeout)
        items.extend(_parse_hugging_face_models(data, topic_ids))
    return items[:limit]


def collect_official_feeds(config: dict[str, Any], topics: list[dict[str, Any]]) -> list[SourceItem]:
    limit = int(config.get("limit", 20))
    timeout = int(config.get("timeout_seconds", 12))
    feeds = [
        "https://openai.com/news/rss.xml",
        "https://www.anthropic.com/news/rss.xml",
        "https://huggingface.co/blog/feed.xml",
        "https://blog.langchain.dev/rss/",
        "https://www.llamaindex.ai/blog/rss.xml",
    ]
    items: list[SourceItem] = []
    topic_ids = [topic["id"] for topic in topics]
    for feed in feeds:
        if len(items) >= limit:
            break
        try:
            items.extend(_parse_rss_feed(fetch_text(feed, timeout), feed, topic_ids))
        except Exception:
            continue
    return items[:limit]


def collect_experimental_aggregators(config: dict[str, Any], topics: list[dict[str, Any]]) -> list[SourceItem]:
    return []


def parse_github_repositories(data: dict[str, Any], topic_ids: list[str]) -> list[SourceItem]:
    items = []
    for repo in data.get("items", []):
        items.append(
            SourceItem(
                source="github",
                type="repository",
                title=repo.get("full_name", ""),
                url=repo.get("html_url", ""),
                summary=repo.get("description") or "",
                topics=topic_ids,
                metadata={
                    "stars": repo.get("stargazers_count", 0),
                    "forks": repo.get("forks_count", 0),
                    "language": repo.get("language"),
                    "topics": repo.get("topics", []),
                    "created_at": repo.get("created_at"),
                    "updated_at": repo.get("updated_at"),
                    "pushed_at": repo.get("pushed_at"),
                },
            )
        )
    return [item for item in items if item.url]


def parse_hn_hits(data: dict[str, Any], topic_ids: list[str]) -> list[SourceItem]:
    items = []
    for hit in data.get("hits", []):
        url = hit.get("url")
        if not url:
            continue
        items.append(
            SourceItem(
                source="hacker_news",
                type="news",
                title=hit.get("title") or hit.get("story_title") or "Untitled",
                url=url,
                summary=hit.get("comment_text") or "",
                topics=topic_ids,
                metadata={"points": hit.get("points"), "created_at": hit.get("created_at")},
            )
        )
    return items


def parse_arxiv_feed(xml_text: str, topic_ids: list[str]) -> list[SourceItem]:
    root = ET.fromstring(xml_text)
    namespace = {"atom": "http://www.w3.org/2005/Atom"}
    items = []
    for entry in root.findall("atom:entry", namespace):
        title = _xml_text(entry, "atom:title", namespace)
        url = _xml_text(entry, "atom:id", namespace)
        summary = " ".join(_xml_text(entry, "atom:summary", namespace).split())
        updated = _xml_text(entry, "atom:updated", namespace)
        items.append(
            SourceItem(
                source="arxiv",
                type="paper",
                title=title,
                url=url,
                summary=summary,
                topics=topic_ids,
                metadata={"updated_at": updated},
            )
        )
    return [item for item in items if item.url]


def _parse_hugging_face_models(data: list[dict[str, Any]], topic_ids: list[str]) -> list[SourceItem]:
    items = []
    for model in data:
        model_id = model.get("modelId") or model.get("id")
        if not model_id:
            continue
        items.append(
            SourceItem(
                source="hugging_face",
                type="model",
                title=model_id,
                url=f"https://huggingface.co/{model_id}",
                summary=", ".join(model.get("pipeline_tag", "").split()) or "",
                topics=topic_ids,
                metadata={
                    "likes": model.get("likes"),
                    "downloads": model.get("downloads"),
                    "last_modified": model.get("lastModified"),
                    "tags": model.get("tags", []),
                },
            )
        )
    return items


def _parse_rss_feed(xml_text: str, feed_url: str, topic_ids: list[str]) -> list[SourceItem]:
    root = ET.fromstring(xml_text)
    items: list[SourceItem] = []
    for node in root.findall(".//item"):
        title = _node_text(node, "title")
        link = _node_text(node, "link")
        summary = _node_text(node, "description")
        pub_date = _node_text(node, "pubDate")
        items.append(
            SourceItem(
                source="official_feeds",
                type="news",
                title=title,
                url=link,
                summary=summary,
                topics=topic_ids,
                metadata={"feed": feed_url, "published_at": _normalize_rss_date(pub_date)},
            )
        )
    return [item for item in items if item.url]


def _topic_keywords(topics: list[dict[str, Any]]) -> list[str]:
    keywords: list[str] = []
    for topic in topics:
        keywords.extend(str(keyword) for keyword in topic.get("keywords", []))
    return keywords


def _xml_text(node: ET.Element, path: str, namespace: dict[str, str]) -> str:
    child = node.find(path, namespace)
    return child.text.strip() if child is not None and child.text else ""


def _node_text(node: ET.Element, name: str) -> str:
    child = node.find(name)
    return child.text.strip() if child is not None and child.text else ""


def _normalize_rss_date(value: str) -> str | None:
    if not value:
        return None
    try:
        return parsedate_to_datetime(value).isoformat()
    except Exception:
        return value
