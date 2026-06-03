from pathlib import Path
import json
import tempfile
import unittest

from scripts.zixun.collector import collect_daily
from scripts.zixun.models import SourceItem


class CollectorTests(unittest.TestCase):
    def test_collect_daily_writes_raw_and_digest_when_one_source_fails(self):
        def ok_source(config, topics):
            return [
                SourceItem(
                    "ok",
                    "link",
                    "Agent tool",
                    "https://x.test/agent",
                    "summary",
                    ["ai_agent"],
                    {},
                )
            ]

        def bad_source(config, topics):
            raise RuntimeError("network down")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = collect_daily(
                root=root,
                date_string="2026-06-03",
                topics=[{"id": "ai_agent", "name": "AI Agent", "keywords": ["agent"]}],
                source_configs={"ok": {"enabled": True}, "bad": {"enabled": True}},
                source_functions={"ok": ok_source, "bad": bad_source},
            )

            raw_path = root / "data" / "raw" / "2026-06-03.json"
            digest_path = root / "data" / "digests" / "2026-06-03-brief.md"
            raw_exists = raw_path.exists()
            digest_exists = digest_path.exists()
            raw = json.loads(raw_path.read_text(encoding="utf-8"))

        self.assertEqual(result.item_count, 1)
        self.assertTrue(raw_exists)
        self.assertTrue(digest_exists)
        self.assertEqual(raw["source_runs"][1]["status"], "failed")
        self.assertIn("Agent tool", raw["items"][0]["title"])
