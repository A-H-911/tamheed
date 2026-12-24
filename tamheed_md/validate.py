"""Compare an exported folder with its store (FORMAT.md, sections 5 to 10).

The check builds a fresh export in memory and compares the folder with it. A finding names a
place: the file, the table, the id and the column. It never holds the value of a column.
"""
from __future__ import annotations

import json
import os
import posixpath
import re
from pathlib import Path, PurePosixPath
from typing import Iterator, NamedTuple

from tamheed_md import MARK, Files, Row, Snapshot, Tables, export, facts, file_name, inside, mdparse, name_text

_RULES = "reference/rules.json"
_EDGES = "trace_edges"
# The file of each table that is not a family.
_RECORD_FILES = {"packages": "data/package.md", "entity_types": "data/registry.md",
                 "omissions": "data/omissions.md", _EDGES: "data/trace-edges.md"}
_LINK = re.compile(r"\[.*\]\((.*)\)")
_LEFT_OUT = " (left out)"


class Report(NamedTuple):
    """The result of a check. `code` is 0 for clean, 1 for differences, 2 for a check that did not run."""
    code: int
    findings: list[str]


class _Stopped(Exception):
    """The check cannot run. The text is the reason."""


def validate(out_dir: str | os.PathLike, package_dir: str | os.PathLike,
             pages_for: export.PagesFor | None = None) -> Report:
    """Compare an exported folder with the store of a package."""
    try:
        snapshot = export.read_store(package_dir)
    except (export.Refused, OSError) as error:
        return _stopped(error)
    return validate_snapshot(out_dir, snapshot, pages_for)


def validate_snapshot(out_dir: str | os.PathLike, snapshot: Snapshot,
                      pages_for: export.PagesFor | None = None) -> Report:
    """Compare an exported folder with a snapshot."""
    root = Path(out_dir)
    try:
        rules = facts.rules()
        expected = export.expected_files(snapshot, rules, pages_for)
        _check_versions(root, rules)
        findings = [*_compare(root, snapshot, rules, expected)]
    except (export.Refused, _Stopped, OSError) as error:
        return _stopped(error)
    return Report(1 if findings else 0, [_one_line(finding) for finding in findings])


def _stopped(error: Exception) -> Report:
    return Report(2, [_one_line(f"the check could not run: {error}")])


def _one_line(text: str) -> str:
    """Give a text that each console can show: a name in the folder can hold any character."""
    return re.sub(r"[^ -~]", lambda found: ascii(found.group())[1:-1], text)


def _check_versions(root: Path, rules: dict) -> None:
    """Stop when another build wrote the folder.

    The reader refuses a file that is not JSON, that is nested too deep, or that is not an object.
    The walk gives the finding for a file whose real place is outside the folder.
    """
    if not inside(root, root / _RULES):
        return
    try:
        found = json.loads((root / _RULES).read_bytes())
    except (ValueError, RecursionError):
        return
    if isinstance(found, dict) and found.get("versions") != rules["versions"]:
        raise _Stopped(f"the versions in {_RULES} are not the versions of this build")


def _compare(root: Path, snapshot: Snapshot, rules: dict, expected: Files) -> Iterator[str]:
    present, refused = _walk(root)
    yield from (f"{name}: {refused[name]}" for name in sorted(refused))
    yield from (f"{name}: the export does not have this file" for name in sorted(present - expected.keys()))
    yield from (f"{name}: the file is absent" for name in sorted(expected.keys() - present)
                if refused.keys().isdisjoint((name, *map(str, PurePosixPath(name).parents))))
    changed = {name: text for name in sorted(present & expected.keys())
               if (text := (root / name).read_bytes().replace(b"\r", b"")) != expected[name].replace(b"\r", b"")}
    yield from (f"{name}: the file differs from a fresh export" for name in changed if not name.startswith("data/"))
    if refused:
        return  # the reader must not follow these links, and it needs the whole folder
    try:
        tables, blocks = mdparse.parse(root), mdparse.built(root)
    except mdparse.Malformed as error:
        # The rest of the reason can hold a text of the file. The word alone does not.
        word = error.reason.split(":")[0]
        yield f"{error.file}, line {error.line}: the file is not in the format ({word})"
        return
    except (KeyError, TypeError, ValueError, StopIteration) as error:
        raise _Stopped(f"{_RULES} does not have the shape of the format") from error
    yield from _rows(tables, snapshot.tables, rules)
    yield from _blocks(blocks, expected, present)
    left_out = {item[:3] for item in snapshot.left_out}
    for name, text in changed.items():
        if name.startswith("data/"):
            yield from _references(name, text.decode("utf-8"), left_out, rules, present)


def _walk(root: Path) -> tuple[set[str], dict[str, str]]:
    """Give the path of each file, and each path that the check does not follow, with the reason.

    A folder whose name starts with a dot is not part of the export. A link counts by its real
    place. `os.walk` is not in use here: its answer for a junction and for a symbolic link differs.
    """
    present: set[str] = set()
    refused: dict[str, str] = {}
    # Each item is a folder, the start of the names in it, and the real places on the way to it.
    waiting: list[tuple[str, str, tuple[str, ...]]] = [(str(root), "", (os.path.realpath(root),))]
    while waiting:
        folder, start, way = waiting.pop()
        with os.scandir(folder) as entries:
            for entry in entries:
                name, is_folder = start + entry.name, entry.is_dir()
                if is_folder and entry.name.startswith("."):
                    continue
                # A file that is no link has its real place in the folder that holds it.
                if (is_folder or entry.is_symlink()) and not inside(root, entry.path):
                    refused[name] = "the real place of this path is outside the folder"
                elif not is_folder:
                    present.add(name)
                elif (real := os.path.realpath(entry.path)) in way:
                    refused[name] = "the link leads back to a folder that holds it"
                else:
                    waiting.append((entry.path, f"{name}/", (*way, real)))
    return present, refused


# --------------------------------------------------------------------------- the rows

def _rows(found: Tables, stored: Tables, rules: dict) -> Iterator[str]:
    for table, columns in rules["columns"].items():
        keys = [column["name"] for column in columns if column["pk"]]
        mine, theirs = _by_key(found.get(table, []), keys), _by_key(stored[table], keys)
        for key in sorted(mine.keys() | theirs.keys()):
            name = " ".join(map(file_name, key))
            place = f"{_RECORD_FILES.get(table, f'data/{table}/{name}.md')}: table {table}, id {name}"
            if key not in theirs:
                yield f"{place}: a row that the store does not hold"
            elif key not in mine:
                yield f"{place}: a row that the folder lacks"
            elif mine[key] != theirs[key]:
                yield from (f"{place}, column {column['name']}: the value differs from the store"
                            for column in columns
                            if mine[key].get(column["name"]) != theirs[key][column["name"]])


def _by_key(rows: list[Row], keys: list[str]) -> dict[tuple[str, ...], Row]:
    return {tuple(str(row.get(name)) for name in keys): row for row in rows}


# --------------------------------------------------------------------------- the built text

def _blocks(found: Files, expected: Files, present: set[str]) -> Iterator[str]:
    """Compare the built block of each entity file and of each family table."""
    for name in sorted(present & expected.keys()):
        if not name.startswith("data/") or name in _RECORD_FILES.values():
            continue
        block = "links" if name.count("/") == 2 else "table"
        mine = found.get(f"{name}#{block}")
        if mine is None:
            yield f"{name}: the built block {block} is absent"
        elif mine != _block(expected[name], block):
            yield f"{name}: the built block {block} is stale"


def _block(content: bytes, name: str) -> bytes:
    """Give the lines of the built block of a fresh file. It stands before each value block."""
    rest = content.partition(f"\n{MARK}built name={name} -->\n".encode("ascii"))[2]
    return rest.partition(f"\n{MARK}end-built name={name} -->\n".encode("ascii"))[0] + b"\n"


# --------------------------------------------------------------------------- the references

def _references(name: str, text: str, left_out: set[tuple], rules: dict, present: set[str]) -> Iterator[str]:
    """Check the reference cells of one file of the folder.

    The reader gives the same id for a link to a wrong folder and for a left-out cell, so the
    rows do not show each fault. Only a file that differs from a fresh export comes here.
    """
    if name == _RECORD_FILES[_EDGES]:
        for line, cells in _first_table(text):
            for column, cell in zip(("from_id", "to_id"), cells):
                if not _has_file(cell, name, present):
                    yield f"{name}, line {line}: table {_EDGES}, column {column}: the link has no file"
        return
    if name.count("/") != 2:
        return
    table = name.split("/")[1]
    entity_id = name_text(posixpath.basename(name)[:-len(".md")])
    columns = {item["column"] for item in rules["references"] if item["table"] == table}
    for _, (column, cell) in _first_table(text):
        place = f"{name}: table {table}, id {file_name(entity_id)}, column {column}"
        if column not in columns or not cell:
            continue
        if cell.endswith(_LEFT_OUT):
            if (table, entity_id, column) not in left_out:
                yield f"{place}: the export does not leave out this reference"
        elif not _has_file(cell, name, present):
            yield f"{place}: the link has no file"


def _first_table(text: str) -> Iterator[tuple[int, list[str]]]:
    """Give the number and the cells of each row of the first table, with no header row.

    The field table can follow with no empty line between the two. It is not part of the first.
    """
    lines = text.split("\n")
    first = next(at for at, line in enumerate(lines) if line.startswith("|"))
    for at in range(first + 2, len(lines)):
        cells = [cell.strip(" ") for cell in lines[at][1:-1].split("|")]
        if not lines[at].startswith("|") or cells == ["custom field", "value"]:
            return
        yield at + 1, cells


def _has_file(cell: str, name: str, present: set[str]) -> bool:
    """Tell if the target of a link is a file of the folder. The reader has accepted the link."""
    target = _LINK.sub(r"\1", cell).replace("%25", "%")
    return posixpath.normpath(posixpath.join(posixpath.dirname(name), target)) in present
