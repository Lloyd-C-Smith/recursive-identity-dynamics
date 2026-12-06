"""Run each encounter in a separate process using the published example."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class MeetRIDTests(unittest.TestCase):
    def test_same_self_changes_its_choice_after_restarting(self):
        visit = """
from pathlib import Path
import sys
from examples.meet_rid import visit_archive
visit_archive(Path(sys.argv[1]), record_outcome=(sys.argv[2] == "record"))
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rid.sqlite"
            encounters = [
                subprocess.run(
                    [sys.executable, "-c", visit, str(path), phase],
                    cwd=Path(__file__).resolve().parents[1],
                    capture_output=True, check=True, text=True,
                ).stdout.splitlines()
                for phase in ("record", "resume")
            ]

        first, second = encounters
        id_lines = [line for line in first if line.startswith("Self ID: ")]
        self.assertEqual(len(id_lines), 1)
        self.assertTrue(id_lines[0].removeprefix("Self ID: "))
        self.assertIn(id_lines[0], second)
        self.assertIn("Choice: isolate the signal", first)
        self.assertIn("Playback: A voice sings four notes.", first)
        self.assertIn("Choice: play both channels", second)
        self.assertIn(
            "Playback: A voice sings four notes. A second voice answers with the same four notes.",
            second,
        )
