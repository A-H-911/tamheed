"""The command `rebuild` (plan 264). FORMAT.md, section 15, is the contract.

A test never prints the text of a row: it names the file, the table or the fixture.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fixtures  # noqa: E402
from tamheed_md import (MARK, Files, LeftOut, Snapshot, export, facts, mdparse, product, rebuild,  # noqa: E402
                        source, validate)

SECRET = "Kestrel"  # a word that a test writes into a value, and that no reason can hold
RULES, MANIFEST = "reference/rules.json", "reference/manifest.json"
STATEMENT = "data/requirements/FR-001.md"
DEFECT = "data/defects/DEF-002.md"  # its cell `found_in` names a standup report
VALUE = f"{MARK}value column=statement -->\n"

_TMP: tempfile.TemporaryDirectory
EXPORTS: dict[str, Path] = {}  # each one has the guide pages
SNAPSHOTS: dict[str, Snapshot] = {}


def setUpModule() -> None:
    """Build and export each fixture one time. A test that changes a folder takes a copy."""
    global _TMP
    _TMP = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(_TMP.cleanup)
    root = Path(_TMP.name)
    for name, build in fixtures.ALL.items():
        package = build(root / "packages")
        SNAPSHOTS[name] = source.read(package)
        EXPORTS[name] = root / f"out-{name}"
        export.export_data(package, EXPORTS[name], product.pages_for)


def contents(folder: Path) -> Files:
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def own_snapshot(out: Path) -> Snapshot:
    """Give the snapshot of the records of a folder, with no code of `rebuild`."""
    tables = mdparse.parse(out)
    known = {row["type_id"] for row in tables["entity_types"]}
    left_out = [LeftOut(**item) for item in json.loads((out / MANIFEST).read_bytes())["left_out"]]
    return Snapshot(tables, left_out, {family["table"]: "registered" if family["type"] in known else "not-registered"
                                       for family in facts.rules()["families"]})


class FolderCase(unittest.TestCase):
    """A test with its own copy of the export of `full`."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.tmp = Path(holder.name)
        self.out = self.tmp / "out"
        shutil.copytree(EXPORTS["full"], self.out)

    def edit(self, name: str, old: str, new: str) -> None:
        """Replace the one place of a file that holds a text."""
        text = (self.out / name).read_bytes().decode("utf-8")
        self.assertEqual(text.count(old), 1, name)
        (self.out / name).write_bytes(text.replace(old, new).encode("utf-8"))

    def cell(self, name: str, column: str, new: str) -> None:
        text = (self.out / name).read_bytes().decode("utf-8")
        text, count = re.subn(rf"^\| {column} \| [^\n]* \|$", lambda _: f"| {column} | {new} |", text,
                              flags=re.MULTILINE)
        self.assertEqual(count, 1, name)
        (self.out / name).write_bytes(text.encode("utf-8"))

    def json(self, name: str, change) -> None:  # noqa: ANN001
        """Change the object of a JSON file in place."""
        value = json.loads((self.out / name).read_bytes())
        change(value)
        (self.out / name).write_text(json.dumps(value), encoding="utf-8")

    def rebuilt(self, *written: str, notes: tuple[str, ...] = (), extra: tuple[str, ...] = (),
                pages: export.PagesFor | None = product.pages_for) -> None:
        """Hold the promise of section 15, and the exact list of the files that `rebuild` wrote."""
        snapshot = own_snapshot(self.out)
        before = contents(self.out)
        self.assertEqual(rebuild.rebuild(self.out, pages), rebuild.Rebuilt(0, list(written), list(notes), ""))
        after = contents(self.out)
        expected = export.expected_files(snapshot, facts.rules(), pages)
        self.assertEqual([name for name in expected if after.get(name) != expected[name]], [])
        self.assertEqual(after.keys() - expected.keys(), set(extra))
        self.assertTrue(all(after[name] == before[name] for name in extra))
        self.assertTrue(own_snapshot(self.out) == snapshot, "the records differ")
        self.assertEqual(rebuild.rebuild(self.out, pages), rebuild.Rebuilt(0, [], list(notes), ""))

    def refused(self, reason: str, out: Path | None = None) -> None:
        """Hold that a refusal has one line with no value, and that it changes no byte."""
        before = contents(self.out)
        found = rebuild.rebuild(out or self.out, product.pages_for)
        self.assertEqual((found.code, found.written), (2, []))
        self.assertIn(reason, found.reason)
        self.assertNotIn(SECRET, found.reason)
        self.assertTrue(found.reason.isascii() and found.reason.isprintable())
        self.assertTrue(contents(self.out) == before, "a refusal changed the folder")


class RebuildTest(FolderCase):
    def test_a_fresh_export(self) -> None:
        for name, folder in EXPORTS.items():
            with self.subTest(name):
                before = contents(folder)
                self.assertEqual(rebuild.rebuild(folder, product.pages_for), rebuild.Rebuilt(0, [], [], ""))
                self.assertTrue(contents(folder) == before)

    def test_an_edit_at_the_start_of_a_value(self) -> None:
        self.edit(STATEMENT, VALUE, f"{VALUE}{SECRET} is new.\n\n")
        self.rebuilt("data/requirements.md", STATEMENT)
        for name in ("data/requirements.md", STATEMENT):
            self.assertIn(f"[{SECRET} is new.", (self.out / name).read_text(encoding="utf-8"))
        report = validate.validate_snapshot(self.out, own_snapshot(self.out), product.pages_for)
        self.assertEqual((report.code, report.findings), (0, []))

    def test_without_pages(self) -> None:
        """The pages of the folder are then no file of the export, so each one stays."""
        for name in ("guide", "index.md"):
            path = self.out / name
            shutil.rmtree(path) if path.is_dir() else path.unlink()
        self.edit(STATEMENT, VALUE, f"{VALUE}{SECRET}\n")
        self.rebuilt("data/requirements.md", STATEMENT, pages=None)

    def test_a_new_record(self) -> None:
        text = (self.out / "data/risks/RISK-001.md").read_text(encoding="utf-8")
        (self.out / "data/risks/RISK-777.md").write_bytes(text.replace("RISK-001", "RISK-777").encode("utf-8"))
        self.rebuilt("data/risks.md", "index.md", MANIFEST)
        self.assertIn("[RISK-777](risks/RISK-777.md)", (self.out / "data/risks.md").read_text(encoding="utf-8"))
        self.assertIn("| [risks](data/risks.md) | 2 | yes |", (self.out / "index.md").read_text(encoding="utf-8"))
        self.assertEqual(json.loads((self.out / MANIFEST).read_bytes())["counts"]["risks"], 2)

    def test_a_new_edge(self) -> None:
        self.edit("data/trace-edges.md", "| --- | --- | --- |\n", "| --- | --- | --- |\n"
                  "| [FR-002](requirements/FR-002.md) | [DEC-001](decisions/DEC-001.md) | derives_from |\n")
        self.rebuilt("data/decisions/DEC-001.md", "data/requirements/FR-002.md", "data/trace-edges.md",
                     "index.md", MANIFEST)

    def test_the_spacing_of_a_person(self) -> None:
        self.edit(STATEMENT, "\n## Long texts\n", "\n\n\n## Long texts\n\n")
        self.rebuilt(STATEMENT)

    def test_the_line_ends_of_a_checkout(self) -> None:
        (self.out / STATEMENT).write_bytes((self.out / STATEMENT).read_bytes().replace(b"\n", b"\r\n"))
        self.rebuilt(STATEMENT)

    def test_a_family_that_leaves_the_registry(self) -> None:
        text = (self.out / "data/registry.md").read_text(encoding="utf-8")
        start = f"{MARK}record table=entity_types -->"
        parts = text.split(start)
        kept = [part for part in parts if "\n| type_id | risk |\n" not in part]
        self.assertEqual(len(kept), len(parts) - 1)
        (self.out / "data/registry.md").write_bytes(start.join(kept).encode("utf-8"))
        rebuild.rebuild(self.out, product.pages_for)
        self.assertIn("Not registered in this store.", (self.out / "data/risks.md").read_text(encoding="utf-8"))
        self.rebuilt()

    def test_built_files_that_are_absent(self) -> None:
        shutil.rmtree(self.out / "guide/gates")
        gates = sorted(name for name in contents(EXPORTS["full"]) if name.startswith("guide/gates/"))
        (self.out / "data/risks.md").unlink()
        self.rebuilt("data/risks.md", *gates)

    def test_a_folder_with_a_dot(self) -> None:
        (self.out / ".obsidian").mkdir()
        (self.out / ".obsidian/app.json").write_bytes(b"{}")
        self.edit(STATEMENT, VALUE, f"{VALUE}{SECRET}\n")
        self.rebuilt("data/requirements.md", STATEMENT, extra=(".obsidian/app.json",),
                     notes=(".obsidian: not checked (a folder whose name starts with a dot), 1 files",))

    def test_a_file_that_the_export_does_not_have(self) -> None:
        (self.out / "notes.md").write_bytes(b"mine")
        self.rebuilt(extra=("notes.md",), notes=("notes.md: the export does not have this file, and it stays",))

    def test_a_folder_of_another_engine_version(self) -> None:
        self.json(RULES, lambda rules: rules.update(versions={"tool": "2", "engine": "1.0.0", "schema": 1},
                                                    event_types=["old"]))
        self.json(MANIFEST, lambda manifest: manifest.update(versions={"tool": "2", "engine": "1.0.0", "schema": 1}))
        (self.out / "reference/schema.sql").write_bytes(b"-- old\n")
        self.rebuilt(MANIFEST, RULES, "reference/schema.sql")
        self.assertEqual(json.loads((self.out / RULES).read_bytes())["versions"], facts.rules()["versions"])

    def test_a_left_out_reference_that_stays(self) -> None:
        """The other tests of the left-out items change one cell. Here each item is as the export wrote it."""
        self.assertIn("| found_in | RPT-001 (left out) |", (self.out / DEFECT).read_text(encoding="utf-8"))
        before = self.left_out()
        self.assertEqual(len([item for item in before if item["column"]]), 2)
        self.rebuilt()
        self.assertEqual(self.left_out(), before)

    def test_a_left_out_reference_that_a_person_replaced(self) -> None:
        for value, more in (("[SL-001](../slices/SL-001.md)", ["data/slices/SL-001.md"]), ("", [])):
            with self.subTest(value):
                self.cell(DEFECT, "found_in", value)
                self.drops("DEF-002", "found_in", ["data/defects.md", *more, MANIFEST])
                self.assertIn(f"\n| found_in | {value} |\n", (self.out / DEFECT).read_text(encoding="utf-8"))
                shutil.rmtree(self.out)
                shutil.copytree(EXPORTS["full"], self.out)

    def test_a_left_out_reference_whose_row_is_gone(self) -> None:
        (self.out / DEFECT).unlink()
        self.drops("DEF-002", "found_in", ["data/defects.md", "index.md", MANIFEST])

    def test_no_note_of_a_drop_in_a_refusal(self) -> None:
        """Nothing is removed then, so no line says so."""
        self.cell(DEFECT, "found_in", "")
        self.cell("data/acceptance_criteria/AC-001.md", "requirement_id", "[FR-404](../requirements/FR-404.md)")
        self.assertEqual(rebuild.rebuild(self.out).code, 2)
        self.assertEqual(rebuild.rebuild(self.out).notes, [])

    def left_out(self) -> list[dict]:
        return json.loads((self.out / MANIFEST).read_bytes())["left_out"]

    def drops(self, key: str, column: str, written: list[str]) -> None:
        """Hold that `rebuild` drops this one item of `defects`, and that the folder is then right."""
        before = self.left_out()
        found = rebuild.rebuild(self.out, product.pages_for)
        self.assertEqual(found, rebuild.Rebuilt(0, written, [
            f"{MANIFEST}: the left-out item defects {key} {column} no longer applies, and rebuild removes it"], ""))
        self.assertEqual(self.left_out(), [item for item in before if (item["key"], item["column"]) != (key, column)])
        self.assertEqual(len(self.left_out()), len(before) - 1)
        self.rebuilt()  # the bytes are those of a fresh export, and the second run writes no file

    def test_a_fault_of_the_system(self) -> None:
        """The error reaches the caller, and no temporary file stays."""
        self.edit(STATEMENT, VALUE, f"{VALUE}{SECRET}\n")
        before = contents(self.out)
        with mock.patch.object(os, "replace", side_effect=PermissionError("no access")):
            with self.assertRaises(PermissionError):
                rebuild.rebuild(self.out)
        self.assertTrue(contents(self.out) == before)


class RefusalTest(FolderCase):
    def test_a_malformed_file(self) -> None:
        self.edit(STATEMENT, "# FR-001\n", f"# {SECRET}\n")
        (self.out / ".obsidian").mkdir()
        self.refused(f"{STATEMENT}, line 1: the file is not in the format (heading)")
        self.assertEqual(len(rebuild.rebuild(self.out).notes), 1)

    def test_no_folder(self) -> None:
        self.refused("the target is not a folder", self.tmp / "absent")
        self.refused("the target is not a folder", self.out / "index.md")

    def link(self, target: Path, link: Path) -> None:
        """Make a symbolic link to a folder, or a junction where the system gives no right for one."""
        try:
            os.symlink(target, link, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                self.skipTest("this system does not let the test make a link")
            import _winapi
            _winapi.CreateJunction(str(target), str(link))

    def test_a_link(self) -> None:
        self.link(self.out, self.tmp / "way")
        self.refused("the target is a symbolic link or a junction", self.tmp / "way")
        away = self.tmp / "away"
        (self.out / "guide").rename(away)
        self.link(away, self.out / "guide")
        before = contents(away)
        self.edit(STATEMENT, VALUE, f"{VALUE}{SECRET}\n")
        self.refused("guide: a symbolic link or a junction")
        self.assertTrue(contents(away) == before)

    def test_a_record_file_that_is_absent(self) -> None:
        """An empty file in its place would hide that the rows are gone."""
        for name in ("data/package.md", "data/registry.md", "data/omissions.md", "data/trace-edges.md"):
            content = (self.out / name).read_bytes()
            (self.out / name).unlink()
            self.refused(f"{name}: the file is absent")
            (self.out / name).write_bytes(content)

    def test_a_json_file_that_is_absent_or_no_object(self) -> None:
        for name in (RULES, MANIFEST):
            content = (self.out / name).read_bytes()
            (self.out / name).unlink()
            self.refused(f"{name}: the file is absent")
            for wrong in (b"{", b"\xff", b"[" * 50_000 + b"]" * 50_000, b"[]", b"7"):
                (self.out / name).write_bytes(wrong)
                self.refused(f"{name}: the file does not hold a JSON object")
            (self.out / name).write_bytes(content)

    def test_another_format(self) -> None:
        for versions in ({"tool": "1"}, {}, [], None, "2"):
            self.json(RULES, lambda rules: rules.update(versions=versions))
            self.refused(f"{RULES}: the folder does not have the format number 2")

    def test_another_shape_of_the_data(self) -> None:
        content = (self.out / RULES).read_bytes()

        def drop_table(rules: dict) -> None:
            del rules["columns"]["risks"]

        cases = (
            (lambda rules: rules["columns"]["risks"].pop(), "the table risks"),
            (drop_table, "the table risks"),
            (lambda rules: rules["columns"].update(a_table=None), "the table a_table"),
            (lambda rules: rules.update(columns=[]), "the key columns"),
            (lambda rules: rules["families"].pop(), "the key families"),
            (lambda rules: rules.pop("references"), "the key references"),
        )
        for change, name in cases:
            with self.subTest(name):
                self.json(RULES, change)
                self.refused(f"{name} differs from the one of this build")
                (self.out / RULES).write_bytes(content)

    def test_a_manifest_of_another_shape(self) -> None:
        content = (self.out / MANIFEST).read_bytes()
        good = {"table": "risks", "key": "RISK-001", "column": None, "reason": "x"}  # but a record is no left-out item
        edge = {**good, "table": "trace_edges"}
        cases = (
            lambda manifest: manifest.pop("left_out"),
            lambda manifest: manifest.update(more=1),
            lambda manifest: manifest.update(left_out={}),
            lambda manifest: manifest["left_out"].append(good),
            lambda manifest: manifest["left_out"].append({**good, "table": "../.."}),
            *(lambda manifest, item=item: manifest.update(left_out=[item])
              for item in (7, {}, {**edge, "more": "x"}, {**edge, "column": []},
                           {**edge, "key": None})),
        )
        for number, change in enumerate(cases):
            with self.subTest(number):
                self.json(MANIFEST, change)
                self.refused(f"{MANIFEST}: the file has another shape")
                (self.out / MANIFEST).write_bytes(content)

    def test_records_that_no_export_can_hold(self) -> None:
        self.cell("data/acceptance_criteria/AC-001.md", "requirement_id", "[FR-404](../requirements/FR-404.md)")
        self.refused("no family of the snapshot holds these ids: 'FR-404'")

    def test_a_wrong_link_in_the_place_of_a_left_out_reference(self) -> None:
        """The item does not hide the fault: the cell no longer has the words of a left-out reference."""
        self.cell(DEFECT, "found_in", "[SL-0O1](../slices/SL-0O1.md)")
        self.refused("no family of the snapshot holds these ids: 'SL-0O1'")
        # A checkout can give each file with carriage returns.
        (self.out / DEFECT).write_bytes((self.out / DEFECT).read_bytes().replace(b"\n", b"\r\n"))
        self.refused("no family of the snapshot holds these ids: 'SL-0O1'")

    def rename(self, old: str, new: str) -> None:
        (self.out / old).rename(self.out / new)
        self.assertIn(Path(new).name, os.listdir((self.out / new).parent))

    def test_a_name_that_differs_only_in_letter_case(self) -> None:
        """On Windows the two names are one file, so a note that the file stays would be wrong."""
        for old, new in (("index.md", "Index.md"), ("data/risks", "data/Risks"), ("data/risks.md", "data/RISKS.md"),
                         ("guide/gates", "guide/Gates"), ("data/registry.md", "data/Registry.md"),
                         (MANIFEST, "reference/Manifest.json")):
            with self.subTest(new):
                self.rename(old, new)
                self.refused(f"{new}: the name differs from {old} only in letter case")
                self.rename(new, old)
        self.assertEqual(rebuild.rebuild(self.out, product.pages_for), rebuild.Rebuilt(0, [], [], ""))

    def test_an_empty_folder_that_differs_only_in_letter_case(self) -> None:
        shutil.rmtree(self.out / "guide")
        (self.out / "Guide").mkdir()
        self.refused("Guide: the name differs from guide only in letter case")

    def test_a_text_with_no_bytes(self) -> None:
        """Half of a surrogate pair is JSON, and it has no UTF-8 form."""
        self.json(MANIFEST, lambda manifest: manifest["left_out"][0].update(reason="\ud800"))
        self.refused("a text of the folder has no UTF-8 form")

    def test_a_folder_in_the_place_of_a_file(self) -> None:
        self.edit(STATEMENT, VALUE, f"{VALUE}{SECRET}\n")
        (self.out / "index.md").unlink()
        (self.out / "index.md").mkdir()
        self.refused("index.md: the export needs a file here")

    def test_a_file_in_the_place_of_a_folder(self) -> None:
        self.edit(STATEMENT, VALUE, f"{VALUE}{SECRET}\n")
        shutil.rmtree(self.out / "guide/gates")
        (self.out / "guide/gates").write_bytes(b"x")
        self.refused("guide/gates: the export needs a folder here")


class FolderSnapshotTest(FolderCase):
    DOT = ".obsidian: not checked (a folder whose name starts with a dot), 0 files"

    def refuses(self, folder: Path) -> None:
        """Hold that the function raises the line that `rebuild` gives."""
        with self.assertRaises(export.Refused) as caught:
            rebuild.folder_snapshot(folder)
        self.assertEqual(rebuild.rebuild(folder).reason, str(caught.exception))
        self.assertTrue(str(caught.exception))

    def test_the_snapshot_of_the_store(self) -> None:
        for name, folder in EXPORTS.items():
            found, notes = rebuild.folder_snapshot(folder)
            for part in Snapshot._fields:
                with self.subTest(name, part=part):
                    self.assertTrue(getattr(found, part) == getattr(SNAPSHOTS[name], part), "the part differs")
            self.assertEqual(notes, [])

    def test_a_malformed_file(self) -> None:
        self.edit(STATEMENT, "# FR-001\n", f"# {SECRET}\n")
        with self.assertRaises(mdparse.Malformed) as caught:
            rebuild.folder_snapshot(self.out)
        self.assertEqual((caught.exception.file, caught.exception.line), (STATEMENT, 1))

    def test_the_line_of_each_refusal(self) -> None:
        self.refuses(self.tmp / "absent")
        good = (self.out / RULES).read_bytes()
        # The name of a table comes from the folder, and it can hold each character.
        self.json(RULES, lambda rules: rules["columns"].update({"a  caf\u00e9\n": []}))
        self.refuses(self.out)
        self.json(RULES, lambda rules: rules.update(versions={"tool": "1"}))
        self.refuses(self.out)
        (self.out / RULES).write_bytes(good)
        for name in (RULES, MANIFEST, "data/trace-edges.md"):
            content = (self.out / name).read_bytes()
            (self.out / name).unlink()
            self.refuses(self.out)
            (self.out / name).write_bytes(content)
        (self.out / MANIFEST).write_bytes(b"{}")
        self.refuses(self.out)

    def test_the_notes(self) -> None:
        (self.out / ".obsidian").mkdir()
        self.cell(DEFECT, "found_in", "")
        before = contents(self.out)
        found, notes = rebuild.folder_snapshot(self.out)
        self.assertEqual(notes, [self.DOT, f"{MANIFEST}: the left-out item defects DEF-002 found_in no longer"
                                           " applies, and rebuild removes it"])
        self.assertEqual(len(found.left_out), len(SNAPSHOTS["full"].left_out) - 1)
        self.assertTrue(contents(self.out) == before, "the function changed the folder")

    def items(self, *items: dict) -> None:
        self.json(MANIFEST, lambda manifest: manifest["left_out"].extend({"reason": "x", **item} for item in items))

    def test_an_item_that_names_no_cell(self) -> None:
        """The key of an item is a text of the folder, and it opens no file."""
        self.items(*({"table": table, "key": key, "column": column} for table, key, column in (
            ("../..", "x", "found_in"), ("defects", "../risks/RISK-001", "id"), ("defects", "\ud800", "found_in"),
            ("defects", "DEF-001", "no_column"), ("packages", "full", "name"))))
        found, notes = rebuild.folder_snapshot(self.out)
        self.assertEqual(found.left_out, SNAPSHOTS["full"].left_out)
        self.assertEqual(len(notes), 5)

    def test_a_long_name(self) -> None:
        """A note and a reason show 80 characters of a name of the folder."""
        long = "x" * 100_000
        self.items({"table": long, "key": long, "column": long})
        shown = "x" * 80
        self.assertEqual(rebuild.folder_snapshot(self.out)[1], [
            f"{MANIFEST}: the left-out item {shown} {shown} {shown} no longer applies, and rebuild removes it"])
        (self.out / ("y" * 90)).write_bytes(b"x")
        self.assertEqual(rebuild.rebuild(self.out, product.pages_for).notes[-1],
                         f"{'y' * 80}: the export does not have this file, and it stays")
        name = f"data/risks/{'z' * 90}.md"
        (self.out / name).write_bytes(b"x")
        self.assertEqual(rebuild.rebuild(self.out).reason,
                         f"{name[:80]}, line 1: the file is not in the format (heading)")

    def test_the_work_grows_with_the_count_of_the_items(self) -> None:
        """Four times the items take less than ten times the time, as in the tests of `mdparse`."""
        content, times = (self.out / MANIFEST).read_bytes(), []
        for size in (10_000, 40_000):
            (self.out / MANIFEST).write_bytes(content)
            self.items(*({"table": "defects", "key": f"DEF-{number}", "column": "found_in"}
                         for number in range(1000, 1000 + size)))
            runs = []
            for _ in range(3):
                start = time.perf_counter()
                self.assertEqual(len(rebuild.folder_snapshot(self.out)[1]), size)
                runs.append(time.perf_counter() - start)
            times.append(min(runs))
        self.assertLess(times[1], 10 * times[0] + 0.05)

    def test_the_notes_of_rebuild_with_a_refusal(self) -> None:
        """A refusal keeps the note of a dot folder, also when it comes after the snapshot. It drops no item."""
        (self.out / ".obsidian").mkdir()
        self.cell(DEFECT, "found_in", "")
        (self.out / "index.md").unlink()
        (self.out / "index.md").mkdir()
        found = rebuild.rebuild(self.out, product.pages_for)
        self.assertEqual((found.code, found.notes), (2, [self.DOT]))
        (self.out / MANIFEST).unlink()
        found = rebuild.rebuild(self.out, product.pages_for)
        self.assertEqual((found.code, found.notes), (2, [self.DOT]))


if __name__ == "__main__":
    unittest.main()
