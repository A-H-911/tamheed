"""Write each file of an exported folder again from the records of the folder (FORMAT.md, section 15).

A person can edit the records by hand. The text that the tool builds from them is then stale.
No store has a part in this. Each file is built in memory first, so a refusal writes nothing.
"""
from __future__ import annotations

import json
import os
import secrets
from pathlib import Path, PurePosixPath
from typing import Iterable, NamedTuple

from tamheed_md import (LEFT_OUT_TABLE, TOOL_VERSION, Files, LeftOut, Snapshot, Tables, export, facts, file_name,
                        is_link, mdparse, one_line, validate)

_RULES = "reference/rules.json"
_MANIFEST = "reference/manifest.json"
_MANIFEST_KEYS = {"versions", "package", "counts", "left_out"}
_READER_KEYS = ("columns", "families", "references")  # the keys of `rules.json` that the reader uses
# The reader takes such a file that is absent as a table with no row. An empty new file would hide the loss.
_RECORD_FILES = ("data/package.md", "data/registry.md", "data/omissions.md", "data/trace-edges.md")
_EDGES = "trace_edges"
_LEFT_OUT = " (left out)"  # the end of the cell of a left-out reference
_NAME_MAX = 80  # a note or a reason holds this many characters of a name of the folder at most


class Rebuilt(NamedTuple):
    """The result of a rebuild. `code` is 0, or 2 for a refusal."""
    code: int
    written: list[str]  # the paths of the files that it wrote, in name order
    notes: list[str]    # what it did not read, and the files that are not part of the export
    reason: str         # the line of a refusal, or the empty text


def rebuild(out_dir: str | os.PathLike, pages_for: export.PagesFor | None = None) -> Rebuilt:
    """Write each file of the export that differs from a fresh export of the folder's own records.

    A fault of the system raises `OSError`. Some files can then be new and others old. A second
    call writes the rest.
    """
    root = Path(out_dir)
    try:
        snapshot, notes = folder_snapshot(root)
        files = _expected(snapshot, pages_for)
        _check_places(root, files, snapshot.registry_status)
    except export.Refused as error:
        return _refusal(root, str(error))
    except mdparse.Malformed as error:
        # The rest of the reason can hold a text of the file. The word alone does not.
        word = error.reason.split(":")[0]
        return _refusal(root, f"{_shown(error.file)}, line {error.line}: the file is not in the format ({word})")
    present = validate.walk(root).present
    notes += [one_line(f"{_shown(name)}: the export does not have this file, and it stays")
              for name in sorted(present - files.keys())]
    changed = [name for name, content in files.items() if not _holds(root / name, content)]
    for name in changed:
        _write(root / name, files[name])
    return Rebuilt(0, sorted(changed), notes, "")


def folder_snapshot(out_dir: str | os.PathLike) -> tuple[Snapshot, list[str]]:
    """Give the snapshot of the records of a folder, and the notes. It writes nothing.

    A refusal raises `export.Refused` with one line. A file that is not in the format raises
    `mdparse.Malformed`, and the caller chooses its line.
    """
    root = Path(out_dir)
    try:
        notes = _notes_of(root)
        rules = facts.rules()
        _check_rules(_object(root, _RULES), rules)
        left_out = _left_out(_object(root, _MANIFEST))
    except export.Refused as error:
        raise export.Refused(one_line(str(error))) from error  # a reason can hold a name of the folder
    tables = mdparse.parse(root)
    cells = _cells(root, left_out, tables, rules)
    kept = []
    for item in left_out:
        table, key, column, _ = item
        if column is None or cells.get((table, key), {}).get(column, "").endswith(_LEFT_OUT):
            kept.append(item)
        else:  # a person replaced the reference by hand. With the item, the writer would hide the new cell
            notes.append(one_line(f"{_MANIFEST}: the left-out item {_shown(table)} {_shown(key)} {_shown(column)}"
                                  " no longer applies, and rebuild removes it"))
    known = {row["type_id"] for row in tables["entity_types"]}
    status = {family["table"]: "registered" if family["type"] in known else "not-registered"
              for family in rules["families"]}
    return Snapshot(tables, kept, status), notes


def _shown(name: str) -> str:
    return name[:_NAME_MAX]


def _refusal(root: Path, reason: str) -> Rebuilt:
    """Give the result of a refusal. Its notes are those of the walk: a refusal removes no left-out item."""
    notes = validate.walk(root).notes if root.is_dir() and not is_link(root) else []
    return Rebuilt(2, [], [one_line(note) for note in notes], one_line(reason))


# --------------------------------------------------------------------------- the folder

def _notes_of(root: Path) -> list[str]:
    """Give the notes of the folder. Refuse a link, and the absence of a file that must be there."""
    if is_link(root):
        raise export.Refused("the target is a symbolic link or a junction. Name the folder that it leads to")
    if not root.is_dir():
        raise export.Refused("the target is not a folder")
    found = validate.walk(root)
    if found.links:
        raise export.Refused(f"{_shown(min(found.links))}: a symbolic link or a junction, and an export holds none")
    absent = {name: name for name in (_RULES, _MANIFEST, *_RECORD_FILES) if name not in found.present}
    _check_case(absent, sorted(found.present))
    for name in absent:
        raise export.Refused(f"{name}: the file is absent")
    return [one_line(note) for note in found.notes]


def _object(root: Path, name: str) -> dict:
    try:
        value = json.loads((root / name).read_bytes())
    except (ValueError, RecursionError):
        value = None
    if not isinstance(value, dict):
        raise export.Refused(f"{name}: the file does not hold a JSON object")
    return value


# --------------------------------------------------------------------------- the snapshot

def _expected(snapshot: Snapshot, pages_for: export.PagesFor | None) -> Files:
    """Give each file of a fresh export of the snapshot."""
    try:
        return export.expected_files(snapshot, facts.rules(), pages_for)
    except UnicodeEncodeError as error:
        raise export.Refused("a text of the folder has no UTF-8 form") from error


def _check_rules(found: dict, rules: dict) -> None:
    """Refuse another format, and a folder whose data has another shape. Other versions are no reason."""
    versions = found.get("versions")
    if not isinstance(versions, dict) or versions.get("tool") != TOOL_VERSION:
        raise export.Refused(f"{_RULES}: the folder does not have the format number {TOOL_VERSION}")
    for key in _READER_KEYS:
        theirs, mine = found.get(key), rules[key]
        if theirs == mine:
            continue
        place = f"the key {key}"
        if key == "columns" and isinstance(theirs, dict):
            table = min(name for name in theirs.keys() | mine.keys()
                        if name not in theirs or name not in mine or theirs[name] != mine[name])
            place = f"the table {_shown(table)}"
        raise export.Refused(f"{_RULES}: {place} differs from the one of this build")


def _left_out(manifest: dict) -> list[LeftOut]:
    """Give the items of the manifest that the export left out of the folder."""
    items = manifest.get("left_out")
    if manifest.keys() != _MANIFEST_KEYS or not isinstance(items, list) or not all(map(_is_item, items)):
        raise export.Refused(f"{_MANIFEST}: the file has another shape than the format gives")
    return [LeftOut(**item) for item in items]


def _is_item(item: object) -> bool:
    """Tell if an item has the four parts. One with no column is a standup report or an edge of one."""
    return (isinstance(item, dict) and item.keys() == set(LeftOut._fields)
            and all(isinstance(value, str) or (value is None and key == "column") for key, value in item.items())
            and (item["column"] is not None or item["table"] in (LEFT_OUT_TABLE, _EDGES)))


def _cells(root: Path, left_out: list[LeftOut], tables: Tables, rules: dict) -> dict[tuple[str, str], dict[str, str]]:
    """Give the cells of the column table of each record that an item names, by the name of the column.

    A path comes from a record of the folder, and never from the text of an item alone.
    """
    records = {(family["table"], row["id"]) for family in rules["families"] for row in tables[family["table"]]}
    cells = {}
    for table, key in records & {(item.table, item.key) for item in left_out}:
        content = (root / f"data/{table}/{file_name(key)}.md").read_bytes()
        text = content.replace(b"\r\n", b"\n").decode("utf-8")
        # The reader has accepted the file, so each row has two cells.
        cells[table, key] = {column: cell for _, (column, cell) in validate._first_table(text)}
    return cells


# --------------------------------------------------------------------------- the write

def _check_places(root: Path, files: Files, families: Iterable[str]) -> None:
    """Refuse a folder in the place of a file, a file in the place of a folder, and another letter case."""
    for name in files:
        if (root / name).is_dir():
            raise export.Refused(f"{name}: the export needs a file here, and it is a folder")
    names = {path for name in files for path in (PurePosixPath(name), *PurePosixPath(name).parents)}
    names |= {PurePosixPath("data", table) for table in families}  # the reader also knows one with no record
    folders: dict[PurePosixPath, dict[str, str]] = {}  # each folder to the paths in it, by their lower case
    for path in names:
        folders.setdefault(path.parent, {})[str(path).lower()] = str(path)
    for folder in sorted(folders):
        if (root / folder).is_file():
            raise export.Refused(f"{folder}: the export needs a folder here, and it is a file")
        if (root / folder).is_dir():
            _check_case(folders[folder], [str(folder / name) for name in sorted(os.listdir(root / folder))])


def _check_case(expected: dict[str, str], found: Iterable[str]) -> None:
    """Refuse a path that differs from an expected one only in letter case. On Windows the two are one file.

    `expected` maps the lower case of each path to the path.
    """
    for name in found:
        path = expected.get(name.lower(), name)
        if path != name:
            raise export.Refused(f"{_shown(name)}: the name differs from {path} only in letter case")


def _holds(path: Path, content: bytes) -> bool:
    return path.is_file() and path.read_bytes() == content


def _write(path: Path, content: bytes) -> None:
    """Write a new file beside the path, and give it the name in one step."""
    path.parent.mkdir(parents=True, exist_ok=True)
    beside = path.parent / f".tamheed-{secrets.token_hex(8)}"
    try:
        with beside.open("xb") as file:
            file.write(content)
        os.replace(beside, path)
    finally:
        beside.unlink(missing_ok=True)
