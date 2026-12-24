"""Write the files under `data/` of an export (FORMAT.md, sections 4 to 8).

`render` reads a `Snapshot` and three keys of `rules.json`. It takes the rows in the order
that the snapshot gives them, which is the order of FORMAT.md, section 8.
"""
from __future__ import annotations

from typing import Iterable, NamedTuple

from tamheed_md import (MARK, Files, Row, Snapshot, Tables, Written, codec, fields_of, file_name, is_simple,
                        link_target, preview)

_PATH_MAX = 200
_EDGES = "trace_edges"
# The files that hold records and are not a family, with the heading of each.
_RECORD_FILES = (("packages", "package", "Package"), ("entity_types", "registry", "Registry"),
                 ("omissions", "omissions", "Omissions"))
_BLOCK_TOKENS = {"marked": "(long)", "fenced": "(fenced)"}
_FIELDS_TOKEN = "(fields)"
# A family table shows each of these cells as a link to the record.
_LINKED_TOKENS = frozenset({*_BLOCK_TOKENS.values(), _FIELDS_TOKEN})


class _Cell(NamedTuple):
    """One value of a record: its name, its cell, and its value block or an empty text."""
    name: str
    text: str
    block: str


class _Context(NamedTuple):
    """The facts that each part of an export needs."""
    tables: Tables
    columns: dict[str, list[dict]]
    references: frozenset[tuple[str, str]]  # each reference column, as its table and its name
    home: dict[str, str]                    # each entity id to its table
    left_out: frozenset[tuple[str, str, str | None]]  # table, id and column of each item that has no file


def render(snapshot: Snapshot, rules: dict) -> Files:
    """Give the files under `data/`: a path to the bytes of the file.

    A path that is too long and a clash of letter case each raise `ValueError`. An id that
    no family holds does too, unless `left_out` lists the reference. The message names the ids.
    A left-out reference in a column that names one family raises `ValueError` too.
    """
    tables = snapshot.tables
    families = [family["table"] for family in rules["families"]]
    context = _Context(tables, rules["columns"],
                       frozenset((item["table"], item["column"]) for item in rules["references"]),
                       {str(row["id"]): table for table in families for row in tables[table]},
                       frozenset((item.table, item.key, item.column) for item in snapshot.left_out))
    for table in families:
        _check_paths(table, [str(row["id"]) for row in tables[table]])
    _check_left_out(snapshot, rules["references"])
    _check_ids(context)

    pages = {name: [f"# {heading}", *(_record(context, table, row) for row in tables[table])]
             for table, name, heading in _RECORD_FILES}
    pages["trace-edges"] = ["# Trace edges", _edge_table(context)]
    links = _links(context, rules["references"])
    for family in rules["families"]:
        table = family["table"]
        registered = snapshot.registry_status[table] == "registered"
        pages[table] = [f"# {table}", _family_table(context, table, _declared(context, family), registered)]
        for row in tables[table]:
            entity_id = str(row["id"])
            name = file_name(entity_id)
            pages[f"{table}/{name}"] = [f"# {name}", _record(context, table, row, links[entity_id])]
    return {f"data/{name}.md": ("\n\n".join(parts) + "\n").encode("utf-8") for name, parts in pages.items()}


# --------------------------------------------------------------------------- the refusals

def _check_paths(table: str, ids: list[str]) -> None:
    """Refuse a path that is too long, and two names that differ in letter case only."""
    seen: dict[str, str] = {}
    for entity_id in ids:
        name = file_name(entity_id)
        if len(f"data/{table}/{name}.md") > _PATH_MAX:
            raise ValueError(f"table {table}: the path of the id {entity_id!a} has more than {_PATH_MAX} characters")
        if name.lower() in seen:
            raise ValueError(f"table {table}: the ids {seen[name.lower()]!a} and {entity_id!a} give file names"
                             " that differ in letter case only")
        seen[name.lower()] = entity_id


def _check_left_out(snapshot: Snapshot, references: list[dict]) -> None:
    """Refuse a left-out reference in a column that cannot name a row of each family."""
    legal = {(item["table"], item["column"]) for item in references if item["target"] == "entity_index"}
    for table, key, column, _ in snapshot.left_out:
        if column is not None and (table, column) not in legal:
            raise ValueError(f"table {table}, row {key!a}: the column {column} cannot hold a left-out reference")


def _check_ids(context: _Context) -> None:
    """Refuse a reference or an edge end that names an id with no file."""
    named = {edge[end] for edge in context.tables[_EDGES] for end in ("from_id", "to_id")}
    named.update(target for table, column in context.references for _, target in _linked(context, table, column))
    missing = sorted(ascii(entity_id) for entity_id in named - context.home.keys())
    if missing:
        raise ValueError(f"no family of the snapshot holds these ids: {', '.join(missing)}")


def _linked(context: _Context, table: str, column: str) -> list[tuple[str, str]]:
    """Give the id and the target of each row whose reference column is a link."""
    return [(str(row["id"]), str(row[column])) for row in context.tables[table]
            if row[column] is not None and (table, row["id"], column) not in context.left_out]


# --------------------------------------------------------------------------- names and tables

def _link_text(entity_id: str) -> str:
    return entity_id if is_simple(entity_id) else file_name(entity_id)


def _link(context: _Context, entity_id: str, prefix: str, text: str | None = None) -> str:
    """Give the link to an entity file. `prefix` is the way from the folder of the page to `data/`."""
    target = f"{prefix}{context.home[entity_id]}/{link_target(file_name(entity_id))}.md"
    return f"[{text or _link_text(entity_id)}]({target})"


def _table(header: Iterable[str], rows: Iterable[Iterable[str]]) -> str:
    names = list(header)
    lines = [names, ["---"] * len(names), *rows]
    return "\n".join(f"| {' | '.join(cells)} |" for cells in lines)


def _built(name: str, content: str) -> str:
    return f"{MARK}built name={name} -->\n\n{content}\n\n{MARK}end-built name={name} -->"


def _edge_table(context: _Context) -> str:
    return _table(("from_id", "to_id", "relation"),
                  ([_link(context, str(edge["from_id"]), ""), _link(context, str(edge["to_id"]), ""),
                    str(edge["relation"])] for edge in context.tables[_EDGES]))


# --------------------------------------------------------------------------- a record

def _record(context: _Context, table: str, row: Row, links: list[str] | None = None) -> str:
    """Give one record. Only an entity file gives `links`, the lines of its built block."""
    cells = _column_cells(context, table, row, "../")
    fields = _field_cells(row)
    parts = [f"{MARK}record table={table} -->", _table(("column", "value"), (cell[:2] for cell in cells))]
    if fields is not None:
        parts.append(_table(("custom field", "value"), (cell[:2] for cell in fields)))
    if links is not None:
        parts.append(_built("links", "## Links\n\n" + ("\n".join(links) or "No links.")))
    parts += [cell.block for cell in (*cells, *(fields or ())) if cell.block]
    return "\n\n".join(parts)


def _column_cells(context: _Context, table: str, row: Row, prefix: str) -> list[_Cell]:
    """Give the cell of each column, in schema order (FORMAT.md, section 5.2)."""
    cells = []
    for column in context.columns[table]:
        name, value = column["name"], row[column["name"]]
        if value is not None and (table, name) in context.references:
            is_left_out = (table, row["id"], name) in context.left_out
            text = f"{file_name(str(value))} (left out)" if is_left_out else _link(context, str(value), prefix)
            cells.append(_Cell(name, text, ""))
        elif name == "custom_attributes" and _fields(row) is not None:
            cells.append(_Cell(name, _FIELDS_TOKEN, ""))
        else:
            cells.append(_cell("column", name, codec.encode(value, column["type"])))
    return cells


def _field_cells(row: Row) -> list[_Cell] | None:
    """Give the cell of each custom field, in stored order. A row with no fields gives None."""
    fields = _fields(row)
    return None if fields is None else [_cell("field", key, codec.encode_attr(value)) for key, value in fields.items()]


def _fields(row: Row) -> dict | None:
    text = row.get("custom_attributes")  # the table of the omissions has no such column
    return fields_of(text) if isinstance(text, str) else None


def _cell(kind: str, name: str, written: Written) -> _Cell:
    if written.form == "inline":
        return _Cell(name, written.text, "")
    marker = f"{kind}={file_name(name)}"
    return _Cell(name, _BLOCK_TOKENS[written.form],
                 f"**{kind}: {name}**\n\n{MARK}value {marker} -->\n{written.text}\n{MARK}end {marker} -->")


# --------------------------------------------------------------------------- built text

def _links(context: _Context, references: list[dict]) -> dict[str, list[str]]:
    """Give the lines of each `links` block. The three loops give the order of the three groups."""
    lines: dict[str, list[str]] = {entity_id: [] for entity_id in context.home}

    def source(entity_id: str) -> str:
        return f"from {_link_text(entity_id)} (`../{context.home[entity_id]}/{file_name(entity_id)}.md`)"

    edges = [(str(edge["from_id"]), str(edge["to_id"]), edge["relation"]) for edge in context.tables[_EDGES]]
    for from_id, to_id, relation in edges:
        lines[from_id].append(f"- `{relation}` to {_link(context, to_id, '../')}")
    for from_id, to_id, relation in edges:
        lines[to_id].append(f"- `{relation}` {source(from_id)}")
    for item in references:
        table, column = item["table"], item["column"]
        for entity_id, target in _linked(context, table, column) if item["in_links"] else ():
            lines[target].append(f"- `{table}.{column}` {source(entity_id)}")
    return lines


def _declared(context: _Context, family: dict) -> list[str]:
    """Give the declared fields that have a column in a family table (FORMAT.md, section 7.2)."""
    rows = [row for row in context.tables["entity_types"] if row["type_id"] == family["type"]]
    if family["table"] == "register_entries":
        rows += context.tables["registers"]
    schema = {column["name"] for column in context.columns[family["table"]]}
    names: list[str] = []
    for row in rows:
        items = (_fields(row) or {}).get("fields")
        for item in items if isinstance(items, list) else ():
            name = item.get("name") if isinstance(item, dict) else None
            if isinstance(name, str) and is_simple(name) and name not in schema and name not in names:
                names.append(name)
    return names


def _family_table(context: _Context, table: str, declared: list[str], registered: bool) -> str:
    """Give the built block of a family table."""
    header = [column["name"] for column in context.columns[table]] + declared
    content = _table(header, (_family_row(context, table, row, declared) for row in context.tables[table]))
    return _built("table", content if registered else f"Not registered in this store.\n\n{content}")


def _family_row(context: _Context, table: str, row: Row, declared: list[str]) -> list[str]:
    """Give the cells of one record in its family table."""
    entity_id = str(row["id"])
    fields = {cell.name: cell.text for cell in _field_cells(row) or ()} if declared else {}

    def shown(text: str, start: str = "") -> str:
        """Give a cell as it is, or a token as the text of a link, with the start of a long title."""
        if text not in _LINKED_TOKENS:
            return text
        return _link(context, entity_id, "", f"{text} {start}\u2026" if start else text)

    texts = []
    for cell in _column_cells(context, table, row, ""):
        is_long_title = cell.name == "title" and cell.text == _BLOCK_TOKENS["marked"]
        text = _link(context, entity_id, "") if cell.name == "id" else cell.text
        texts.append(shown(text, preview(str(row["title"])) if is_long_title else ""))
    return texts + [shown(fields.get(name, "")) for name in declared]
