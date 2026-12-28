"""The shared contract of `tamheed_md/__init__.py` (plan 264, T0): names, id order, custom fields.

It also holds the proof that no id the DDL admits can form a reserved Windows file name.
"""
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

import tamheed_md as md  # noqa: E402

md.use_engine()
import store  # noqa: E402
import tamheed_server as srv  # noqa: E402

GOLDEN = Path(__file__).resolve().parent / "golden"

# Windows refuses these as a file name, with any extension and in any letter case. The part
# before the first dot counts, without its trailing spaces.
_DEVICES = ({"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
            | {f"{stem}{n}" for stem in ("COM", "LPT") for n in "0123456789\u00b9\u00b2\u00b3"})

# Tails that a hostile writer could put after the digit of an id. The DDL admits each.
_TAILS = ["", "0", ".", "..", ". ", " ", ".md", "/..", "/../x", "\\x", ":x", "*", "?", '"', "<>|",
          ".CON", " CON", "/CON", "%2F", "%", "%25", "a.", "A", "a", "\u0661", "\u00e9", "e\u0301",
          "\n", "\r\n", "\t", "\x00", "\x7f", "\u2028", "-", "--", "- -", "_", "~", "#", "[x](y)",
          "`", "<!-- tamheed:end column=id -->", "x" * 300]


def _reserved(name: str) -> bool:
    return name.split(".")[0].rstrip(" ").upper() in _DEVICES


def _id_globs() -> dict[str, list[str]]:
    """Each entity table's id patterns, read from the DDL the engine runs."""
    conn = store.connect()
    tables = sorted(set(srv.ENTITY_TABLES.values()) - set(srv._NON_ID_TABLES))
    out = {}
    for table in tables:
        sql = conn.execute("SELECT sql FROM sqlite_master WHERE name = ?", (table,)).fetchone()[0]
        out[table] = re.findall(r"id\s+GLOB\s+'([^']+)'", sql)
    conn.close()
    return out


class FileNameTest(unittest.TestCase):
    def test_safe_text_is_its_own_name(self):
        for text in ("FR-001", "ADR-0001", "WBS-1.10", "a_b-c.d", "x"):
            self.assertEqual(md.file_name(text), text)

    def test_unsafe_characters_become_percent_bytes(self):
        self.assertEqual(md.file_name("FR-1/x"), "FR-1%2Fx")
        self.assertEqual(md.file_name("FR-1 x"), "FR-1%20x")
        self.assertEqual(md.file_name("FR-1%2F"), "FR-1%252F")
        self.assertEqual(md.file_name("FR-1\u00e9"), "FR-1%C3%A9")
        self.assertEqual(md.file_name("FR-1\u0661"), "FR-1%D9%A1")
        self.assertEqual(md.file_name("FR-1\n"), "FR-1%0A")

    def test_a_dot_at_the_end_is_encoded(self):
        self.assertEqual(md.file_name("FR-1."), "FR-1%2E")
        self.assertEqual(md.file_name("FR-1.."), "FR-1.%2E")
        self.assertEqual(md.file_name("."), "%2E")
        self.assertEqual(md.file_name(".."), ".%2E")

    def test_name_text_is_the_inverse(self):
        for tail in _TAILS:
            text = "FR-1" + tail
            self.assertEqual(md.name_text(md.file_name(text)), text)

    def test_name_text_refuses_a_name_that_file_name_does_not_write(self):
        for name in ("FR-1%2f", "FR-1%41", "FR-1.", "FR-1%", "FR-1%2", "FR-1 x", "FR-1\u00e9",
                     "FR-1%FF"):
            with self.assertRaises(ValueError, msg=name):
                md.name_text(name)

    def test_two_texts_never_share_a_name(self):
        texts = ["FR-1" + tail for tail in _TAILS]
        self.assertEqual(len({md.file_name(t) for t in texts}), len(set(texts)))

    def test_link_target_and_its_inverse(self):
        self.assertEqual(md.link_target("FR-001.md"), "FR-001.md")
        self.assertEqual(md.link_target("FR-1%2Fx.md"), "FR-1%252Fx.md")
        self.assertEqual(md.target_name("FR-1%252Fx.md"), "FR-1%2Fx.md")
        for bad in ("FR-1%2Fx.md", "FR-1%", "FR-1%2"):
            with self.assertRaises(ValueError, msg=bad):
                md.target_name(bad)


class ReservedNameProofTest(unittest.TestCase):
    """No id that the DDL admits can form a reserved Windows name once it is encoded."""

    def test_every_entity_table_has_an_id_pattern_with_a_letter_head_and_a_hyphen(self):
        globs = _id_globs()
        self.assertEqual(len(globs), len(srv.ENTITY_TABLES) - len(srv._NON_ID_TABLES))
        for table, patterns in globs.items():
            self.assertTrue(patterns, table)
            for pattern in patterns:
                # letters, one hyphen, then one digit at least: the head ends in "-"
                self.assertRegex(pattern, r"^[A-Z]+-\[0-9\]", (table, pattern))

    def test_no_device_name_holds_a_hyphen(self):
        # The stem of an encoded id starts with HEAD + "-", and "-" is never encoded.
        self.assertFalse([name for name in _DEVICES if "-" in name])
        self.assertEqual(md.file_name("-"), "-")

    def test_hostile_ids_of_every_family(self):
        conn = store.connect()
        seen: dict[str, str] = {}
        for patterns in _id_globs().values():
            for pattern in patterns:
                digits = pattern.replace("[0-9]", "7")
                for tail in _TAILS:
                    # A pattern with no `*` at its end admits its digits and nothing more.
                    # Measured: GLOB reads a text up to its first NUL character only, so the
                    # DDL admits any tail that starts with one, for every pattern.
                    open_end = digits.endswith("*") or tail.startswith("\x00")
                    entity_id = digits.rstrip("*") + tail
                    admitted = conn.execute("SELECT ? GLOB ?", (entity_id, pattern)).fetchone()[0]
                    self.assertEqual(admitted, int(open_end or tail == ""), (pattern, tail))
                    if not admitted:
                        continue
                    name = md.file_name(entity_id) + ".md"
                    self.assertFalse(_reserved(name), name)
                    self.assertRegex(name, r"^[A-Z]+-7+[A-Za-z0-9._%-]*\.md$")
                    self.assertNotIn(name[:-3][-1:], (".", " "))
                    self.assertEqual(md.name_text(name[:-3]), entity_id)
                    self.assertEqual(seen.setdefault(name.lower(), entity_id).lower(),
                                     entity_id.lower(), "two ids, one name")
        conn.close()

    def test_the_folder_and_fixed_names_are_not_reserved(self):
        conn = store.connect()
        for table in store._tables(conn):
            self.assertRegex(table, r"^[a-z_]+$")
            self.assertFalse(_reserved(table), table)
        conn.close()
        for name in ("package.md", "registry.md", "omissions.md", "trace-edges.md", "index.md"):
            self.assertFalse(_reserved(name), name)


class IdOrderTest(unittest.TestCase):
    def test_the_order_expression_is_the_engines(self):
        self.assertEqual(md.ID_ORDER_SQL, srv._by_id())

    def test_the_golden_order(self):
        golden = json.loads((GOLDEN / "id_order.json").read_text(encoding="utf-8"))
        for case in golden["cases"]:
            shuffled = sorted(case["ordered"], key=lambda i: (len(i), i[::-1]))
            self.assertEqual(md.in_id_order(shuffled), case["ordered"], case["name"])

    def test_the_golden_order_is_what_the_engine_returns(self):
        golden = json.loads((GOLDEN / "id_order.json").read_text(encoding="utf-8"))
        conn = store.connect()
        conn.execute("CREATE TABLE probe (id TEXT)")
        for case in golden["cases"]:
            conn.execute("DELETE FROM probe")
            conn.executemany("INSERT INTO probe VALUES (?)", [(i,) for i in reversed(case["ordered"])])
            got = [r[0] for r in conn.execute(f"SELECT id FROM probe ORDER BY {srv._by_id()}")]
            self.assertEqual(got, case["ordered"], case["name"])
        conn.close()

    def test_an_empty_list_and_a_repeat(self):
        self.assertEqual(md.in_id_order([]), [])
        self.assertEqual(md.in_id_order(["PE-2", "PE-1", "PE-2"]), ["PE-1", "PE-2", "PE-2"])


class SimpleTextTest(unittest.TestCase):
    def test_simple_text(self):
        for text in ("x", "Triage email", "a" * 120, "p95 > 200 ms", "50% of *all* rows",
                     "\u0627\u0644\u0646\u0635", "a\u00a0b", "{x}", "12", "-", "#1", "(long) x"):
            self.assertTrue(md.is_simple(text), repr(text))

    def test_text_that_is_not_simple(self):
        for text in ("", "a" * 121, "a\nb", "a\tb", "a|b", "a`b", "a<b", "a[b", "a]b", "a\\b",
                     " a", "a ", " ", "a\rb", "a\x00b", "a\x80b", "a\u0085b", "a\u2028b",
                     "a\ud800b", '""', "(long)", "(fenced)", "(fields)"):
            self.assertFalse(md.is_simple(text), repr(text))


class OpenFenceTest(unittest.TestCase):
    """FORMAT.md, "A code fence that stays open" (the operator's ruling of 2026-12-24)."""

    def test_a_value_that_ends_inside_a_fence(self):
        for text in ("```\ncode", "~~~\ncode", "text\n\n```python\ncode\n", "   ```\ncode", "````\ncode\n```",
                     "```\ncode\n~~~", "~~~\ncode\n```", "```\ncode\n``` not a closing line",
                     "```\ncode\n    ```", "```\na\n```\n```\nb", "~~~ info with ` in it\ncode", "```"):
            self.assertTrue(md.ends_in_fence(text), repr(text))

    def test_a_value_that_does_not(self):
        for text in ("", "plain", "```\ncode\n```", "~~~\ncode\n~~~", "```\ncode\n`````", "```\n~~~\n```",
                     "```\ncode\n```  \t", "   ```\ncode\n   ```", "    ```\nfour spaces: indented code, no fence",
                     "``` a `tick` in the info\nno fence opens", "a ``` in a line", "``\ntwo only", "```\na\n```\n```\nb\n```"):
            self.assertFalse(md.ends_in_fence(text), repr(text))

    def test_plain_text(self):
        for text in ("x", "a\nb", "```\ncode\n```", "a\tb", "<pre>"):
            self.assertTrue(md.is_plain(text), repr(text))
        for text in ("a\rb", "x <!-- tamheed:end column=x -->", "```\ncode", "a\u2028b"):
            self.assertFalse(md.is_plain(text), repr(text))


class FieldsTest(unittest.TestCase):
    def test_the_two_bounds_hold_at_their_exact_value(self):
        # The object itself is level 1. A review changed the bound by one and no test failed.
        def nested(levels: int) -> str:
            return '{"a": ' * (levels - 1) + "{}" + "}" * (levels - 1)

        self.assertIsInstance(md.fields_of(nested(64)), dict)
        self.assertIsNone(md.fields_of(nested(65)))
        lists = '{"a": ' + "[" * 63 + "]" * 63 + "}"
        self.assertIsInstance(md.fields_of(lists), dict)
        self.assertIsNone(md.fields_of('{"a": ' + "[" * 64 + "]" * 64 + "}"))
        self.assertIsInstance(md.fields_of('{"n": ' + "9" * 1000 + "}"), dict)
        self.assertIsNone(md.fields_of('{"n": ' + "9" * 1001 + "}"))
        self.assertIsInstance(md.fields_of('{"n": -' + "9" * 1000 + "}"), dict)

    def test_a_number_that_a_float_does_not_hold_keeps_the_text_as_it_is(self):
        # A field table goes through a Python float. A number that a float changes would
        # then be another number in the export, and nothing would say so.
        for lossy in ('{"n": 1e-400}', '{"n": 12345678901234567.89}', '{"a": [0.1, {"b": 0.30000000000000001}]}',
                      '{"n": 1.7976931348623157e309}', '{"n": 9007199254740993.0}',
                      '{"n": 1e-9999999999999999999}', '{"n": 1e9999999999999999999}',
                      '{"n": 0.' + "1" * 5000 + '}'):
            self.assertIsNone(md.fields_of(lossy), lossy)
        for exact in ('{"n": 0.1}', '{"n": 1.50}', '{"n": 1e3}', '{"n": -0.0}', '{"n": 2.5e-10}',
                      '{"n": 9007199254740992.0}', '{"n": 12345678901234567}'):
            self.assertIsInstance(md.fields_of(exact), dict, exact)

    def test_an_object_with_a_key_that_is_not_simple_is_plain_text(self):
        for text in ('{"":1}', '{"a|b":1}', '{"a\\nb":1}', '{" a":1}', '{"(long)":1}',
                     '{"' + "k" * 121 + '":1}', '{"ok":1,"a<b":2}'):
            self.assertIsNone(md.fields_of(text), text)
            self.assertEqual(md.normal(text), text)
        # only the top level counts: a nested key is part of a value
        self.assertEqual(md.fields_of('{"a":{"x|y":1}}'), {"a": {"x|y": 1}})

    def test_an_object_gives_its_fields_in_stored_order(self):
        self.assertEqual(list(md.fields_of('{"b":1,"a":2}') or ()), ["b", "a"])
        self.assertEqual(md.fields_of("{}"), {})

    def test_what_is_not_an_object_gives_none(self):
        for text in (None, "", "x", "[1]", '"x"', "5", "null", "{", '{"a":1,"a":2}',
                     '{"a":{"b":1,"b":2}}', '{"a":NaN}', '{"a":Infinity}', '{"a":-Infinity}',
                     '{"a":1e999}', '{"a":[-1e999]}'):
            self.assertIsNone(md.fields_of(text), text)

    def test_the_bounds_hold_on_every_python(self):
        deep_ok = '{"a":' + "[" * 62 + "]" * 62 + "}"
        deep_no = '{"a":' + "[" * 64 + "]" * 64 + "}"
        self.assertIsNotNone(md.fields_of(deep_ok))
        self.assertIsNone(md.fields_of(deep_no))
        self.assertIsNone(md.fields_of('{"a":' + "[" * 100000 + "]" * 100000 + "}"))
        self.assertIsNotNone(md.fields_of('{"a":' + "9" * 1000 + "}"))
        self.assertIsNone(md.fields_of('{"a":' + "9" * 1001 + "}"))
        self.assertIsNone(md.fields_of('{"a":-' + "9" * 5000 + "}"))

    def test_the_normal_form_keeps_type_and_order(self):
        self.assertEqual(md.normal('{"b":1,"a":true}'), '{"b": 1, "a": true}')
        self.assertEqual(md.normal('{"a":1.0}'), '{"a": 1.0}')
        self.assertEqual(md.normal('{"a":"\\u0633"}'), '{"a": "\u0633"}')
        self.assertNotEqual(md.normal('{"a":1}'), md.normal('{"a":true}'))
        self.assertNotEqual(md.normal('{"a":1}'), md.normal('{"a":1.0}'))

    def test_the_normal_form_of_plain_text_is_the_text(self):
        for text in (None, "", "plain", "[1, 2]", '{"a":1,"a":2}', '{"a":NaN}'):
            self.assertEqual(md.normal(text), text)

    def test_the_normal_form_does_not_change_when_taken_twice(self):
        for text in ('{"b":1,"a":[1.5,{"c":null}]}', '{"a":-0.0}', '{"a":1e2}', '{"a":"\\ud800"}'):
            once = md.normal(text)
            self.assertEqual(md.normal(once), once)
            self.assertEqual(md.fields_text(md.fields_of(text) or {}), once)


class PreviewTest(unittest.TestCase):
    """The start of a long text in a cell (FORMAT.md, section 5.2). Each expected text is written by hand."""

    def test_the_preview_of_a_text(self):
        cases = {
            ("a" * 200, 60): "a" * 60,
            ("a" * 200, 120): "a" * 120,
            ("First line\nsecond", 120): "First line second",
            ("First line\n\n- an item\n- a second item", 120): "First line - an item - a second item",
            ("Use `code` and <b> [x] a|b \\ end", 120): "Use code and b> x a b end",
            ("\tlead and   many   spaces ", 120): "lead and many spaces",
            ("x" * 59 + " yz", 60): "x" * 59,
            ("\nonly a second line", 120): "only a second line",
            ("`|<", 120): "",
            ("a\x07b", 120): "a b",
            ("Cost is $$5 or more, and a note %%hidden%% follows.", 120): "Cost is 5 or more, and a note hidden follows.",
            ("50% of $5 stays, and %%% and $$$ go.", 120): "50% of $5 stays, and and go.",
            ("## A heading\n\n| a | b |", 120): "## A heading a b",
            ("\u00e9t\u00e9 \u0627\u0644", 3): "\u00e9t\u00e9",
        }
        for (text, limit), want in cases.items():
            self.assertEqual(md.preview(text, limit), want, (text, limit))

    def test_the_limits(self):
        self.assertEqual((md.PREVIEW_RECORD, md.PREVIEW_TABLE, md.PREVIEW_MIN), (120, 60, 40))

    def test_a_preview_fits_a_cell_and_a_link_text(self):
        seed = 264
        letters = "ab |`<[]\\\t\n*_()!#%$\u00e9\u0627"
        for _ in range(3000):
            text = ""
            for _ in range(1 + seed % 90):
                seed = (seed * 1103515245 + 12345) % 2 ** 31
                text += letters[seed % len(letters)]
            short = md.preview(text, md.PREVIEW_TABLE)
            self.assertLessEqual(len(short), md.PREVIEW_TABLE)
            self.assertFalse(set(short) & set("\n\t|`<[]\\"))
            self.assertNotIn("%%", short)
            self.assertNotIn("$$", short)
            self.assertEqual(short, short.strip(" "))
            self.assertNotIn("  ", short)
            self.assertTrue(md.preview(text, md.PREVIEW_RECORD).startswith(short.rstrip(" ")))

    def test_a_preview_that_fits_its_text(self):
        text = "The system triages each incoming email.\nIt reads the subject and the sender of each one."
        whole = "The system triages each incoming email. It reads the subject and the sender of each one."
        self.assertEqual(md.preview(text, 10 ** 6), whole)
        self.assertTrue(md.preview_fits(whole[:40], text))       # 40 characters are enough
        self.assertTrue(md.preview_fits(whole[:41], text))
        self.assertTrue(md.preview_fits(whole, text))            # the whole text, 88 characters
        self.assertFalse(md.preview_fits(whole[:39], text))      # one too few
        self.assertFalse(md.preview_fits("", text))
        self.assertFalse(md.preview_fits("The system sorts each incoming email. It reads the", text))  # not a start
        self.assertTrue(md.preview_fits("short `text`"[:0] + "short text", "short `text`"))  # a short text, whole
        self.assertFalse(md.preview_fits("short", "short `text`"))                          # a part of a short text
        self.assertTrue(md.preview_fits("", "`|<"))                                         # a text with an empty preview
        long = "b" * 300
        self.assertTrue(md.preview_fits("b" * 120, long))
        self.assertFalse(md.preview_fits("b" * 121, long))       # more than a cell holds

    def test_the_heading_of_a_block(self):
        self.assertEqual(md.block_heading("column", "exit_criteria", "PH-7"), "exit_criteria of PH-7")
        self.assertEqual(md.block_heading("field", "found_by", "WBS-40.93"), "field found_by of WBS-40.93")
        self.assertEqual(md.block_heading("field", "review notes", "FR-001"), "field review%20notes of FR-001")
        self.assertEqual(md.block_heading("field", "**a**", "FR 9/x"), "field %2A%2Aa%2A%2A of FR%209%2Fx")
        self.assertEqual(md.block_heading("column", "reason", "execution-plan"), "reason of execution-plan")
        with self.assertRaises(ValueError):
            md.block_heading("cell", "x", "y")

    def test_the_anchor_of_a_heading(self):
        self.assertEqual(md.anchor("exit_criteria of PH-7"), "exit_criteria%20of%20PH-7")
        self.assertEqual(md.anchor("field review%20notes of FR-001"), "field%20review%2520notes%20of%20FR-001")
        self.assertEqual(md.anchor("The files, and a comma"), "The%20files,%20and%20a%20comma")
        self.assertEqual(md.anchor("a `code` name"), "a%20%60code%60%20name")
        self.assertEqual(md.anchor("a;/?:@&=+$,b~c"), "a;/?:@&=+$,b~c")


class LinkTest(unittest.TestCase):
    def link(self, target: Path, link: Path) -> None:
        try:
            os.symlink(target, link, target_is_directory=target.is_dir())
        except OSError:  # Windows with no right to make a symbolic link: a junction needs none
            import _winapi
            _winapi.CreateJunction(str(target), str(link))


    def test_a_plain_file_and_a_plain_folder_are_no_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "out"
            (root / "data").mkdir(parents=True)
            (root / "data" / "a.md").write_text("x", encoding="utf-8")
            for path in (root, root / "data", root / "data" / "a.md", root / "data" / "absent.md"):
                self.assertFalse(md.is_link(path), path.name)

    def test_a_link_to_a_folder_is_a_link_wherever_it_leads(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, other = Path(tmp) / "out", Path(tmp) / "outer"
            (root / "data" / "real").mkdir(parents=True)
            other.mkdir()
            self.link(other, root / "data" / "away")
            self.link(root / "data" / "real", root / "data" / "near")
            self.assertTrue(md.is_link(root / "data" / "away"))
            self.assertTrue(md.is_link(root / "data" / "near"))
            # A path below a link is no link itself: the caller refuses the link first.
            (root / "data" / "real" / "f.md").write_text("x", encoding="utf-8")
            self.assertFalse(md.is_link(root / "data" / "near" / "f.md"))

    def test_a_folder_reached_by_a_link_is_no_link_inside(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = Path(tmp) / "real"
            (real / "data").mkdir(parents=True)
            self.link(real, Path(tmp) / "alias")
            self.assertFalse(md.is_link(Path(tmp) / "alias" / "data"))

    def test_a_folder_named_by_its_short_form_is_no_link(self):
        # Windows gives a long name a second spelling, such as `ALONGF~1`. It is one folder.
        try:
            import ctypes
            short_name = ctypes.windll.kernel32.GetShortPathNameW
        except (ImportError, AttributeError):
            self.skipTest("this system has no short form of a name")
        with tempfile.TemporaryDirectory() as tmp:
            real = Path(tmp) / "a long folder name of this test"
            real.mkdir()
            buffer = ctypes.create_unicode_buffer(600)
            short_name(str(real), buffer, 600)
            if os.path.basename(buffer.value) == real.name:
                self.skipTest("this drive gives no short form")
            self.assertFalse(md.is_link(buffer.value))
            self.assertFalse(md.is_link(real))

    def test_a_link_that_leads_nowhere_is_a_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            gone = Path(tmp) / "gone"
            gone.mkdir()
            self.link(gone, Path(tmp) / "left")
            gone.rmdir()
            self.assertTrue(md.is_link(Path(tmp) / "left"))

    def test_a_link_to_a_file_is_a_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            target, link = Path(tmp) / "t.md", Path(tmp) / "l.md"
            target.write_text("x", encoding="utf-8")
            try:
                os.symlink(target, link)
            except OSError:
                self.skipTest("this system gives no right to link a file")
            self.assertTrue(md.is_link(link))


class OneLineTest(unittest.TestCase):
    def test_each_character_outside_printable_ascii_is_an_escape(self):
        cases = {
            "plain text": "plain text",
            "caf\u00e9": "caf\\xe9",
            "a\nb\rc\td": "a\\nb\\rc\\td",
            "\x1b[2J bell\x07 back\x08": "\\x1b[2J bell\\x07 back\\x08",
            "\u202e rtl": "\\u202e rtl",
            "\x7f": "\\x7f",
        }
        for text, want in cases.items():
            self.assertEqual(md.one_line(text), want)
        self.assertTrue(all(" " <= ch <= "~" for ch in md.one_line("".join(map(chr, range(0, 0x3000))))))


class TypesTest(unittest.TestCase):
    def test_the_shared_types_hold_their_fields(self):
        left = md.LeftOut("trace_edges", "RPT-001|FR-001|relates_to", None, "a standup report")
        snap = md.Snapshot({"requirements": []}, [left], {"requirements": "registered"})
        self.assertEqual(snap.left_out[0].column, None)
        self.assertEqual(md.Written("inline", "x"), ("inline", "x"))
        self.assertEqual(md.TOOL_VERSION, "2")
        self.assertIn("(long)", md.TOKENS)  # the word of format 1 stays reserved
        block = md.Block("data/requirements/FR-001.md", 9, "statement of FR-001", "marked", "The system", "The system triages.")
        self.assertEqual((block.line, block.form, block.shown), (9, "marked", "The system"))
        self.assertEqual(md.INLINE_MAX, 120)

    def test_the_control_set(self):
        for ch in "\x00\x08\x0b\x0c\r\x1f\x80\x85\x9f\u2028\u2029\ud800\udfff":
            self.assertTrue(md.CONTROL.search(ch), repr(ch))
        for ch in "\n\t a\x7f\u00a0\u0633\u200f\ufeff":
            self.assertFalse(md.CONTROL.search(ch), repr(ch))

    def test_json_text_can_escape_each_control_character(self):
        # The fenced form writes a control character as a JSON escape. So each character of
        # the set must leave the text under one of the two `json.dumps` calls of FORMAT.md.
        for code in list(range(0x20)) + list(range(0x80, 0xA0)) + [0x2028, 0x2029, 0xD800, 0xDFFF]:
            ch = chr(code)
            if not md.CONTROL.search(ch):
                continue
            text = json.dumps(ch, ensure_ascii=False)
            if md.CONTROL.search(text):
                text = json.dumps(ch)
            self.assertFalse(md.CONTROL.search(text), hex(code))
            self.assertEqual(json.loads(text), ch)

    def test_use_engine_adds_each_folder_once(self):
        md.use_engine()
        md.use_engine()
        server = str(REPO / "plugins" / "tamheed" / "server")
        self.assertEqual(sys.path.count(server), 1)


if __name__ == "__main__":
    unittest.main()
