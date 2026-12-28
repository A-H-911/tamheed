"""The export and its validation (plan 264, T7). FORMAT.md is the contract.

A test never prints the text of a row: it names the file, the table or the fixture.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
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
from tamheed_md import (LEFT_OUT_TABLE, MARK, PREVIEW_RECORD, Files, Snapshot, anchor, block_heading,  # noqa: E402
                        codec, export, facts, file_name, link_target, preview, product, rebuild, source, validate)

srv = fixtures.srv
PAGES: Files = {"index.md": b"# Index\n", "guide/families/adrs.md": b"# ADRs\n"}
NOT_COMPARED = "data: the rows and the built blocks were not compared"
SECRET = "Kestrel" # a word that a test writes into a value, and that no finding can hold
# What each fixture gives as notes. A fixture that is not here gives none.
NOTES = {"hostile": [
    'data/requirements/FR-043.md: a link to "field owner of FR-043" lands on another heading',
    'data/requirements/FR-044.md: a link to "rationale of FR-044" lands on another heading']}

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


def long_cell(file: str, heading: str, shown: str) -> str:
    """Give the cell of a value that has a block with this heading."""
    return f"[{shown}]({link_target(file)}#{anchor(heading)})"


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

    def write(self, snapshot: Snapshot, change: Callable[[str, str], str]) -> validate.Report:
        """Write the export of a snapshot with a change to the text of each file, and validate it."""
        for name, content in export.expected_files(snapshot, facts.rules(), None).items():
            (self.out / name).parent.mkdir(parents=True, exist_ok=True)
            (self.out / name).write_bytes(change(name, content.decode("utf-8")).encode("utf-8"))
        return validate.validate_snapshot(self.out, snapshot)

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
                self.assertEqual(validate.validate(EXPORTS[name], package),
                                 validate.Report(0, [], NOTES.get(name, [])))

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
        heading = block_heading("column", column, row["id"])
        self.cell(name, column, long_cell(f"{row['id']}.md", heading, f"{written.text}\u2026"))
        with (self.out / name).open("ab") as file:
            file.write(f"\n## Long texts\n\n### {heading}\n\n{MARK}value column={column} -->\n{written.text}\n"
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
        heading = block_heading("column", "entity_type", "x")  # the value itself can have no heading
        cell = long_cell("omissions.md", heading, "(fenced)")
        self.edit("data/omissions.md", r"^\| entity_type \| [^\n]* \|$", f"| entity_type | {cell} |")
        with (self.out / "data/omissions.md").open("ab") as file:
            file.write(f'\n## Long texts\n\n### {heading}\n\n'
                       f'{MARK}value column=entity_type record=x -->\n```json\n"\\ud800"\n```\n'
                       f"{MARK}end column=entity_type record=x -->\n".encode("ascii"))
        report = validate.validate_snapshot(self.out, self.snapshot)
        self.assertEqual(report.code, 1)
        self.assertEqual(len(report.findings), 2)
        self.assertTrue(report.findings[0].startswith("data/omissions.md, line "))
        self.assertTrue(report.findings[0].endswith("(link)"))
        self.assertTrue(report.findings[1].startswith(NOT_COMPARED))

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

    def test_carriage_returns(self) -> None:
        report = self.write(SNAPSHOTS["hostile"], lambda _, text: text.replace("\n", "\r\n"))
        self.assertEqual(report, validate.Report(0, [], NOTES["hostile"]))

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
                self.assertEqual(report, validate.Report(0, [], NOTES.get(name, [])))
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


class PreviewTest(FolderCase):
    """The cell of a long text: its preview must fit the text."""

    FILE = "data/requirements/FR-002.md"
    TEXT = "The system drafts one reply for each email that a person sends to the team. " * 3 + "It ends here."

    def store(self, text: str) -> Snapshot:
        """Give the snapshot of `full` with this statement in FR-002."""
        tables = SNAPSHOTS["full"].tables
        rows = [{**row, "statement": text} if row["id"] == "FR-002" else row for row in tables["requirements"]]
        return SNAPSHOTS["full"]._replace(tables={**tables, "requirements": rows})

    def check(self, text: str, old: str, new: str, *starts: str) -> None:
        """Replace one place of the file, and hold the start of each finding. No case gives a note."""
        def change(name: str, content: str) -> str:
            if name != self.FILE:
                return content
            self.assertEqual(content.count(old), 1)
            return content.replace(old, new)

        report = self.write(self.store(text), change)
        self.assertEqual((report.code, report.notes), (1 if starts else 0, []))
        self.assertEqual(len(report.findings), len(starts), report.findings)
        for found, start in zip(report.findings, starts):
            self.assertTrue(found.startswith(start), found)
            self.no_value(found, self.store(text))

    def finding(self) -> str:
        """Give the finding for the cell of the statement, with the line where the cell now is."""
        lines = export.expected_files(self.store(self.TEXT), facts.rules(), None)[self.FILE].decode("utf-8").split("\n")
        line = next(at for at, text in enumerate(lines, 1) if text.startswith("| statement |"))
        return f"{self.FILE}, line {line}: the preview of statement of FR-002 does not fit its text"

    VALUE = f"{FILE}: table requirements, id FR-002, column statement: the value differs"

    def test_a_text_that_changes_at_its_end(self) -> None:
        self.check(self.TEXT, "It ends here.", "It ends there.", self.VALUE)

    def test_a_text_that_changes_at_its_start(self) -> None:
        self.check(self.TEXT, f"\n{self.TEXT}\n", f"\n{SECRET}{self.TEXT}\n", self.VALUE, self.finding())

    def test_the_length_of_a_preview(self) -> None:
        full = f"[{preview(self.TEXT, PREVIEW_RECORD)}\u2026]"
        for shown, starts in ((self.TEXT[:40], ()), (self.TEXT[:39], (self.finding(),)), ("", (self.finding(),)),
                              (self.TEXT[:39] + "X", (self.finding(),))):
            with self.subTest(len(shown)):
                self.check(self.TEXT, full, f"[{shown}\u2026]", *starts)

    def test_a_short_text(self) -> None:
        """A short text with two lines has a block. Its whole preview is enough, and a part of it is not."""
        self.check("One.\nTwo.", "[One. Two.\u2026]", "[One. Two.\u2026]")
        self.check("One.\nTwo.", "[One. Two.\u2026]", "[One.\u2026]", self.finding())


class LostLinkTest(FolderCase):
    """A link that lands on another heading gives a note, and the code stays."""

    def notes(self, *headings: str, **values: str) -> None:
        """Hold the headings of FR-002 that a note names, for these values of its columns."""
        tables = SNAPSHOTS["full"].tables
        rows = [{**row, **values} if row["id"] == "FR-002" else row for row in tables["requirements"]]
        snapshot = SNAPSHOTS["full"]._replace(tables={**tables, "requirements": rows})
        self.assertEqual(self.write(snapshot, lambda _, text: text), validate.Report(0, [], [
            f'data/requirements/FR-002.md: a link to "{heading}" lands on another heading' for heading in headings]))

    def test_a_stored_heading_that_equals_a_generated_one(self) -> None:
        for line in ("### rationale of FR-002", "# RATIONALE of fr-002", "######\trationale of FR-002  ",
                     "   ### rationale of FR-002", "### rationale of FR-002 ###", "# \trationale of FR-002\t# ",
                     "```\n# rationale of FR-002\n```"):
            with self.subTest(line):
                self.notes("rationale of FR-002", statement=f"a\n{line}\nb", rationale="c\nd")

    def test_a_line_that_is_no_such_heading(self) -> None:
        for line in ("rationale of FR-002", "###rationale of FR-002", "####### rationale of FR-002",
                     "### rationale of FR-001", "### the rationale of FR-002", "### title of FR-002",
                     "    ### rationale of FR-002", "\t### rationale of FR-002", "### rationale of FR-002###",
                     "### rationale of FR-002 ### x", "###", "### ###", ""):
            with self.subTest(line):
                self.notes(statement=f"a\n{line}\nb", rationale="c\nd")

    def test_a_heading_line_after_the_heading_of_the_block(self) -> None:
        """The heading of the block comes first, so the link lands on it."""
        self.notes(statement="a\n### statement of FR-002\nb")
        self.notes(statement="a\nb", rationale="c\n### statement of FR-002\n### rationale of FR-002")

    def test_a_long_line_takes_no_time(self) -> None:
        for line in ("#" * 200_000, "# " + "# " * 200_000 + "x", "# " + " \t" * 200_000 + "x"):
            self.assertNotEqual(validate._heading_text(line), "x of y")

    def test_a_heading_in_a_fenced_block(self) -> None:
        """The value holds marker text, so a fence holds it, and a viewer shows its lines as code."""
        self.notes(statement=f"{MARK}\n### rationale of FR-002", rationale="c\nd")

    def test_two_keys_that_differ_in_letter_case(self) -> None:
        """The first heading wins, so the note names each later one."""
        fields = {"Owner": "a\nb", "owner": "c\nd", "OWNER": "e\nf", "other": "g\nh"}
        self.notes("field owner of FR-002", "field OWNER of FR-002", custom_attributes=json.dumps(fields))

    def test_two_causes_give_one_note(self) -> None:
        fields = {"Owner": "### field owner of FR-002\n### field owner of FR-002", "owner": "a\nb"}
        self.notes("field owner of FR-002", custom_attributes=json.dumps(fields))

    def test_a_heading_of_another_file(self) -> None:
        self.notes(statement="### statement of FR-001\nb")


class AloneFolder(FolderCase):
    """A test with a copy of the export of `full` and its pages, and no store."""

    FILE = "data/requirements/FR-001.md"
    RULES, MANIFEST = "reference/rules.json", "reference/manifest.json"
    OLD = f"{MANIFEST}: older than the folder, and rebuild writes it again"
    pages: Files

    @classmethod
    def setUpClass(cls) -> None:
        cls.pages = product.pages_for(SNAPSHOTS["full"])

    def setUp(self) -> None:
        super().setUp()
        shutil.copytree(EXPORTS["full"], self.out)
        for name, content in self.pages.items():
            (self.out / name).parent.mkdir(parents=True, exist_ok=True)
            (self.out / name).write_bytes(content)

    def edit(self, name: str, old: str, new: str) -> None:
        text = (self.out / name).read_bytes().decode("utf-8")
        self.assertEqual(text.count(old), 1, name)
        (self.out / name).write_bytes(text.replace(old, new).encode("utf-8"))

    def versions(self) -> None:
        """Give the folder the engine version of another release."""
        for name in (self.RULES, self.MANIFEST):
            value = json.loads((self.out / name).read_bytes())
            value["versions"]["engine"] = "0.0.1"
            (self.out / name).write_text(json.dumps(value), encoding="utf-8")

    def check(self, code: int, *findings: str, notes: tuple[str, ...] = ()) -> None:
        before = contents(self.out)
        report = validate.validate(self.out, pages_for=product.pages_for)
        self.assertEqual(report, validate.Report(code, list(findings), list(notes)))
        for line in (*report.findings, *report.notes):
            self.assertNotIn(SECRET, line)
            self.assertTrue(line.isascii() and line.isprintable())
        self.assertTrue(contents(self.out) == before, "the check changed the folder")


class AloneTest(AloneFolder):
    """A folder with no store is compared with its own records."""

    def rebuilt(self) -> None:
        """Hold that the folder is clean after a rebuild."""
        self.assertEqual(rebuild.rebuild(self.out, product.pages_for).code, 0)
        self.check(0)

    def test_a_fresh_export(self) -> None:
        for name, folder in EXPORTS.items():
            with self.subTest(name):
                self.assertEqual(validate.validate(folder), validate.Report(0, [], NOTES.get(name, [])))
        self.check(0)

    def test_a_value_that_changes_at_its_end(self) -> None:
        end = f"\n{MARK}end column=statement -->"
        self.edit(self.FILE, end, f"\n{SECRET}{end}")
        self.check(0)
        report = validate.validate(self.out, PACKAGES["full"], product.pages_for)
        self.assertEqual((report.code, report.notes), (1, []))
        self.assertEqual(report.findings, [
            f"{self.FILE}: table requirements, id FR-001, column statement: the value differs from the store"])

    def test_a_value_that_changes_at_its_start(self) -> None:
        start = f"{MARK}value column=statement -->\n"
        self.edit(self.FILE, start, f"{start}{SECRET} ")
        lines = (self.out / self.FILE).read_text(encoding="utf-8").split("\n")
        line = next(at for at, text in enumerate(lines, 1) if text.startswith("| statement |"))
        self.check(1, "data/requirements.md: the built block table is stale",
                   f"{self.FILE}, line {line}: the preview of statement of FR-001 does not fit its text")
        self.rebuilt()

    def test_a_new_record(self) -> None:
        text = (self.out / "data/risks/RISK-001.md").read_text(encoding="utf-8")
        (self.out / "data/risks/RISK-777.md").write_bytes(text.replace("RISK-001", "RISK-777").encode("utf-8"))
        self.check(1, "index.md: the file differs from a fresh export", "data/risks.md: the built block table is stale",
                   notes=(self.OLD,))
        self.rebuilt()

    def test_a_manifest_that_differs(self) -> None:
        """Alone it gives a note and the code 0. With a store it is a finding."""
        self.edit(self.MANIFEST, '"risks": 1', '"risks": 7')
        self.check(0, notes=(self.OLD,))
        self.assertEqual(validate.validate(self.out, PACKAGES["full"], product.pages_for), validate.Report(
            1, [f"{self.MANIFEST}: the file differs from a fresh export"]))

    def test_a_left_out_reference_that_a_person_replaced(self) -> None:
        """The note of `folder_snapshot` is a note of the report."""
        name = "data/defects/DEF-002.md"
        text = (self.out / name).read_text(encoding="utf-8")
        text, count = re.subn(r"^\| found_in \| [^\n]* \|$", "| found_in |  |", text, flags=re.MULTILINE)
        self.assertEqual(count, 1)
        (self.out / name).write_bytes(text.encode("utf-8"))
        own = rebuild.folder_snapshot(self.out)[1]
        self.assertEqual(len(own), 1)
        report = validate.validate(self.out, pages_for=product.pages_for)
        self.assertEqual(report.notes, [*own, self.OLD])

    def cell(self, name: str, column: str, new: str) -> str:
        """Write a cell. Give the finding for a reference there that names no record."""
        text = (self.out / name).read_text(encoding="utf-8")
        text, count = re.subn(rf"^\| {column} \| [^\n]* \|$", lambda _: f"| {column} | {new} |", text,
                              flags=re.MULTILINE)
        self.assertEqual(count, 1, name)
        (self.out / name).write_bytes(text.encode("utf-8"))
        table, entity_id = name[:-len(".md")].split("/")[1:]
        return f"{name}: table {table}, id {entity_id}, column {column}: the link has no file"

    def test_a_reference_that_names_no_record(self) -> None:
        (self.out / ".viewer").mkdir()
        notes = (".viewer: not checked (a folder whose name starts with a dot), 0 files",)
        one = self.cell("data/acceptance_criteria/AC-001.md", "requirement_id", "[FR-404](../requirements/FR-404.md)")
        self.check(1, one, validate._NOT_COMPARED, notes=notes)
        two = self.cell("data/defects/DEF-001.md", "found_in", "[SL-404](../slices/SL-404.md)")
        self.check(1, one, two, validate._NOT_COMPARED, notes=notes)

    def test_a_reference_to_a_record_of_another_family(self) -> None:
        """The folder has the id, and not in the family that the column asks for."""
        found = self.cell("data/acceptance_criteria/AC-001.md", "requirement_id", "[SL-001](../requirements/SL-001.md)")
        self.check(1, found, validate._NOT_COMPARED)

    def test_an_edge_that_names_no_record(self) -> None:
        name = "data/trace-edges.md"
        text = (self.out / name).read_text(encoding="utf-8")
        old = next(line for line in text.split("\n") if "(decisions/DEC-001.md)" in line)
        self.edit(name, old, old.replace("DEC-001", "DEC-404"))
        column = "from_id" if old.startswith("| [DEC-001]") else "to_id"
        found = (f"{name}, line {text.split(chr(10)).index(old) + 1}: table trace_edges, column {column}:"
                 " the link has no file")
        self.check(1, found, validate._NOT_COMPARED)
        content = (self.out / name).read_bytes()
        (self.out / name).write_bytes(content.replace(b"\n", b"\r\n"))
        self.check(1, found, validate._NOT_COMPARED)

    def test_a_left_out_cell_that_the_manifest_does_not_list(self) -> None:
        """The cell of DEF-002 is a left-out reference that the manifest lists, so it gives no finding."""
        self.assertIn(("defects", "DEF-002", "found_in"), {item[:3] for item in SNAPSHOTS["full"].left_out})
        self.check(1, self.cell("data/defects/DEF-001.md", "found_in", "RPT-9 (left out)"), validate._NOT_COMPARED)

    def test_a_reference_that_names_no_record_and_other_versions(self) -> None:
        self.versions()
        self.cell("data/defects/DEF-001.md", "found_in", "RPT-9 (left out)")
        self.check(2, f"the check could not run: the versions in {self.RULES} are not the versions of this build")

    def test_a_malformed_file(self) -> None:
        (self.out / ".viewer").mkdir()
        self.edit(self.FILE, "# FR-001\n\n", f"# {SECRET}\n\n")
        self.check(1, f"{self.FILE}, line 1: the file is not in the format (heading)", validate._NOT_COMPARED,
                   notes=(".viewer: not checked (a folder whose name starts with a dot), 0 files",))

    def test_a_folder_with_a_link(self) -> None:
        (self.tmp / "away").mkdir()
        make_link(self, self.tmp / "away", self.out / "near")
        self.check(2, "the check could not run: near: a symbolic link or a junction, and an export holds none")

    def test_a_folder_with_a_dot(self) -> None:
        (self.out / ".viewer").mkdir()
        self.check(0, notes=(".viewer: not checked (a folder whose name starts with a dot), 0 files",))

    def test_another_engine_version(self) -> None:
        self.versions()
        self.check(2, f"the check could not run: the versions in {self.RULES} are not the versions of this build")
        self.rebuilt()

    def test_another_engine_version_and_a_malformed_file(self) -> None:
        """The versions come before each other comparison, as with a store."""
        self.versions()
        self.edit(self.FILE, "# FR-001\n\n", f"# {SECRET}\n\n")
        self.check(2, f"the check could not run: the versions in {self.RULES} are not the versions of this build")

    def test_a_folder_that_is_refused(self) -> None:
        (self.out / self.MANIFEST).unlink()
        self.check(2, f"the check could not run: {self.MANIFEST}: the file is absent")
        self.assertEqual(validate.validate(self.tmp / "absent"), validate.Report(
            2, ["the check could not run: the target is not a folder"]))

    def test_a_fault_of_the_system(self) -> None:
        with mock.patch.object(facts, "rules", side_effect=PermissionError("no access")):
            self.check(2, "the check could not run: no access")

    def test_a_text_with_no_utf_8_form(self) -> None:
        (self.out / ".viewer").mkdir()
        manifest = json.loads((self.out / self.MANIFEST).read_bytes())
        manifest["left_out"][0]["reason"] = "\ud800"
        (self.out / self.MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
        self.check(2, "the check could not run: a text of the folder has no UTF-8 form",
                   notes=(".viewer: not checked (a folder whose name starts with a dot), 0 files",))


class FixedRulesTest(AloneFolder):
    """A folder alone is tested with the rules of `reference/rules.json`."""

    ALLOWED = "the value is not one that the schema allows"
    EMPTY = "the column must have a value"
    RELATION = "table trace_edges, column relation: the relation does not fit its two ends"

    def record(self, name: str, column: str, new: str) -> str:
        """Write a cell and give the place of a finding there."""
        text = (self.out / name).read_text(encoding="utf-8")
        text, count = re.subn(rf"^\| {column} \| [^\n]* \|$", lambda _: f"| {column} | {new} |", text,
                              flags=re.MULTILINE)
        self.assertEqual(count, 1, name)
        (self.out / name).write_bytes(text.encode("utf-8"))
        table, entity_id = name[:-len(".md")].split("/")[1:]
        return f"{name}: table {table}, id {entity_id}, column {column}"

    def after(self, *findings: str) -> None:
        """Hold the findings after a rebuild: the built text is right then, and each fault stays."""
        self.assertEqual(rebuild.rebuild(self.out, product.pages_for).code, 0)
        self.check(1 if findings else 0, *findings)

    def test_a_status_that_does_not_exist(self) -> None:
        place = self.record("data/requirements/FR-002.md", "lifecycle_status", SECRET)
        self.after(f"{place}: {self.ALLOWED}")

    def test_the_folder_is_still_compared(self) -> None:
        place = self.record("data/requirements/FR-002.md", "priority", "x")[:-len("priority")]
        self.record("data/requirements/FR-002.md", "source_kind", SECRET)
        self.check(1, f"{place}source_kind: {self.ALLOWED}", "data/requirements.md: the built block table is stale")

    def test_an_integer_that_is_not_allowed(self) -> None:
        place = self.record("data/requirements/FR-002.md", "mvp", "2")
        self.after(f"{place}: {self.ALLOWED}")

    def test_a_mode_with_a_pattern(self) -> None:
        fault = f"data/package.md: table packages, id full, column mode: {self.ALLOWED}"
        for mode, findings in (("stage:3", ()), ("plan", ()), ("stagex", (fault,)), ("Stage:3", (fault,))):
            with self.subTest(mode):
                text = (self.out / "data/package.md").read_text(encoding="utf-8")
                text = re.sub(r"^\| mode \| [^\n]* \|$", f"| mode | {mode} |", text, flags=re.MULTILINE)
                (self.out / "data/package.md").write_bytes(text.encode("utf-8"))
                self.after(*findings)

    def test_a_column_with_no_value(self) -> None:
        """A default of the schema does not fill the cell, and a column that can be null gives nothing."""
        place = self.record("data/requirements/FR-002.md", "lifecycle_status", "")
        self.record("data/requirements/FR-002.md", "source_kind", "brief")
        self.record("data/requirements/FR-002.md", "disposition", "")
        self.after(f"{place}: {self.EMPTY}")

    def test_the_files_with_many_records(self) -> None:
        self.edit("data/omissions.md", "| reason | The team holds no standup. |", "| reason |  |")
        text = (self.out / "data/registry.md").read_text(encoding="utf-8")
        type_id = re.search(r"^\| type_id \| ([^\n]*) \|$", text, flags=re.MULTILINE).group(1)
        text = re.sub(r"^\| generation_class \| [^\n]* \|$", f"| generation_class | {SECRET} |", text, count=1,
                      flags=re.MULTILINE)
        (self.out / "data/registry.md").write_bytes(text.encode("utf-8"))
        self.after(f"data/registry.md: table entity_types, id {type_id}, column generation_class: {self.ALLOWED}",
                   f"data/omissions.md: table omissions, id standup-report, column reason: {self.EMPTY}")

    def test_an_id_that_fits_no_pattern(self) -> None:
        """`FR-[0-9]*` asks for one digit, and then it takes each text. So `FR-1x` is right in SQLite too."""
        text = (self.out / "data/requirements/FR-002.md").read_text(encoding="utf-8")
        for name in ("FR-1x", "FR-x1", "fr-7"):
            (self.out / f"data/requirements/{name}.md").write_bytes(text.replace("FR-002", name).encode("utf-8"))
        self.after(*(f"data/requirements/{name}.md: table requirements, id {name}, column id:"
                     " the id does not fit a pattern of its family" for name in ("FR-x1", "fr-7")))

    def test_two_faults_in_one_record(self) -> None:
        name = "data/requirements/FR-002.md"
        one, two = self.record(name, "title", ""), self.record(name, "lifecycle_status", SECRET)
        self.after(f"{one}: {self.EMPTY}", f"{two}: {self.ALLOWED}")

    def add_edge(self, start: str, end: str, relation: str) -> str:
        """Add an edge at the end of the table, and give its row."""
        row = f"| [{start.split('/')[1]}]({start}.md) | [{end.split('/')[1]}]({end}.md) | {relation} |"
        with (self.out / "data/trace-edges.md").open("ab") as file:
            file.write(f"{row}\n".encode("ascii"))
        return row

    def line(self, row: str) -> int:
        return (self.out / "data/trace-edges.md").read_text(encoding="utf-8").split("\n").index(row) + 1

    def test_a_relation_that_does_not_fit(self) -> None:
        one, two = "requirements/FR-001", "requirements/FR-002"
        for start, end, relation, right in (
                (one, two, "tests", False), (one, two, SECRET, False), (one, "decisions/DEC-001", "supersedes", False),
                (one, two, "supersedes", True), (one, "decisions/DEC-001", "relates_to", True),
                (one, two, "derives_from", True)):
            with self.subTest(relation, right=right):
                before = contents(self.out)
                row = self.add_edge(start, end, relation)
                self.assertEqual(rebuild.rebuild(self.out, product.pages_for).code, 0)
                self.check(*((0,) if right else (1, f"data/trace-edges.md, line {self.line(row)}: {self.RELATION}")))
                for name, content in before.items():
                    (self.out / name).write_bytes(content)

    def test_the_sides_of_a_relation(self) -> None:
        for rule, right in (({"from": "ANY", "to": ["risk"]}, True), ({"from": ["risk"], "to": "ANY"}, False),
                            ("ANY", True), ("SAME_TYPE", False), (None, False)):
            self.assertIs(validate._relation_fits(rule, "test", "risk"), right)

    def test_a_reference_that_names_no_record_and_a_fault(self) -> None:
        """The edge with the lost end has one finding, and each other fault has its own."""
        place = self.record("data/requirements/FR-002.md", "lifecycle_status", SECRET)
        lost = self.line(self.add_edge("requirements/FR-404", "requirements/FR-001", "tests"))
        self.check(1, f"data/trace-edges.md, line {lost}: table trace_edges, column from_id: the link has no file",
                   f"{place}: {self.ALLOWED}", validate._NOT_COMPARED)

    def test_a_check_that_stops_keeps_the_faults(self) -> None:
        place = self.record("data/requirements/FR-002.md", "lifecycle_status", SECRET)
        with mock.patch.object(export, "expected_files", side_effect=export.Refused("no")):
            self.check(2, f"{place}: {self.ALLOWED}", "the check could not run: no")

    def test_a_store_gives_no_such_finding(self) -> None:
        self.record("data/requirements/FR-002.md", "lifecycle_status", SECRET)
        report = validate.validate(self.out, PACKAGES["full"], product.pages_for)
        self.assertEqual(report.findings, ["data/requirements/FR-002.md: table requirements, id FR-002,"
                                           " column lifecycle_status: the value differs from the store"])

    def test_the_patterns_are_those_of_sqlite(self) -> None:
        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        rules = facts.rules()
        patterns = {"a?c", "[^a-c]x", "*", "a*c*", *(item for found in rules["id_patterns"].values() for item in found),
                    *(item for found in rules["allowed_patterns"].values() for more in found.values()
                      for item in more)}
        for pattern in patterns:
            for text in ("", "abc", "ABC", "dx", "ax", "a\nc", "FR-1", "FR-1x", "FR-x", "fr-1", "NFR-12", "ADR-0001",
                         "ADR-00012", "stage:", "stage:3", "stagex", "SL-1\n"):
                answer = connection.execute("SELECT ? GLOB ?", (text, pattern)).fetchone()[0]
                self.assertEqual(validate._fits(text, [pattern]), bool(answer), (text, pattern))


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
