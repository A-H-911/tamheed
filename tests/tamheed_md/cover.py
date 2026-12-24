"""Line coverage with the standard library only (plan 264, T0).

    python tests/tamheed_md/cover.py            run every test_*.py beside this file, then
                                                report the lines of tamheed_md/*.py that no
                                                test ran. Exit 1 on a failed test or a missed line.

Three rules keep one verdict on every Python from 3.10 (plan 264, R5):

1. The files come from the disk. A module that no test imports reads as not covered.
2. The package leaves `sys.modules` before the run, so the lines that run at import count.
3. The lines that can run and the lines that did run come from one interpreter: `co_lines()`
   of each code object, and the `line` events of `sys.settrace` (PEP 626).

No platform branch and no version branch.
"""
from __future__ import annotations

import os
import sys
import threading
import unittest
from pathlib import Path
from typing import Callable, Iterable, TypeVar

T = TypeVar("T")
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PACKAGE = REPO / "tamheed_md"


def _key(filename: str) -> str:
    # One file can have two spellings: a short name on Windows, a link on macOS. The real
    # path is the same for both.
    return os.path.normcase(os.path.realpath(filename))


def executable_lines(path: Path) -> set[int]:
    """Give the lines of a source file that hold code, by this interpreter's compiler."""
    stack = [compile(path.read_text(encoding="utf-8"), str(path), "exec")]
    lines: set[int] = set()
    while stack:
        code = stack.pop()
        # co_lines() gives None for an instruction with no line, and 0 for the start of a module
        lines.update(line for _start, _end, line in code.co_lines() if line)
        # Python 3.14 compiles the annotations of a scope into a code object of this name.
        # It runs only when a caller asks for the annotations, so its lines do not count.
        stack.extend(const for const in code.co_consts
                     if hasattr(const, "co_lines") and const.co_name != "__annotate__")
    return lines


class _Tracer:
    def __init__(self, files: Iterable[Path]):
        self.hits: dict[str, set[int]] = {_key(str(path)): set() for path in files}
        self._known: dict[str, str | None] = {}

    def _file(self, filename: str) -> str | None:
        if filename not in self._known:
            key = _key(filename)
            self._known[filename] = key if key in self.hits else None
        return self._known[filename]

    def on_call(self, frame, event, arg):  # noqa: ANN001, ARG002 - the sys.settrace signature
        key = self._file(frame.f_code.co_filename)
        if key is None:
            return None
        hits = self.hits[key]
        hits.add(frame.f_lineno)

        def on_line(frame, event, arg):  # noqa: ANN001, ARG001
            if event == "line":
                hits.add(frame.f_lineno)
            return on_line

        return on_line


def measure(files: Iterable[Path], run: Callable[[], T]) -> tuple[T, dict[Path, list[int]]]:
    """Run `run` under the tracer. Give its result, and for each file the lines that did not run."""
    files = [Path(path).resolve() for path in files]
    tracer = _Tracer(files)
    before = sys.gettrace()
    threading.settrace(tracer.on_call)
    sys.settrace(tracer.on_call)
    try:
        result = run()
    finally:
        sys.settrace(before)
        threading.settrace(before)  # type: ignore[arg-type]
    missed = {path: sorted(executable_lines(path) - tracer.hits[_key(str(path))]) for path in files}
    return result, missed


def forget(package: str) -> None:
    """Remove a package and its modules from `sys.modules`, so the next import runs each line."""
    for name in [n for n in sys.modules if n == package or n.startswith(package + ".")]:
        del sys.modules[name]


def run_suites(test_dir: Path = HERE, package_dir: Path = PACKAGE,
               stream=None) -> tuple[unittest.TestResult, dict[Path, list[int]]]:  # noqa: ANN001
    """Run every `test_*.py` of `test_dir` under the tracer, over every `*.py` of `package_dir`."""
    files = sorted(package_dir.rglob("*.py"))
    forget(package_dir.name)
    for name in [n for n in sys.modules if n.startswith("test_")]:
        del sys.modules[name]

    def run() -> unittest.TestResult:
        suite = unittest.TestLoader().discover(str(test_dir), pattern="test_*.py", top_level_dir=str(test_dir))
        return unittest.TextTestRunner(stream=stream or sys.stderr, verbosity=0).run(suite)

    return measure(files, run)


def report(missed: dict[Path, list[int]], root: Path = REPO) -> tuple[int, int, list[str]]:
    """Give the count of lines with code, the count of missed ones, and one text line per file."""
    total = lost = 0
    lines = []
    for path, gone in sorted(missed.items()):
        count = len(executable_lines(path))
        total, lost = total + count, lost + len(gone)
        where = f" missed: {', '.join(map(str, gone))}" if gone else ""
        lines.append(f"{path.relative_to(root).as_posix()}: {count - len(gone)} of {count}{where}")
    return total, lost, lines


def main() -> int:
    result, missed = run_suites()
    total, lost, lines = report(missed)
    sys.stdout.write("\n".join(lines) + "\n")
    share = 100.0 if not total else 100.0 * (total - lost) / total
    sys.stdout.write(f"line coverage: {total - lost} of {total} lines ({share:.1f}%),"
                     f" {result.testsRun} tests\n")
    return 0 if result.wasSuccessful() and not lost else 1


if __name__ == "__main__":
    sys.exit(main())
