"""The facts of the engine that an export carries: `schema.sql` and `rules.json`.

`FORMAT.md`, section 10, gives the shape of each key. This module reads each value from the
engine at call time and types no name of the engine.
"""
from __future__ import annotations

import re
import sqlite3
from contextlib import closing

from tamheed_md import LEFT_OUT_TABLE, REPO, TOOL_VERSION, use_engine

use_engine()
import ste_lint  # noqa: E402
import store  # noqa: E402
import tamheed_server as srv  # noqa: E402

_TEXT = r"'(?:[^']|'')*'"
_COMMENT = re.compile(rf"({_TEXT})|--[^\n]*")
# The groups are the column, the body of its set, and the patterns that the column also accepts.
_IN_SET = re.compile(rf"CHECK\s*\(\s*(\w+)\s+IN\s*\(((?:{_TEXT}|[^')])*)\)"
                     rf"((?:\s+OR\s+\1\s+GLOB\s+{_TEXT})*)")
_GLOB = re.compile(rf"(\w+)\s+GLOB\s+({_TEXT})")
_VALUE = re.compile(rf"{_TEXT}|-?\d+")


def schema_sql() -> str:
    """Give the definition of the engine's database as one text that SQLite can run."""
    with closing(store.connect()) as conn:
        rows = conn.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY rowid")
        return "".join(f"{sql};\n" for (sql,) in rows)


def _literal(text: str) -> str | int:
    """Give the value of one SQL literal: a text in quotes or an integer."""
    return text[1:-1].replace("''", "'") if text.startswith("'") else int(text)


def _columns(conn: sqlite3.Connection, table: str) -> list[dict]:
    return [{"name": name, "type": sql_type, "notnull": bool(notnull), "pk": bool(pk), "default": default}
            for _, name, sql_type, notnull, default, pk in conn.execute(f"PRAGMA table_info({table})")]


def _definition(conn: sqlite3.Connection, table: str) -> str:
    """Give the definition of one table with no comment. A text in quotes stays as it is."""
    (sql,) = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone()
    return _COMMENT.sub(lambda m: m.group(1) or "", sql)


def _families() -> list[dict]:
    return [{"type": kind, "table": srv.ENTITY_TABLES[kind], "label": label, "prefix": prefix, "class": group}
            for kind, label, prefix, group in srv.BASELINE_ENTITY_TYPES
            if srv.ENTITY_TABLES[kind] != LEFT_OUT_TABLE]


def _references(conn: sqlite3.Connection, tables: set[str]) -> list[dict]:
    """Give each foreign key of a family table that names an entity.

    The engine's own rule tells which columns its links skip.
    """
    parents = tables | store.DERIVED_TABLES
    _, skipped = srv._fk_columns(conn)
    found = [{"table": table, "column": row[3], "target": row[2], "in_links": (table, row[3]) not in skipped}
             for table in tables for row in conn.execute(f"PRAGMA foreign_key_list({table})")
             if row[2] in parents]
    return sorted(found, key=lambda item: (item["table"], item["column"]))


def _filled(found: dict[str, list | dict]) -> dict:
    """Leave out each table that has nothing."""
    return {table: item for table, item in found.items() if item}


def _id_patterns(keys: dict[str, set[str]], definitions: dict[str, str]) -> dict[str, list]:
    """Give the patterns of each primary key."""
    return _filled({table: [_literal(text) for name, text in _GLOB.findall(sql) if name in keys[table]]
                    for table, sql in definitions.items()})


def _allowed_values(definitions: dict[str, str]) -> dict[str, dict[str, list]]:
    """Give the set of values in the check of each column."""
    return _filled({table: {name: [_literal(text) for text in _VALUE.findall(body)]
                            for name, body, _ in _IN_SET.findall(sql)}
                    for table, sql in definitions.items()})


def _allowed_patterns(keys: dict[str, set[str]], definitions: dict[str, str]) -> dict[str, dict[str, list]]:
    """Give the patterns that a column accepts next to its set. A primary key is not here."""
    return _filled({table: {name: [_literal(text) for _, text in _GLOB.findall(more)]
                            for name, _, more in _IN_SET.findall(sql) if more and name not in keys[table]}
                    for table, sql in definitions.items()})


def _side(types: frozenset[str] | None) -> str | list[str]:
    """Give one side of a relation. The engine writes None for a side with no limit."""
    return "ANY" if types is None else sorted(types)


def _relations(allowed: dict[str, dict[str, list]]) -> dict[str, str | dict]:
    """Give the end types of each relation. A relation of the schema with no rule takes any type."""
    # The column of the relations is the one whose closed set holds each relation with a rule.
    names = next(values for sets in allowed.values() for values in sets.values()
                 if set(srv.RELATION_RULES) <= set(values))
    found: dict[str, str | dict] = {}
    for name in names:
        rule = srv.RELATION_RULES.get(name, "ANY")
        found[name] = rule if isinstance(rule, str) else {"from": _side(rule[0]), "to": _side(rule[1])}
    return found


def _plain_words() -> dict:
    words = ste_lint.load_vocabulary(REPO / "plugins" / "tamheed" / "references" / "vocabulary.md")
    return {key: sorted(value) if isinstance(value, (set, frozenset)) else value
            for key, value in words.items()}


def rules() -> dict:
    """Give the content of `rules.json`, with the keys of FORMAT.md, section 10."""
    families = _families()
    with closing(store.connect()) as conn:
        tables = [table for table in store._tables(conn) if table != LEFT_OUT_TABLE]
        columns = {table: _columns(conn, table) for table in tables}
        definitions = {table: _definition(conn, table) for table in tables}
        references = _references(conn, {family["table"] for family in families})
    keys = {table: {item["name"] for item in items if item["pk"]} for table, items in columns.items()}
    allowed = _allowed_values(definitions)
    return {
        "columns": columns,
        "families": families,
        "references": references,
        "id_patterns": _id_patterns(keys, definitions),
        "allowed_values": allowed,
        "allowed_patterns": _allowed_patterns(keys, definitions),
        "relations": _relations(allowed),
        "event_types": sorted(srv.PE_EVENT_TYPES),
        "server_only_events": dict(srv._SERVER_ONLY_EVENTS),
        "plugin_skills": sorted(srv._plugin_skill_names()),
        "plain_words": _plain_words(),
        "versions": {"tool": TOOL_VERSION, "engine": srv._plugin_version(), "schema": store.schema_version()},
    }
