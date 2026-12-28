"""A family that the engine does not have goes through the writer and the reader.

`fixtures.full` fills its own list of tables, so a family that a later release adds has no
row there (the operator's ruling: no tracking). This suite proves the other half: the writer
and the reader take a family from the rules alone. The family here is made up, so the test
needs no change when the engine gains or loses a family.
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
sys.path.insert(0, str(HERE))

import fixtures  # noqa: E402
from tamheed_md import Snapshot, facts, mdparse, mdrender, source  # noqa: E402

TABLE = "zz_gadgets"
LONG_TITLE = "A long title of a gadget.\n\nIts second paragraph has a `code` span."


def _column(name: str, kind: str = "TEXT", key: bool = False) -> dict:
    return {"name": name, "type": kind, "notnull": key, "pk": key, "default": None}


def _made_up(rules: dict) -> dict:
    """Give the rules with one more family: text, an integer, a reference and custom fields."""
    more = copy.deepcopy(rules)
    more["columns"][TABLE] = [_column("id", key=True), _column("title"), _column("rank", "INTEGER"),
                              _column("about"), _column("custom_attributes")]
    more["families"].append({"type": "gadget", "table": TABLE, "label": "Gadgets", "prefix": "ZZ",
                             "class": "Optional"})
    more["references"].append({"table": TABLE, "column": "about", "target": "entity_index", "in_links": True})
    more["references"].sort(key=lambda item: (item["table"], item["column"]))
    return more


class GenericFamilyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rules = _made_up(facts.rules())
        with tempfile.TemporaryDirectory() as tmp:
            stored = source.read(fixtures.sparse(Path(tmp) / "store"))
            families = {family["table"] for family in cls.rules["families"]}
            other = next(rows[0]["id"] for table, rows in sorted(stored.tables.items())
                         if rows and table in families)
            cls.rows = [
                {"id": "ZZ-001", "title": "A short title", "rank": 7, "about": other, "custom_attributes": None},
                {"id": "ZZ-002", "title": LONG_TITLE, "rank": None, "about": None,
                 "custom_attributes": json.dumps({"k": [1, "1", True]}, ensure_ascii=False)},
                # The text of a JSON object in a column that is not `custom_attributes` is text.
                {"id": "ZZ-003", "title": '{"a": 1, "b": [true]}', "rank": 0, "about": None,
                 "custom_attributes": '{"n": 1e-400}'},
            ]
            cls.other = other
            cls.stored = stored
            snapshot = Snapshot({**stored.tables, TABLE: cls.rows}, stored.left_out,
                                {**stored.registry_status, TABLE: "registered"})
            cls.files = mdrender.render(snapshot, cls.rules)
            out = Path(tmp) / "out"
            for name, content in cls.files.items():
                (out / name).parent.mkdir(parents=True, exist_ok=True)
                (out / name).write_bytes(content)
            (out / "reference").mkdir()
            text = json.dumps(cls.rules, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
            (out / "reference" / "rules.json").write_bytes(text.encode("utf-8"))
            cls.read = mdparse.parse(out)
            cls.blocks = mdparse.built(out)

    def test_the_writer_gives_its_records_and_its_table(self) -> None:
        mine = sorted(name for name in self.files if f"/{TABLE}" in name)
        self.assertEqual(mine, [f"data/{TABLE}.md", f"data/{TABLE}/ZZ-001.md", f"data/{TABLE}/ZZ-002.md",
                                f"data/{TABLE}/ZZ-003.md"])

    def test_the_reader_gives_the_rows_back_with_type(self) -> None:
        self.assertEqual(self.read[TABLE], self.rows)
        for found, wanted in zip(self.read[TABLE], self.rows):
            self.assertEqual(list(found), list(wanted))
            self.assertEqual([type(value) for value in found.values()], [type(value) for value in wanted.values()])

    def test_a_number_that_a_float_does_not_hold_stays_text(self) -> None:
        # `1e-400` would become zero in a field table. The record keeps the stored text.
        record = self.files[f"data/{TABLE}/ZZ-003.md"].decode("utf-8")
        self.assertNotIn("| custom field | value |", record)
        self.assertIn("1e-400", record)
        self.assertEqual(self.read[TABLE][2]["custom_attributes"], '{"n": 1e-400}')

    def test_its_built_blocks_are_there(self) -> None:
        self.assertEqual(sorted(name for name in self.blocks if f"/{TABLE}" in name),
                         [f"data/{TABLE}.md#table", f"data/{TABLE}/ZZ-001.md#links",
                          f"data/{TABLE}/ZZ-002.md#links", f"data/{TABLE}/ZZ-003.md#links"])

    def test_the_target_of_its_reference_names_it_as_a_source(self) -> None:
        # The reference is a link in the record of ZZ-001. The `links` block of the target
        # names the source as text (FORMAT.md, section 7.1).
        target = next(name for name in self.blocks if name.endswith(f"/{self.other}.md#links"))
        self.assertIn(f"- `{TABLE}.about` from ZZ-001 (`../{TABLE}/ZZ-001.md`)",
                      self.blocks[target].decode("utf-8"))
        self.assertIn(f"]({target.split('#')[0].replace('data/', '../')})",
                      self.files[f"data/{TABLE}/ZZ-001.md"].decode("utf-8"))

    def test_the_families_of_the_engine_stay_as_they_were(self) -> None:
        for table, rows in self.stored.tables.items():
            self.assertEqual(self.read[table], rows)


if __name__ == "__main__":
    unittest.main()
