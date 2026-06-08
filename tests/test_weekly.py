from pathlib import Path
import json
import tempfile
import unittest

from scripts.zixun.weekly import build_weekly_context, completed_week_date_range, weekly_date_range


class WeeklyTests(unittest.TestCase):
    def test_weekly_date_range_includes_end_date_for_manual_rolling_window(self):
        start, end = weekly_date_range("2026-06-08")

        self.assertEqual(start, "2026-06-02")
        self.assertEqual(end, "2026-06-08")

    def test_completed_week_date_range_uses_previous_monday_to_sunday(self):
        start, end = completed_week_date_range("2026-06-08")

        self.assertEqual(start, "2026-06-01")
        self.assertEqual(end, "2026-06-07")

    def test_build_weekly_context_reads_raw_and_daily_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw_dir = root / "data" / "raw"
            report_dir = root / "reports"
            raw_dir.mkdir(parents=True)
            report_dir.mkdir(parents=True)
            (raw_dir / "2026-06-07.json").write_text(
                json.dumps(
                    {
                        "date": "2026-06-07",
                        "source_runs": [{"source": "github", "status": "ok", "item_count": 1}],
                        "items": [
                            {
                                "source": "github",
                                "type": "repo",
                                "title": "agent-harness",
                                "url": "https://github.com/example/agent-harness",
                                "summary": "Harness for agent eval and replay.",
                                "topics": ["ai_agent"],
                                "metadata": {"stars": 1200, "stars_today": 220},
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (report_dir / "2026-06-07.md").write_text(
                "# AI 工程日报 2026-06-07\n\n"
                "## Agent 早期信号预警\n\n"
                "- MCP and skills are becoming agent infrastructure.\n",
                encoding="utf-8",
            )

            result = build_weekly_context(root, "2026-06-08")
            content = Path(result.context_path).read_text(encoding="utf-8")

        self.assertEqual(result.start_date, "2026-06-01")
        self.assertEqual(result.end_date, "2026-06-07")
        self.assertIn("# AI Weekly Context 2026-06-01 to 2026-06-07", content)
        self.assertIn("agent-harness", content)
        self.assertIn("MCP and skills", content)
        self.assertIn("github: ok (1)", content)
        self.assertIn("## Missing Days", content)
        self.assertIn("2026-06-01", content)
        self.assertNotIn("### 2026-06-08", content)

    def test_build_weekly_context_accepts_custom_day_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            result = build_weekly_context(root, "2026-06-08", days=3)

        self.assertEqual(result.start_date, "2026-06-06")
        self.assertEqual(result.end_date, "2026-06-08")
