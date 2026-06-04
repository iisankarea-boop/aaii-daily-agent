import unittest
from unittest.mock import patch

from scripts.zixun.sources import (
    collect_ai_news,
    collect_arxiv,
    collect_github,
    collect_hacker_news,
    collect_hugging_face,
    parse_arxiv_feed,
    parse_github_repositories,
    parse_github_trending,
    parse_hn_hits,
)


class SourceTests(unittest.TestCase):
    def test_parse_github_repositories(self):
        data = {
            "items": [
                {
                    "full_name": "owner/repo",
                    "html_url": "https://github.com/owner/repo",
                    "description": "agent tool",
                    "stargazers_count": 7,
                    "forks_count": 2,
                    "language": "Python",
                    "topics": ["agent"],
                    "created_at": "2026-06-01T00:00:00Z",
                    "updated_at": "2026-06-02T00:00:00Z",
                    "pushed_at": "2026-06-03T00:00:00Z",
                }
            ]
        }

        items = parse_github_repositories(data, ["ai_agent"])

        self.assertEqual(items[0].title, "owner/repo")
        self.assertEqual(items[0].metadata["stars"], 7)

    def test_parse_github_trending_extracts_repositories(self):
        html = """
        <article class="Box-row">
          <a href="/sponsors/not-a-repo">Sponsor</a>
          <h2 class="h3 lh-condensed">
            <a href="/owner/repo">
              owner
              /
              repo
            </a>
          </h2>
          <p class="col-9 color-fg-muted my-1 pr-4">Agent workflow runner</p>
          <span itemprop="programmingLanguage">Python</span>
          <a href="/owner/repo/stargazers">1,234</a>
          <a href="/owner/repo/forks">56</a>
          <span class="d-inline-block float-sm-right">42 stars today</span>
        </article>
        """

        items = parse_github_trending(html, ["ai_agent"])

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, "owner/repo")
        self.assertEqual(items[0].url, "https://github.com/owner/repo")
        self.assertEqual(items[0].summary, "Agent workflow runner")
        self.assertEqual(items[0].metadata["stars"], 1234)
        self.assertEqual(items[0].metadata["forks"], 56)
        self.assertEqual(items[0].metadata["language"], "Python")
        self.assertEqual(items[0].metadata["stars_today"], 42)

    def test_parse_hn_hits_skips_items_without_url(self):
        data = {
            "hits": [
                {"title": "LLM tool", "url": "https://x.test/tool", "points": 10},
                {"title": "No URL"},
            ]
        }

        items = parse_hn_hits(data, ["llm_app"])

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].source, "hacker_news")

    def test_parse_arxiv_feed_extracts_entries(self):
        xml = "<?xml version='1.0'?><feed xmlns='http://www.w3.org/2005/Atom'><entry><title>Agent RAG</title><id>https://arxiv.org/abs/1234.5678</id><summary>Research summary</summary><updated>2026-06-03T00:00:00Z</updated></entry></feed>"

        items = parse_arxiv_feed(xml, ["rag"])

        self.assertEqual(items[0].type, "paper")
        self.assertEqual(items[0].url, "https://arxiv.org/abs/1234.5678")

    def test_collect_github_uses_trending_today(self):
        calls = []

        def fake_fetch_text(url, timeout):
            calls.append(url)
            return "<html></html>"

        topics = [{"id": "ai_agent", "keywords": ["agent", "tool use", "workflow"]}]

        with patch("scripts.zixun.sources.fetch_text", fake_fetch_text):
            collect_github({"limit": 2, "timeout_seconds": 1}, topics)

        self.assertEqual(calls, ["https://github.com/trending?since=daily"])

    def test_collect_github_filters_low_star_items_unless_fast_rising(self):
        html = """
        <article class="Box-row">
          <h2 class="h3 lh-condensed"><a href="/owner/established">owner / established</a></h2>
          <p class="col-9 color-fg-muted my-1 pr-4">Stable project</p>
          <a href="/owner/established/stargazers">1,500</a>
          <a href="/owner/established/forks">10</a>
          <span class="d-inline-block float-sm-right">5 stars today</span>
        </article>
        <article class="Box-row">
          <h2 class="h3 lh-condensed"><a href="/owner/noise">owner / noise</a></h2>
          <p class="col-9 color-fg-muted my-1 pr-4">Too early</p>
          <a href="/owner/noise/stargazers">12</a>
          <a href="/owner/noise/forks">1</a>
          <span class="d-inline-block float-sm-right">3 stars today</span>
        </article>
        <article class="Box-row">
          <h2 class="h3 lh-condensed"><a href="/owner/breakout">owner / breakout</a></h2>
          <p class="col-9 color-fg-muted my-1 pr-4">Breaking out quickly</p>
          <a href="/owner/breakout/stargazers">80</a>
          <a href="/owner/breakout/forks">2</a>
          <span class="d-inline-block float-sm-right">120 stars today</span>
        </article>
        """

        def fake_fetch_text(url, timeout):
            return html

        topics = [{"id": "data_engineering", "keywords": ["crawler"]}]

        with patch("scripts.zixun.sources.fetch_text", fake_fetch_text):
            items = collect_github(
                {"limit": 10, "timeout_seconds": 1, "min_stars": 1000, "min_stars_today_for_low_star": 100},
                topics,
            )

        self.assertEqual([item.title for item in items], ["owner/established", "owner/breakout"])

    def test_collect_hacker_news_uses_small_keyword_queries(self):
        calls = []

        def fake_fetch_json(url, timeout):
            calls.append(url)
            return {"hits": []}

        topics = [{"id": "llm_app", "keywords": ["LLM", "agent", "RAG"]}]

        with patch("scripts.zixun.sources.fetch_json", fake_fetch_json):
            collect_hacker_news({"limit": 2, "timeout_seconds": 1}, topics)

        self.assertEqual(len(calls), 2)
        self.assertNotIn("LLM+agent+RAG", calls[0])

    def test_collect_hugging_face_uses_small_keyword_queries(self):
        calls = []

        def fake_fetch_json(url, timeout):
            calls.append(url)
            return []

        topics = [{"id": "rag", "keywords": ["embedding", "rerank", "agent"]}]

        with patch("scripts.zixun.sources.fetch_json", fake_fetch_json):
            collect_hugging_face({"limit": 2, "timeout_seconds": 1}, topics)

        self.assertEqual(len(calls), 2)
        self.assertNotIn("embedding+rerank+agent", calls[0])

    def test_collect_arxiv_uses_http_api_endpoint(self):
        calls = []
        xml = "<?xml version='1.0'?><feed xmlns='http://www.w3.org/2005/Atom'></feed>"

        def fake_fetch_text(url, timeout, verify_tls=True):
            calls.append((url, verify_tls))
            return xml

        topics = [{"id": "rag", "keywords": ["RAG"]}]

        with patch("scripts.zixun.sources.fetch_text", fake_fetch_text):
            collect_arxiv({"limit": 1, "timeout_seconds": 1}, topics)

        self.assertTrue(calls[0][0].startswith("http://export.arxiv.org/api/query?"))
        self.assertFalse(calls[0][1])

    def test_collect_ai_news_reads_configured_rss_feeds(self):
        calls = []
        rss = """<?xml version="1.0"?>
        <rss><channel>
          <item>
            <title>Major AI model release</title>
            <link>https://news.test/ai</link>
            <description>Important AI industry news.</description>
            <pubDate>Thu, 04 Jun 2026 00:00:00 GMT</pubDate>
          </item>
        </channel></rss>
        """

        def fake_fetch_text(url, timeout):
            calls.append(url)
            return rss

        with patch("scripts.zixun.sources.fetch_text", fake_fetch_text):
            items = collect_ai_news(
                {"limit": 5, "timeout_seconds": 1, "feeds": "https://news.test/rss.xml"},
                [{"id": "ai_agent"}],
            )

        self.assertEqual(calls, ["https://news.test/rss.xml"])
        self.assertEqual(items[0].source, "ai_news")
        self.assertEqual(items[0].type, "news")
        self.assertEqual(items[0].title, "Major AI model release")
