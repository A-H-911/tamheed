"""The reader of an exported folder (plan 264, T6). FORMAT.md is the contract.

A test never prints the text of a row: it names the file, the table or the case.
"""
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tracemalloc
import unittest
from pathlib import Path
from typing import Callable, Iterator
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from tamheed_md import Block, anchor, block_heading, link_target, mdparse  # noqa: E402

GOLDEN = Path(__file__).resolve().parent / "golden"
EXPORT = GOLDEN / "export"
SNAPSHOT = json.loads((GOLDEN / "snapshot.json").read_text(encoding="utf-8"))["tables"]
CASES = json.loads((GOLDEN / "malformed" / "cases.json").read_text(encoding="utf-8"))["cases"]
RULES = json.loads((EXPORT / "reference" / "rules.json").read_text(encoding="utf-8"))
FAMILIES = [family["table"] for family in RULES["families"]]

FR1 = "data/requirements/FR-001.md"
FR2 = "data/requirements/FR-002.md"
FR3 = "data/requirements/FR-003.md"
FR10 = "data/requirements/FR-10%7Cx.md"
NFR1 = "data/requirements/NFR-1.md"
AC1 = "data/acceptance_criteria/AC-001.md"
SL1 = "data/slices/SL-001.md"
PE3 = "data/progress_entries/PE-003.md"
EDGES = "data/trace-edges.md"
REGISTRY = "data/registry.md"
PACKAGE = "data/package.md"
OMISSIONS = "data/omissions.md"
LINKS = "<!-- tamheed:built name=links -->"
END_LINKS = "<!-- tamheed:end-built name=links -->"
LONG = "## Long texts"


def link_cell(file: str, kind: str, name: str, record: str, shown: str = "x\u2026") -> str:
    """Give the cell of a value with a block."""
    target = link_target(file.rsplit("/", 1)[-1])
    return f"[{shown}]({target}#{anchor(block_heading(kind, name, record))})"


def typed(tables: dict) -> dict:
    """Give the rows in a shape where `1`, `true` and `1.0` differ. The column order stays out."""
    return {table: [{name: (type(value).__name__, value) for name, value in row.items()} for row in rows]
            for table, rows in tables.items()}


class FolderTest(unittest.TestCase):
    """A test that works on its own copy of the golden export."""

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "out"
        shutil.copytree(EXPORT, self.out)

    def read(self, file: str) -> str:
        return (self.out / file).read_bytes().decode("utf-8")

    def write(self, file: str, text: str) -> None:
        (self.out / file).write_bytes(text.encode("utf-8"))

    def swap(self, file: str, old: str, new: str) -> None:
        """Replace the first `old` of a file."""
        text = self.read(file)
        self.assertIn(old, text, file)
        self.write(file, text.replace(old, new, 1))

    def line_of(self, file: str, line: str, nth: int = 1) -> int:
        at = [n for n, text in enumerate(self.read(file).split("\n"), 1) if text == line]
        return at[nth - 1]

    def every_file(self, change: Callable[[str], str]) -> None:
        for path in (self.out / "data").rglob("*.md"):
            path.write_bytes(change(path.read_bytes().decode("utf-8")).encode("utf-8"))

    def refuses(self, file: str, line: int, word: str, call: Callable = mdparse.parse) -> None:
        with self.assertRaises(mdparse.Malformed) as caught:
            call(self.out)
        error = caught.exception
        # The reason starts with its word, so a second word in the sentence proves nothing.
        self.assertEqual((error.file, error.line, error.reason.split(":")[0]), (file, line, word))

    def reads_the_snapshot(self) -> None:
        got = typed(mdparse.parse(self.out))
        self.assertEqual(sorted(got), sorted(SNAPSHOT))
        for table, rows in typed(SNAPSHOT).items():
            self.assertTrue(got[table] == rows, f"the table {table} differs")

    @contextlib.contextmanager
    def record(self) -> Iterator[list[Path]]:
        """Give the list of each file that is read and each folder that is listed."""
        opened: list[Path] = []
        real_read, real_list = Path.read_bytes, Path.iterdir

        def read(path: Path) -> bytes:
            opened.append(path)
            return real_read(path)

        def listed(path: Path) -> Iterator[Path]:
            opened.append(path)
            return real_list(path)

        def scanned(path: Path) -> Iterator[os.DirEntry]:
            opened.append(Path(path))
            return real_scan(path)

        real_scan = os.scandir
        with mock.patch.object(Path, "read_bytes", read), mock.patch.object(Path, "iterdir", listed), \
                mock.patch.object(os, "scandir", scanned):
            yield opened

    def value(self, table: str, row: int, column: str) -> object:
        return mdparse.parse(self.out)[table][row][column]


class GoldenTest(FolderTest):
    def test_the_golden_export_gives_the_snapshot(self):
        self.reads_the_snapshot()

    def test_each_row_has_every_column_in_schema_order(self):
        for table, rows in mdparse.parse(EXPORT).items():
            for row in rows:
                self.assertEqual(list(row), [column["name"] for column in RULES["columns"][table]], table)

    def test_each_malformed_case(self):
        self.assertGreaterEqual(len(CASES), 49)
        for case in CASES:
            with self.subTest(case["file"]):
                before = (self.out / case["as"]).read_bytes()
                shutil.copyfile(GOLDEN / "malformed" / case["file"], self.out / case["as"])
                self.refuses(case["as"], case["line"], case["reason"])
                (self.out / case["as"]).write_bytes(before)
        self.reads_the_snapshot()

    def test_the_error_holds_its_three_parts(self):
        error = mdparse.Malformed("data/x.md", 3, "form: no")
        self.assertIsInstance(error, ValueError)
        self.assertEqual((error.file, error.line, error.reason), ("data/x.md", 3, "form: no"))
        self.assertEqual(str(error), "data/x.md, line 3: form: no")

    def test_the_text_of_the_error_is_one_line_of_printable_ascii(self):
        error = mdparse.Malformed("data/\u0633\n.md", 3, "form: a\nb\x1b[2J\u2028\u00e9")
        for text in (str(error), error.reason):
            self.assertRegex(text, r"\A[ -~]+\Z")
        self.assertTrue(error.reason.startswith("form: a"))
        self.assertEqual(error.file, "data/\u0633\n.md")  # the path stays the path

    def test_a_name_of_the_rules_does_not_come_back_raw(self):
        columns = [*RULES["columns"]["slices"], {"name": "x\n\x1b[2J", "type": "TEXT", "pk": False}]
        self.write("reference/rules.json", json.dumps({**RULES, "columns": {**RULES["columns"], "slices": columns}}))
        with self.assertRaises(mdparse.Malformed) as caught:
            mdparse.parse(self.out)
        self.assertRegex(str(caught.exception), r"\A[ -~]+\Z")
        self.assertIn("\\x1b[2J", caught.exception.reason)

    def test_the_module_imports_no_engine_and_no_writer(self):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import tamheed_md.mdparse;"
                "print(sorted({'store', 'tamheed_server', 'tamheed_md.mdrender'} & set(sys.modules)))")
        done = subprocess.run([sys.executable, "-c", code, str(REPO)], capture_output=True, text=True, check=True)
        self.assertEqual(done.stdout.strip(), "[]")


class BuiltTest(FolderTest):
    def expected(self) -> dict[str, bytes]:
        """Cut the blocks out of the golden files with no help from the parser."""
        want = {}
        for table in FAMILIES:
            for path in (EXPORT / "data" / table).glob("*.md"):
                want[f"data/{table}/{path.name}#links"] = self.cut(path, "links")
            want[f"data/{table}.md#table"] = self.cut(EXPORT / "data" / f"{table}.md", "table")
        return want

    def cut(self, path: Path, name: str) -> bytes:
        text = path.read_bytes()
        after = text.split(f"<!-- tamheed:built name={name} -->\n".encode())
        self.assertEqual(len(after), 2, path.name)
        return after[1].split(f"<!-- tamheed:end-built name={name} -->\n".encode())[0]

    def test_the_golden_export(self):
        got, want = mdparse.built(EXPORT), self.expected()
        self.assertEqual(sorted(got), sorted(want))
        self.assertEqual(len(want), sum(len(SNAPSHOT[table]) + 1 for table in FAMILIES))
        self.assertTrue(got == want)

    def test_the_blocks_of_the_index(self):
        self.write("index.md", "# golden\n\nSome text.\n\n<!-- tamheed:built name=statistics -->\n\n| a |\n\n"
                               "<!-- tamheed:end-built name=statistics -->\n\n| a | table |\n\n"
                               "<!-- tamheed:built name=start-here -->\n<!-- tamheed:end-built name=start-here -->\n")
        got = mdparse.built(self.out)
        self.assertEqual(got["index.md#statistics"], b"\n| a |\n\n")
        self.assertEqual(got["index.md#start-here"], b"")
        self.assertEqual(len(got), len(self.expected()) + 2)
        self.reads_the_snapshot()

    def test_a_marker_line_inside_a_value_is_no_built_block(self):
        self.swap(NFR1, "The line above is part of the value.", f"{LINKS}\nx\n{END_LINKS}")
        self.assertTrue(mdparse.built(self.out) == self.expected())

    def test_windows_line_ends_give_the_same_blocks(self):
        self.every_file(lambda text: text.replace("\n", "\r\n"))
        self.assertTrue(mdparse.built(self.out) == self.expected())

    def test_an_absent_file_or_block_gives_no_key(self):
        text = self.read(SL1)
        self.write(SL1, text[:text.index(LINKS)])
        (self.out / "data/kpis.md").unlink()
        want = self.expected()
        del want["data/kpis.md#table"], want[f"{SL1}#links"]
        self.assertTrue(mdparse.built(self.out) == want)
        self.reads_the_snapshot()

    def test_the_refusals_of_a_family_table(self):
        file = "data/kpis.md"
        start, end = "<!-- tamheed:built name=table -->", "<!-- tamheed:end-built name=table -->"
        good = self.read(file)
        for change, line, word in (
                (lambda t: t.replace("# kpis", "# KPIs"), 1, "heading"),
                (lambda t: t.replace(start, LINKS), 3, "built"),
                (lambda t: t.replace(end, ""), 3, "built"),
                (lambda t: t.replace(end, END_LINKS), 3, "built"),
                (lambda t: t + f"{start}\n{end}\n", len(good.split("\n")), "built"),
                (lambda t: t.replace(start, f"text\n{start}"), 3, "part")):
            self.write(file, change(good))
            self.refuses(file, line, word, mdparse.built)
            self.reads_the_snapshot()  # parse reads no family table

    def test_the_refusals_of_the_index(self):
        self.write("index.md", "# x\n\n<!-- tamheed:built name=table -->\n<!-- tamheed:end-built name=table -->\n")
        self.refuses("index.md", 3, "built", mdparse.built)


class TolerantTest(FolderTest):
    def test_more_spaces_around_a_cell(self):
        def widen(text: str) -> str:
            lines = text.split("\n")
            end = next((n for n, line in enumerate(lines) if line == LONG), len(lines))
            wide = ["|  " + line[1:-1].replace("|", "   |  ") + "   |" if line.startswith("|") else line
                    for line in lines[:end]]
            return "\n".join(wide + lines[end:])
        self.every_file(widen)
        self.assertIn("|   id    |   FR-001    |", self.read(FR1))
        self.reads_the_snapshot()

    def test_no_space_around_a_cell(self):
        self.swap(FR1, "| id | FR-001 |", "|id|FR-001|")
        self.swap(FR1, "| rationale |  |", "|rationale||")
        self.reads_the_snapshot()

    def test_another_delimiter_row(self):
        for row in ("|---|:---:|", "| :- | -: |", "  | - | - |  ", "--- | ---", "|\t---\t|---"):
            self.every_file(lambda text: text.replace("| --- | --- |\n| id", f"{row}\n| id"))
            self.swap(FR1, "| --- | --- |\n| owner", f"{row}\n| owner")
            self.reads_the_snapshot()
            shutil.rmtree(self.out)
            shutil.copytree(EXPORT, self.out)
        self.swap(EDGES, "| --- | --- | --- |", "|---|:---:|--:|")
        self.reads_the_snapshot()

    def parts(self, text: str, gap: str) -> str:
        """Put `gap` in place of each empty line that is outside a block."""
        lines, inside = [], False
        for line in text.split("\n")[:-1]:
            inside = (inside or line.startswith(("<!-- tamheed:value", "<!-- tamheed:built"))) and not line.startswith(
                ("<!-- tamheed:end column", "<!-- tamheed:end field", "<!-- tamheed:end-built"))
            lines.append(line + "\n" if line or inside else gap)
        return "".join(lines)

    def test_more_or_fewer_empty_lines(self):
        for gap in ("\n\n\n", ""):
            for path in (EXPORT / "data").rglob("*.md"):
                file = path.relative_to(EXPORT).as_posix()
                if file != NFR1:  # its fenced value holds an end marker, which `parts` misreads
                    self.write(file, self.parts(path.read_bytes().decode("utf-8"), gap))
            self.reads_the_snapshot()
        self.assertIn("(fields) |\n| last_referenced | abc1234 |\n| custom field | value |", self.read(FR1))

    def test_empty_lines_at_the_end_or_no_last_newline(self):
        self.every_file(lambda text: text + "\n\n")
        self.reads_the_snapshot()
        self.every_file(lambda text: text.rstrip("\n"))
        self.reads_the_snapshot()

    def test_the_edges_in_another_order(self):
        lines = self.read(EDGES).split("\n")
        self.write(EDGES, "\n".join(lines[:4] + lines[-2:3:-1]) + "\n")
        self.reads_the_snapshot()

    def test_the_records_of_the_registry_in_another_order(self):
        marker = "<!-- tamheed:record table=entity_types -->"
        tables, section, blocks = self.read(REGISTRY).partition(LONG)
        head, *records = tables.split(marker)
        self.write(REGISTRY, head + "".join(marker + record for record in reversed(records)) + section + blocks)
        self.reads_the_snapshot()

    def test_files_that_the_format_does_not_name(self):
        for folder in (".obsidian", "data/.obsidian", "data/requirements/.obsidian", "data/other"):
            (self.out / folder).mkdir()
            self.write(f"{folder}/note.md", "no heading")
        self.write("data/requirements/note.txt", "x")
        self.write("data/other.md", "x")
        self.reads_the_snapshot()

    def test_windows_line_ends(self):
        self.every_file(lambda text: text.replace("\n", "\r\n"))
        self.reads_the_snapshot()

    def test_an_absent_file_gives_no_row(self):
        shutil.rmtree(self.out / "data")
        self.assertEqual(mdparse.parse(self.out), {table: [] for table in RULES["columns"]})

    def test_a_file_with_no_record_where_none_must_be(self):
        self.write(REGISTRY, "# Registry\n")
        self.assertEqual(mdparse.parse(self.out)["entity_types"], [])


class ValueTest(FolderTest):
    def test_a_link_inside_a_value_is_text(self):
        links = "[x](../requirements/NONE.md) [[wiki]] [y](nowhere)"
        self.swap(FR1, "See [the brief]", f"{links} See [the brief]")
        self.assertIn(links, self.value("requirements", 0, "statement"))

    def test_the_cell_decides_the_form_of_a_block(self):
        self.swap(FR3, "\nThis value comes after the open fence.", "\n```text\nx\n```")
        self.assertTrue(self.value("requirements", 2, "rationale") == "```text\nx\n```\nA viewer shows it as text.")

    def test_a_space_that_is_not_u0020_is_part_of_a_value(self):
        self.swap(FR1, "| Triage each email |", "| \u00a0Triage\u2003 |")
        self.assertTrue(self.value("requirements", 0, "title") == "\u00a0Triage\u2003")

    def test_a_line_break_that_only_splitlines_sees_does_not_end_a_line(self):
        self.swap(FR1, "\n- The label set is small.", "\n- The label\x0b set")
        self.refuses(FR1, 67, "form")  # a control character in a marked block, on one line
        self.swap(FR1, "The label\x0b set", "The label\x7f set")
        self.assertIn("The label\x7f set", self.value("requirements", 0, "custom_attributes"))

    def test_fields_that_are_written_as_plain_text(self):
        self.swap(SL1, "| custom_attributes |  |", "| custom_attributes | {} |")
        self.refuses(SL1, self.line_of(SL1, "| custom_attributes | {} |"), "form")

    def test_fields_that_are_written_as_a_long_text(self):
        self.swap(FR2, "[1, 2]", '{"a": "x|y"}')
        self.refuses(FR2, self.line_of(FR2, "<!-- tamheed:value column=custom_attributes -->"), "form")

    def test_an_object_in_another_column_is_text(self):
        self.swap(FR1, "| Triage each email |", "| {} |")
        self.assertEqual(self.value("requirements", 0, "title"), "{}")

    def test_the_fields_token_in_another_column(self):
        self.swap(FR1, "| Triage each email |", "| (fields) |")
        self.refuses(FR1, 9, "form")


class RefusalTest(FolderTest):
    """The refusals of FORMAT.md 5.6 that have no golden case."""

    def test_a_file_that_is_not_utf8(self):
        for file in (FR1, REGISTRY, EDGES, "reference/rules.json"):
            before = (self.out / file).read_bytes()
            (self.out / file).write_bytes(before + b"\xff")
            self.refuses(file, 1, "UTF-8")
            (self.out / file).write_bytes(before)

    def test_rules_that_are_not_json(self):
        self.write("reference/rules.json", '{\n"columns": }')
        self.refuses("reference/rules.json", 2, "form")

    def test_rules_that_are_nested_too_deep(self):
        deep = "[" * 50_000 + "]" * 50_000
        good = json.dumps(RULES)
        for text in ("[" * 2000 + "]" * 2000, deep, good[:-1] + f', "more": {deep}}}',
                     good[:-1] + ', "more": ' + "9" * 5000 + "}"):  # Python refuses so long an integer
            self.write("reference/rules.json", text)
            for call in (mdparse.parse, mdparse.built):
                self.refuses("reference/rules.json", 1, "form", call)

    def test_each_part_of_the_rules_in_another_shape(self):
        """Put a value of each JSON type in the place of each part that the reader uses."""
        places = [(), ("columns",), ("families",), ("references",), ("columns", "requirements"),
                  ("columns", "trace_edges"), ("columns", "requirements", 0), ("families", 0), ("references", 0),
                  ("families", 0, "table"), *(("columns", "requirements", 0, key) for key in ("name", "type", "pk")),
                  *(("references", 0, key) for key in ("table", "column", "target", "in_links"))]
        for place in places:
            for value in (None, 5, "a text", [], {}):
                rules = json.loads(json.dumps(RULES))
                part = rules
                for key in place[:-1]:
                    part = part[key]
                if place:
                    part[place[-1]] = value
                else:
                    rules = value
                self.write("reference/rules.json", json.dumps(rules))
                same_shape = value == [] and place in (("families",), ("references",)) or (
                    value == "a text" and place[-1:] in (("name",), ("column",)))
                for call in (mdparse.parse, mdparse.built):
                    with self.subTest(place=place, value=value, call=call.__name__):
                        if place == () and value == {}:  # an object that lacks the three keys
                            with self.assertRaises(KeyError):
                                call(self.out)
                        elif same_shape:
                            self.gives_rows_or_malformed(call)
                        else:
                            self.refuses("reference/rules.json", 1, "form", call)

    def gives_rows_or_malformed(self, call: Callable) -> None:
        """No other exception leaves the call. A test that raises one reads as an error."""
        try:
            self.assertIsInstance(call(self.out), dict)
        except mdparse.Malformed:
            pass

    def test_an_absent_key_inside_the_rules(self):
        for place in (("columns", "requirements", 0, "name"), ("columns", "requirements", 0, "type"),
                      ("columns", "packages", 0, "pk"), ("families", 0, "table"), ("references", 0, "table"),
                      ("references", 0, "column"), ("references", 0, "target"), ("references", 0, "in_links"),
                      # a table that the reader needs, and a column that each entity needs
                      *(("columns", name) for name in ("packages", "entity_types", "omissions", "trace_edges",
                                                       "requirements")),
                      ("columns", "requirements", 0), ("columns", "omissions", 0), ("columns", "trace_edges", 0)):
            rules = json.loads(json.dumps(RULES))
            part = rules
            for key in place[:-1]:
                part = part[key]
            del part[place[-1]]
            with self.subTest(place):
                self.refuses_the_rules(rules)

    def refuses_the_rules(self, rules: dict) -> None:
        self.write("reference/rules.json", json.dumps(rules))
        for call in (mdparse.parse, mdparse.built):
            self.refuses("reference/rules.json", 1, "form", call)

    def test_a_table_name_that_can_leave_the_folder(self):
        first_family, *families = RULES["families"]
        first_reference, *references = RULES["references"]
        for name in ("../x", "..", ".", "/etc", "C:/x", "C:\\x", "C:", "a/b", "a\\b", "Requirements", "a.b", "a1",
                     "", "a b", "requirements\n", "\u0430", None, 5, True, ["requirements"], {"a": 1}):
            with self.subTest(ascii(name)):
                self.refuses_the_rules({**RULES, "families": [*families, {**first_family, "table": name}]})
                for key in ("table", "target"):
                    self.refuses_the_rules({**RULES, "references": [*references, {**first_reference, key: name}]})
                if isinstance(name, str):  # a key of a JSON object is always text
                    self.refuses_the_rules({**RULES, "columns": {**RULES["columns"], name: []}})

    def test_rules_that_name_one_thing_two_times(self):
        self.refuses_the_rules({**RULES, "families": [*RULES["families"], RULES["families"][0]]})
        columns = RULES["columns"]["slices"]
        self.refuses_the_rules({**RULES, "columns": {**RULES["columns"], "slices": [*columns, columns[1]]}})

    def test_a_reference_that_switches_off_a_check(self):
        def reference(table: str, column: str) -> dict:
            return {"table": table, "column": column, "target": "requirements", "in_links": True}

        for table, column in (("requirements", "id"), ("packages", "name"), ("packages", "title"),
                              ("omissions", "entity_type"), ("trace_edges", "relation"), ("no_such_table", "x")):
            with self.subTest(table=table, column=column):
                self.refuses_the_rules({**RULES, "references": [*RULES["references"], reference(table, column)]})
        # The reader uses `id` as the key of an entity, also when the rules do not say so.
        columns = [{**column, "pk": False} for column in RULES["columns"]["requirements"]]
        self.refuses_the_rules({**RULES, "columns": {**RULES["columns"], "requirements": columns},
                                "references": [*RULES["references"], reference("requirements", "id")]})

    def test_a_family_outside_the_folder_is_not_read(self):
        outside = self.out.parent / "outside"
        shutil.copytree(EXPORT / "data" / "requirements", outside)
        shutil.copyfile(EXPORT / "data" / "requirements.md", self.out.parent / "outside.md")
        self.assertTrue((self.out / "data" / "../../outside").is_dir())
        family = {**RULES["families"][0], "table": "../../outside"}
        columns = {**RULES["columns"], "../../outside": RULES["columns"]["requirements"]}
        with self.record() as opened:
            self.refuses_the_rules({**RULES, "families": [family], "columns": columns})
        self.assertEqual(set(opened), {self.out / "reference/rules.json"})

    def test_rules_that_are_absent_or_lack_a_key(self):
        for key in ("columns", "families", "references"):
            self.write("reference/rules.json", json.dumps({name: RULES[name] for name in RULES if name != key}))
            for call in (mdparse.parse, mdparse.built):
                with self.assertRaises(KeyError, msg=key):
                    call(self.out)
        (self.out / "reference/rules.json").unlink()
        for call in (mdparse.parse, mdparse.built):
            with self.assertRaises(FileNotFoundError):
                call(self.out)

    def test_a_line_of_spaces_is_not_empty(self):
        self.swap(FR1, "### statement of FR-001\n\n", "### statement of FR-001\n  \n")
        self.refuses(FR1, 50, "part")  # the heading has no marker after it

    def test_an_empty_file(self):
        self.write(FR1, "")
        self.refuses(FR1, 1, "heading")

    def test_a_block_of_another_table(self):
        block = ("### objective of FR-002\n\n<!-- tamheed:value column=objective -->\na\nb\n"
                 "<!-- tamheed:end column=objective -->\n")
        self.write(FR2, self.read(FR2) + "\n" + block)
        self.refuses(FR2, self.line_of(FR2, "<!-- tamheed:value column=objective -->"), "block")

    def test_a_record_of_another_table_in_the_registry(self):
        marker = "<!-- tamheed:record table=omissions -->"
        self.swap(REGISTRY, "<!-- tamheed:record table=entity_types -->", marker)
        self.refuses(REGISTRY, 3, "table")

    def test_two_records_with_one_primary_key(self):
        self.swap(REGISTRY, "| type_id | decision |", "| type_id | acceptance-criterion |")
        self.refuses(REGISTRY, 13, "key")

    def test_a_primary_key_that_is_null(self):
        self.swap(OMISSIONS, "| entity_type | lesson |", "| entity_type |  |")
        self.refuses(OMISSIONS, 14, "key")

    def test_a_primary_key_that_the_codec_refuses(self):
        self.swap(OMISSIONS, "| entity_type | lesson |", "| entity_type | les`son |")
        self.refuses(OMISSIONS, 14, "form")

    def test_an_id_that_is_null_or_has_no_file_name(self):
        self.swap(FR1, "| id | FR-001 |", "| id |  |")
        self.refuses(FR1, 7, "name")
        self.write(FR1, (EXPORT / FR1).read_text(encoding="utf-8"))
        self.swap(FR10, "<!-- tamheed:value column=id -->\nFR-10|x", '<!-- tamheed:value column=id -->\n```json\n"FR-\\ud800"\n```')
        self.swap(FR10, "[FR-10 x\u2026]", "[(fenced)]")
        self.refuses(FR10, 7, "name")

    def test_an_id_in_a_block_that_the_codec_refuses(self):
        self.swap(FR10, "\nFR-10|x\n", "\nFR-10\n")
        self.refuses(FR10, 37, "form")

    def test_a_carriage_return_that_no_newline_follows(self):
        for file, old, new, line in (
                (FR1, "| title | Triage", "| title | Tri\rage", 9),
                (FR1, "## Scope\n", "#\r# Scope\n", 53),  # inside a marked block that starts at line 52
                (FR1, "- `derives_from`", "\r- `derives_from`", 41),
                (REGISTRY, "# Registry\n", "# Registry\r\r\n", 1),
                (EDGES, "| implements |\n", "| implements |\n\r", 10),
                ("reference/rules.json", '"columns"', '\r"columns"', 2)):
            with self.subTest(file=file, line=line):
                good = self.read(file)
                self.swap(file, old, new)
                self.refuses(file, line, "line")
                self.write(file, self.read(file).replace("\n", "\r\n"))  # the other line ends do not hide it
                self.refuses(file, line, "line")
                self.write(file, good)
        self.write("index.md", "# x\ra\n")
        self.refuses("index.md", 1, "line", mdparse.built)
        self.write("index.md", "# x\n")
        self.swap("data/kpis.md", "| id |", "| id\r |")
        self.refuses("data/kpis.md", 7, "line", mdparse.built)

    def test_the_heading_of_each_fixed_file(self):
        for file, heading in ((PACKAGE, "# Package\n"), (REGISTRY, "# Registry\n"), (OMISSIONS, "# Omissions\n")):
            for wrong in ("# Other\n", heading.lower(), " " + heading, "\n" + heading):
                good = self.read(file)
                self.swap(file, heading, wrong)
                self.refuses(file, 1, "heading")
                self.write(file, good)

    def test_text_in_place_of_a_record_with_more_lines_after_it(self):
        for file, heading in ((PACKAGE, "# Package"), (REGISTRY, "# Registry"), (FR1, "# FR-001")):
            good = self.read(file)
            self.write(file, f"{heading}\n\ntext\n\nmore text\nand more\n")
            self.refuses(file, 3, "record")
            self.write(file, good)

    def test_a_whole_built_block_of_another_name(self):
        block = "<!-- tamheed:built name=table -->\n\nx\n\n<!-- tamheed:end-built name=table -->\n"
        self.swap(FR1, LINKS, block + "\n" + LINKS)
        self.refuses(FR1, 37, "built")
        self.swap(FR1, block, "")
        self.reads_the_snapshot()

    def test_no_record(self):
        for text, line, word in (("# Package\n", 1, "record"), ("# Package\n\ntext\n", 3, "record")):
            self.write(PACKAGE, text)
            self.refuses(PACKAGE, line, word)

    def test_a_line_before_the_record(self):
        self.swap(PACKAGE, "# Package\n", "# Package\n\ntext\n")
        self.refuses(PACKAGE, 3, "part")
        shutil.copyfile(EXPORT / PACKAGE, self.out / PACKAGE)
        self.swap(REGISTRY, "# Registry\n", "# Registry\n\ntext\n")
        self.refuses(REGISTRY, 3, "part")

    def test_two_records_where_one_must_be(self):
        for file in (PACKAGE, FR1):
            text = self.read(file)
            marker = text.split("\n")[2]
            self.write(file, text + text.split("\n", 1)[1])
            self.refuses(file, self.line_of(file, marker, 2), "record")
            self.write(file, text)

    def test_the_column_table(self):
        good = self.read(SL1)
        for old, new, line, word in (
                ("| column | value |", "| name | value |", 5, "column"),
                ("| --- | --- |", "| --- |", 6, "column"),
                ("| --- | --- |\n", "", 6, "column"),
                ("| --- | --- |", "| --- | -x- |", 6, "column"),
                ("| title | Intake |", "| title | In|take |", 8, "column"),
                ("| title | Intake |", "| title | Intake", 8, "column"),
                ("| last_referenced |  |\n", "", 17, "column"),
                ("| last_referenced |  |\n", "| last_referenced |  |\n| more |  |\n", 19, "column")):
            self.write(SL1, good)
            self.swap(SL1, old, new)
            self.refuses(SL1, line, word)
        for text, line in (("\n".join(good.split("\n")[:3]), 3), ("\n".join(good.split("\n")[:5]), 5),
                           ("\n".join(good.split("\n")[:6]), 6)):
            self.write(SL1, text)  # the file stops: the last line is the place
            self.refuses(SL1, line, "column")

    def test_the_lowest_line_wins(self):
        self.swap(FR1, "| mvp | 1 |", "| mvp | +1 |")
        self.swap(FR1, "| kind | functional |", "| kind | func`tional |")
        self.swap(FR1, "### statement of FR-001", "text")
        self.refuses(FR1, 8, "form")

    def test_a_missing_block_wins_over_the_blocks_after_it(self):
        text = self.read(FR2)
        start = text.index("### rationale of FR-002")
        self.write(FR2, text[:start] + text[text.index("### source_span of FR-002"):].replace("a hard", "x"))
        self.refuses(FR2, 11, "block")

    def test_the_field_table(self):
        good = self.read(FR1)
        for old, new, line, word in (
                ('| owner | "ops" |', '| owner | ops |', 27, "form"),
                ('| owner | "ops" |', '| ow`ner | "ops" |', 25, "field"),
                ('| owner | "ops" |', '|  | "ops" |', 25, "field"),
                ('| owner | "ops" |', '| owner |', 27, "column"),
                ('| owner | "ops" |', '| owner | ' + "1" * 119 + " |", 0, ""),
                ("| --- | --- |\n| owner", "| x | --- |\n| owner", 26, "column"),
                ("| custom field | value |", "| custom | value |", 22, "field")):
            self.write(FR1, good)
            self.swap(FR1, old, new)
            if line:
                self.refuses(FR1, line, word)
            else:
                mdparse.parse(self.out)

    def test_a_field_that_breaks_a_bound_of_the_object(self):
        block = '```json\n[\n  ' + "9" * 1001 + "\n]\n```"
        text = self.read(FR1)
        start = text.index("```json")
        self.write(FR1, text[:start] + block + text[text.index("\n<!-- tamheed:end field=history"):])
        self.refuses(FR1, 25, "field")

    def test_the_links_block(self):
        good = self.read(SL1)
        links = good[good.index(LINKS):]
        for text, word in ((good.replace(END_LINKS, ""), "built"),
                           (good.replace(LINKS, "<!-- tamheed:built name=table -->"), "built")):
            self.write(SL1, text)
            self.refuses(SL1, 20, word)
        self.write(SL1, good)
        self.write(PACKAGE, self.read(PACKAGE) + "\n" + links)
        self.refuses(PACKAGE, 28, "built")

    def test_a_links_block_with_no_end_does_not_take_the_next_block(self):
        self.write(FR1, self.read(FR1).replace(END_LINKS + "\n", "") + END_LINKS + "\n")
        self.refuses(FR1, 37, "built")

    def test_blocks_and_labels(self):
        good = self.read(FR2)
        marker, end = "<!-- tamheed:value column=title -->", "<!-- tamheed:end column=title -->"
        for old, new, line, word in (
                ("### title of FR-002\n", "### title of FR-002\n\n### title of FR-002\n", 36, "part"),
                (end, "", 38, "end"),
                (marker, marker + "\n" + marker, 38, "end"),
                (end, "x\n<!-- tamheed:record table=requirements -->\n" + end, 38, "form"),
                (end, end + "\n" + end, 41, "part"),
                ("### title of FR-002\n\n" + marker,
                 "### field a%zz of FR-002\n\n<!-- tamheed:value field=a%zz -->", 9, "block")):
            self.write(FR2, good)
            self.swap(FR2, old, new)
            self.refuses(FR2, line, word)
        self.write(FR2, good + "### field a%zz of FR-002\n<!-- tamheed:value field=a%zz -->\n")
        self.refuses(FR2, 62, "block")
        self.write(FR2, good + "### title of FR-002\n")
        self.refuses(FR2, 61, "part")

    def test_a_block_with_no_line(self):
        self.swap(FR2, "[1, 2]\n", "")
        self.refuses(FR2, 58, "form")

    def test_fences(self):
        good = self.read(FR3)
        for old, new, word in (
                ("````text", "```text", "end"),       # the body closes the fence too soon
                ("````text", "````python", "form"),
                ("````\n<!-- tamheed:end", "<!-- tamheed:end", "form"),
                ("````\n<!-- tamheed:end column=statement -->", "````", "end")):
            self.write(FR3, good)
            self.swap(FR3, old, new)
            self.refuses(FR3, 37, word)
        self.write(FR3, good[:good.index("\n<!-- tamheed:end column=statement -->")])
        self.refuses(FR3, 11, "block")  # the file stops at the fence: the block of row 11 is absent too

    def test_links(self):
        good = self.read(AC1)
        old = "[FR-001](../requirements/FR-001.md)"
        for new in ("[FR-001](requirements/FR-001.md)", "[FR-001](../requirements/FR-001.md) ,", "(long)", "x",
                    "[FR-001](../requirements/FR-001)", "[FR-001 ](../requirements/FR-001.md)", '""',
                    "[FR-1/x](../requirements/FR-1%252fx.md)", "[x](../requirements/FR-1%25FF.md)",
                    "[FR-1\u00e9](../requirements/FR-1\u00e9.md)"):
            self.write(AC1, good)
            self.swap(AC1, old, new)
            self.refuses(AC1, 10, "link")

    def test_a_left_out_reference(self):
        self.assertEqual(self.value("progress_entries", 2, "subject_id"), "RPT-001")
        for cell, value in (("RPT-1%2Fx (left out)", "RPT-1/x"), ("  RPT-1%7Cx (left out)  ", "RPT-1|x"),
                            ("FR-9 (left out)", "FR-9")):
            self.write(PE3, (EXPORT / PE3).read_text(encoding="utf-8"))
            self.swap(PE3, "RPT-001 (left out)", cell)
            self.assertEqual(self.value("progress_entries", 2, "subject_id"), value)

    def test_the_refusals_of_a_left_out_reference(self):
        for cell in ("RPT-1/x (left out)", "RPT-1%2fx (left out)", "RPT-1%FF (left out)", "RPT-1. (left out)",
                     "RPT-1\u00e9 (left out)", "RPT-1  (left out)", "RPT-1(left out)", "RPT-1 (Left out)", "RPT-1",
                     "(left out)", "RPT-1 (left out) x", "[RPT-1](../standup_reports/RPT-1.md) (left out)",
                     # an entity of the folder, in the file itself, another family and an encoded name
                     "PE-003 (left out)", "SL-001 (left out)", "FR-9%2Fx (left out)", "FR-10%7Cx (left out)"):
            self.write(PE3, (EXPORT / PE3).read_text(encoding="utf-8"))
            self.swap(PE3, "RPT-001 (left out)", cell)
            self.refuses(PE3, 10, "link")

    def test_the_left_out_form_needs_a_reference_to_the_entity_index(self):
        # Each reference column of one table: the target alone decides.
        targets = {item["column"]: item["target"] for item in RULES["references"]
                   if item["table"] == "acceptance_criteria"}
        self.assertEqual(sorted(set(targets.values()) - {"entity_index"}),
                         ["acceptance_criteria", "requirements", "slices"])
        good = (EXPORT / AC1).read_text(encoding="utf-8").split("\n")
        for column, target in targets.items():
            line = next(n for n, text in enumerate(good, 1) if text.startswith(f"| {column} |"))
            self.write(AC1, "\n".join(good[:line - 1] + [f"| {column} | RPT-001 (left out) |"] + good[line:]))
            if target == "entity_index":
                self.assertEqual(self.value("acceptance_criteria", 0, column), "RPT-001")
            else:
                self.refuses(AC1, line, "link")

    def test_an_edge_end_and_a_plain_column_have_no_left_out_form(self):
        self.swap(EDGES, "[AC-001](acceptance_criteria/AC-001.md)", "RPT-001 (left out)")
        self.refuses(EDGES, 5, "link")
        shutil.copyfile(EXPORT / EDGES, self.out / EDGES)
        self.swap(SL1, "| Intake |", "| RPT-001 (left out) |")
        self.assertEqual(self.value("slices", 0, "title"), "RPT-001 (left out)")

    def test_a_reference_to_the_entity_index_names_a_family(self):
        old = "[DEC-001](../decisions/DEC-001.md)"
        self.write(NFR1, self.read(NFR1).replace(old, "[FR-001](../requirements/FR-001.md)"))
        self.assertEqual(self.value("requirements", 6, "disposition_reason_ref"), "FR-001")
        self.write(NFR1, self.read(NFR1).replace("../requirements", "../entity_types"))
        self.refuses(NFR1, 17, "link")

    def test_a_link_to_a_file_that_is_absent_is_not_checked(self):
        self.write(AC1, self.read(AC1).replace("FR-001", "FR-999"))
        self.assertEqual(self.value("acceptance_criteria", 0, "requirement_id"), "FR-999")

    def test_the_edge_table(self):
        good = self.read(EDGES)
        for old, new, line, word in (
                ("| from_id | to_id |", "| to_id | from_id |", 3, "column"),
                (" | verifies |", " |", 5, "column"),
                ("| verifies |", "| (long) |", 5, "form"),
                ("| verifies |", "|  |", 5, "form"),
                ("(requirements/FR-001.md) | verifies", "(omissions/FR-001.md) | verifies", 5, "link"),
                ("(requirements/FR-001.md) | verifies", "(../requirements/FR-001.md) | verifies", 5, "link"),
                ("| implements |\n", "| implements |\n\ntext\n", 11, "part")):
            self.write(EDGES, good)
            self.swap(EDGES, old, new)
            self.refuses(EDGES, line, word)
        self.write(EDGES, "# Trace edges\n")
        self.refuses(EDGES, 1, "column")
        self.write(EDGES, "# Edges\n")
        self.refuses(EDGES, 1, "heading")


class LinkCellTest(FolderTest):
    """The cell of a value with a block (FORMAT.md, section 5.2)."""

    def test_the_words_of_a_preview_are_not_compared(self):
        old = "[This value ends with a newline.\u2026]"
        for shown in ("\u2026", "other words\u2026", "a](b\u2026", "(fenced)\u2026", "[x](y)\u2026"):
            self.write(FR2, (EXPORT / FR2).read_text(encoding="utf-8"))
            self.swap(FR2, old, f"[{shown}]")
            self.reads_the_snapshot()

    def test_a_cell_that_is_no_link_form(self):
        good = self.read(FR1)
        title, owner = "| title | Triage each email |", '| owner | "ops" |'
        for cell in ("(long)", "(fenced)", "[x)", "[x\u2026]", "[]()", "[(fields)](FR-001.md)", "[(long)](FR-001.md)",
                     "[x\u2026](FR-001.md#title%20of%20FR-001) x", "[x...](FR-001.md#title%20of%20FR-001)"):
            for old, line in ((title, 9), (owner, 27)):
                with self.subTest(cell=ascii(cell), line=line):
                    self.write(FR1, good)
                    self.swap(FR1, old, f"{old[:9].rstrip()} {cell} |")
                    self.refuses(FR1, line, "form")

    def test_the_target_is_the_heading_of_the_block_in_the_same_file(self):
        good = self.read(FR1)
        for old, line in (("FR-001.md#statement%20of%20FR-001", 10), ("FR-001.md#field%20review%2520notes%20of%20FR-001", 34),
                          ("FR-001.md#field%20history%20of%20FR-001", 35)):
            anchor_only = old.partition("#")[2]
            for new in ("", "#" + anchor_only, "FR-001.md", old + " ", " " + old, old.lower(), f"./{old}",
                        f"../requirements/{old}", f"requirements/{old}", old.replace("%20", " "), old.replace("%20", "-"),
                        old.replace("FR-001.md", "FR-001"), old + "2", "<" + old + ">"):
                with self.subTest(old=old, new=new):
                    self.write(FR1, good)
                    self.swap(FR1, f"({old})", f"({new})")
                    self.refuses(FR1, line, "link")

    def test_the_name_of_a_file_and_of_a_record_is_encoded_two_times(self):
        self.swap(FR10, "(FR-10%257Cx.md#", "(FR-10%7Cx.md#")
        self.refuses(FR10, 7, "link")
        self.write(FR10, (EXPORT / FR10).read_text(encoding="utf-8"))
        self.swap(FR10, "of%20FR-10%257Cx)", "of%20FR-10%7Cx)")
        self.refuses(FR10, 7, "link")

    def test_a_link_cell_in_a_column_of_integers(self):
        self.swap(FR3, "| mvp | 0 |", f"| mvp | {link_cell(FR3, 'column', 'mvp', 'FR-003')} |")
        marker = "### rationale of FR-003\n"
        block = "### mvp of FR-003\n\n<!-- tamheed:value column=mvp -->\n007\n<!-- tamheed:end column=mvp -->\n"
        self.write(FR3, self.read(FR3) + "\n" + block)
        self.assertIn(marker, self.read(FR3))
        self.assertEqual(self.value("requirements", 2, "mvp"), "007")

    def test_a_reference_column_has_no_link_form(self):
        self.swap(AC1, "[FR-001](../requirements/FR-001.md)", link_cell(AC1, "column", "requirement_id", "AC-001"))
        self.refuses(AC1, 10, "link")

    def test_a_file_whose_name_the_format_does_not_write(self):
        file = "data/requirements/FR 2.md"
        self.write(file, self.read(FR2).replace("FR-002", "FR 2"))
        self.refuses(file, 7, "name")

    def test_the_id_of_an_entity_in_a_block_with_another_value(self):
        self.swap(FR10, "\nFR-10|x\n", "\nFR-11|x\n")
        self.refuses(FR10, 7, "name")


class LongTextsTest(FolderTest):
    """The line `## Long texts` and the heading of each block (FORMAT.md, sections 5 and 5.3)."""

    def test_the_line_in_a_wrong_place(self):
        good = self.read(FR1)
        for text, line, word in (
                (good.replace(LONG + "\n\n", "") + "\n" + LONG + "\n", 50, "heading"),  # after each block
                (good + "\n" + LONG + "\n", 91, "heading"),
                (good.replace(LONG, LONG + "\n" + LONG), 49, "heading"),
                (good.replace(LONG, LONG.lower()), 48, "part"),
                (good.replace(LONG, LONG + " "), 48, "part"),
                # the links block comes before the line, and the line is not lost
                (good.replace(LONG + "\n\n", "").replace(LINKS, LONG + "\n\n" + LINKS), 39, "order")):
            with self.subTest(line=line, word=word):
                self.write(FR1, text)
                self.refuses(FR1, line, word)

    def test_the_line_with_no_block_after_it(self):
        for file in (SL1, REGISTRY, OMISSIONS, PACKAGE):
            good = self.read(file)
            text = good.partition("\n" + LONG)[0]
            value = "1" if file == REGISTRY else ""  # the cell of a field is never empty
            self.write(file, "\n".join(line.split("[")[0] + value + " |" if "](" in line and line[0] == "|" else line
                                       for line in text.split("\n")))
            mdparse.parse(self.out)  # a record with no block needs no such line
            self.write(file, self.read(file) + "\n" + LONG + "\n")
            self.refuses(file, self.line_of(file, LONG), "heading")
            self.write(file, good)

    def test_the_line_inside_a_value_is_text(self):
        self.swap(FR1, "\n- The label set is small.", "\n" + LONG)
        self.assertIn(LONG, self.value("requirements", 0, "custom_attributes"))

    def test_the_heading_of_a_block(self):
        good, heading = self.read(FR1), "### statement of FR-001"
        for new in ("# statement of FR-001", "#### statement of FR-001", heading + " ", heading.upper(),
                    "### statement of FR-002", "### statement", "### field statement of FR-001", "**field: statement**"):
            with self.subTest(new):
                self.write(FR1, good)
                self.swap(FR1, heading, new)
                self.refuses(FR1, 52, "label")
        self.swap(FR1, new, "The statement")  # a line that is no heading belongs to no part
        self.refuses(FR1, 50, "part")

    def test_the_first_fault_of_the_list_wins_on_the_marker_line(self):
        start = self.read(FR1).partition(LONG)[0]
        block = "<!-- tamheed:value column=rationale -->\nx\n<!-- tamheed:end column=rationale -->\n"
        for head, line, word in (("", 1, "label"), ("### x of FR-001\n", 2, "label"),
                                 ("### rationale of FR-001\n", 2, "heading"),
                                 (LONG + "\n### rationale of FR-001\n", 3, "block")):
            text = start.replace(self.cell(start, 10), "| statement |  |").replace(
                self.cell(start, 34), "| x | 1 |").replace(self.cell(start, 35), "| y | 1 |")
            self.write(FR1, text + head + block)
            self.refuses(FR1, 47 + line, word)

    def cell(self, text: str, line: int) -> str:
        return text.split("\n")[line - 1]


class ManyRecordsTest(FolderTest):
    """The files that hold more than one record (FORMAT.md, section 5)."""

    KPI, LESSON = "column=reason record=kpi", "column=reason record=lesson"

    def omission(self, name: str) -> str:
        cell = link_cell(OMISSIONS, "column", "reason", name)
        return (f"<!-- tamheed:record table=omissions -->\n\n| column | value |\n| --- | --- |\n"
                f"| entity_type | {name} |\n| reason | {cell} |\n\n")

    def block(self, name: str, text: str = "a\nb") -> str:
        return (f"### reason of {name}\n\n<!-- tamheed:value column=reason record={name} -->\n{text}\n"
                f"<!-- tamheed:end column=reason record={name} -->\n\n")

    def test_the_records_and_their_blocks_in_another_order(self):
        head = "# Omissions\n\n"
        self.write(OMISSIONS, head + self.omission("b") + self.omission("a") + LONG + "\n\n"
                   + self.block("b", "b\nb") + self.block("a", "a\na"))
        self.assertEqual(mdparse.parse(self.out)["omissions"],
                         [{"entity_type": "a", "reason": "a\na"}, {"entity_type": "b", "reason": "b\nb"}])
        self.assertEqual([block.heading for block in mdparse.blocks(self.out)][-2:], ["reason of b", "reason of a"])
        self.write(OMISSIONS, head + self.omission("b") + self.omission("a") + LONG + "\n\n"
                   + self.block("a") + self.block("b"))
        self.refuses(OMISSIONS, self.line_of(OMISSIONS, "<!-- tamheed:value column=reason record=a -->"), "order")

    def test_a_record_after_the_blocks_of_another(self):
        self.write(OMISSIONS, "# Omissions\n\n" + self.omission("a") + LONG + "\n\n" + self.block("a")
                   + self.omission("b") + self.block("b"))
        self.refuses(OMISSIONS, self.line_of(OMISSIONS, "<!-- tamheed:record table=omissions -->", 2), "record")

    def test_a_line_between_two_records(self):
        self.swap(OMISSIONS, "\n\n<!-- tamheed:record table=omissions -->\n\n| column | value |\n| --- | --- |\n| entity_type | lesson",
                  "\n\ntext\n<!-- tamheed:record table=omissions -->\n\n| column | value |\n| --- | --- |\n| entity_type | lesson")
        self.refuses(OMISSIONS, 10, "part")

    def test_a_marker_that_names_no_record(self):
        good = self.read(OMISSIONS)
        for name in ("column=reason", "column=reason record=", "column=reason record=KPI", "column=reason record=a%zz"):
            self.write(OMISSIONS, good.replace(self.KPI, name))
            self.refuses(OMISSIONS, 21, "record")

    def test_the_other_refusals_of_a_block(self):
        good = self.read(OMISSIONS)
        for old, new, line, word in (
                ("### reason of kpi", "### reason of lesson", 21, "label"),
                ("### reason of kpi\n", "", 20, "label"),
                (f"end {self.KPI}", "end column=reason", 21, "end"),
                (f"{self.LESSON} -->\nThe", f"{self.KPI} -->\nThe", 15, "block"),
                (LONG + "\n\n", "", 19, "heading"),
                ("omissions.md#reason%20of%20kpi", "omissions.md#reason%20of%20lesson", 8, "link")):
            with self.subTest(word=word, line=line):
                self.write(OMISSIONS, good)
                self.swap(OMISSIONS, old, new)
                self.refuses(OMISSIONS, line, word)

    def test_a_marker_of_a_file_with_one_record_names_no_record(self):
        for file, name, line in ((PACKAGE, "column=mvp_definition", 13), (FR10, "column=id", 7)):
            self.write(file, self.read(file).replace(name, name + " record=golden"))
            self.refuses(file, line, "block")
            shutil.copyfile(EXPORT / file, self.out / file)

    def keyed(self, link_name: str, value: str) -> str:
        """Give an omission whose key is in a block of its own."""
        name, key = link_name, link_cell(OMISSIONS, "column", "entity_type", link_name)
        file_form = name.replace("|", "%7C")
        reason = link_cell(OMISSIONS, "column", "reason", name)
        return (f"# Omissions\n\n<!-- tamheed:record table=omissions -->\n\n| column | value |\n| --- | --- |\n"
                f"| entity_type | {key} |\n| reason | {reason} |\n\n{LONG}\n\n"
                f"### entity_type of {file_form}\n\n<!-- tamheed:value column=entity_type record={file_form} -->\n{value}\n"
                f"<!-- tamheed:end column=entity_type record={file_form} -->\n\n" + self.block(file_form))

    def test_a_primary_key_in_a_block(self):
        self.write(OMISSIONS, self.keyed("a|b", "a|b"))
        self.assertEqual(mdparse.parse(self.out)["omissions"], [{"entity_type": "a|b", "reason": "a\nb"}])
        self.write(OMISSIONS, self.keyed("a|b", "a|c"))
        self.refuses(OMISSIONS, 7, "link")  # the heading is not the one of the value
        self.write(OMISSIONS, self.keyed("a|b", "a|b").replace("entity_type%20of%20a%257Cb", "entity_type%20of%20a%7Cb"))
        self.refuses(OMISSIONS, 7, "link")

    def test_the_name_of_the_package_in_a_block(self):
        text = self.read(PACKAGE).replace("| name | golden |", f"| name | {link_cell(PACKAGE, 'column', 'name', 'a|b')} |")
        text = text.replace("of%20golden", "of%20a%257Cb").replace("of golden", "of a%7Cb").replace(
            LONG + "\n", LONG + "\n\n### name of a%7Cb\n\n<!-- tamheed:value column=name -->\na|b\n<!-- tamheed:end column=name -->\n")
        self.write(PACKAGE, text)
        self.assertEqual(self.value("packages", 0, "name"), "a|b")


class BlocksTest(FolderTest):
    def test_the_golden_export(self):
        got = mdparse.blocks(EXPORT)
        # A stored text can hold a `### ` line. The heading of a block has the opening marker two lines below.
        want = [(path.relative_to(EXPORT).as_posix(), heading) for table in [*FAMILIES, "."]
                for path in ([EXPORT / file for file in (PACKAGE, REGISTRY, OMISSIONS)] if table == "."
                             else sorted((EXPORT / "data" / table).glob("*.md")))
                for heading in re.findall("^### (.*)\n\n<!-- tamheed:value ", path.read_text(encoding="utf-8"), re.M)]
        self.assertGreater(len(want), 15)
        self.assertEqual([(block.file, block.heading) for block in got], want)
        for block in got:
            line = (EXPORT / block.file).read_text(encoding="utf-8").split("\n")[block.line - 1]
            shown = block.shown if block.form == "fenced" else block.shown + "\u2026"
            self.assertIn(f"| [{shown}]({link_target(block.file.rsplit('/', 1)[-1])}#{anchor(block.heading)}) |", line)

    def test_the_parts_of_a_block(self):
        got = [block for block in mdparse.blocks(EXPORT) if block.file in (FR2, NFR1, OMISSIONS)]
        self.assertIn(Block(FR2, 11, "rationale of FR-002", "marked", "This value ends with a newline.",
                            "This value ends with a newline.\n"), got)
        self.assertIn(Block(NFR1, 9, "title of NFR-1", "fenced", "(fenced)", '```json\n"p95\\runder 200 ms"\n```'), got)
        self.assertEqual([block.line for block in got if block.file == OMISSIONS], [8, 15])

    def test_one_ellipsis_leaves_the_preview(self):
        self.swap(FR2, "ends with a newline.\u2026]", "ends\u2026\u2026]")
        self.assertIn("This value ends\u2026", [block.shown for block in mdparse.blocks(self.out)])

    def test_the_refusals_are_those_of_parse(self):
        for case in CASES:
            with self.subTest(case["file"]):
                before = (self.out / case["as"]).read_bytes()
                shutil.copyfile(GOLDEN / "malformed" / case["file"], self.out / case["as"])
                self.refuses(case["as"], case["line"], case["reason"], mdparse.blocks)
                (self.out / case["as"]).write_bytes(before)


class PlaceTest(FolderTest):
    """No link below the folder is followed (FORMAT.md, section 12)."""

    def link_folder(self, target: Path, link: Path) -> None:
        try:
            os.symlink(target, link, target_is_directory=True)
        except OSError:  # Windows with no right to make a symbolic link: a junction needs none
            import _winapi
            _winapi.CreateJunction(str(target), str(link))

    def link_file(self, target: Path, link: Path) -> None:
        try:
            os.symlink(target, link)
        except OSError:
            self.skipTest("this system gives no right to make a link to a file")

    def move_out(self, name: str) -> Path:
        """Move a file or a folder of the export to a place outside. Give that place."""
        outside = self.out.parent / "outside"
        shutil.move(self.out / name, outside)
        return outside

    def refuses_the_place(self, name: str, calls: tuple = (mdparse.parse, mdparse.built)) -> None:
        home = os.path.realpath(self.out)
        for call in calls:
            with self.record() as opened:
                self.refuses(name, 1, "place", call)
            for path in opened:
                self.assertEqual(os.path.commonpath([home, os.path.realpath(path)]), home, path.name)

    def test_a_folder_that_leads_outside(self):
        for link in ("data/requirements", "data/kpis", "data", "reference"):
            with self.subTest(link):
                if not (self.out / link).exists():  # a family with no entity has no folder
                    (self.out / link).mkdir()
                outside = self.move_out(link)
                self.link_folder(outside, self.out / link)
                self.refuses_the_place(link)
                shutil.rmtree(self.out.parent / "outside")
                self.refuses_the_place(link)  # the same for a link whose target is gone
                self.setUp()

    def test_a_link_with_the_name_of_a_file_that_leads_to_a_folder_outside(self):
        outside = self.out.parent / "outside"
        outside.mkdir()
        for name, calls in (("data/requirements/FR-004.md", (mdparse.parse, mdparse.built)),
                            ("data/registry.md", (mdparse.parse,)), ("data/trace-edges.md", (mdparse.parse,)),
                            ("data/kpis.md", (mdparse.built,)), ("index.md", (mdparse.built,))):
            with self.subTest(name):
                (self.out / name).unlink(missing_ok=True)
                self.link_folder(outside, self.out / name)
                self.refuses_the_place(name, calls)
                self.setUp()
                outside = self.out.parent / "outside"
                outside.mkdir()

    def test_a_file_that_leads_outside(self):
        both = (mdparse.parse, mdparse.built)
        self.write("index.md", "# x\n")
        for name, calls in ((FR1, both), ("reference/rules.json", both), (PACKAGE, both[:1]), (REGISTRY, both[:1]),
                            (OMISSIONS, both[:1]), (EDGES, both[:1]), ("data/kpis.md", both[1:]),
                            ("index.md", both[1:])):
            outside = self.move_out(name)
            self.link_file(outside, self.out / name)
            self.refuses_the_place(name, calls)
            outside.write_bytes(b"\xff")  # the place comes before the content
            self.refuses_the_place(name, calls)
            self.setUp()
            self.write("index.md", "# x\n")

    def test_a_file_is_checked_when_the_system_calls_it_a_link(self):
        """This runs on a system that gives no right to make a link to a file."""
        real = mdparse.is_link
        with mock.patch.object(os.path, "islink", lambda path: Path(path).name == "FR-001.md"), \
                mock.patch.object(mdparse, "is_link", lambda path: Path(path).name == "FR-001.md" or real(path)):
            self.refuses_the_place(FR1)

    def test_a_link_to_a_place_inside_is_not_followed(self):
        for link, real in (("data/requirements", "real"), ("data", "real"), ("reference", "data/.reference")):
            shutil.move(self.out / link, self.out / real)
            self.link_folder(self.out / real, self.out / link)
            self.refuses_the_place(link)
            self.setUp()

    def test_a_link_to_a_file_inside_is_not_followed(self):
        shutil.move(self.out / FR1, self.out / "FR-001.md")
        self.link_file(self.out / "FR-001.md", self.out / FR1)
        self.refuses_the_place(FR1)

    def test_an_exported_folder_that_is_reached_by_a_link(self):
        real = self.out
        self.out = real.parent / "alias"
        self.link_folder(real, self.out)
        self.reads_the_snapshot()
        self.assertTrue(mdparse.built(self.out) == mdparse.built(real))

    def test_the_count_of_place_checks_does_not_grow_with_the_files(self):
        counts = []
        text = self.read(SL1)
        for last in (2, 60):
            for n in range(2, last + 1):
                self.write(f"data/slices/SL-{n:03}.md", text.replace("SL-001", f"SL-{n:03}"))
            for call in (mdparse.parse, mdparse.built):
                with mock.patch.object(mdparse, "is_link", wraps=mdparse.is_link) as asked:
                    call(self.out)
                paths = [str(args.args[0]) for args in asked.call_args_list]
                self.assertEqual(len(paths), len(set(paths)), "a path is checked two times")
                counts.append(len(paths))
        self.assertEqual(counts[:2], counts[2:])
        self.assertGreaterEqual(min(counts), len(FAMILIES) + 2)  # data, reference and each family

    def test_a_folder_that_the_format_does_not_name_can_lead_outside(self):
        outside = self.out.parent / "outside"
        outside.mkdir()
        for link in ("data/requirements/.obsidian", ".obsidian", "data/other"):
            self.link_folder(outside, self.out / link)
        self.reads_the_snapshot()


class GrowthTest(FolderTest):
    """The work grows with the size of an input, and not with its square.

    Each test measures one size and four times that size. Linear work takes four times as long,
    and quadratic work takes sixteen times as long. The bound is ten times.
    """

    def grows_with_the_size(self, prepare: Callable[[int], Callable[[], object]], small: int) -> None:
        times = []
        for size in (small, 4 * small):
            call = prepare(size)
            runs = []
            for _ in range(3):
                start = time.perf_counter()
                call()
                runs.append(time.perf_counter() - start)
            times.append(min(runs))
        # The allowance is for a busy machine: two of these calls take a millisecond. Work that
        # grows with the square takes seconds at these sizes, so the test still sees it.
        self.assertLess(times[1], 10 * times[0] + 0.05)

    def parses_only(self, file: str, text: str) -> Callable[[], object]:
        """Make a folder that holds one file. Give a call that reads it and refuses it."""
        shutil.rmtree(self.out / "data", ignore_errors=True)
        (self.out / file).parent.mkdir(parents=True)
        self.write(file, text)

        def call() -> None:
            with self.assertRaises(mdparse.Malformed):
                mdparse.parse(self.out)
        return call

    def test_a_long_cell_of_a_reference(self):
        good = self.read(AC1)
        self.grows_with_the_size(lambda size: self.parses_only(
            AC1, good.replace("[FR-001](../requirements/FR-001.md)", "[" + "](/" * size, 1)), 8000)

    def test_a_long_link_cell(self):
        good = self.read(FR1)
        for old, start in (("| Triage each email |", "| "), ('| "ops" |', "| ")):
            for cell in (lambda size: "[" + "](" * size + ")", lambda size: "[" * size + "\u2026](" + ")" * size,
                         lambda size: "[" + "x\u2026](FR-001.md#" * size + ")"):
                self.grows_with_the_size(lambda size: self.parses_only(
                    FR1, good.replace(old, f"{start}{cell(size)} |", 1)), 20_000)

    def test_many_cells_of_a_record_with_a_long_name(self):
        """The name of the record comes from a link, so a file can hold a very long one."""
        def prepare(size: int) -> Callable[[], object]:
            name = "n" * 20 * size
            rows = "".join(f"| k{n} | [x\u2026](registry.md#x) |\n" for n in range(size))
            blocks = "".join(f"### x\n<!-- tamheed:value field=k{n} record={name if not n else 'x'} -->\n" for n in range(size))
            return self.parses_only(REGISTRY, (
                "# Registry\n<!-- tamheed:record table=entity_types -->\n| column | value |\n| - | - |\n"
                f"| type_id | {link_cell(REGISTRY, 'column', 'type_id', name)} |\n| label | x |\n| id_prefix | x |\n"
                "| generation_class | x |\n| custom_attributes | (fields) |\n\n| custom field | value |\n| - | - |\n"
                f"{rows}\n{LONG}\n{blocks}"))
        self.grows_with_the_size(prepare, 1000)

    def test_many_opening_markers(self):
        good = self.read(FR1)
        self.grows_with_the_size(lambda size: self.parses_only(
            FR1, good + "<!-- tamheed:value column=x -->\n" * size), 10_000)

    def test_many_fences_with_no_end(self):
        good = self.read(FR3)
        self.grows_with_the_size(lambda size: self.parses_only(
            FR3, good + "<!-- tamheed:value column=statement -->\n````text\n" * size), 10_000)

    def test_many_blocks_in_another_order(self):
        good = self.read(FR1)

        def prepare(size: int) -> Callable[[], object]:
            cells = "".join(f"| key {n} | {link_cell(FR1, 'field', f'key {n}', 'FR-001')} |\n" for n in range(size))
            blocks = "".join(f"<!-- tamheed:value field=key%20{n} -->\n" for n in reversed(range(size)))
            return self.parses_only(FR1, good.replace('| owner | "ops" |\n', cells, 1) + blocks)
        self.grows_with_the_size(prepare, 4000)

    def test_many_left_out_cells(self):
        family = RULES["families"][0]["table"]

        def prepare(size: int) -> Callable[[], object]:
            with mock.patch.object(mdparse, "_entity_names", lambda root, table: (
                    [f"FR-{n}" for n in range(size)] if table == family else [])):
                rules = mdparse.read_rules(self.out)
            return lambda: [mdparse._left_out_id(f"RPT-{n}", rules) for n in range(size)]
        self.grows_with_the_size(prepare, 1000)

    def test_many_families_and_many_links(self):
        def prepare(size: int) -> Callable[[], object]:
            tables = ["x" + "".join(chr(97 + int(digit)) for digit in str(n)) for n in range(size)]
            columns = {**RULES["columns"], **{table: RULES["columns"]["requirements"][:1] for table in tables}}
            self.write("reference/rules.json", json.dumps(
                {**RULES, "families": [{"table": table} for table in [*tables, *FAMILIES]], "columns": columns}))
            self.write(EDGES, "# Trace edges\n\n| from_id | to_id | relation |\n| --- | --- | --- |\n" + "".join(
                f"| [FR-{n}](requirements/FR-{n}.md) | [FR-1](requirements/FR-1.md) | x |\n" for n in range(size)))
            with mock.patch.object(mdparse, "_entity_names", lambda root, table: []):
                rules = mdparse.read_rules(self.out)
            return lambda: mdparse._edges(mdparse._File(self.out, EDGES), "trace_edges", "# Trace edges", rules)
        self.grows_with_the_size(prepare, 1000)

    def test_the_reasons_do_not_hold_a_long_name_many_times(self):
        """The first block has a long name. No refusal of a later block repeats it."""
        good = self.read(FR1)
        peaks = []
        for size in (300, 1200):
            keys = ["k" * 40 * size, *(f"key {n}" for n in range(size))]
            cells = "".join(f"| {key} | {link_cell(FR1, 'field', key, 'FR-001')} |\n" for key in keys)
            blocks = "".join(f"<!-- tamheed:value field=key%20{n} -->\n" for n in range(size))
            call = self.parses_only(FR1, good.replace('| owner | "ops" |\n', cells, 1) + blocks)
            tracemalloc.start()
            call()
            peaks.append(tracemalloc.get_traced_memory()[1])
            tracemalloc.stop()
        self.assertLess(peaks[1], 10 * peaks[0])

    def test_a_long_column_name_is_not_repeated_for_each_record(self):
        good = "# Registry\n" + "<!-- tamheed:record table=entity_types -->\n| column | value |\n| - | - |\n| id | x |\n" * 2
        name = "n" * 100_000
        columns = {**RULES["columns"], "entity_types": [{"name": "id", "type": "TEXT", "pk": True},
                                                        {"name": name, "type": "TEXT", "pk": False}]}
        self.write("reference/rules.json", json.dumps({**RULES, "columns": columns}))
        self.write(REGISTRY, good)
        with self.assertRaises(mdparse.Malformed) as caught:
            mdparse._records(mdparse._File(self.out, REGISTRY), "entity_types", "# Registry",
                             mdparse.read_rules(self.out))
        self.assertLess(len(caught.exception.reason), 200)


if __name__ == "__main__":
    unittest.main()
