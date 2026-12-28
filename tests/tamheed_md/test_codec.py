"""The codec of `tamheed_md` (plan 264, T1): the one written form of each value.

A failure names a case or a count, never a value: the console of Windows is cp1252.
"""
import json
import random
import re
import sys
import unittest
from collections import Counter
from pathlib import Path
from typing import Callable

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from tamheed_md import CONTROL, INLINE_MAX, MARK, TOKENS, Written  # noqa: E402
from tamheed_md.codec import Malformed, decode, decode_attr, encode, encode_attr  # noqa: E402

GOLDEN = Path(__file__).resolve().parent / "golden"
SEED = 264
ROUNDS = 2000
# Two surrogates that stand side by side as two characters. JSON reads them as one character.
SPLIT_PAIR = re.compile("[\ud800-\udbff][\udc00-\udfff]")

_PIECES = ["\x00", "\x07", "\x0b", "\x0c", "\r", "\r\n", "\x1f", "\x7f", "\x80", "\x85", "\x9f",
           "\u2028", "\u2029", "\n", "\n\n", "\t", "|", "`", "``", "```", "````", "\n```\n", "\n~~~\n",
           "```text\n", "```json\n", "~", "~~~", "<", ">", "[", "]", "](", "\\", "\\u007c", "\\n",
           '"', MARK, "\n<!-- tamheed:end column=x -->\n", *sorted(TOKENS), " ", "  ", "   ```",
           "\u0627\u0644\u0646\u0635", "\u0660", "\U0001f642", "\U00010000", "\ud800", "\udfff", "\ufeff",
           "\u00a0", "a", "word", "0", "null", "true", "{", "}", "%2F"]
_INTEGER_SHAPES = ["0", "-0", "+0", "7", "+5", "-12", "007", "-007", "9223372036854775808", "9" * 119,
                   "9" * 120, "9" * 121, "1_0", "\u0661", "1.0", "1e5", " 1", "1 ", "--1", "+"]


def cases(name: str) -> list[dict]:
    return json.loads((GOLDEN / name).read_text(encoding="utf-8"))["cases"]


def same(left: object, right: object) -> bool:
    """Compare with type at every level, with key order and the sign of zero: `repr` shows them all."""
    return repr(left) == repr(right)


def hostile_text(rng: random.Random) -> str:
    kind = rng.randrange(8)
    if kind == 0:
        return rng.choice(_INTEGER_SHAPES)
    if kind == 1:
        return rng.choice(sorted(TOKENS))
    if kind == 2:
        text = "x" * rng.randrange(INLINE_MAX - 5, INLINE_MAX + 4)
        return text + rng.choice(["", "", "", *_PIECES])
    text = "".join(rng.choice(_PIECES) for _ in range(rng.randrange(0, 9)))
    if kind == 3:
        text += "y" * max(0, rng.randrange(INLINE_MAX - 3, INLINE_MAX + 4) - len(text))
    return SPLIT_PAIR.sub("", text)


def hostile_int(rng: random.Random) -> int:
    return rng.choice([0, -1, 2**63 - 1, -2**63, rng.randrange(-10**6, 10**6)])


def hostile_json(rng: random.Random, depth: int = 0) -> object:
    kind = rng.randrange(8 if depth < 4 else 6)
    if kind == 6:
        return [hostile_json(rng, depth + 1) for _ in range(rng.randrange(0, 5))]
    if kind == 7:
        return {hostile_text(rng): hostile_json(rng, depth + 1) for _ in range(rng.randrange(0, 5))}
    if kind == 0:
        return rng.choice([None, True, False])
    if kind == 1:
        return rng.choice([hostile_int(rng), 10**30, -10**119, 10**118, 10**119, 10**120, 10**900])
    if kind == 2:
        return rng.choice([0.0, -0.0, 1.0, 1e16, 5e-324, 1.7976931348623157e308,
                           rng.uniform(-1e3, 1e3), rng.uniform(-1, 1) * 10.0 ** rng.randrange(-300, 300)])
    return hostile_text(rng)


class GoldenTest(unittest.TestCase):
    def test_values_both_ways(self) -> None:
        for case in cases("values.json"):
            with self.subTest(case["name"]):
                written = Written(case["form"], case["text"])
                self.assertTrue(encode(case["value"], case["sql_type"]) == written, "encode")
                self.assertTrue(same(decode(written, case["sql_type"]), case["value"]), "decode")

    def test_attrs_both_ways(self) -> None:
        for case in cases("attrs.json"):
            with self.subTest(case["name"]):
                written = Written(case["form"], case["text"])
                self.assertTrue(encode_attr(case["value"]) == written, "encode_attr")
                self.assertTrue(same(decode_attr(written), case["value"]), "decode_attr")

    def test_refused(self) -> None:
        for case in cases("refused.json"):
            with self.subTest(case["name"]), self.assertRaises(Malformed) as caught:
                written = Written(case["form"], case["text"])
                if case["kind"] == "column":
                    decode(written, case["sql_type"])
                else:
                    decode_attr(written)
            self.assertTrue(caught.exception.reason, case["name"])


class RoundTripTest(unittest.TestCase):
    def check_shape(self, written: Written, number: int) -> None:
        """Check what the reader of a file needs from each form."""
        self.assertFalse(bool(CONTROL.search(written.text)), f"value {number}: a control character")
        if written.form == "inline":
            fits = "\n" not in written.text and "|" not in written.text
            self.assertTrue(fits and written.text == written.text.strip(" "), f"value {number}: no cell")
        if written.form == "marked":
            self.assertFalse(MARK in written.text, f"value {number}: marker text")
        if written.form == "fenced":
            opening, *body, closing = written.text.split("\n")
            self.assertTrue(opening in (closing + "text", closing + "json"), f"value {number}: the fence")
            self.assertFalse(closing in "\n".join(body), f"value {number}: the fence is in the body")

    def test_hostile_column_values(self) -> None:
        for sql_type in ("TEXT", "INTEGER"):
            rng = random.Random(SEED)
            forms = Counter()
            for number in range(ROUNDS):
                as_int = sql_type == "INTEGER" and number % 4 == 0
                value = hostile_int(rng) if as_int else hostile_text(rng)
                written = encode(value, sql_type)
                forms[written.form] += 1
                self.check_shape(written, number)
                self.assertTrue(same(decode(written, sql_type), value), f"{sql_type} value {number}")
            self.assertGreater(min(forms[form] for form in ("inline", "marked", "fenced")), 50)

    def test_hostile_field_values(self) -> None:
        rng = random.Random(SEED)
        forms = Counter()
        for number in range(ROUNDS):
            value = hostile_json(rng)
            written = encode_attr(value)
            forms[written.form] += 1
            self.check_shape(written, number)
            self.assertTrue(same(decode_attr(written), value), f"value {number}")
        self.assertGreater(min(forms[form] for form in ("inline", "marked", "fenced")), 50)

    def test_hostile_input_is_refused_or_obeys_the_law(self) -> None:
        rng = random.Random(SEED)
        seen = Counter()
        for number in range(ROUNDS):
            text = hostile_text(rng)
            if number % 2:
                fence = "`" * rng.randrange(2, 6)
                text = f"{fence}{rng.choice(['text', 'json', ''])}\n{text}\n{fence}"
            written = Written(rng.choice(["inline", "marked", "fenced"]), text)
            for read, write in ((lambda w: decode(w, "TEXT"), lambda v: encode(v, "TEXT")),
                                (lambda w: decode(w, "INTEGER"), lambda v: encode(v, "INTEGER")),
                                (decode_attr, encode_attr)):
                try:
                    value = read(written)
                except Malformed:
                    seen["refused"] += 1
                    continue
                seen["accepted"] += 1
                self.assertTrue(write(value) == written, f"input {number}")
        self.assertGreater(min(seen["refused"], seen["accepted"]), 100)


class NoFormTest(unittest.TestCase):
    def refuses(self, name: str, call: Callable[..., object], *args: object) -> None:
        with self.subTest(name), self.assertRaises(Malformed) as caught:
            call(*args)
        self.assertEqual(caught.exception.args, (caught.exception.reason,))

    def test_a_column_value_with_no_form(self) -> None:
        for sql_type in ("TEXT", "INTEGER"):
            for value in (True, False, 1.0, float("nan"), b"x", [], {}):
                self.refuses(f"{type(value).__name__} in {sql_type}", encode, value, sql_type)
        self.refuses("an integer in a TEXT column", encode, 7, "TEXT")

    def test_a_field_value_with_no_form(self) -> None:
        deep: list = []
        for _ in range(100_000):
            deep = [deep]
        for name, value in {
            "nan": float("nan"), "infinity": float("inf"), "nested": {"a": [1, -float("inf")]},
            "bytes": b"x", "a tuple": [(1, 2)], "a key that is not text": {1: "a"}, "too deep": deep,
        }.items():
            self.refuses(name, encode_attr, value)
        while deep:  # take it apart by hand: a deep list can overflow the stack when Python frees it
            deep = deep.pop()

    def test_a_split_surrogate_pair_has_no_form(self) -> None:
        # JSON reads the two escapes as one character, so no written form gives this text back.
        split = "\ud83d" + "\ude42"
        self.refuses("a column", encode, split, "TEXT")
        self.refuses("a field", encode_attr, split)
        self.refuses("a nested key", encode_attr, {"a": {split: 1}})
        self.refuses("the written form", decode, Written("fenced", '```json\n"\\ud83d\\ude42"\n```'), "TEXT")
        self.assertTrue(same(decode(encode("\ude42\ud83d", "TEXT"), "TEXT"), "\ude42\ud83d"), "the other order")

    def test_field_input_with_no_form(self) -> None:
        for name, text in {
            "nan in a list": "[NaN]", "minus infinity": "-Infinity", "a key two times": '{"a": 1, "a": 2}',
            "a space first": " 3", "minus zero": "-0", "another exponent": "1E5", "too deep": "[" * 100_000,
        }.items():
            self.refuses(name, decode_attr, Written("inline", text))

    def test_column_input_with_no_form(self) -> None:
        for name, body in {"null": "null", "true": "true", "a list": "[1]", "a number": "5"}.items():
            self.refuses(name, decode, Written("fenced", f"```json\n{body}\n```"), "INTEGER")
        for name, text in {"no body": "```json\n```", "one line": "```json", "no text": ""}.items():
            self.refuses(name, decode, Written("fenced", text), "TEXT")
        self.refuses("more digits than Python reads", decode, Written("inline", "+" + "9" * 5000), "INTEGER")


if __name__ == "__main__":
    unittest.main()
