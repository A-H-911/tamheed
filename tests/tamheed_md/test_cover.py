"""The line tracer gives no false miss on the torture file and finds the one seeded miss."""
import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cover  # noqa: E402

TORTURE = HERE / "torture.py"


def _run_torture() -> list:
    cover.forget("torture")
    return importlib.import_module("torture").run()


class CoverTest(unittest.TestCase):
    def test_the_torture_file_misses_the_seeded_line_and_no_other(self):
        source = TORTURE.read_text(encoding="utf-8").split("\n")
        seeded = [number for number, line in enumerate(source, 1) if line.endswith("# cover: miss")]
        self.assertEqual(len(seeded), 1)
        result, missed = cover.measure([TORTURE], _run_torture)
        self.assertEqual(missed[TORTURE], seeded)
        self.assertEqual(result[1], "ran")
        self.assertGreater(len(cover.executable_lines(TORTURE)), 100)

    def test_a_module_that_nothing_imports_is_not_covered(self):
        with tempfile.TemporaryDirectory() as tmp:
            lonely = Path(tmp) / "lonely.py"
            lonely.write_text("VALUE = 1\n\n\ndef never():\n    return VALUE\n", encoding="utf-8")
            _, missed = cover.measure([lonely], lambda: None)
            self.assertEqual(missed[lonely.resolve()], [1, 4, 5])

    def test_a_module_imported_before_the_run_is_measured_after_forget(self):
        with tempfile.TemporaryDirectory() as tmp:
            module = Path(tmp) / "early_mod.py"
            module.write_text("VALUE = 1\n\n\ndef used():\n    return VALUE\n", encoding="utf-8")
            sys.path.insert(0, tmp)
            try:
                importlib.import_module("early_mod")
                _, stale = cover.measure([module], lambda: importlib.import_module("early_mod").used())
                # the import ran before the tracer, so line 1 reads as missed. The call
                # event of used() still marks its own first line.
                self.assertEqual(stale[module.resolve()], [1])

                def fresh():
                    cover.forget("early_mod")
                    return importlib.import_module("early_mod").used()

                _, missed = cover.measure([module], fresh)
                self.assertEqual(missed[module.resolve()], [])
            finally:
                sys.path.remove(tmp)
                cover.forget("early_mod")

    def test_a_file_reached_by_another_spelling_of_its_path_is_measured(self):
        # A CI runner gives the temporary folder a short name, and macOS puts it behind a
        # link. The frame then names the file by one spelling and the caller by another.
        with tempfile.TemporaryDirectory() as tmp:
            real = Path(tmp) / "real"
            real.mkdir()
            (real / "linked_mod.py").write_text("VALUE = 1\n\n\ndef used():\n    return VALUE\n", encoding="utf-8")
            link = Path(tmp) / "link"
            try:
                os.symlink(real, link, target_is_directory=True)
            except OSError:  # Windows with no right to make a symbolic link: a junction needs none
                import _winapi
                _winapi.CreateJunction(str(real), str(link))
            sys.path.insert(0, str(link))
            try:
                def fresh():
                    cover.forget("linked_mod")
                    return importlib.import_module("linked_mod").used()

                _, missed = cover.measure([real / "linked_mod.py"], fresh)
                self.assertEqual(list(missed.values()), [[]])
            finally:
                sys.path.remove(str(link))
                cover.forget("linked_mod")

    def test_the_tracer_restores_the_trace_function(self):
        before = sys.gettrace()
        cover.measure([TORTURE], lambda: None)
        self.assertIs(sys.gettrace(), before)

    def test_the_report_counts_lines(self):
        _, missed = cover.measure([TORTURE], _run_torture)
        total, lost, lines = cover.report(missed, root=HERE)
        self.assertEqual(lost, 1)
        self.assertEqual(lines, [f"torture.py: {total - 1} of {total} missed: {missed[TORTURE][0]}"])


if __name__ == "__main__":
    unittest.main()
