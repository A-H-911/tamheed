"""Compare an exported folder with its store (FORMAT.md, sections 5 to 10).

The check builds a fresh export in memory and compares the folder with it. A finding names a
place: the file, the table, the id and the column. It never holds the value of a column.
"""
from __future__ import annotations

import json
import os
import posixpath
from pathlib import Path, PurePosixPath
from typing import Iterator, NamedTuple

from tamheed_md import (MARK, Files, Row, Snapshot, Tables, export, facts, file_name, is_link, mdparse,
                        name_text, one_line)

_RULES = "reference/rules.json"
_EDGES = "trace_edges"
# The file of each table that is not a family.
_RECORD_FILES = {"packages": "data/package.md", "entity_types": "data/registry.md",
                 "omissions": "data/omissions.md", _EDGES: "data/trace-edges.md"}
_LEFT_OUT = " (left out)"
_NOT_COMPARED = ("data: the rows and the built blocks were not compared."
                 " Correct the findings above, then run the check again")


class Report(NamedTuple):
    """The result of a check. `code` is 0 for clean, 1 for differences, 2 for a check that did not run."""
    code: int
    findings: list[str]
    notes: list[str] = []  # what the check did not read. A note does not change the code


class _Walk(NamedTuple):
    """The paths of a folder: its files, its links, and a note for each folder that is not checked."""
    present: set[str]
    links: set[str]
    notes: list[str]


class _Stopped(Exception):
    """The check cannot run. The text is the reason."""


def validate(out_dir: str | os.PathLike, package_dir: str | os.PathLike,
             pages_for: export.PagesFor | None = None) -> Report:
    """Compare an exported folder with the store of a package."""
    try:
        snapshot = export.read_store(package_dir)
    except (export.Refused, OSError) as error:
        return Report(2, [_stop_line(error)])
    return validate_snapshot(out_dir, snapshot, pages_for)


def validate_snapshot(out_dir: str | os.PathLike, snapshot: Snapshot,
                      pages_for: export.PagesFor | None = None) -> Report:
    """Compare an exported folder with a snapshot.

    When something stops the check, the findings before it stay, and the last line gives the reason.
    """
    root = Path(out_dir)
    findings: list[str] = []
    notes: list[str] = []
    try:
        rules = facts.rules()
        expected = export.expected_files(snapshot, rules, pages_for)
        _check_versions(root, rules)
        walk = _walk(root)
        notes += [one_line(note) for note in walk.notes]
        for finding in _compare(root, snapshot, rules, expected, walk):
            findings.append(one_line(finding))
    except (export.Refused, _Stopped, OSError) as error:
        return Report(2, [*findings, _stop_line(error)], notes)
    return Report(1 if findings else 0, findings, notes)


def _stop_line(error: Exception) -> str:
    return one_line(f"the check could not run: {error}")


def _check_versions(root: Path, rules: dict) -> None:
    """Stop when another build wrote the folder.

    The reader refuses a file that is not JSON, that is nested too deep, or that is not an object.
    The walk gives the finding for a link.
    """
    if any(is_link(root / name) for name in (posixpath.dirname(_RULES), _RULES)):
        return
    try:
        found = json.loads((root / _RULES).read_bytes())
    except (ValueError, RecursionError):
        return
    if isinstance(found, dict) and found.get("versions") != rules["versions"]:
        raise _Stopped(f"the versions in {_RULES} are not the versions of this build")


def _compare(root: Path, snapshot: Snapshot, rules: dict, expected: Files, walk: _Walk) -> Iterator[str]:
    present, links, _ = walk
    yield from (f"{name}: a symbolic link or a junction, and an export holds none" for name in sorted(links))
    yield from (f"{name}: the export does not have this file" for name in sorted(present - expected.keys()))
    yield from (f"{name}: the file is absent" for name in sorted(expected.keys() - present)
                if links.isdisjoint((name, *map(str, PurePosixPath(name).parents))))
    changed = {name: text for name in sorted(present & expected.keys())
               if (text := _lines((root / name).read_bytes())) != _lines(expected[name])}
    yield from (f"{name}: the file differs from a fresh export" for name in changed if not name.startswith("data/"))
    try:
        # The reader needs the whole folder, and rules that this build wrote.
        if links or _RULES in changed:
            if not links:
                _check_rules(root)
            yield _NOT_COMPARED
            return
        tables, blocks = mdparse.parse(root), mdparse.built(root)
    except mdparse.Malformed as error:
        # The rest of the reason can hold a text of the file. The word alone does not.
        word = error.reason.split(":")[0]
        yield f"{error.file}, line {error.line}: the file is not in the format ({word})"
        yield _NOT_COMPARED
        return
    yield from _rows(tables, snapshot.tables, rules)
    yield from _blocks(blocks, expected, present)
    left_out = {item[:3] for item in snapshot.left_out}
    for name, text in changed.items():
        if name.startswith("data/"):
            yield from _references(name, text.decode("utf-8"), left_out, rules, present)


def _lines(content: bytes) -> bytes:
    """Read a carriage return and a newline as one newline: a checkout can give such line ends."""
    return content.replace(b"\r\n", b"\n")


def _check_rules(root: Path) -> None:
    """Refuse a `rules.json` that is not in the format. A key that is absent stops the check."""
    try:
        mdparse.read_rules(root)
    except KeyError as error:
        raise _Stopped(f"{_RULES} does not have the shape of the format") from error


def _walk(root: Path) -> _Walk:
    """List the folder. No link is entered. A folder whose name starts with a dot gives a note.

    `os.walk` is not in use here: its answer for a junction and for a symbolic link differs.
    """
    present: set[str] = set()
    links: set[str] = set()
    hidden: list[str] = []
    waiting = [(str(root), "")]  # each item is a folder and the start of the names in it
    while waiting:
        folder, start = waiting.pop()
        for entry, is_folder in _entries(folder):
            name = start + entry.name
            if entry.is_symlink() or is_folder and is_link(entry.path):
                links.add(name)
            elif not is_folder:
                present.add(name)
            elif entry.name.startswith("."):
                hidden.append(f"{name}: not checked (a folder whose name starts with a dot),"
                              f" {_count(entry.path)} files")
            else:
                waiting.append((entry.path, f"{name}/"))
    return _Walk(present, links, sorted(hidden))


def _count(folder: str) -> int:
    """Count the files of a folder and of each folder below it. A link counts as one file."""
    count = 0
    waiting = [folder]
    while waiting:
        for entry, is_folder in _entries(waiting.pop()):
            if is_folder and not is_link(entry.path):
                waiting.append(entry.path)
            else:
                count += 1
    return count


def _entries(folder: str) -> list[tuple[os.DirEntry[str], bool]]:
    """Give each entry of a folder, and if it is a folder. The answer does not follow a symbolic link."""
    with os.scandir(folder) as entries:
        return [(entry, entry.is_dir(follow_symlinks=False)) for entry in entries]


# --------------------------------------------------------------------------- the rows

def _rows(found: Tables, stored: Tables, rules: dict) -> Iterator[str]:
    for table, columns in rules["columns"].items():
        keys = [column["name"] for column in columns if column["pk"]]
        mine, theirs = _by_key(found.get(table, []), keys), _by_key(stored[table], keys)
        for key in sorted(mine.keys() | theirs.keys()):
            name = " ".join(map(_key_name, key))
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


def _key_name(text: str) -> str:
    """Give the file name of a key. Half of a surrogate pair has none, and the report escapes it."""
    try:
        return file_name(text)
    except UnicodeEncodeError:
        return ascii(text)[1:-1]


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
    target = cell[cell.rfind("](") + 2:-1].replace("%25", "%")
    return posixpath.normpath(posixpath.join(posixpath.dirname(name), target)) in present
