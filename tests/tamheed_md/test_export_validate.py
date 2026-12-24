"""The export and its validation (plan 264, T7). FORMAT.md is the contract.

A test never prints the text of a row: it names the file, the table or the fixture.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Callable
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fixtures  # noqa: E402
from tamheed_md import (LEFT_OUT_TABLE, MARK, Files, Snapshot, codec, export, facts, file_name,  # noqa: E402
                        source, validate)

srv = fixtures.srv
PAGES: Files = {"index.md": b"# Index\n", "guide/families/adrs.md": b"# ADRs\n"}
NOT_COMPARED = "data: the rows and the built blocks were not compared"
SECRET = "Kestrel" # a word that a test writes into a value, and that no finding can hold

_TMP: tempfile.TemporaryDirectory
PACKAGES: dict[str, Path] = {}
SNAPSHOTS: dict[str, Snapshot] = {}
EXPORTS: dict[str, Path] = {}


def setUpModule() -> None:
    """Build and export each fixture one time. A test that changes a folder takes a copy."""
    global _TMP
    _TMP = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(_TMP.cleanup)
    root = Path(_TMP.name)
    for name, build in fixtures.ALL.items():
        PACKAGES[name] = build(root / "packages")
        SNAPSHOTS[name] = source.read(PACKAGES[name])
        EXPORTS[name] = root / f"out-{name}"
        export.export_data(PACKAGES[name], EXPORTS[name])


def contents(folder: Path) -> Files:
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def pages_for(snapshot: Snapshot) -> Files:
    assert snapshot.tables["packages"]
    return dict(PAGES)


def make_link(case: unittest.TestCase, target: Path, link: Path) -> None:
    """Make a symbolic link. On a system that gives no right for that, make a junction."""
    try:
        os.symlink(target, link, target_is_directory=target.is_dir())
    except OSError:
        if not target.is_dir():
            case.skipTest("this system does not let the test make a link to a file")
        import _winapi
        _winapi.CreateJunction(str(target), str(link))


class FolderCase(unittest.TestCase):
    """A test with a folder of its own."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.tmp = Path(holder.name)
        self.out = self.tmp / "out"

    def no_value(self, finding: str, snapshot: Snapshot) -> None:
        """Hold that a finding has no text of a row. An id is a place and not a text."""
        self.assertNotIn(SECRET, finding)
        self.assertTrue(finding.isascii() and finding.isprintable())
        for table, rows in snapshot.tables.items():
            for value in {value for row in rows for value in row.values() if isinstance(value, str)}:
                if " " in value:
                    self.assertFalse(value in finding, f"a finding holds a value of {table}")


class CleanTest(FolderCase):
    def test_the_files_of_the_adrs(self) -> None:
        names = {path.name for path in (EXPORTS["full"] / "data" / "adrs").iterdir()}
        self.assertEqual(names, {f"{file_name(str(row['id']))}.md" for row in SNAPSHOTS["full"].tables["adrs"]})

    def test_each_fixture_is_clean(self) -> None:
        for name, package in PACKAGES.items():
            with self.subTest(name):
                self.assertEqual(validate.validate(EXPORTS[name], package), validate.Report(0, []))

    def test_two_exports_give_the_same_bytes(self) -> None:
        for name, package in PACKAGES.items():
            with self.subTest(name):
                export.export_data(package, self.tmp / name)
                self.assertTrue(contents(self.tmp / name) == contents(EXPORTS[name]), "the bytes differ")

    def test_the_files_outside_data(self) -> None:
        files, snapshot, rules = contents(EXPORTS["full"]), SNAPSHOTS["full"], facts.rules()
        self.assertEqual({name for name in files if not name.startswith("data/")},
                         {".gitattributes", "reference/schema.sql", "reference/rules.json", "reference/manifest.json"})
        self.assertEqual(files[".gitattributes"], b"* text eol=lf\n")
        self.assertTrue(files["reference/schema.sql"] == facts.schema_sql().encode("utf-8"))
        manifest = json.loads(files["reference/manifest.json"])
        self.assertEqual(manifest, {
            "versions": rules["versions"], "package": "full",
            "counts": {table: len(snapshot.tables[table]) for table in rules["columns"]},
            "left_out": [item._asdict() for item in snapshot.left_out]})
        for name, value in (("rules", rules), ("manifest", manifest)):
            text = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
            self.assertTrue(files[f"reference/{name}.json"] == text.encode("utf-8"), name)
        for name, content in files.items():
            self.assertTrue(content.endswith(b"\n") and not content.endswith(b"\n\n"), name)

    def test_the_manifest_is_the_last_file(self) -> None:
        files = export.expected_files(SNAPSHOTS["sparse"], facts.rules(), pages_for)
        self.assertEqual(list(files)[-1], "reference/manifest.json")

    def test_an_empty_target_and_the_pages(self) -> None:
        self.out.mkdir()
        export.export_data(PACKAGES["sparse"], self.out, pages_for)
        files = contents(self.out)
        self.assertEqual({name: files[name] for name in PAGES}, PAGES)
        self.assertEqual(validate.validate(self.out, PACKAGES["sparse"], pages_for), validate.Report(0, []))
        self.assertEqual([path.name for path in self.tmp.iterdir()], ["out"])


class FaultTest(FolderCase):
    """Each test puts one fault in a copy of the export of `full`."""

    def setUp(self) -> None:
        super().setUp()
        shutil.copytree(EXPORTS["full"], self.out)
        self.snapshot = SNAPSHOTS["full"]

    def edit(self, name: str, pattern: str, new: str) -> None:
        """Replace the one place of a file that a pattern matches."""
        text = (self.out / name).read_bytes().decode("utf-8")
        text, count = re.subn(pattern, lambda _: new, text, flags=re.MULTILINE | re.DOTALL)
        self.assertEqual(count, 1, name)
        (self.out / name).write_bytes(text.encode("utf-8"))

    def cell(self, name: str, column: str, new: str) -> None:
        self.edit(name, rf"^\| {column} \| [^\n]* \|$", f"| {column} | {new} |")

    def findings(self, *starts: str, pages: export.PagesFor | None = None) -> None:
        """Hold that the check gives code 1 and one finding for each start of a line."""
        report = validate.validate_snapshot(self.out, self.snapshot, pages)
        self.assertEqual(report.code, 1)
        self.assertEqual(len(report.findings), len(starts), report.findings)
        for found, start in zip(report.findings, starts):
            self.assertTrue(found.startswith(start), found)
            self.no_value(found, self.snapshot)

    def test_a_changed_value(self) -> None:
        self.cell("data/requirements/FR-002.md", "title", SECRET)
        self.findings("data/requirements/FR-002.md: table requirements, id FR-002, column title: ")

    def test_a_changed_value_in_a_file_with_many_records(self) -> None:
        self.cell("data/package.md", "title", SECRET)
        self.findings("data/package.md: table packages, id full, column title: ")

    def test_an_integer_that_becomes_text(self) -> None:
        table, column, row = next(
            (table, column["name"], row) for table, columns in facts.rules()["columns"].items() for column in columns
            if column["type"] == "INTEGER" for row in self.snapshot.tables[table]
            if "id" in row and isinstance(row[column["name"]], int)
            and f"{MARK}value" not in (self.out / f"data/{table}/{row['id']}.md").read_text(encoding="utf-8"))
        name = f"data/{table}/{row['id']}.md"
        written = codec.encode(str(row[column]), "INTEGER")
        self.assertEqual(written.form, "marked")
        self.cell(name, column, "(long)")
        with (self.out / name).open("ab") as file:
            file.write(f"\n**column: {column}**\n\n{MARK}value column={column} -->\n{written.text}\n"
                       f"{MARK}end column={column} -->\n".encode("utf-8"))
        self.findings(f"{name}: table {table}, id {row['id']}, column {column}: the value differs")

    def test_a_text_that_becomes_an_integer(self) -> None:
        rows = [{**row, "mvp": str(row["mvp"])} if row["id"] == "FR-001" else row
                for row in self.snapshot.tables["requirements"]]
        self.snapshot = self.snapshot._replace(tables={**self.snapshot.tables, "requirements": rows})
        report = validate.validate_snapshot(self.out, self.snapshot)
        self.assertEqual(report.code, 1)
        self.assertTrue(report.findings[0].startswith(
            "data/requirements/FR-001.md: table requirements, id FR-001, column mvp: "))

    def test_a_link_to_another_entity(self) -> None:
        name = "data/acceptance_criteria/AC-001.md"
        self.cell(name, "requirement_id", "[FR-002](../requirements/FR-002.md)")
        self.findings(f"{name}: table acceptance_criteria, id AC-001, column requirement_id: the value differs")

    def test_a_link_with_no_file(self) -> None:
        name = "data/acceptance_criteria/AC-001.md"
        self.cell(name, "requirement_id", "[FR-404](../requirements/FR-404.md)")
        start = f"{name}: table acceptance_criteria, id AC-001, column requirement_id: "
        self.findings(f"{start}the value differs", f"{start}the link has no file")

    def test_a_link_to_the_wrong_folder(self) -> None:
        """The id is right, so the rows are equal."""
        self.cell("data/defects/DEF-001.md", "found_in", "[SL-001](../risks/SL-001.md)")
        self.findings("data/defects/DEF-001.md: table defects, id DEF-001, column found_in: the link has no file")

    def test_an_edge_to_the_wrong_folder(self) -> None:
        self.edit("data/trace-edges.md", r"\(decisions/DEC-001\.md\)", "(risks/DEC-001.md)")
        self.findings("data/trace-edges.md, line ")

    def test_an_edge_that_is_absent(self) -> None:
        self.edit("data/trace-edges.md", r"^\| \[FR-001\][^\n]* derives_from \|\n", "")
        self.findings("data/trace-edges.md: table trace_edges, id FR-001 DEC-001 derives_from: a row that the folder")

    def test_a_left_out_cell_that_becomes_a_link(self) -> None:
        seen = 0
        for table, key, column, _ in self.snapshot.left_out:
            if column is None:
                continue
            name = f"data/{table}/{key}.md"
            before = (self.out / name).read_bytes()
            value = next(row[column] for row in self.snapshot.tables[table] if row["id"] == key)
            self.cell(name, column, f"[{value}](../defects/{value}.md)")
            self.findings(f"{name}: table {table}, id {key}, column {column}: the link has no file")
            (self.out / name).write_bytes(before)
            seen += 1
        self.assertGreater(seen, 0)

    def test_a_link_that_becomes_a_left_out_cell(self) -> None:
        self.cell("data/defects/DEF-001.md", "found_in", "SL-001 (left out)")
        self.findings("data/defects/DEF-001.md, line ", NOT_COMPARED)

    def test_a_left_out_cell_that_the_store_does_not_have(self) -> None:
        self.cell("data/defects/DEF-001.md", "found_in", f"{SECRET} (left out)")
        start = "data/defects/DEF-001.md: table defects, id DEF-001, column found_in: "
        self.findings(f"{start}the value differs", f"{start}the export does not leave out")

    def test_a_stale_block(self) -> None:
        self.edit("data/adrs/ADR-0001.md", r"^No links\.$", SECRET)
        self.edit("data/adrs.md", r"^\| \[ADR-0001\]", f"| {SECRET}")
        self.findings("data/adrs.md: the built block table is stale", "data/adrs/ADR-0001.md: the built block links is")

    def test_an_absent_block(self) -> None:
        for name in ("data/adrs/ADR-0001.md", "data/adrs.md"):
            self.edit(name, rf"^{MARK}built .*{MARK}end-built [^\n]*\n", "")
        self.findings("data/adrs.md: the built block table is absent",
                      "data/adrs/ADR-0001.md: the built block links is absent")

    def test_an_extra_file(self) -> None:
        for name in ("notes.md", "data/adrs/caf\u00e9.txt"):
            (self.out / name).write_bytes(b"x\n")
        self.findings("data/adrs/caf\\xe9.txt: the export does not have", "notes.md: the export does not have")

    def test_an_extra_entity(self) -> None:
        text = (self.out / "data/risks/RISK-001.md").read_text(encoding="utf-8")
        (self.out / "data/risks/RISK-777.md").write_bytes(text.replace("RISK-001", "RISK-777").encode("utf-8"))
        self.findings("data/risks/RISK-777.md: the export does not have",
                      "data/risks/RISK-777.md: table risks, id RISK-777: a row that the store does not hold")

    def test_a_missing_file(self) -> None:
        for name in ("data/risks/RISK-001.md", ".gitattributes"):
            (self.out / name).unlink()
        self.findings(".gitattributes: the file is absent", "data/risks/RISK-001.md: the file is absent",
                      "data/risks/RISK-001.md: table risks, id RISK-001: a row that the folder lacks")

    def test_a_folder_with_a_dot_is_not_read(self) -> None:
        for folder in (".obsidian", "data/.trash"):
            (self.out / folder).mkdir()
            (self.out / folder / "x.md").write_bytes(b"x")
        self.assertEqual(validate.validate_snapshot(self.out, self.snapshot), validate.Report(0, [], [
            f"{name}: not checked (a folder whose name starts with a dot), 1 files"
            for name in (".obsidian", "data/.trash")]))

    def test_the_count_of_files_that_are_not_checked(self) -> None:
        """A note counts the files of each folder below, and it does not change the code."""
        (self.out / ".caf\u00e9/a/.b").mkdir(parents=True)
        for name in ("x", "a/x", "a/y", "a/.b/x"):
            (self.out / ".caf\u00e9" / name).write_bytes(b"\xff")
        self.edit("data/adrs/ADR-0001.md", r"^No links\.$", SECRET)
        report = validate.validate_snapshot(self.out, self.snapshot)
        self.assertEqual((report.code, len(report.findings)), (1, 1))
        self.assertEqual(report.notes, [
            ".caf\\xe9: not checked (a folder whose name starts with a dot), 4 files"])

    def test_the_files_of_reference(self) -> None:
        self.edit("reference/manifest.json", r'"a standup report"', f'"{SECRET}"')
        self.findings("reference/manifest.json: the file differs")
        with (self.out / "reference/schema.sql").open("ab") as file:
            file.write(b"-- more\n")
        self.edit("reference/rules.json", r'^  "event_types": \[', '  "event_types": [ "x",')
        self.findings(*(f"reference/{name}: the file differs" for name in ("manifest.json", "rules.json", "schema.sql")),
                      NOT_COMPARED)

    def test_rules_that_leave_a_family_out(self) -> None:
        """The rules of the folder do not steer the check, so each of these files gives a report."""
        rules = facts.rules()
        rules["families"] = [item for item in rules["families"] if item["table"] != "acceptance_criteria"]
        text = json.dumps(rules, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        (self.out / "reference/rules.json").write_bytes(text.encode("utf-8"))
        for content in (b"\xff\xfe", b"no table\n", b"| a |\n| - |\n| requirement_id | " + b"[](" * 40_000 + b" |\n"):
            (self.out / "data/acceptance_criteria/AC-001.md").write_bytes(content)
            report = validate.validate_snapshot(self.out, self.snapshot)
            self.assertEqual(report.code, 1)
            self.assertTrue(report.findings[-1].startswith(NOT_COMPARED))
            # The reader can refuse these rules too. No finding names the file of the family.
            self.assertTrue(all(found.startswith("reference/rules.json") for found in report.findings[:-1]))

    def test_a_key_that_has_no_file_name(self) -> None:
        """Half of a surrogate pair has no UTF-8 form."""
        rows = [{**row, "entity_type": "\ud800"} for row in self.snapshot.tables["omissions"]]
        found = {**self.snapshot.tables, "omissions": rows}
        lines = [*validate._rows(found, self.snapshot.tables, facts.rules())]
        self.assertEqual(lines[1], "data/omissions.md: table omissions, id \\ud800: a row that the store does not hold")
        self.edit("data/omissions.md", r"^\| entity_type \| [^\n]* \|$", "| entity_type | (fenced) |")
        with (self.out / "data/omissions.md").open("ab") as file:
            file.write(f'\n**column: entity_type**\n\n{MARK}value column=entity_type -->\n```json\n"\\ud800"\n```\n'
                       f"{MARK}end column=entity_type -->\n".encode("ascii"))
        report = validate.validate_snapshot(self.out, self.snapshot)
        self.assertEqual(report.code, 1)
        self.assertTrue(all(found.startswith(("data/omissions.md", NOT_COMPARED)) for found in report.findings))

    def test_a_long_cell_takes_no_time(self) -> None:
        """A pattern with two stars took cubic time here."""
        self.assertFalse(validate._has_file("[](" * 100_000 + ")", "data/adrs/ADR-0001.md", set()))

    def test_a_lone_carriage_return(self) -> None:
        for name in (".gitattributes", "reference/schema.sql", "reference/manifest.json"):
            content = (self.out / name).read_bytes()
            (self.out / name).write_bytes(content[:4] + b"\r" + content[4:])
            self.findings(f"{name}: the file differs")
            (self.out / name).write_bytes(content)
        self.edit("data/requirements/FR-001.md", "Triage each email", "Triage\r each email")
        self.assertEqual(validate.validate_snapshot(self.out, self.snapshot).code, 1)

    def test_a_page(self) -> None:
        for name, content in PAGES.items():
            (self.out / name).parent.mkdir(parents=True, exist_ok=True)
            (self.out / name).write_bytes(content.replace(b"\n", b"\r\n"))
        self.assertEqual(validate.validate_snapshot(self.out, self.snapshot, pages_for).code, 0)
        (self.out / "index.md").write_bytes(b"# Index \n")
        self.findings("index.md: the file differs", pages=pages_for)

    def test_a_file_that_is_not_in_the_format(self) -> None:
        self.cell("data/risks/RISK-001.md", "title", f"`{SECRET}`")
        self.edit("data/adrs/ADR-0001.md", r"^# ADR-0001$", f"# {SECRET}")
        self.findings("data/adrs/ADR-0001.md, line 1: the file is not in the format (heading)", NOT_COMPARED)

    def test_a_rules_file_that_is_not_json(self) -> None:
        (self.out / "reference/rules.json").write_bytes(b"{")
        self.findings("reference/rules.json: the file differs", "reference/rules.json, line 1: the file is not in",
                      NOT_COMPARED)

    def test_a_rules_file_that_is_nested_too_deep(self) -> None:
        deep = "[" * 50_000 + "]" * 50_000
        text = (self.out / "reference/rules.json").read_text(encoding="utf-8")
        for content in (deep, text.replace("{", f'{{"deep": {deep},', 1)):
            (self.out / "reference/rules.json").write_bytes(content.encode("utf-8"))
            self.findings("reference/rules.json: the file differs",
                          "reference/rules.json, line 1: the file is not in the format (form)", NOT_COMPARED)

    def test_a_rules_file_of_another_shape(self) -> None:
        rules = facts.rules()
        for value in ([], 7, {**rules, "columns": []}, {**rules, "families": [7]}, {**rules, "references": {"x": 1}}):
            (self.out / "reference/rules.json").write_text(json.dumps(value), encoding="utf-8")
            self.findings("reference/rules.json: the file differs",
                          "reference/rules.json, line 1: the file is not in the format (form)", NOT_COMPARED)


_OPENED: list[list[str]] = []  # the last item takes each path that the process opens or lists


def _record_path(event: str, args: tuple) -> None:
    if _OPENED and event in ("open", "os.scandir", "os.listdir") and isinstance(args[0], (str, os.PathLike)):
        _OPENED[-1].append(os.fspath(args[0]))


sys.addaudithook(_record_path)


class LinkTest(FolderCase):
    """An export holds no link. Each one is a finding, wherever it leads, and the check reads none."""

    def setUp(self) -> None:
        super().setUp()
        shutil.copytree(EXPORTS["full"], self.out)
        self.away = self.tmp / "away"

    def link(self, target: Path, link: Path) -> None:
        make_link(self, target, link)

    def move_out(self, name: str) -> None:
        """Put a path of the folder outside, and a link in its place."""
        (self.out / name).rename(self.away)
        self.link(self.away, self.out / name)

    def check(self, out: Path | None = None) -> validate.Report:
        """Validate, and hold that nothing outside the folder is opened."""
        _OPENED.append([])
        try:
            report = validate.validate_snapshot(out or self.out, SNAPSHOTS["full"])
        finally:
            opened = {os.path.realpath(path) for path in _OPENED.pop()}
        self.assertTrue([path for path in opened if path.startswith(os.path.realpath(self.out))])
        self.assertEqual([path for path in opened if path.startswith(os.path.realpath(self.away))], [])
        return report

    def links(self, *names: str) -> None:
        """Hold that the findings are the links, and the line that says what was not compared."""
        report = self.check()
        self.assertEqual((report.code, report.notes), (1, []))
        self.assertEqual(report.findings[:-1],
                         [f"{name}: a symbolic link or a junction, and an export holds none" for name in names])
        self.assertTrue(report.findings[-1].startswith(NOT_COMPARED))

    def test_a_family_folder_outside(self) -> None:
        self.move_out("data/adrs")
        self.links("data/adrs")

    def test_an_entity_file_outside(self) -> None:
        self.move_out("data/adrs/ADR-0001.md")
        self.links("data/adrs/ADR-0001.md")

    def test_the_rules_file_outside(self) -> None:
        self.move_out("reference/rules.json")
        self.links("reference/rules.json")

    def test_the_folder_of_the_rules_outside(self) -> None:
        self.move_out("reference")
        self.links("reference")

    def test_the_other_files_are_still_compared(self) -> None:
        self.move_out("data/adrs")
        (self.out / "data/risks/RISK-001.md").unlink()
        (self.out / "notes.md").write_bytes(b"x\n")
        self.assertEqual([found.split(":")[0] for found in self.check().findings],
                         ["data/adrs", "notes.md", "data/risks/RISK-001.md", "data"])

    def test_an_extra_folder_outside(self) -> None:
        """A link whose name starts with a dot is a link too."""
        self.away.mkdir()
        (self.away / "x.md").write_bytes(b"x\n")
        self.link(self.away, self.out / "more")
        self.link(self.away, self.out / ".viewer")
        self.links(".viewer", "more")

    def test_links_that_lead_inside(self) -> None:
        self.link(self.out / "data" / "adrs", self.out / "near")
        self.link(self.out, self.out / "data" / "top")
        self.links("data/top", "near")

    def test_a_link_in_a_folder_that_is_not_checked(self) -> None:
        self.away.mkdir()
        for name in ("x", "y"):
            (self.away / name).write_bytes(b"x")
        (self.out / ".viewer").mkdir()
        self.link(self.away, self.out / ".viewer" / "away")
        report = self.check()
        self.assertEqual((report.code, report.findings), (0, []))
        self.assertEqual(report.notes, [
            ".viewer: not checked (a folder whose name starts with a dot), 1 files"])

    def test_many_links_in_each_folder(self) -> None:
        """Each folder has two links to the next one, so 2 to the power 40 paths lead to the last one."""
        for at in range(41):
            (self.out / "z" / str(at)).mkdir(parents=True)
        names = [f"z/{at}/{side}" for at in range(40) for side in "ab"]
        for name in names:
            self.link(self.out / "z" / str(int(name.split("/")[1]) + 1), self.out / name)
        self.links(*sorted(names))

    def test_a_folder_that_is_itself_a_link(self) -> None:
        self.link(self.out, self.tmp / "alias")
        self.assertEqual(self.check(self.tmp / "alias"), validate.Report(0, []))


class SameContentTest(FolderCase):
    """A folder that a person wrote in another way, with the same content, is clean."""

    def write(self, snapshot: Snapshot, change: Callable[[str, str], str]) -> validate.Report:
        for name, content in export.expected_files(snapshot, facts.rules(), None).items():
            (self.out / name).parent.mkdir(parents=True, exist_ok=True)
            (self.out / name).write_bytes(change(name, content.decode("utf-8")).encode("utf-8"))
        return validate.validate_snapshot(self.out, snapshot)

    def test_carriage_returns(self) -> None:
        report = self.write(SNAPSHOTS["hostile"], lambda _, text: text.replace("\n", "\r\n"))
        self.assertEqual(report, validate.Report(0, []))

    def test_no_empty_line_between_the_tables(self) -> None:
        """The names of the fields here are names of reference columns."""
        snapshot = SNAPSHOTS["full"]
        names = {item["column"] for item in facts.rules()["references"] if item["table"] == "risks"}
        rows = [{**row, "custom_attributes": json.dumps(dict.fromkeys(sorted(names), "x (left out)"))}
                for row in snapshot.tables["risks"]]
        snapshot = snapshot._replace(tables={**snapshot.tables, "risks": rows})
        report = self.write(snapshot, lambda name, text: text.replace("|\n\n| custom field", "|\n| custom field")
                            if name.startswith("data/risks/") else text)
        self.assertEqual(report, validate.Report(0, []))

    def test_a_change_of_layout_in_each_kind_of_file(self) -> None:
        """Each file differs from a fresh export, so the check follows each link, also to a hostile name."""
        for name in ("full", "hostile"):
            with self.subTest(name):
                report = self.write(SNAPSHOTS[name], lambda path, text: text.replace("\n\n", "\n\n\n", 1)
                                    if path.startswith("data/") else text)
                self.assertEqual(report, validate.Report(0, []))
                shutil.rmtree(self.out)

    def test_a_table_that_runs_to_the_end_of_the_file(self) -> None:
        """The file of the edges has no last newline here, so its last line is a row."""
        report = self.write(SNAPSHOTS["full"], lambda name, text: text.rstrip("\n")
                            if name == "data/trace-edges.md" else text)
        self.assertTrue((self.out / "data/trace-edges.md").read_bytes().endswith(b"|"))
        self.assertEqual(report, validate.Report(0, []))

    def test_a_value_that_looks_like_a_built_block(self) -> None:
        snapshot = SNAPSHOTS["sparse"]
        value = f"a\n{MARK}built name=table -->\n{MARK}built name=links -->\nb"
        tables = {**snapshot.tables, "packages": [{**snapshot.tables["packages"][0], "mvp_definition": value}],
                  "decisions": [{**row, "decision": value} for row in snapshot.tables["decisions"]]}
        self.assertEqual(self.write(snapshot._replace(tables=tables), lambda _, text: text), validate.Report(0, []))


class StoppedTest(FolderCase):
    """Each case gives code 2 and raises nothing. The last finding says what stopped the check."""

    def setUp(self) -> None:
        super().setUp()
        shutil.copytree(EXPORTS["sparse"], self.out)
        self.rules = self.out / "reference" / "rules.json"

    def stopped(self, report: validate.Report, word: str, *before: str) -> None:
        """Hold the code, the reason and the findings before it."""
        self.assertEqual(report.code, 2)
        self.assertEqual(report.findings[:-1], [f"{name}: the file differs from a fresh export" for name in before])
        self.assertTrue(report.findings[-1].startswith("the check could not run: "))
        self.assertIn(word, report.findings[-1])
        self.no_value(report.findings[-1], SNAPSHOTS["sparse"])

    def check(self, snapshot: Snapshot | None = None) -> validate.Report:
        return validate.validate_snapshot(self.out, snapshot or SNAPSHOTS["sparse"])

    def test_no_folder_and_no_rules(self) -> None:
        self.rules.unlink()
        self.stopped(self.check(), "rules.json")
        self.stopped(validate.validate(self.tmp / "absent", PACKAGES["sparse"]), "rules.json")

    def test_a_file_that_the_system_cannot_read(self) -> None:
        self.rules.unlink()
        self.rules.mkdir()
        self.stopped(self.check(), "rules.json")

    def test_a_folder_that_the_system_cannot_list(self) -> None:
        scandir = os.scandir

        def fail(path: str) -> object:
            if Path(path) == self.out / "data":
                raise PermissionError("no access")
            return scandir(path)

        with mock.patch("os.scandir", fail):
            self.stopped(self.check(), "no access")

    def test_an_engine_that_the_system_cannot_read(self) -> None:
        with mock.patch.object(facts, "rules", side_effect=PermissionError("no access")):
            self.stopped(self.check(), "no access")

    def test_rules_that_lack_a_key(self) -> None:
        for key in ("columns", "families", "references"):
            rules = facts.rules()
            del rules[key]
            self.rules.write_text(json.dumps(rules), encoding="utf-8")
            self.stopped(self.check(), "shape", "reference/rules.json")

    def test_the_findings_before_the_stop_stay(self) -> None:
        (self.out / ".gitattributes").write_bytes(b"x\n")
        (self.out / ".viewer").mkdir()
        with mock.patch.object(validate.mdparse, "parse", side_effect=PermissionError("no access")):
            report = self.check()
        self.stopped(report, "no access", ".gitattributes")
        self.assertEqual(len(report.notes), 1)

    def test_other_versions(self) -> None:
        rules = facts.rules()
        for value in ({**rules, "versions": {**rules["versions"], "engine": "x"}}, {**rules, "versions": None}, {}):
            self.rules.write_text(json.dumps(value), encoding="utf-8")
            self.stopped(self.check(), "versions")

    def test_a_store_that_source_refuses(self) -> None:
        self.stopped(validate.validate(self.out, self.tmp), "data folder")
        with mock.patch.object(source, "read", side_effect=source.Moved("x.jsonl")):
            self.stopped(validate.validate(self.out, PACKAGES["sparse"]), "x.jsonl")
        with mock.patch.object(source, "read", side_effect=PermissionError("no access")):
            self.stopped(validate.validate(self.out, PACKAGES["sparse"]), "no access")

    def test_a_store_that_the_writer_refuses(self) -> None:
        snapshot = SNAPSHOTS["sparse"]
        edges = [{**edge, "to_id": "DEC-404"} for edge in snapshot.tables["trace_edges"]]
        self.stopped(self.check(snapshot._replace(tables={**snapshot.tables, "trace_edges": edges})), "DEC-404")


class RefusalTest(FolderCase):
    def refused(self, package: Path, out: Path, word: str, pages: export.PagesFor | None = None) -> None:
        before = sorted(self.tmp.rglob("*"))
        with self.assertRaises(export.Refused) as caught:
            export.export_data(package, out, pages)
        self.assertIn(word, str(caught.exception))
        self.assertNotIn("\n", str(caught.exception))
        self.assertEqual(sorted(self.tmp.rglob("*")), before)

    def test_a_target_that_is_not_empty(self) -> None:
        self.out.mkdir()
        (self.out / "mine.txt").write_bytes(b"mine")
        self.refused(PACKAGES["sparse"], self.out, "empty")
        self.refused(PACKAGES["sparse"], self.out / "mine.txt", "empty")
        self.assertEqual((self.out / "mine.txt").read_bytes(), b"mine")

    def test_a_target_with_no_parent(self) -> None:
        self.refused(PACKAGES["sparse"], self.out / "a" / "b", "does not exist")

    def test_the_target_and_the_package_hold_each_other(self) -> None:
        package = self.tmp / "holder" / "sparse"
        shutil.copytree(PACKAGES["sparse"], package)
        for out in (package, package / "out", package / "data" / "out", package.parent, package.parent / "x" / ".."):
            self.refused(package, out, "each other")

    def test_a_store_that_source_refuses(self) -> None:
        self.refused(self.tmp / "absent", self.out, "data folder")
        with mock.patch.object(source, "read", side_effect=source.Moved("x.jsonl")):
            self.refused(PACKAGES["sparse"], self.out, "x.jsonl")

    def test_an_engine_with_no_version(self) -> None:
        with mock.patch.object(Path, "read_text", side_effect=FileNotFoundError):
            nothing = srv._plugin_version()  # the engine's own answer when it cannot read its manifest
        with mock.patch.object(srv, "_plugin_version", return_value=nothing):
            self.refused(PACKAGES["sparse"], self.out, "version")

    def test_a_page_with_a_wrong_path(self) -> None:
        for name in ("data/x.md", "Data/x.md", "reference/x.md", "data", "../x.md", "guide/../../x.md", "/x.md",
                     "C:/x.md", "guide\\x.md", ".obsidian/x.md", ".gitattributes", "guide//x.md", "guide/", "", "a\n",
                     "data./package.md", "guide./x.md", "guide/x.", "guide/x.."):
            with self.subTest(name):
                self.refused(PACKAGES["sparse"], self.out, "a page", lambda _, name=name: {name: b"x\n"})

    def test_a_target_that_is_a_link(self) -> None:
        """The parent of the target can be reached through a link. The target itself cannot be one."""
        real = self.tmp / "real"
        real.mkdir()
        make_link(self, real, self.out)
        self.refused(PACKAGES["sparse"], self.out, "link")
        with self.assertRaises(export.Refused) as caught:
            export.init(self.out, "new-one", "T", "rnd")
        self.assertIn("link", str(caught.exception))
        self.assertEqual(list(real.iterdir()), [])
        export.export_data(PACKAGES["sparse"], self.out / "new")
        self.assertTrue((real / "new" / "reference" / "manifest.json").is_file())

    def test_the_access_rights_are_those_of_a_plain_folder(self) -> None:
        has_icacls = shutil.which("icacls") is not None
        if has_icacls:  # the parent gives a right to the group of the users, which has this one number
            subprocess.run(["icacls", str(self.tmp), "/grant", "*S-1-5-32-545:(OI)(CI)R"], capture_output=True,
                           check=True)
        plain = self.tmp / "plain"
        (plain / "data").mkdir(parents=True)
        (plain / "data" / "package.md").write_bytes(b"x\n")
        export.export_data(PACKAGES["sparse"], self.out)
        for name in ("", "data", "data/package.md"):
            self.assertEqual((self.out / name).stat().st_mode, (plain / name).stat().st_mode, name)
        if not has_icacls:
            self.skipTest("this system has no icacls")
        for name in ("", "data", "data/package.md"):
            rights = [subprocess.run(["icacls", str(path)], capture_output=True, check=True).stdout
                      .replace(os.fsencode(path), b"").split() for path in (plain / name, self.out / name)]
            self.assertTrue(rights[0] == rights[1], f"the access rights of the folder differ: {name!r}")

    def test_a_rename_that_fails(self) -> None:
        """The empty folder of the user stays, and nothing is left beside it."""
        self.out.mkdir()
        with mock.patch.object(Path, "rename", side_effect=PermissionError("no access")):
            with self.assertRaises(PermissionError):
                export.export_data(PACKAGES["sparse"], self.out)
        self.assertEqual(list(self.tmp.rglob("*")), [self.out])

    def test_a_page_function_that_fails(self) -> None:
        with self.assertRaises(ZeroDivisionError):
            export.export_data(PACKAGES["sparse"], self.out, lambda _: {"index.md": bytes(1 // 0)})
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_a_failure_after_some_files(self) -> None:
        """One name is a folder and a file, so the system refuses it. The files of `data/` come before it."""
        written = []
        write_bytes = Path.write_bytes

        def spy(path: Path, content: bytes) -> int:
            count = write_bytes(path, content)
            written.append(path)
            return count

        with mock.patch.object(Path, "write_bytes", spy), self.assertRaises(OSError):
            export.export_data(PACKAGES["sparse"], self.out, lambda _: {"guide": b"x\n", "guide/x.md": b"x\n"})
        self.assertGreater(len(written), 0)
        self.assertEqual(list(self.tmp.iterdir()), [])


class InitTest(FolderCase):
    def setUp(self) -> None:
        super().setUp()
        self.system = self.tmp / "system"  # the folder of the system for temporary files
        self.system.mkdir()
        patch = mock.patch.object(tempfile, "tempdir", str(self.system))
        patch.start()
        self.addCleanup(patch.stop)

    def left_nothing(self, *names: str) -> None:
        self.assertIsNone(srv._CURRENT)
        self.assertEqual(list(self.system.iterdir()), [])
        self.assertEqual({path.name for path in self.tmp.iterdir()}, {"system", *names})

    def test_a_new_package(self) -> None:
        root = srv.PACKAGE_ROOT
        snapshot = export.init(self.out, "new-one", "A new package", "rnd", pages_for)
        self.left_nothing("out")
        self.assertEqual(srv.PACKAGE_ROOT, root)
        files = contents(self.out)
        for family in facts.rules()["families"]:
            self.assertIn(f"data/{family['table']}.md", files)
            self.assertEqual(snapshot.tables[family["table"]], [])
        self.assertFalse([name for name in files if LEFT_OUT_TABLE in name])
        self.assertTrue(snapshot.tables["entity_types"] == SNAPSHOTS["sparse"].tables["entity_types"])
        self.assertEqual(files["data/registry.md"].count(f"{MARK}record".encode("ascii")),
                         len(snapshot.tables["entity_types"]))
        for line in ("| name | new-one |", "| title | A new package |", "| profile | rnd |"):
            self.assertIn(f"\n{line}\n", files["data/package.md"].decode("utf-8"))
        self.assertEqual(validate.validate_snapshot(self.out, snapshot, pages_for), validate.Report(0, []))

    def test_a_refusal_of_the_engine(self) -> None:
        for name, profile in (("Bad Name", "rnd"), ("../x", "rnd"), ("ok", "nonsense")):
            root = srv.PACKAGE_ROOT
            with self.assertRaises(export.Refused) as caught:
                export.init(self.out, name, "T", profile)
            self.assertEqual(srv.PACKAGE_ROOT, root)
            with tempfile.TemporaryDirectory() as other, mock.patch.object(srv, "PACKAGE_ROOT", Path(other)):
                reason = srv.package_create(name, "T", profile)["error"]
            self.assertEqual(str(caught.exception), " ".join(reason.split()))
            self.left_nothing()

    def test_a_failure_inside_the_engine(self) -> None:
        create = srv.package_create

        def fail(*args: str) -> dict:
            self.assertTrue(create(*args)["ok"])
            raise PermissionError("no access")

        with mock.patch.object(srv, "package_create", fail), self.assertRaises(PermissionError):
            export.init(self.out, "new-one", "T", "rnd")
        self.left_nothing()

    def test_a_close_that_did_not_write(self) -> None:
        close = srv.package_close
        with mock.patch.object(srv, "package_close", lambda: {**close(), "warning": "not each\ntable"}):
            with self.assertRaises(export.Refused) as caught:
                export.init(self.out, "new-one", "T", "rnd")
        self.assertEqual(str(caught.exception), "not each table")
        self.left_nothing()

    def test_a_target_that_is_not_empty(self) -> None:
        with self.assertRaises(export.Refused):
            export.init(self.tmp, "new-one", "T", "rnd")
        self.left_nothing()

    def test_a_package_that_is_open_stays_open(self) -> None:
        with fixtures._package(self.tmp / "mine", "mine", "Mine"):
            current = srv._CURRENT
            with self.assertRaises(export.Refused):
                export.init(self.out, "new-one", "T", "rnd")
            self.assertIs(srv._CURRENT, current)
        self.left_nothing("mine")


if __name__ == "__main__":
    unittest.main()
