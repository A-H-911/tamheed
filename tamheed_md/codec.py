"""The one written form of each value (FORMAT.md, sections 5.2 to 5.6).

`encode` and `decode` work on the value of a column. `encode_attr` and `decode_attr` work on
the value of a custom field. A reader accepts a written form only when the writer gives the
same form for the value that was read.
"""
from __future__ import annotations

import json
import re
from typing import Any

from tamheed_md import CONTROL, INLINE_MAX, Written, is_plain, is_simple

_EMPTY_TEXT = '""'
_INTEGER_SHAPE = re.compile(r"[+-]?[0-9]+")
_BACKTICKS = re.compile("`+")
_FENCED = re.compile("(`{3,})(text|json)\n(.*)\n\\1", re.DOTALL)


class Malformed(ValueError):
    """A value has no written form, or a written form gives no value."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def encode(value: None | str | int, sql_type: str) -> Written:
    """Give the one written form of the value of a column."""
    if value is None:
        return Written("inline", "")
    is_integer_column = sql_type == "INTEGER"
    if is_integer_column and type(value) is int:  # a bool is an int for isinstance
        return Written("inline", str(value))
    if not isinstance(value, str):
        raise Malformed(f"a value of the type {type(value).__name__} has no form in a column of the type {sql_type}")
    if value == "":
        return Written("inline", _EMPTY_TEXT)
    if is_simple(value) and not (is_integer_column and _INTEGER_SHAPE.fullmatch(value)):
        return Written("inline", value)
    if is_plain(value):
        return Written("marked", value)
    if CONTROL.search(value):
        return _fenced("json", _json_text(value))
    return _fenced("text", value)


def decode(w: Written, sql_type: str) -> None | str | int:
    """Give the value of a column from its written form. Refuse each other form."""
    value = _cell_value(w.text, sql_type) if w.form == "inline" else _block_value(w)
    if encode(value, sql_type) != w:
        raise Malformed("this is not the one written form of the value of the column")
    return value


def encode_attr(value: object) -> Written:
    """Give the one written form of the value of a custom field."""
    cell = _json_text(value).replace("|", "\\u007c")
    is_text = isinstance(value, str)
    if len(cell) <= INLINE_MAX and not (is_text and "\n" in value):
        return Written("inline", cell)
    if is_text and is_plain(value):
        return Written("marked", value)
    return _fenced("json", _json_text(value, indent=2))


def decode_attr(w: Written) -> object:
    """Give the value of a custom field from its written form. Refuse each other form."""
    value = _parsed(w.text) if w.form == "inline" else _block_value(w)
    if encode_attr(value) != w:
        raise Malformed("this is not the one written form of the value of the field")
    return value


def _cell_value(cell: str, sql_type: str) -> None | str | int:
    """Read a cell of a column. The caller refuses a cell that `encode` does not write."""
    if cell == "":
        return None
    if cell == _EMPTY_TEXT:
        return ""
    if sql_type == "INTEGER" and _INTEGER_SHAPE.fullmatch(cell):
        return _parsed(cell)
    return cell


def _block_value(w: Written) -> Any:
    """Read a marked block or a fenced block. The caller refuses a value of the wrong type."""
    if w.form == "marked":
        return w.text
    fence = _FENCED.fullmatch(w.text) if w.form == "fenced" else None
    if fence is None:
        raise Malformed("this is not a marked block and not a fenced block")
    _, word, body = fence.groups()
    return body if word == "text" else _parsed(body)


def _fenced(word: str, body: str) -> Written:
    """Put a body in a fence that is longer than each run of backticks in it."""
    longest = max(map(len, _BACKTICKS.findall(body)), default=0)
    fence = "`" * max(3, longest + 1)
    return Written("fenced", f"{fence}{word}\n{body}\n{fence}")


def _json_text(value: object, indent: int | None = None) -> str:
    """Give the JSON text of a value. Refuse a value that JSON does not give back."""
    try:
        text = json.dumps(value, ensure_ascii=False, allow_nan=False, indent=indent)
        if CONTROL.search(text):
            text = json.dumps(value, allow_nan=False, indent=indent)
        # A tuple, a key that is not text and a split surrogate pair all come back changed.
        if json.loads(text) == value:
            return text
    except (TypeError, ValueError, RecursionError) as error:
        raise Malformed("the value has no JSON text") from error
    raise Malformed("JSON does not give the value back")


def _parsed(text: str) -> Any:
    """Read a JSON text."""
    try:
        return json.loads(text)
    except (ValueError, RecursionError) as error:
        raise Malformed("the text is not a JSON value") from error
