import unittest
from unittest.mock import patch

from scripts.zixun.sources import (
    collect_arxiv,
    collect_github,
    collect_hacker_news,
    collect_hugging_face,
    parse_arxiv_feed,
    parse_github_repositories,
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

    def test_collect_github_uses_small_keyword_queries(self):
        calls = []

        def fake_fetch_json(url, timeout):
            calls.append(url)
            return {"items": []}

        topics = [{"id": "ai_agent", "keywords": ["agent", "tool use", "workflow"]}]

        with patch("scripts.zixun.sources.fetch_json", fake_fetch_json):
            collect_github({"limit": 2, "timeout_seconds": 1}, topics)

        self.assertEqual(len(calls), 2)
        self.assertNotIn("+OR+", calls[0])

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
