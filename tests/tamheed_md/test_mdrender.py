"""The writer of the files under `data/` (plan 264, T5). FORMAT.md is the contract.

A test never prints the text of a row: it names the file, the table or the fixture.
"""
import json
import posixpath
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fixtures  # noqa: E402
from tamheed_md import (Files, LeftOut, Row, Snapshot, facts, file_name, is_simple, link_target,  # noqa: E402
                        mdparse, mdrender, source)

GOLDEN = Path(__file__).resolve().parent / "golden"
EXPORT = GOLDEN / "export"
RULES = json.loads((EXPORT / "reference" / "rules.json").read_text(encoding="utf-8"))
FAMILIES = [family["table"] for family in RULES["families"]]
NOT_REGISTERED = "Not registered in this store."


def golden_snapshot() -> Snapshot:
    """Give a new copy each time, so a test can change it."""
    raw = json.loads((GOLDEN / "snapshot.json").read_text(encoding="utf-8"))
    return Snapshot(raw["tables"], [LeftOut(*item) for item in raw["left_out"]], raw["registry_status"])


def typed(tables: dict) -> dict:
    """Give the rows in a shape where `1`, `true` and `1.0` differ, with the order of the columns."""
    return {table: [[(name, type(value).__name__, value) for name, value in row.items()] for row in rows]
            for table, rows in tables.items()}


def write(folder: Path, files: Files, rules: dict) -> None:
    for name, content in {**files, "reference/rules.json": json.dumps(rules).encode("utf-8")}.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)


def entity_files(snapshot: Snapshot, rules: dict) -> set[str]:
    return {f"data/{family['table']}/{file_name(str(row['id']))}.md"
            for family in rules["families"] for row in snapshot.tables[family["table"]]}


def table_rows(files: Files, table: str) -> list[list[str]]:
    """Give the cells of a family table: the header row first, and no delimiter row."""
    lines = [line for line in files[f"data/{table}.md"].decode("utf-8").split("\n") if line.startswith("|")]
    return [[cell.strip(" ") for cell in line[1:-1].split("|")] for line in lines[:1] + lines[2:]]


def declare(snapshot: Snapshot, type_id: str, fields: object) -> None:
    """Put a declaration of fields in the registry row of a family."""
    row = next(row for row in snapshot.tables["entity_types"] if row["type_id"] == type_id)
    row["custom_attributes"] = json.dumps({"fields": fields})


class GoldenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.snapshot = golden_snapshot()
        self.files = mdrender.render(self.snapshot, RULES)

    def test_the_set_of_files(self) -> None:
        expected = {path.relative_to(EXPORT).as_posix() for path in (EXPORT / "data").rglob("*.md")}
        self.assertEqual(set(self.files), expected)

    def test_each_file_byte_for_byte(self) -> None:
        for name, content in self.files.items():
            with self.subTest(name):
                self.assertTrue(content == (EXPORT / name).read_bytes(), "the bytes differ")

    def test_render_does_not_change_the_snapshot(self) -> None:
        self.assertTrue(typed(self.snapshot.tables) == typed(golden_snapshot().tables))


class FamilyTableTest(unittest.TestCase):
    def setUp(self) -> None:
        self.snapshot = golden_snapshot()

    def header(self, table: str) -> list[str]:
        """Give the names of the columns that come from a declaration."""
        names = table_rows(mdrender.render(self.snapshot, RULES), table)[0]
        schema = [column["name"] for column in RULES["columns"][table]]
        self.assertEqual(names[:len(schema)], schema)
        return names[len(schema):]

    def test_a_family_that_is_not_registered(self) -> None:
        for table in FAMILIES:
            with self.subTest(table):
                status = {**golden_snapshot().registry_status, table: "not-registered"}
                text = mdrender.render(self.snapshot._replace(registry_status=status), RULES)[f"data/{table}.md"]
                start = f"# {table}\n\n<!-- tamheed:built name=table -->\n\n{NOT_REGISTERED}\n\n| id |"
                self.assertTrue(text.decode("utf-8").startswith(start))

    def test_a_family_with_no_row(self) -> None:
        for table in FAMILIES:
            self.snapshot.tables[table] = []
        self.snapshot.tables["trace_edges"] = []
        files = mdrender.render(self.snapshot, RULES)
        self.assertEqual({name for name in files if name.count("/") > 1}, set())
        for table in FAMILIES:
            self.assertEqual(len(table_rows(files, table)), 1, table)

    def test_registry_and_omissions_with_no_row(self) -> None:
        self.snapshot.tables["entity_types"] = []
        self.snapshot.tables["omissions"] = []
        files = mdrender.render(self.snapshot, RULES)
        self.assertTrue(files["data/registry.md"] == b"# Registry\n")
        self.assertTrue(files["data/omissions.md"] == b"# Omissions\n")

    def test_which_declared_names_have_a_column(self) -> None:
        declare(self.snapshot, "requirement", [
            {"name": "weight"}, {"name": "title"}, {"name": "a|b"}, {"name": ""}, {"name": 5}, {"name": ["x"]},
            {"label": "x"}, "owner", None, {"name": "weight"}, {"name": "owner team"}])
        self.assertEqual(self.header("requirements"), ["weight", "owner team"])

    def test_a_fields_value_that_is_not_a_list(self) -> None:
        for fields in ({"name": "x"}, "x", 5, None):
            declare(self.snapshot, "requirement", fields)
            self.assertEqual(self.header("requirements"), [])

    def test_a_declaration_in_text_that_is_not_fields(self) -> None:
        for text in ('[{"name": "x"}]', '{"fields": [{"name": "x"}], "fields": []}', None):
            next(row for row in self.snapshot.tables["entity_types"]
                 if row["type_id"] == "requirement")["custom_attributes"] = text
            self.assertEqual(self.header("requirements"), [])

    def test_the_family_comes_before_its_registers(self) -> None:
        declare(self.snapshot, "register-entry", [{"name": "family field"}, {"name": "granted_by"}])
        first = self.snapshot.tables["registers"][0]
        more: Row = {**first, "id": "REG-002",
                     "custom_attributes": json.dumps({"fields": [{"name": "late"}, {"name": "source"}]})}
        self.snapshot.tables["registers"].append(more)
        self.assertEqual(self.header("register_entries"), ["family field", "granted_by", "source", "late"])
        self.assertEqual(self.header("registers"), [])

    def test_the_cells_of_declared_fields(self) -> None:
        names = ["owner", "review notes", "history", "reviewer", "nothing"]
        declare(self.snapshot, "requirement", [{"name": name} for name in names])
        header, *rows = table_rows(mdrender.render(self.snapshot, RULES), "requirements")
        cells = {row[0]: row[header.index("owner"):] for row in rows}
        target = "(requirements/FR-001.md)"
        self.assertEqual(cells[f"[FR-001]{target}"], ['"ops"', f"[(long)]{target}", f"[(fenced)]{target}", "null", ""])
        self.assertEqual({tuple(row) for name, row in cells.items() if name != f"[FR-001]{target}"}, {("",) * 5})


class TitlePreviewTest(unittest.TestCase):
    """A family table shows the start of a long title (FORMAT.md, section 7.2)."""

    def setUp(self) -> None:
        self.snapshot = golden_snapshot()

    def cell(self, table: str, column: str, rules: dict = RULES) -> str:
        """Give one cell of the first record of a family table, with the target of its link cut off."""
        header, first, *_ = table_rows(mdrender.render(self.snapshot, rules), table)
        name = file_name(self.snapshot.tables[table][0]["id"])
        return first[header.index(column)].replace(f"]({table}/{name}.md)", "]")

    def test_the_cell_of_a_title(self) -> None:
        cases = {
            "word " * 40 + "end": "[(long) " + ("word " * 12).strip() + "\u2026]",
            "The first line\nThe second line": "[(long) The first line\u2026]",
            "Use `code` here": "[(long) Use code here\u2026]",
            "Less < more": "[(long) Less more\u2026]",
            "\nOnly a second line": "[(long)]",
            "a\rb": "[(fenced)]",
            "```\nno closing fence": "[(fenced)]",
            "A short title": "A short title",
            "(long)": "[(long) (long)\u2026]",
        }
        for n, (title, want) in enumerate(cases.items()):
            with self.subTest(case=n):
                self.snapshot.tables["risks"][0]["title"] = title
                self.assertTrue(self.cell("risks", "title") == want, "the cell differs")

    def test_the_record_does_not_change(self) -> None:
        row = self.snapshot.tables["risks"][0]
        row["title"] = "The first line\nThe second line"
        record = mdrender.render(self.snapshot, RULES)[f"data/risks/{file_name(row['id'])}.md"].decode("utf-8")
        self.assertTrue("\n| title | (long) |\n" in record)
        self.assertFalse("\u2026" in record)

    def test_another_column_has_no_preview(self) -> None:
        self.snapshot.tables["risks"][0].update(title="The first line\nThe second line", description="One\nTwo")
        self.assertEqual(self.cell("risks", "description"), "[(long)]")

    def test_a_family_with_no_title_column(self) -> None:
        row = self.snapshot.tables["risks"][0]
        row["description"] = "One\nTwo"
        # A declared field can then have the name `title`, and it has no preview.
        row["custom_attributes"] = json.dumps({"title": "One long line " * 20})
        declare(self.snapshot, "risk", [{"name": "title"}])
        columns = [column for column in RULES["columns"]["risks"] if column["name"] != "title"]
        rules = {**RULES, "columns": {**RULES["columns"], "risks": columns}}
        self.assertEqual(self.cell("risks", "description", rules), "[(long)]")
        self.assertEqual(self.cell("risks", "title", rules), "[(long)]")


class RefusalTest(unittest.TestCase):
    def setUp(self) -> None:
        self.snapshot = golden_snapshot()

    def add(self, table: str, entity_id: str, **more: object) -> None:
        row = {column["name"]: None for column in RULES["columns"][table]}
        self.snapshot.tables[table].append({**row, "id": entity_id, **more})

    def refused(self, *ids: str) -> None:
        with self.assertRaises(ValueError) as caught:
            mdrender.render(self.snapshot, RULES)
        self.assertIs(type(caught.exception), ValueError)
        for entity_id in ids:
            self.assertIn(entity_id, str(caught.exception))

    def test_a_path_that_is_too_long(self) -> None:
        room = 200 - len("data/risks/.md")
        longest = "RISK-9" + "x" * (room - len("RISK-9"))
        self.add("risks", longest)
        path = f"data/risks/{longest}.md"
        self.assertEqual(len(path), 200)
        self.assertTrue(path in mdrender.render(self.snapshot, RULES), "the longest path is absent")
        self.add("risks", longest + "y")
        self.refused(longest + "y")

    def test_the_length_is_the_length_of_the_encoded_name(self) -> None:
        self.add("risks", "RISK-9" + "/" * 70)
        self.refused("RISK-9" + "/" * 70)

    def test_a_clash_of_letter_case(self) -> None:
        self.add("risks", "RISK-7a")
        self.add("decisions", "RISK-7A")  # another folder is no clash
        mdrender.render(self.snapshot, RULES)
        self.add("risks", "RISK-7A")
        self.refused("RISK-7a", "RISK-7A")

    def test_a_reference_to_an_id_that_no_family_holds(self) -> None:
        self.snapshot.tables["slices"][0]["phase_id"] = "PH-404"
        self.refused("PH-404")

    def test_a_reference_of_the_journal_too(self) -> None:
        self.snapshot.tables["progress_entries"][0]["subject_id"] = "RPT-404"
        self.refused("RPT-404")

    def test_the_two_ends_of_an_edge(self) -> None:
        self.snapshot.tables["trace_edges"].append(
            {"from_id": "FR-404", "to_id": "DEC-404", "relation": "derives_from"})
        self.refused("FR-404", "DEC-404")


class LeftOutReferenceTest(unittest.TestCase):
    """A reference to a row that the export leaves out keeps its id (FORMAT.md, section 4)."""

    def setUp(self) -> None:
        self.snapshot = golden_snapshot()
        self.before = mdrender.render(self.snapshot, RULES)
        # This column has `in_links` true, so a careless writer looks for a `links` block.
        self.row = self.snapshot.tables["risks"][0]
        self.row["disposition_reason_ref"] = "RPT-9|x"

    def listed(self, *items: tuple[str, str, str]) -> Snapshot:
        more = [LeftOut(*item, "a reference to a standup report") for item in items]
        return self.snapshot._replace(left_out=[*self.snapshot.left_out, *more])

    def test_the_cell_in_the_record_and_in_the_family_table(self) -> None:
        files = mdrender.render(self.listed(("risks", self.row["id"], "disposition_reason_ref")), RULES)
        record = f"data/risks/{file_name(self.row['id'])}.md"
        line = "\n| disposition_reason_ref | RPT-9%7Cx (left out) |\n"
        self.assertTrue(line in files[record].decode("utf-8"))
        header, first, *_ = table_rows(files, "risks")
        self.assertEqual(first[header.index("disposition_reason_ref")], "RPT-9%7Cx (left out)")
        changed = {name for name, content in files.items() if content != self.before.get(name)}
        self.assertEqual(changed, {record, "data/risks.md"}, "no other file names the row")

    def test_a_reference_that_is_not_listed_is_refused(self) -> None:
        other = self.snapshot.tables["risks"][1]["id"]
        for items in ([], [("risks", other, "disposition_reason_ref")], [("risks", self.row["id"], "discharged_by")],
                      [("slices", self.row["id"], "disposition_reason_ref")]):
            with self.assertRaises(ValueError) as caught:
                mdrender.render(self.listed(*items), RULES)
            self.assertIn("RPT-9|x", str(caught.exception))

    def test_a_column_that_names_one_family_is_never_left_out(self) -> None:
        self.row["disposition_reason_ref"] = None
        entity_id = "SL-9\u00e9"
        blank = {column["name"]: None for column in RULES["columns"]["slices"]}
        self.snapshot.tables["slices"].append({**blank, "id": entity_id, "phase_id": "RPT-001"})
        for column in ("phase_id", "title"):  # the target is one family, and the column is no reference
            with self.assertRaises(ValueError) as caught:
                mdrender.render(self.listed(("slices", entity_id, column)), RULES)
            for part in ("slices", ascii(entity_id), column):
                self.assertIn(part, str(caught.exception))

    def test_an_edge_end_is_never_left_out(self) -> None:
        self.row["disposition_reason_ref"] = None
        self.snapshot.tables["trace_edges"].append(
            {"from_id": "RPT-001", "to_id": "FR-001", "relation": "relates_to"})
        with self.assertRaises(ValueError) as caught:
            mdrender.render(self.snapshot, RULES)
        self.assertIn("RPT-001", str(caught.exception))


class FixtureTest(unittest.TestCase):
    """Each fixture is a store that the engine wrote. The reader gives its rows back."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.rules = facts.rules()
        cls.snapshots = {}
        with tempfile.TemporaryDirectory() as tmp:
            for name, build in fixtures.ALL.items():
                cls.snapshots[name] = source.read(build(Path(tmp)))
        cls.files = {name: mdrender.render(snapshot, cls.rules) for name, snapshot in cls.snapshots.items()}

    def test_the_reader_gives_the_rows_back(self) -> None:
        for name, snapshot in self.snapshots.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                write(Path(tmp), self.files[name], self.rules)
                parsed = typed(mdparse.parse(tmp))
                expected = typed(snapshot.tables)
                self.assertEqual(set(parsed), set(expected))
                for table, rows in expected.items():
                    self.assertTrue(parsed[table] == rows, f"the rows of {table} differ")

    def test_each_left_out_reference_keeps_its_id(self) -> None:
        seen = set()
        for name, snapshot in self.snapshots.items():
            for table, key, column, _ in snapshot.left_out:
                if column is not None:
                    value = next(row[column] for row in snapshot.tables[table] if row["id"] == key)
                    self.assertIsNotNone(value, (name, table, column))
                    line = f"\n| {column} | {file_name(str(value))} (left out) |\n"
                    content = self.files[name][f"data/{table}/{file_name(key)}.md"].decode("utf-8")
                    self.assertTrue(line in content, (name, table, column))
                    seen.add((name, table))
        self.assertLessEqual({("full", "defects"), ("full", "progress_entries")}, seen)

    def test_each_file_has_its_built_block(self) -> None:
        for name, snapshot in self.snapshots.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                write(Path(tmp), self.files[name], self.rules)
                expected = ({f"{path}#links" for path in entity_files(snapshot, self.rules)}
                            | {f"data/{family['table']}.md#table" for family in self.rules["families"]})
                self.assertEqual(set(mdparse.built(tmp)), expected)

    def test_the_set_of_files(self) -> None:
        fixed = {f"data/{name}.md" for name in ("package", "registry", "omissions", "trace-edges")}
        fixed |= {f"data/{family['table']}.md" for family in self.rules["families"]}
        for name, snapshot in self.snapshots.items():
            self.assertEqual(set(self.files[name]), fixed | entity_files(snapshot, self.rules), name)

    def test_the_status_of_each_family(self) -> None:
        seen = set()
        for name, snapshot in self.snapshots.items():
            for table, status in snapshot.registry_status.items():
                shown = f"\n{NOT_REGISTERED}\n" in self.files[name][f"data/{table}.md"].decode("utf-8")
                self.assertEqual(shown, status == "not-registered", (name, table))
                seen.add((status, bool(snapshot.tables[table])))
        self.assertLessEqual({("registered", True), ("registered", False), ("not-registered", False)}, seen)

    def test_two_calls_give_equal_bytes(self) -> None:
        for name, snapshot in self.snapshots.items():
            again = mdrender.render(snapshot, self.rules)
            self.assertTrue(list(again.items()) == list(self.files[name].items()), name)

    def test_the_bytes_of_each_file(self) -> None:
        for name, files in self.files.items():
            for path, content in files.items():
                with self.subTest(name, path=path):
                    content.decode("utf-8")
                    self.assertFalse(b"\r" in content)
                    self.assertFalse(content.startswith(b"\xef\xbb\xbf"))
                    self.assertTrue(content.endswith(b"\n") and not content.endswith(b"\n\n"))

    def test_the_links_blocks_hold_each_relation(self) -> None:
        """The reader does not read built text into rows, so this test derives the lines itself."""
        for name, snapshot in self.snapshots.items():
            home = {row["id"]: family["table"] for family in self.rules["families"]
                    for row in snapshot.tables[family["table"]]}

            def text(entity_id: str) -> str:
                return entity_id if is_simple(entity_id) else file_name(entity_id)

            def source_of(entity_id: str) -> str:
                return f"{text(entity_id)} (`../{home[entity_id]}/{file_name(entity_id)}.md`)"

            for entity_id, table in home.items():
                edges = snapshot.tables["trace_edges"]
                lines = [f"- `{e['relation']}` to [{text(e['to_id'])}]"
                         f"(../{home[e['to_id']]}/{link_target(file_name(e['to_id']))}.md)"
                         for e in edges if e["from_id"] == entity_id]
                lines += [f"- `{e['relation']}` from {source_of(e['from_id'])}"
                          for e in edges if e["to_id"] == entity_id]
                lines += [f"- `{r['table']}.{r['column']}` from {source_of(row['id'])}"
                          for r in self.rules["references"] if r["in_links"]
                          for row in snapshot.tables[r["table"]] if row[r["column"]] == entity_id]
                block = ("<!-- tamheed:built name=links -->\n\n## Links\n\n" + ("\n".join(lines) or "No links.")
                         + "\n\n<!-- tamheed:end-built name=links -->\n")
                content = self.files[name][f"data/{table}/{file_name(entity_id)}.md"].decode("utf-8")
                self.assertTrue(block in content, (name, file_name(entity_id)))

    def test_each_link_of_a_family_table_has_its_file(self) -> None:
        for name, files in self.files.items():
            for family in self.rules["families"]:
                for row in table_rows(files, family["table"])[1:]:
                    for target in re.findall(r"^\[.*\]\((.*)\)$", "\n".join(row), re.MULTILINE):
                        path = posixpath.join("data", target.replace("%25", "%"))
                        self.assertTrue(path in files, (name, path))


class ImportTest(unittest.TestCase):
    def test_the_module_does_not_import_the_engine(self) -> None:
        code = ("import sys; import tamheed_md.mdrender;"
                " sys.exit(bool({'store', 'tamheed_server', 'ste_lint'} & set(sys.modules)))")
        self.assertEqual(subprocess.run([sys.executable, "-c", code], cwd=REPO).returncode, 0)


if __name__ == "__main__":
    unittest.main()
