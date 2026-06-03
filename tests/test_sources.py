import unittest

from scripts.zixun.sources import parse_arxiv_feed, parse_github_repositories, parse_hn_hits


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
