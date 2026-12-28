"""The four commands of the tool: `export`, `validate`, `rebuild` and `init`.

    python tamheed_md export <package-dir> <out-dir>
    python tamheed_md validate <out-dir> [<package-dir>]
    python tamheed_md rebuild <out-dir>
    python tamheed_md init <out-dir> --name <name> --title <title> --profile <profile>

With no package, `validate` compares the folder with its own records. `rebuild` writes the
derived text of a folder again from its records. Neither needs a store then.

The exit code is 0 for success, 1 when `validate` finds a difference, and 2 for a refusal
or for a fault of the tool.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TextIO

# `python tamheed_md` puts this folder on the path, and not the folder that holds the package.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tamheed_md import export, one_line, product, rebuild, validate  # noqa: E402

_RESULT = {0: "clean", 1: "the folder differs from the store", 2: "the check did not run"}
# With a folder alone, the last line says what the check tested, and what it did not.
_ALONE = {0: "clean: the format, the built text and the rules of reference/rules.json. The guide has the other rules",
          1: "the folder differs from its own records", 2: _RESULT[2]}


def main(argv: list[str] | None = None) -> int:
    """Run one command. Give the exit code."""
    args = _parser().parse_args(argv)
    try:
        if args.command == "validate":
            report = validate.validate(args.out_dir, args.package_dir, product.pages_for)
            for line in (*report.findings, *report.notes):
                _say(line, sys.stdout)
            _say((_ALONE if args.package_dir is None else _RESULT)[report.code], sys.stdout)
            return report.code
        if args.command == "rebuild":
            result = rebuild.rebuild(args.out_dir, product.pages_for)
            for line in result.notes:
                _say(line, sys.stdout)
            if result.code:
                _say(f"refused: {result.reason}", sys.stderr)
                return result.code
            count = len(result.written)
            _say(f"rebuilt: {count} files" if count else "rebuilt: no file differs", sys.stdout)
            return 0
        if args.command == "export":
            export.export_data(args.package_dir, args.out_dir, product.pages_for)
        else:
            export.init(args.out_dir, args.name, args.title, args.profile, product.pages_for)
    except (export.Refused, OSError) as error:
        _say(f"refused: {error}", sys.stderr)
        return 2
    except Exception as error:  # noqa: BLE001 - the last line of defence of a command
        # Python ends with the code 1 for an error that nobody catches, and 1 means here that
        # the folder differs. A fault of the tool is the code 2, with its name.
        _say(f"failed: {type(error).__name__}: {error}", sys.stderr)
        return 2
    _say(f"wrote {args.out_dir}", sys.stdout)
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tamheed_md", description="Write a Tamheed store as Markdown files.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("export", help="write the store of a package into a new folder")
    one.add_argument("package_dir")
    one.add_argument("out_dir")
    two = commands.add_parser("validate", help="compare an exported folder with its store, or with its own records")
    two.add_argument("out_dir")
    two.add_argument("package_dir", nargs="?")
    four = commands.add_parser("rebuild", help="write the derived text of an exported folder again")
    four.add_argument("out_dir")
    three = commands.add_parser("init", help="write the export of a new and empty package")
    three.add_argument("out_dir")
    for name in ("name", "title", "profile"):
        three.add_argument(f"--{name}", required=True)
    return parser


def _say(text: str, stream: TextIO) -> None:
    """Write one line that each console can show. A text can hold any character."""
    stream.write(one_line(text) + "\n")


if __name__ == "__main__":
    sys.exit(main())
