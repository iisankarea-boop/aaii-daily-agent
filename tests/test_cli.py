import subprocess
import sys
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
