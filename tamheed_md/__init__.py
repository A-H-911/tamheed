"""Export a Tamheed store to Markdown data and instructions (plan 264).

The tool has three commands: export, validate and init. `FORMAT.md` in this folder is the
contract that every module follows. This file holds the code that more than one module
needs: the shared types, the file-name rule, the id order and the custom-field rule.
"""
from __future__ import annotations

import json
import math
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import Iterable, NamedTuple

# The one typed constant of the tool (plan 264, section 9.2). Every other value that an
# export carries is read from the engine at export time.
TOOL_VERSION = "1"

REPO = Path(__file__).resolve().parent.parent

# FORMAT.md, "Simple text": the longest value that a cell holds inline.
INLINE_MAX = 120
# Every hidden line of the format starts with this text.
MARK = "<!-- tamheed:"
# FORMAT.md, section 9: the one stored table that an export leaves out, with its family.
LEFT_OUT_TABLE = "standup_reports"
# FORMAT.md, "Characters": a value that holds one of these is never written as raw text.
# C0 without tab and newline, C1, the two Unicode line breaks, the surrogates. U+007F is
# not in the set: `json.dumps(..., ensure_ascii=False)` writes no escape for it, and no tool
# reads it as a line end. The all-ASCII form of `json.dumps` does escape it.
CONTROL = re.compile("[\x00-\x08\x0b-\x1f\x80-\x9f\u2028\u2029\ud800-\udfff]")
# The engine's id order (`_by_id` in tamheed_server.py). A test holds the two equal.
ID_ORDER_SQL = ("SUBSTR(id, 1, INSTR(id, '-')),"
                " CAST(SUBSTR(id, INSTR(id, '-') + 1) AS INTEGER), id")

_MAX_DEPTH = 64       # a custom-field value nests this deep at most
_MAX_DIGITS = 1000    # an integer of a custom field has this many digits at most

Row = dict[str, None | str | int]
Tables = dict[str, list[Row]]
Files = dict[str, bytes]
Census = dict[str, dict]


class LeftOut(NamedTuple):
    """One item of the store that the export does not write."""
    table: str
    key: str
    column: str | None
    reason: str


class Snapshot(NamedTuple):
    """What the export reads from one store."""
    tables: Tables
    left_out: list[LeftOut]
    registry_status: dict[str, str]


class Written(NamedTuple):
    """The one written form of a value. `form` is `inline`, `marked` or `fenced`."""
    form: str
    text: str


def use_engine() -> None:
    """Put the two folders of the engine on the import path, each one time."""
    for folder in ("db", "server"):
        path = str(REPO / "plugins" / "tamheed" / folder)
        if path not in sys.path:
            sys.path.insert(0, path)


# --------------------------------------------------------------------------- simple text

# A cell that is one of these four texts is never a value.
TOKENS = frozenset({'""', "(long)", "(fenced)", "(fields)"})
_NOT_SIMPLE = frozenset("\n\t|`<[]\\")


def is_simple(text: str) -> bool:
    """Tell if a text is simple: a cell holds it as it is (FORMAT.md, "Simple text")."""
    return (1 <= len(text) <= INLINE_MAX
            and not _NOT_SIMPLE.intersection(text)
            and not CONTROL.search(text)
            and text[0] != " " and text[-1] != " "
            and text not in TOKENS)


PREVIEW_MAX = 60
_NOT_IN_A_PREVIEW = re.compile(f"[\\t|`<\\[\\]\\\\]|{CONTROL.pattern}")


def preview(text: str) -> str:
    """Give the start of a long title for a family table (FORMAT.md, section 7.2).

    The result has one line and no character that simple text forbids. It can be empty.
    """
    line = _NOT_IN_A_PREVIEW.sub(" ", text.split("\n", 1)[0])
    return re.sub(" +", " ", line).strip(" ")[:PREVIEW_MAX].rstrip(" ")


# --------------------------------------------------------------------------- the folder

def inside(folder: str | os.PathLike, path: str | os.PathLike) -> bool:
    """Tell if the real place of a path is the folder or is in it.

    A symbolic link and a junction count by the place that they lead to.
    """
    home = os.path.normcase(os.path.realpath(folder))
    real = os.path.normcase(os.path.realpath(path))
    try:
        return os.path.commonpath([home, real]) == home
    except ValueError:  # two drives have no common path
        return False


# --------------------------------------------------------------------------- plain text

_FENCE_START = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")


def ends_in_fence(text: str) -> bool:
    """Tell if a text ends inside a code fence that it opened (FORMAT.md, section 3)."""
    fence = ""  # the run of characters that opened the fence, or empty when none is open
    for line in text.split("\n"):
        if fence:
            body = line.lstrip(" ")
            run = body.rstrip(" \t")
            if len(line) - len(body) <= 3 and len(run) >= len(fence) and set(run) == {fence[0]}:
                fence = ""
        else:
            start = _FENCE_START.fullmatch(line)
            if start and not (start.group(1)[0] == "`" and "`" in start.group(2)):
                fence = start.group(1)
    return bool(fence)


def is_plain(text: str) -> bool:
    """Tell if a text is plain: a writer puts it between two marker lines as it is."""
    return not CONTROL.search(text) and MARK not in text and not ends_in_fence(text)


# --------------------------------------------------------------------------- names

_KEPT = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-")


def file_name(text: str) -> str:
    """Give the one ASCII name of a text. The name has no `.md` at its end."""
    name = "".join(ch if ch in _KEPT else "".join(f"%{byte:02X}" for byte in ch.encode("utf-8"))
                   for ch in text)
    return name[:-1] + "%2E" if name.endswith(".") else name


def name_text(name: str) -> str:
    """Give the text that `file_name` wrote as this name. Any other name raises ValueError."""
    raw = re.sub(rb"%([0-9A-F]{2})", lambda m: bytes([int(m.group(1), 16)]), name.encode("ascii"))
    text = raw.decode("utf-8")
    if file_name(text) != name:
        raise ValueError(f"{name!r} is not a name that file_name writes")
    return text


def link_target(name: str) -> str:
    """Give the form of a file name inside a Markdown link."""
    return name.replace("%", "%25")


def target_name(target: str) -> str:
    """Give the file name that `link_target` wrote as this target. Any other raises ValueError."""
    name = target.replace("%25", "%")
    if link_target(name) != target:
        raise ValueError(f"{target!r} is not a target that link_target writes")
    return name


# --------------------------------------------------------------------------- id order

def in_id_order(ids: Iterable[str]) -> list[str]:
    """Give the ids in the engine's id order. SQLite does the sort, as it does in the engine."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE TABLE t (id TEXT)")
        conn.executemany("INSERT INTO t VALUES (?)", [(entity_id,) for entity_id in ids])
        return [row[0] for row in conn.execute(f"SELECT id FROM t ORDER BY {ID_ORDER_SQL}")]
    finally:
        conn.close()


# --------------------------------------------------------------------------- custom fields

def _unique_keys(pairs: list) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("a key is written twice")
    return fields


def _no_constant(name: str) -> None:
    raise ValueError(f"{name} is not a JSON value")


def _bounded_int(digits: str) -> int:
    if len(digits.lstrip("-")) > _MAX_DIGITS:
        raise ValueError("an integer has too many digits")
    return int(digits)


def _bounded(value: object) -> bool:
    """Tell if a parsed value nests at most `_MAX_DEPTH` levels and each number is finite."""
    stack = [(value, 1)]
    while stack:
        item, depth = stack.pop()
        if isinstance(item, float) and not math.isfinite(item):
            return False
        if isinstance(item, (dict, list)):
            if depth > _MAX_DEPTH:
                return False
            children = item.values() if isinstance(item, dict) else item
            stack.extend((child, depth + 1) for child in children)
    return True


def fields_of(text: str | None) -> dict | None:
    """Give the custom fields of a stored `custom_attributes` text, in stored order.

    The result is None when the text is not a JSON object. The engine's rule applies: a key
    that is written twice or a number that is not finite makes the text plain text. Two
    bounds give one answer on every Python version: 64 levels and 1000 digits. A key of the
    object that is not simple text also makes the text plain text.
    """
    if text is None:
        return None
    try:
        value = json.loads(text, object_pairs_hook=_unique_keys, parse_constant=_no_constant,
                           parse_int=_bounded_int)
    except (ValueError, RecursionError):
        return None
    if not isinstance(value, dict) or not _bounded(value):
        return None
    return value if all(is_simple(key) for key in value) else None


def fields_text(fields: dict) -> str:
    """Give the normal form of custom fields: the text that a `Row` holds."""
    return json.dumps(fields, ensure_ascii=False)


def normal(text: str | None) -> str | None:
    """Give the normal form of a stored `custom_attributes` text. Plain text stays as it is."""
    fields = fields_of(text)
    return text if fields is None else fields_text(fields)
