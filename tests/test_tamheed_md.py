"""The Markdown export tool `tamheed_md/` (plan 264).

One test: every suite under `tests/tamheed_md/` passes, and together they run every line of
`tamheed_md/*.py`. The line tracer `tests/tamheed_md/cover.py` does both and exits 0 only then.
It runs in its own process, so its trace function never meets another suite.
"""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
COVER = REPO_ROOT / "tests" / "tamheed_md" / "cover.py"


class MarkdownExportTest(unittest.TestCase):
    def test_every_suite_passes_and_every_line_runs(self):
        done = subprocess.run([sys.executable, "-X", "utf8", str(COVER)], cwd=REPO_ROOT,
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        # The tail is ASCII on purpose: a legacy console cannot print every character.
        tail = (done.stdout[-3000:] + done.stderr[-3000:]).encode("ascii", "backslashreplace").decode()
        self.assertEqual(done.returncode, 0, tail)


if __name__ == "__main__":
    unittest.main()
