"""Read an exported folder back into rows (FORMAT.md, sections 2 to 8).

`parse` gives the rows of the records. `built` gives the text of the built blocks as it is
in the folder. The reader collects each fault of a file and raises the one on the lowest
line. The reason of a fault starts with the word that FORMAT.md, section 5.6, gives for it.
"""
from __future__ import annotations

import codecs
import json
import os
import re
from pathlib import Path
from typing import Any, NamedTuple

from tamheed_md import (MARK, Files, Row, Tables, Written, fields_of, fields_text, file_name, in_id_order,
                        inside, is_simple, link_target, name_text, target_name)
from tamheed_md import codec

_RULES = "reference/rules.json"
_EDGES = ("trace_edges", "data/trace-edges.md", "# Trace edges")
_REGISTRY = ("entity_types", "data/registry.md", "# Registry")
_OMISSIONS = ("omissions", "data/omissions.md", "# Omissions")
_PACKAGE = ("packages", "data/package.md", "# Package")
_COLUMN_HEADER = ["column", "value"]
_FIELD_HEADER = ["custom field", "value"]
_LEFT_OUT = " (left out)"  # the end of a reference to a row that the export leaves out
_BLOCK_FORMS = {"(long)": "marked", "(fenced)": "fenced"}

_TABLE_NAME = re.compile("[a-z_]+")
_RECORD = re.compile(f"{MARK}record table=(.*) -->")
_VALUE = re.compile(f"{MARK}value ((?:column|field)=.*) -->")
_BUILT = re.compile(f"{MARK}built name=(.*) -->")
_LABEL = re.compile(r"\*\*(?:column|field): .*\*\*")
_FENCE = re.compile("(`{3,})(?:text|json)")
_LINK = re.compile(r"\[.*\]\((.*)/([^/]*)\.md\)")
_DELIMITER = re.compile(r"[ \t]*:?-+:?[ \t]*")


class Malformed(ValueError):
    """A file of the folder breaks a rule of the format."""

    def __init__(self, file: str, line: int, reason: str) -> None:
        super().__init__(f"{file}, line {line}: {reason}")
        self.file = file
        self.line = line
        self.reason = reason


class _Rules(NamedTuple):
    """The facts that the reader takes from `rules.json`, and the entities of the folder."""
    columns: dict[str, list[dict]]
    families: list[str]
    targets: dict[tuple[str, str], list[str]]  # a reference column to the tables that it can name
    any_family: set[tuple[str, str]]  # the reference columns whose target is `entity_index`
    names: dict[str, list[str]]  # a family to the names of its entity files in the folder


class _Cell(NamedTuple):
    """A cell of a record, and the place of its value."""
    line: int
    form: str
    store: dict[str, Any]
    key: str
    sql_type: str | None  # None for a custom field


class _File:
    """The lines of one file and the faults that the reader found in them."""

    def __init__(self, root: Path, name: str) -> None:
        self.name = name
        self.faults: list[tuple[int, str]] = []
        if os.path.islink(root / name):
            _check_place(root, name, name)
        raw = (root / name).read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            raise Malformed(name, 1, "UTF-8: the file is not UTF-8 text") from error
        if raw.startswith(codecs.BOM_UTF8):
            raise Malformed(name, 1, "mark: the file starts with a byte order mark")
        self.text = text.replace("\r", "")
        # The empty lines at the end go, so the last item is the last line with text.
        self.lines = self.text.rstrip("\n").split("\n")

    def fault(self, at: int, word: str, text: str) -> None:
        """Keep a fault. A place after the last line becomes the last line."""
        self.faults.append((min(at, len(self.lines) - 1) + 1, f"{word}: {text}"))

    def check(self) -> None:
        """Raise the fault on the lowest line. The first one that was found wins on one line."""
        if self.faults:
            raise Malformed(self.name, *min(self.faults, key=lambda fault: fault[0]))

    def heading(self, text: str) -> None:
        if self.lines[0] != text:
            self.fault(0, "heading", f"the first line must be {text!r}")

    def skip(self, at: int) -> int:
        """Give the place of the next line that is not empty."""
        while at < len(self.lines) and not self.lines[at]:
            at += 1
        return at

    def find(self, line: str, at: int) -> int | None:
        """Give the first place of a line from `at`."""
        return self.lines.index(line, at) if line in self.lines[at:] else None

    def match(self, pattern: re.Pattern[str], at: int) -> re.Match[str] | None:
        return pattern.fullmatch(self.lines[at]) if at < len(self.lines) else None


class _Record:
    """One record while the reader builds it."""

    def __init__(self, table: str, start: int) -> None:
        self.table = table
        self.start = start
        self.row: Row = {}
        self.fields: dict[str, Any] = {}
        self.read: dict[str, int] = {}      # each column that has its value, with its line
        self.cells: dict[str, _Cell] = {}   # each cell that asks for a block, by its marker name
        self.waiting: list[str] = []        # the marker names that have no block yet
        self.fields_line: int | None = None
        self.links: bytes | None = None
        self.values = False                 # true after the first value block


# --------------------------------------------------------------------------- the interface

def parse(out_dir: str | Path) -> Tables:
    """Give the rows of an exported folder, in the order of FORMAT.md, section 8."""
    root = Path(out_dir)
    rules = _read_rules(root)
    tables: Tables = {table: [] for table in rules.columns}
    for table in rules.families:
        rows = {str(record.row["id"]): record.row
                for _, record in _entities(root, table, rules)}
        tables[table] = [rows[entity_id] for entity_id in in_id_order(rows)]
    for table, name, heading in (_PACKAGE, _REGISTRY, _OMISSIONS):
        if _is_file(root, name):
            tables[table] = _records(_File(root, name), table, heading, rules)
    table, name, heading = _EDGES
    if _is_file(root, name):
        tables[table] = _edges(_File(root, name), table, heading, rules)
    return tables


def built(out_dir: str | Path) -> Files:
    """Give the content of each built block as it is in the folder. The key is `<path>#<name>`."""
    root = Path(out_dir)
    rules = _read_rules(root)
    found: Files = {}
    for table in rules.families:
        for name, record in _entities(root, table, rules):
            if record.links is not None:
                found[f"{name}#links"] = record.links
        name = f"data/{table}.md"
        if _is_file(root, name):
            file= _File(root, name)
            file.heading(f"# {table}")
            found.update(_page_blocks(file, 1, ("table",), strict=True))
    if _is_file(root, "index.md"):
        found.update(_page_blocks(_File(root, "index.md"), 0, ("statistics", "start-here"), strict=False))
    return found


# --------------------------------------------------------------------------- the files

def _read_rules(root: Path) -> _Rules:
    _check_place(root, "reference", _RULES)
    _is_file(root, _RULES)  # refuses a link to a place outside that is no file, and `_File` does the rest
    file = _File(root, _RULES)
    try:
        rules = json.loads(file.text)
    except json.JSONDecodeError as error:
        raise Malformed(_RULES, error.lineno, "form: the file is not JSON") from error
    except (RecursionError, ValueError) as error:  # too many levels, or an integer with too many digits
        raise Malformed(_RULES, 1, "form: the JSON reader cannot read the file") from error
    if not isinstance(rules, dict) or not _has_the_shape(rules["columns"], rules["families"], rules["references"]):
        raise Malformed(_RULES, 1, "form: the file has not the shape of the format")
    families = [family["table"] for family in rules["families"]]
    ends = [item[key] for item in rules["references"] for key in ("table", "target")]
    # The file is part of the folder, and a path comes from a name. So this check comes before each path.
    for name in [*families, *rules["columns"], *ends]:
        if not _TABLE_NAME.fullmatch(name):
            raise Malformed(_RULES, 1, "form: a table name can hold only the letters a to z and _")
    any_family = {(item["table"], item["column"]) for item in rules["references"] if item["target"] == "entity_index"}
    targets = {(item["table"], item["column"]): [item["target"]] for item in rules["references"]}
    targets.update(dict.fromkeys(any_family, families))
    _check_place(root, "data", "data")  # a refusal names the link itself, and not each family under it
    names = {table: _entity_names(root, table) for table in families}
    return _Rules(rules["columns"], families, targets, any_family, names)


def _has_the_shape(columns: object, families: object, references: object) -> bool:
    """Tell if the three parts of `rules.json` hold all that the reader uses."""
    def items(value: object, **types: type) -> bool:
        return isinstance(value, list) and all(
            isinstance(item, dict) and all(type(item.get(key)) is kind for key, kind in types.items())
            for item in value)

    if not (isinstance(columns, dict)
            and all(items(table, name=str, type=str, pk=bool) for table in columns.values())
            and all(column["type"] in ("TEXT", "INTEGER") for table in columns.values() for column in table)
            and items(families, table=str)
            and items(references, table=str, column=str, target=str, in_links=bool)):
        return False
    return (all(any(column["name"] == "id" for column in columns.get(family["table"], [])) for family in families)
            and all(any(column["pk"] for column in columns.get(table, []))
                    for table, _, _ in (_PACKAGE, _REGISTRY, _OMISSIONS))
            and len(columns.get(_EDGES[0], [])) == 3)


def _check_place(root: Path, path: str, name: str) -> None:
    """Refuse a path whose real place is outside the folder. `name` is the path that the refusal gives.

    The reader calls this for each folder that it enters, and for a file only when the file is a link.
    The place of each other file is the folder that holds it.
    """
    if not inside(root, root / path):
        raise Malformed(name, 1, "place: the path leads to a place outside the folder")


def _is_file(root: Path, name: str) -> bool:
    """Tell if a path is a file. A path that is no file can still be a link to a place outside."""
    found = (root / name).is_file()
    if not found:
        _check_place(root, name, name)
    return found


def _entity_names(root: Path, table: str) -> list[str]:
    """Give the name of each entity file of a family, with no `.md`."""
    folder = f"data/{table}"
    _check_place(root, folder, folder)
    if not (root / folder).is_dir():
        return []
    with os.scandir(root / folder) as entries:  # the listing tells the kind of each entry at no cost
        found = [entry.name for entry in entries
                 if entry.name.endswith(".md") and (entry.is_file() or _is_file(root, f"{folder}/{entry.name}"))]
    return [name[:-3] for name in sorted(found)]


def _entities(root: Path, table: str, rules: _Rules) -> list[tuple[str, _Record]]:
    """Read each entity file of a family. Give its path and its record."""
    files = [(f"data/{table}/{name}.md", name) for name in rules.names[table]]
    return [(path, _entity(_File(root, path), table, name, rules)) for path, name in files]


def _entity(file: _File, table: str, name: str, rules: _Rules) -> _Record:
    file.heading(f"# {name}")
    record = _one_record(file, table, rules, entity=True)
    if "id" in record.read and not _names(record.row["id"], name):
        file.fault(record.read["id"], "name", "the id does not give the name of the file")
    file.check()
    return record


def _names(entity_id: object, name: str) -> bool:
    try:
        return isinstance(entity_id, str) and file_name(entity_id) == name
    except UnicodeEncodeError:  # half of a surrogate pair has no UTF-8 form
        return False


def _one_record(file: _File, table: str, rules: _Rules, entity: bool) -> _Record:
    """Read the record of a file that holds one record."""
    at = _record_start(file, 1)
    if at == len(file.lines):
        file.fault(at, "record", "the file holds no record")
        file.check()
    record, at = _record(file, at, table, rules, entity)
    if at < len(file.lines):
        file.fault(at, "record", "the file must hold one record")
    return record


def _records(file: _File, table: str, heading: str, rules: _Rules) -> list[Row]:
    """Read `package.md`, `registry.md` or `omissions.md`."""
    file.heading(heading)
    if table == _PACKAGE[0]:
        records = [_one_record(file, table, rules, entity=False)]
    else:
        records = []
        at = _record_start(file, 1)
        while at < len(file.lines):
            record, at = _record(file, at, table, rules, entity=False)
            records.append(record)
    key = next(column["name"] for column in rules.columns[table] if column["pk"])
    rows: dict[str, Row] = {}
    for record in records:
        if key not in record.read:
            continue  # the cell has a fault of its own
        value = record.row[key]
        if value is None:
            file.fault(record.read[key], "key", f"the primary key {key} is null")
        elif value in rows:
            file.fault(record.start, "key", f"a second record has the same primary key {key}")
        rows[str(value)] = record.row
    file.check()
    return [rows[value] for value in sorted(rows)]


def _record_start(file: _File, at: int) -> int:
    """Give the place of the first record marker. Refuse each line before it."""
    start = next((n for n in range(at, len(file.lines)) if file.match(_RECORD, n)), len(file.lines))
    for n in range(at, start):
        if file.lines[n]:
            if start == len(file.lines):
                file.fault(n, "record", "a record must start here")
            else:
                file.fault(n, "part", "the line belongs to no part of the file")
    return start


def _edges(file: _File, table: str, heading: str, rules: _Rules) -> list[Row]:
    """Read the edge table."""
    file.heading(heading)
    names = [column["name"] for column in rules.columns[table]]
    lines, at = _table(file, file.skip(1), names)
    edges: dict[tuple[str, ...], Row] = {}
    for line, cells in lines:
        if len(cells) != len(names):
            file.fault(line, "column", f"the row must have {len(names)} cells")
            continue
        *ends, relation = cells
        ids = [_linked_id(cell, "", rules.families) for cell in ends]
        if None in ids:
            file.fault(line, "link", "an end of the edge is not the link of an entity")
        if not is_simple(relation):
            file.fault(line, "form", "the relation is not simple text")
        key = (*map(str, ids), relation)
        if key in edges:
            file.fault(line, "key", "a second row has the same edge")
        edges[key] = dict(zip(names, key))
    for n in range(at, len(file.lines)):
        if file.lines[n]:
            file.fault(n, "part", "the line belongs to no part of the file")
    file.check()
    return [edges[key] for key in sorted(edges)]


# --------------------------------------------------------------------------- a record

def _record(file: _File, at: int, table: str, rules: _Rules, entity: bool) -> tuple[_Record, int]:
    """Read the record that starts at a marker line. Give the place after it too."""
    record = _Record(table, at)
    if file.lines[at] != f"{MARK}record table={table} -->":
        file.fault(at, "table", f"the record must be one of {table}")
    at = file.skip(_columns(file, record, file.skip(at + 1), rules))
    header = at if at < len(file.lines) and _cells(file.lines[at]) == _FIELD_HEADER else None
    if header is not None:
        at = _field_table(file, record, header)
        if record.fields_line is None:
            file.fault(header, "field", "no cell of the record asks for a field table")
    elif record.fields_line is not None:
        file.fault(record.fields_line, "field", "the record has no field table")
    at = _blocks(file, record, at, entity)
    for name in record.waiting:
        file.fault(record.cells[name].line, "block", f"the cell has no block {name}")
    if header is not None:
        text = fields_text(record.fields)
        fields = fields_of(text)
        if fields is None or fields_text(fields) != text:
            file.fault(header, "field", "the fields do not come back from their normal form")
        record.row["custom_attributes"] = text
    return record, at


def _columns(file: _File, record: _Record, at: int, rules: _Rules) -> int:
    """Read the column table. Give the place after it."""
    schema = rules.columns[record.table]
    lines, after = _table(file, at, _COLUMN_HEADER)
    # With no empty line between the two tables, the header of the field table ends this one.
    header = next((n for n, (_, cells) in enumerate(lines) if cells == _FIELD_HEADER), None)
    if header is not None:
        after = lines[header][0]
        lines = lines[:header]
    for n, (line, cells) in enumerate(lines):
        if len(cells) != 2 or n >= len(schema) or cells[0] != schema[n]["name"]:
            file.fault(line, "column", "the row is not the next column of the schema")
            return after
        _column_cell(file, record, line, schema[n], cells[1], rules)
    if len(lines) < len(schema):
        file.fault(max(at, after - 1), "column", f"the column {schema[len(lines)]['name']} is absent")
    return after


def _column_cell(file: _File, record: _Record, line: int, column: dict, text: str, rules: _Rules) -> None:
    name = column["name"]
    record.row[name] = None  # each column has its place in schema order, before its block comes
    targets = rules.targets.get((record.table, name))
    if targets is not None:
        if text.endswith(_LEFT_OUT) and (record.table, name) in rules.any_family:
            record.row[name] = _left_out_id(text[:-len(_LEFT_OUT)], rules)
        elif text:
            record.row[name] = _linked_id(text, "../", targets)
        if text and record.row[name] is None:
            file.fault(line, "link", f"the cell of {name} is not a reference in the form of the format")
    elif name == "custom_attributes" and text == "(fields)":
        record.fields_line = line
    else:
        _cell(file, record, f"column={name}", text, _Cell(line, _BLOCK_FORMS.get(text, "inline"), record.row, name,
                                                          column["type"]))


def _field_table(file: _File, record: _Record, at: int) -> int:
    """Read the field table. Give the place after it."""
    lines, after = _table(file, at, _FIELD_HEADER)
    for line, cells in lines:
        if len(cells) != 2:
            file.fault(line, "column", "the row must have two cells")
        elif cells[0] in record.fields:
            file.fault(line, "key", "a second row has the same key")
        else:
            key, text = cells
            record.fields[key] = None
            _cell(file, record, f"field={file_name(key)}", text,
                  _Cell(line, _BLOCK_FORMS.get(text, "inline"), record.fields, key, None))
    return after


def _cell(file: _File, record: _Record, name: str, text: str, cell: _Cell) -> None:
    """Read the value of a cell, or keep the cell until its block comes."""
    if cell.form == "inline":
        _store(file, record, cell, Written("inline", text), cell.line)
    else:
        record.cells[name] = cell
        record.waiting.append(name)


def _store(file: _File, record: _Record, cell: _Cell, written: Written, at: int) -> None:
    """Decode a value and put it in its place. `at` is the line that a refusal names."""
    try:
        if cell.sql_type is None:
            cell.store[cell.key] = codec.decode_attr(written)
            return
        value = codec.decode(written, cell.sql_type)
    except codec.Malformed as error:
        file.fault(at, "form", error.reason)
        return
    if cell.key == "custom_attributes" and isinstance(value, str) and fields_of(value) is not None:
        file.fault(at, "form", "custom fields have one written form, the field table")
    cell.store[cell.key] = value
    record.read[cell.key] = cell.line


def _linked_id(cell: str, prefix: str, tables: list[str]) -> str | None:
    """Give the id of a link to an entity of one of the tables. Give None for each other text."""
    link = _LINK.fullmatch(cell)
    if link is None:
        return None
    folder, name = link.groups()
    try:
        entity_id = name_text(target_name(name))
    except ValueError:
        return None
    text = entity_id if is_simple(entity_id) else file_name(entity_id)
    right = cell == f"[{text}]({folder}/{link_target(file_name(entity_id))}.md)"
    return entity_id if right and folder in [prefix + table for table in tables] else None


def _left_out_id(name: str, rules: _Rules) -> str | None:
    """Give the id of a row that the export leaves out. Give None for a wrong name or an entity of the folder."""
    if any(name in names for names in rules.names.values()):
        return None
    try:
        return name_text(name)
    except ValueError:
        return None


# --------------------------------------------------------------------------- tables

def _cells(line: str) -> list[str]:
    """Split a row of a table. A line that is not a row has no cell."""
    if len(line) < 2 or line[0] != "|" or line[-1] != "|":
        return []
    return [cell.strip(" ") for cell in line[1:-1].split("|")]


def _table(file: _File, at: int, header: list[str]) -> tuple[list[tuple[int, list[str]]], int]:
    """Read the table that must start at `at`. Give its rows with their places, and the place after it."""
    if at >= len(file.lines) or _cells(file.lines[at]) != header:
        file.fault(at, "column", f"the header row of a table must be here: {', '.join(header)}")
        return [], at
    if at + 1 >= len(file.lines) or not _is_delimiter(file.lines[at + 1], len(header)):
        file.fault(at + 1, "column", "the delimiter row of the table must be here")
        return [], at + 2
    after = at + 2
    while after < len(file.lines) and file.lines[after].startswith("|"):
        after += 1
    return [(n, _cells(file.lines[n])) for n in range(at + 2, after)], after


def _is_delimiter(line: str, count: int) -> bool:
    """Tell if GFM reads the line as the delimiter row of a table of `count` columns."""
    row = line.strip(" \t")
    row = row[row.startswith("|"):len(row) - row.endswith("|")]
    cells = row.split("|")
    return len(cells) == count and all(_DELIMITER.fullmatch(cell) for cell in cells)


# --------------------------------------------------------------------------- blocks

def _blocks(file: _File, record: _Record, at: int, entity: bool) -> int:
    """Read the built block and the value blocks of a record. Give the place after the record."""
    while at < len(file.lines) and not file.match(_RECORD, at):
        name = file.match(_BUILT, at)
        if name:
            at = _links(file, record, at, name.group(1), entity)
            continue
        label = file.lines[at] if file.match(_LABEL, at) else None
        marker_at = at if label is None else file.skip(at + 1)
        marker = file.match(_VALUE, marker_at)
        if marker:
            at = _value_block(file, record, marker_at, marker.group(1), label)
            continue
        if file.lines[at]:
            file.fault(at, "part", "the line belongs to no part of the record")
        at += 1
    return at


def _links(file: _File, record: _Record, at: int, name: str, entity: bool) -> int:
    """Read the `links` block of a record. Give the place after it."""
    content, after = _built_block(file, at, name)
    if name != "links" or not entity:
        file.fault(at, "built", "the record cannot hold this built block")
    elif record.values:
        file.fault(at, "order", "the links block comes after a value block")
    elif record.links is not None:
        file.fault(at, "built", "the record holds a second links block")
    if content is None:
        file.fault(at, "built", f"the built block {name} has no end marker")
    record.links = content
    return after


def _built_block(file: _File, at: int, name: str) -> tuple[bytes | None, int]:
    """Give the content of a built block and the place after it. No end marker gives None."""
    end = next((n for n in range(at + 1, len(file.lines)) if file.lines[n].startswith(MARK)), len(file.lines) - 1)
    if file.lines[end] != f"{MARK}end-built name={name} -->":
        return None, at + 1
    return "".join(line + "\n" for line in file.lines[at + 1:end]).encode("utf-8"), end + 1


def _page_blocks(file: _File, at: int, names: tuple[str, ...], strict: bool) -> Files:
    """Read the built blocks of a page that is built text. A strict page holds nothing more."""
    found: Files = {}
    while at < len(file.lines):
        marker = file.match(_BUILT, at)
        if marker is None:
            if strict and file.lines[at]:
                file.fault(at, "part", "the line belongs to no part of the file")
            at += 1
            continue
        name = marker.group(1)
        content, after = _built_block(file, at, name)
        key = f"{file.name}#{name}"
        if content is None or name not in names or key in found:
            file.fault(at, "built", f"the built block {name} has no end marker, a wrong name or a second copy")
        else:
            found[key] = content
        at = after
    file.check()
    return found


def _value_block(file: _File, record: _Record, at: int, name: str, label: str | None) -> int:
    """Read the value block whose opening marker is at `at`. Give the place after it."""
    record.values = True
    cell = record.cells.get(name)
    text, after = _block_text(file, at, name, cell.form if cell else "marked")
    if label != _label(name):
        file.fault(at, "label", f"the label line of the block {name} is absent or wrong")
    if cell is None or name not in record.waiting:
        file.fault(at, "block", f"no cell asks for the block {name}, or it is the second one")
        return after
    if name != record.waiting[0]:
        file.fault(at, "order", f"the next block must be {record.waiting[0]}")
    record.waiting.remove(name)
    if text is None:
        file.fault(at, "end", f"the block {name} has no end marker in its place")
    else:
        _store(file, record, cell, Written(cell.form, text), at)
    return after


def _label(name: str) -> str:
    """Give the label line of the block with this marker name."""
    kind, _, key = name.partition("=")
    try:
        return f"**{kind}: {name_text(key)}**"
    except ValueError:  # no cell has such a name, and the caller refuses the block
        return f"**{kind}: {key}**"


def _block_text(file: _File, at: int, name: str, form: str) -> tuple[str | None, int]:
    """Give the lines of a block and the place after it. No end marker gives None."""
    end_marker = f"{MARK}end {name} -->"
    fence = file.match(_FENCE, at + 1) if form == "fenced" else None
    close = file.find(fence.group(1), at + 2) if fence else None
    if close is not None:
        if file.lines[close + 1:close + 2] != [end_marker]:
            return None, close + 1
        return "\n".join(file.lines[at + 1:close + 1]), close + 2
    end = file.find(end_marker, at + 1)
    # A second opening marker of the same name shows that the end marker is the other block's.
    if end is None or file.lines[at] in file.lines[at + 1:end]:
        return None, at + 1
    return "\n".join(file.lines[at + 1:end]), end + 1
