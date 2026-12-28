"""Read one Tamheed store into a `Snapshot` (plan 264, T4; `FORMAT.md` sections 8 and 9).

The read takes no lock and writes nothing. The store can be open in a session of the engine.
"""
from __future__ import annotations

import json
import math
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from tamheed_md import (LEFT_OUT_TABLE, LeftOut, Row, Snapshot, Tables, unique_keys, is_link, normal,
                        use_engine)

use_engine()
import store  # noqa: E402
import tamheed_server as srv  # noqa: E402

_EDGES = "trace_edges"
# What the engine or the JSON reader raises for a file that it does not accept. A text that
# is not UTF-8 is a ValueError. A row that is not an object gives one of the next two.
_NOT_LOADED = (ValueError, TypeError, AttributeError, OverflowError, RecursionError, sqlite3.Error)


class WrongShape(Exception):
    """The store is not one that this build can export. The text is the reason."""


class Moved(Exception):
    """A file of the store changed during the read. The text is the name of the file."""


def read(package_dir: str | os.PathLike) -> Snapshot:
    """Give the exported content of the store in `<package_dir>/data`.

    The tables and the families are in name order. `left_out` has three groups: the standup
    reports in id order, their edges in key order, then the references to them. The
    references are in the order of table, column and id. A row keeps the id in such a
    reference, because an empty cell has a meaning of its own.

    A store that is not this build's shape raises `WrongShape`. A file that changes, appears
    or leaves during the read raises `Moved`. A file that the system cannot read raises
    `OSError`.

    The engine opens some stores that this function refuses. Such a store holds a link, a
    file that a failed write left, or a file that `_check_lines` refuses.

    One limit: a table with no file is a table with no row, as in the engine. So a file that
    is lost, or that is cut exactly at the end of a line, is not found here. The load finds
    it only when another row names a lost row.
    """
    package = Path(package_dir)
    data = package / "data"
    if is_link(data):
        raise WrongShape("the data folder is a link, and this tool follows no link")
    if not data.is_dir():
        raise WrongShape("the package folder holds no data folder")
    before = _contents(data)
    try:
        _check_package_row(before)
        with closing(_load(data)) as conn:
            _check_files(package, before, store._tables(conn))
            return _snapshot(conn)
    finally:
        # This check also runs after a refusal. A file that moved is then the true cause.
        after = _contents(data)
        for name in sorted(before.keys() | after.keys()):
            if before.get(name) != after.get(name):
                raise Moved(name)


def _contents(data: Path) -> dict[str, bytes]:
    """Give the bytes of each file of the data folder.

    A link is refused before the first file is read. A plain folder in the data folder is no
    part of a store, as in the engine: nothing in it is read, and it stops nothing.
    """
    paths = sorted(data.iterdir())
    for path in paths:
        if is_link(path):
            raise WrongShape(f"data/{path.name!a} is a link, and this tool follows no link")
    files = {}
    for path in paths:
        if path.is_file():
            try:
                files[path.name] = path.read_bytes()
            except FileNotFoundError:
                raise Moved(path.name) from None
    return files


def _check_package_row(files: dict[str, bytes]) -> None:
    """Refuse a half written store, a store that has no single package row, and a store that
    an engine before v4 wrote."""
    for name in files:
        if name.endswith(".jsonl.unflushed"):
            raise WrongShape(f"a write to the store failed and left the file {name!a}. Open the"
                             " package with the engine first, and follow its warning")
    try:
        lines = files.get("packages.jsonl", b"").decode("utf-8").split("\n")
        rows = [json.loads(line) for line in lines if line.strip()]
        versions = [str(row.get("package_version")) for row in rows]
    except _NOT_LOADED as exc:
        raise WrongShape(f"packages.jsonl does not hold JSON rows: {exc}") from exc
    if len(versions) != 1:
        raise WrongShape(f"the table packages has {len(versions)} rows and must have one")
    if not versions[0].startswith("4."):
        raise WrongShape("the store is not a version 4 store. Migrate the package first")


def _load(data: Path) -> sqlite3.Connection:
    try:
        return store.load(data)
    except _NOT_LOADED as exc:
        raise WrongShape(f"the engine does not load the store: {exc}") from exc


def _check_files(package: Path, files: dict[str, bytes], tables: list[str]) -> None:
    """Refuse what the engine's loader accepts without a word: a file that is no table of
    this build, a file that `_check_lines` refuses, and a file that lacks a column. The
    loader fills that column with null."""
    known = {f"{table}.jsonl" for table in tables}
    for name, content in files.items():
        if name.lower().endswith(".jsonl"):
            if name not in known:
                raise WrongShape(f"the data file {name!a} is not a table of this build")
            _check_lines(name, content.decode("utf-8"))
    behind = srv._columns_behind(package)
    if behind:
        lacks = ", ".join(f"{table}.{column}" for table in sorted(behind) for column in behind[table])
        raise WrongShape(f"an earlier engine wrote the store. It lacks these columns: {lacks}")


def _check_lines(name: str, text: str) -> None:
    """Refuse a file that the engine did not write whole, and a line with two readings.

    The engine writes no file for a table with no row, and it ends each line with a newline.
    A key that a line holds two times and a number that is not finite have two readings: the
    engine's loader keeps the last value, and it turns `NaN` into null.
    """
    if not text.strip():
        raise WrongShape(f"the data file {name} holds no row. A table with no row has no file")
    if not text.endswith("\n"):
        raise WrongShape(f"the last line of the data file {name} has no newline: the file can be cut")
    for number, line in enumerate(text.split("\n"), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line, object_pairs_hook=unique_keys)
        except ValueError as exc:
            raise WrongShape(f"{name}:{number}: {exc}") from exc
        if any(isinstance(value, float) and not math.isfinite(value) for value in row.values()):
            raise WrongShape(f"{name}:{number}: a number is not finite")


def _snapshot(conn: sqlite3.Connection) -> Snapshot:
    kinds = {table: kind for kind, table in srv.ENTITY_TABLES.items()
             if table not in srv._NON_ID_TABLES}
    stored = {table: _rows(conn, table, table in kinds) for table in sorted(store._tables(conn))}
    left_out = [LeftOut(LEFT_OUT_TABLE, row["id"], None, "a standup report")
                for row in stored[LEFT_OUT_TABLE]]
    reports = {item.key for item in left_out}
    tables: Tables = {table: rows for table, rows in stored.items() if table != LEFT_OUT_TABLE}
    left_out += [LeftOut(_EDGES, f"{edge['from_id']} {edge['to_id']} {edge['relation']}", None,
                         "an edge of a standup report")
                 for edge in tables[_EDGES] if _touches(edge, reports)]
    tables[_EDGES] = [edge for edge in tables[_EDGES] if not _touches(edge, reports)]
    families = sorted(kinds.keys() - {LEFT_OUT_TABLE})
    for table in families:
        for column in sorted({key[3] for key in conn.execute(f"PRAGMA foreign_key_list({table})")}):
            left_out += [LeftOut(table, row["id"], column, "a reference to a standup report")
                         for row in tables[table] if row[column] in reports]
    known = {row["type_id"] for row in tables["entity_types"]}
    status = {table: "registered" if kinds[table] in known else "not-registered"
              for table in families}
    return Snapshot(tables, left_out, status)


def _touches(edge: Row, reports: set) -> bool:
    return edge["from_id"] in reports or edge["to_id"] in reports


def _rows(conn: sqlite3.Connection, table: str, is_family: bool) -> list[Row]:
    """Give the rows of one table in the order of `FORMAT.md` section 8."""
    columns, keys = store._columns(conn, table), store._pk_columns(conn, table)
    order = srv._by_id() if is_family else ", ".join(keys)
    rows = []
    for values in conn.execute(f"SELECT {', '.join(columns)} FROM {table} ORDER BY {order}"):
        row = dict(zip(columns, values))
        for column, value in row.items():
            if value is None and column in keys:
                raise WrongShape(f"table {table}: a row holds null in its primary key, column {column}")
            if value is not None and not isinstance(value, (str, int)):
                key = " ".join(str(row[name]) for name in keys)
                raise WrongShape(f"table {table}, row {key!a}, column {column}:"
                                 " the value is not null, text or an integer")
        if "custom_attributes" in row:
            row["custom_attributes"] = normal(row["custom_attributes"])
        rows.append(row)
    return rows
