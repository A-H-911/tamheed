"""The three commands of the tool: `export`, `validate` and `init`.

    python tamheed_md export <package-dir> <out-dir>
    python tamheed_md validate <out-dir> <package-dir>
    python tamheed_md init <out-dir> --name <name> --title <title> --profile <profile>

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

from tamheed_md import export, one_line, product, validate  # noqa: E402

_RESULT = {0: "clean", 1: "the folder differs from the store", 2: "the check did not run"}


def main(argv: list[str] | None = None) -> int:
    """Run one command. Give the exit code."""
    args = _parser().parse_args(argv)
    try:
        if args.command == "validate":
            report = validate.validate(args.out_dir, args.package_dir, product.pages_for)
            for line in (*report.findings, *report.notes):
                _say(line, sys.stdout)
            _say(_RESULT[report.code], sys.stdout)
            return report.code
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
    two = commands.add_parser("validate", help="compare an exported folder with its store")
    two.add_argument("out_dir")
    two.add_argument("package_dir")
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
