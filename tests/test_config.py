from pathlib import Path
import tempfile
import unittest

from scripts.zixun.config import load_config


class ConfigTests(unittest.TestCase):
    def test_loads_topics_and_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config_dir = root / "config"
            config_dir.mkdir()
            (config_dir / "topics.yaml").write_text(
                "topics:\n"
                "  - id: ai_agent\n"
                "    name: AI Agent\n"
                "    keywords:\n"
                "      - agent\n"
                "      - tool use\n",
                encoding="utf-8",
            )
            (config_dir / "sources.yaml").write_text(
                "sources:\n"
                "  github:\n"
                "    enabled: true\n"
                "    limit: 5\n"
                "    timeout_seconds: 3\n",
                encoding="utf-8",
            )

            config = load_config(root)

        self.assertEqual(config.topics[0]["id"], "ai_agent")
        self.assertEqual(config.topics[0]["keywords"], ["agent", "tool use"])
        self.assertTrue(config.sources["github"]["enabled"])
        self.assertEqual(config.sources["github"]["limit"], 5)
