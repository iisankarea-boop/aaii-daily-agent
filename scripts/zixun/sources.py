from __future__ import annotations

from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
import json
import re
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
        "ai_news": collect_ai_news,
        "experimental_aggregators": collect_experimental_aggregators,
    }


def collect_github(config: dict[str, Any], topics: list[dict[str, Any]]) -> list[SourceItem]:
    limit = int(config.get("limit", 20))
    timeout = int(config.get("timeout_seconds", 12))
    min_stars = int(config.get("min_stars", 1000))
    min_stars_today_for_low_star = int(config.get("min_stars_today_for_low_star", 100))
    topic_ids = [topic["id"] for topic in topics]
    html = fetch_text("https://github.com/trending?since=daily", timeout)
    items = parse_github_trending(html, topic_ids)
    return _filter_github_repositories(items, min_stars, min_stars_today_for_low_star)[:limit]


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


def collect_ai_news(config: dict[str, Any], topics: list[dict[str, Any]]) -> list[SourceItem]:
    limit = int(config.get("limit", 20))
    timeout = int(config.get("timeout_seconds", 12))
    feeds = _config_list(config.get("feeds")) or [
        "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
        "https://techcrunch.com/category/artificial-intelligence/feed/",
        "https://venturebeat.com/category/ai/feed/",
        "https://www.technologyreview.com/topic/artificial-intelligence/feed/",
        "https://blogs.microsoft.com/ai/feed/",
        "https://blogs.nvidia.com/feed/",
        "https://deepmind.google/discover/blog/rss.xml",
        "https://ai.meta.com/blog/rss/",
        "https://aws.amazon.com/blogs/machine-learning/feed/",
    ]
    items: list[SourceItem] = []
    topic_ids = [topic["id"] for topic in topics]
    for feed in feeds:
        if len(items) >= limit:
            break
        try:
            items.extend(_parse_rss_feed(fetch_text(feed, timeout), feed, topic_ids, source="ai_news"))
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


def parse_github_trending(html_text: str, topic_ids: list[str]) -> list[SourceItem]:
    parser = _GitHubTrendingParser(topic_ids)
    parser.feed(html_text)
    return parser.items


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


def _parse_rss_feed(
    xml_text: str,
    feed_url: str,
    topic_ids: list[str],
    source: str = "official_feeds",
) -> list[SourceItem]:
    root = ET.fromstring(xml_text)
    items: list[SourceItem] = []
    for node in root.findall(".//item"):
        title = _node_text(node, "title")
        link = _node_text(node, "link")
        summary = _node_text(node, "description")
        pub_date = _node_text(node, "pubDate")
        items.append(
            SourceItem(
                source=source,
                type="news",
                title=title,
                url=link,
                summary=summary,
                topics=topic_ids,
                metadata={"feed": feed_url, "published_at": _normalize_rss_date(pub_date)},
            )
        )
    return [item for item in items if item.url]


def _config_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [part.strip() for part in str(value).split(",") if part.strip()]


def _topic_keywords(topics: list[dict[str, Any]]) -> list[str]:
    keywords: list[str] = []
    for topic in topics:
        keywords.extend(str(keyword) for keyword in topic.get("keywords", []))
    return keywords


class _GitHubTrendingParser(HTMLParser):
    def __init__(self, topic_ids: list[str]) -> None:
        super().__init__()
        self.topic_ids = topic_ids
        self.items: list[SourceItem] = []
        self.current: dict[str, Any] | None = None
        self.article_depth = 0
        self.in_repo_heading = False
        self.field: str | None = None
        self.link_kind: str | None = None
        self.buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        classes = set((attr.get("class") or "").split())
        if tag == "article" and "Box-row" in classes:
            self.current = {"summary": "", "stars": 0, "forks": 0, "language": None, "stars_today": 0}
            self.article_depth = 1
            return

        if self.current is None:
            return

        self.article_depth += 1
        if tag == "h2" and {"h3", "lh-condensed"}.issubset(classes):
            self.in_repo_heading = True

        if tag == "a":
            href = attr.get("href") or ""
            if self.in_repo_heading and not self.current.get("repo_href") and _is_repo_href(href):
                self.current["repo_href"] = href
                self.field = "title"
                self.buffer = []
            elif href.endswith("/stargazers"):
                self.link_kind = "stars"
                self.buffer = []
            elif href.endswith("/forks"):
                self.link_kind = "forks"
                self.buffer = []
        elif tag == "p" and self.current.get("summary") == "":
            self.field = "summary"
            self.buffer = []
        elif tag == "span" and attr.get("itemprop") == "programmingLanguage":
            self.field = "language"
            self.buffer = []
        elif tag == "span" and "float-sm-right" in classes:
            self.field = "stars_today"
            self.buffer = []

    def handle_data(self, data: str) -> None:
        if self.current is not None and (self.field or self.link_kind):
            self.buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.current is None:
            return

        if tag == "a" and self.field == "title":
            self.current["title"] = _normalize_text(" ".join(self.buffer)).replace(" / ", "/")
            self.field = None
            self.buffer = []
        elif tag == "a" and self.link_kind:
            self.current[self.link_kind] = _parse_int(" ".join(self.buffer))
            self.link_kind = None
            self.buffer = []
        elif tag == "p" and self.field == "summary":
            self.current["summary"] = _normalize_text(" ".join(self.buffer))
            self.field = None
            self.buffer = []
        elif tag == "span" and self.field == "language":
            self.current["language"] = _normalize_text(" ".join(self.buffer))
            self.field = None
            self.buffer = []
        elif tag == "span" and self.field == "stars_today":
            self.current["stars_today"] = _parse_int(" ".join(self.buffer))
            self.field = None
            self.buffer = []
        elif tag == "h2":
            self.in_repo_heading = False

        self.article_depth -= 1
        if tag == "article" or self.article_depth <= 0:
            self._finish_current()

    def _finish_current(self) -> None:
        if self.current is None:
            return
        href = self.current.get("repo_href", "")
        title = self.current.get("title", "").strip()
        if href and title:
            self.items.append(
                SourceItem(
                    source="github",
                    type="repository",
                    title=title,
                    url=f"https://github.com{href}",
                    summary=self.current.get("summary", ""),
                    topics=self.topic_ids,
                    metadata={
                        "stars": self.current.get("stars", 0),
                        "forks": self.current.get("forks", 0),
                        "language": self.current.get("language"),
                        "stars_today": self.current.get("stars_today", 0),
                    },
                )
            )
        self.current = None
        self.article_depth = 0
        self.in_repo_heading = False
        self.field = None
        self.link_kind = None
        self.buffer = []


def _is_repo_href(value: str) -> bool:
    return re.fullmatch(r"/[^/\s]+/[^/\s]+", value) is not None


def _parse_int(value: str) -> int:
    match = re.search(r"[\d,]+", value)
    return int(match.group(0).replace(",", "")) if match else 0


def _normalize_text(value: str) -> str:
    return " ".join(value.split())


def _filter_github_repositories(
    items: list[SourceItem],
    min_stars: int,
    min_stars_today_for_low_star: int,
) -> list[SourceItem]:
    filtered: list[SourceItem] = []
    for item in items:
        stars = int(item.metadata.get("stars") or 0)
        stars_today = int(item.metadata.get("stars_today") or 0)
        if stars >= min_stars or stars_today >= min_stars_today_for_low_star:
            filtered.append(item)
    return filtered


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
