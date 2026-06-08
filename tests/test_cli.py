import subprocess
import sys
from pathlib import Path
import tempfile
import unittest


class CliTests(unittest.TestCase):
    def test_collect_daily_script_can_show_help_when_run_by_path(self):
        result = subprocess.run(
            [sys.executable, "scripts/collect_daily.py", "--help"],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Collect raw signals", result.stdout)

    def test_render_html_script_can_show_help_when_run_by_path(self):
        result = subprocess.run(
            [sys.executable, "scripts/render_html.py", "--help"],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Render a local Markdown report", result.stdout)

    def test_build_weekly_context_script_can_show_help_when_run_by_path(self):
        result = subprocess.run(
            [sys.executable, "scripts/build_weekly_context.py", "--help"],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Build weekly context", result.stdout)

    def test_build_weekly_context_defaults_to_previous_complete_week(self):
        script = Path("scripts/build_weekly_context.py").resolve()
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, str(script), "--end-date", "2026-06-08"],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("range: 2026-06-01 to 2026-06-07", result.stdout)
