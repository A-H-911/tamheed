"""The whole product: the pages of an export, and the four commands (plan 264, T13b)."""
from __future__ import annotations

import contextlib
import io
import posixpath
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))

import fixtures  # noqa: E402
from tamheed_md import __main__ as cli  # noqa: E402
from tamheed_md import export, facts, guide, product, rebuild, validate  # noqa: E402

import tamheed_server as srv  # noqa: E402  (the import of `export` put the engine on the path)

STATIC = REPO / "tamheed_md" / "guide_static"
# The pages of `guide/` that are files of `guide_static/`. They carry their census entries themselves.
WRITTEN_BY_A_PERSON = frozenset({"guide/format.md", "guide/builders.md", "guide/workflows.md", "guide/method.md"})
# A generated page that holds its entries itself (FORMAT.md, section 1).
ONE_PAGE = frozenset({"guide/not-in-this-export.md"})
GUIDE = ("format.md", "builders.md", "workflows.md", "method.md", "operations.md", "gates.md",
         "readiness.md", "coverage.md", "not-in-this-export.md")


def run(*words: str) -> tuple[int, str, str]:
    """Run the command line in this process. Give the code and what it wrote."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli.main([str(word) for word in words])
        except SystemExit as stop:  # argparse stops this way for a wrong command line
            code = stop.code
    return code, out.getvalue(), err.getvalue()


_LINK = re.compile(r"\]\(([^)\s]+)\)")


_RESERVED = re.compile("%(3B|2F|3F|3A|40|26|3D|2B|24|2C|23)", re.IGNORECASE)


def _as_obsidian_reads(anchor: str) -> str:
    """Decode an anchor as `decodeURI` does: each escape, but not that of a reserved character."""
    return unquote(_RESERVED.sub(lambda found: "%25" + found.group(1), anchor))


def _no_code(text: str) -> str:
    """Give a page with no fenced block and no code span: a link there is an example."""
    lines, fenced = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced:
            lines.append(re.sub(r"`[^`]*`", "", line))
    return "\n".join(lines)


def _headings(text: str) -> set[str]:
    return {match.group(1) for line in _no_code_lines(text) if (match := re.match(r"#{1,6} (.+)$", line))}


def _no_code_lines(text: str) -> list[str]:
    """Give the lines outside each fenced block, with their code spans as they are."""
    lines, fenced = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced:
            lines.append(line)
    return lines


def files_of(folder: Path) -> set[str]:
    return {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()}


class PagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.package = fixtures.full(Path(cls.tmp.name) / "store")
        cls.snapshot = export.read_store(cls.package)
        cls.pages = product.pages_for(cls.snapshot)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_the_pages_are_the_index_the_guide_and_one_page_for_each_rule(self) -> None:
        families = {f"guide/families/{family['table']}.md" for family in facts.rules()["families"]}
        named = {"index.md", *(f"guide/{name}" for name in GUIDE), *families}
        # An entry that names a generated page has a page of its own, in the folder of that name.
        own = {f"{entry['page'][:-len('.md')]}/{entry['id']}.md"
               for content in guide.load_census().values() for entry in content["entries"]
               if entry.get("page") and entry["page"] not in WRITTEN_BY_A_PERSON | ONE_PAGE}
        self.assertTrue(own)
        self.assertEqual(set(self.pages), named | own)
        for name in own:
            self.assertIn(posixpath.basename(name)[:-len(".md")].encode("utf-8"), self.pages[name], name)

    def test_three_static_pages_are_copied_as_they_are(self) -> None:
        for name in ("format.md", "builders.md", "method.md"):
            self.assertEqual(self.pages[f"guide/{name}"], (STATIC / name).read_bytes().replace(b"\r\n", b"\n"))

    def test_the_two_halves_make_one_workflows_page(self) -> None:
        page = self.pages["guide/workflows.md"].decode("utf-8")
        first = (STATIC / "workflows-a.md").read_text(encoding="utf-8")
        second = (STATIC / "workflows-b.md").read_text(encoding="utf-8")
        self.assertEqual(page, first.rstrip("\n") + "\n\n" + second.rstrip("\n") + "\n")
        self.assertEqual(sum(1 for line in page.split("\n") if line.startswith("# ")), 1)

    def test_no_page_holds_a_carriage_return_and_each_ends_with_one_newline(self) -> None:
        for name, content in self.pages.items():
            self.assertNotIn(b"\r", content, name)
            self.assertTrue(content.endswith(b"\n") and not content.endswith(b"\n\n"), name)

    def test_each_census_entry_is_on_the_page_that_it_names(self) -> None:
        # A page that a person wrote must carry the entries that name it, as a generated one does.
        for content in guide.load_census().values():
            for entry in content["entries"]:
                if "page" in entry:
                    self.assertIn(entry["id"].encode("utf-8"), self.pages[entry["page"]], entry["id"])

    def test_each_link_of_a_page_has_its_file_and_its_heading(self) -> None:
        # Measured in Obsidian: an anchor lands on its heading when it decodes to the text of
        # the heading. Obsidian decodes as `decodeURI` of JavaScript does: the escape of a
        # reserved character, such as `%2C` for a comma, stays as it is.
        files = set(export.expected_files(self.snapshot, facts.rules(), product.pages_for))
        headings = {name: _headings(content.decode("utf-8")) for name, content in self.pages.items()}
        checked = 0
        for name, content in self.pages.items():
            for target in _LINK.findall(_no_code(content.decode("utf-8"))):
                if "://" in target:
                    continue
                path, _, anchor = target.partition("#")
                found = posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) if path else name
                self.assertIn(found.replace("%25", "%"), files, f"{name}: {target}")
                if anchor:
                    checked += 1
                    self.assertIn(_as_obsidian_reads(anchor), headings.get(found, ()), f"{name}: {target}")
        self.assertGreater(checked, 0)

    def test_two_calls_give_the_same_bytes(self) -> None:
        self.assertEqual(product.pages_for(self.snapshot), self.pages)


class CommandTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.package = fixtures.full(cls.root / "store")
        cls.out = cls.root / "out"
        cls.code, cls.said, cls.errors = run("export", cls.package, cls.out)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_export_writes_the_whole_folder(self) -> None:
        self.assertEqual((self.code, self.errors), (0, ""))
        snapshot = export.read_store(self.package)
        expected = export.expected_files(snapshot, facts.rules(), product.pages_for)
        found = files_of(self.out)
        self.assertEqual(found, set(expected))
        for name in ("index.md", ".gitattributes", "reference/schema.sql", "reference/rules.json",
                     "reference/manifest.json", "data/package.md", "data/registry.md",
                     "data/omissions.md", "data/trace-edges.md", *(f"guide/{page}" for page in GUIDE)):
            self.assertIn(name, found)

    def test_validate_is_clean_on_what_export_wrote(self) -> None:
        code, said, errors = run("validate", self.out, self.package)
        self.assertEqual((code, errors), (0, ""))
        self.assertEqual(said.strip().split("\n")[-1], "clean")

    def test_validate_names_each_folder_that_it_does_not_check(self) -> None:
        # A viewer keeps its settings in such a folder, and so can a planted file. The word
        # "clean" must not cover what the check did not read.
        hidden = self.out / ".settings"
        hidden.mkdir()
        (hidden / "a.json").write_text("{}", encoding="utf-8")
        try:
            code, said, errors = run("validate", self.out, self.package)
        finally:
            (hidden / "a.json").unlink()
            hidden.rmdir()
        lines = said.strip().split("\n")
        self.assertEqual((code, errors, lines[-1]), (0, "", "clean"))
        self.assertEqual([line for line in lines if ".settings" in line and "not checked" in line], lines[:-1])
        self.assertEqual(len(lines), 2)

    def test_validate_names_a_stale_block_of_the_index(self) -> None:
        index = self.out / "index.md"
        kept = index.read_bytes()
        try:
            lines = kept.decode("utf-8").split("\n")
            at = next(i for i, line in enumerate(lines) if line.startswith("| [requirements]("))
            lines[at] = lines[at].replace(" | ", " | 9", 1)
            index.write_bytes("\n".join(lines).encode("utf-8"))
            code, said, _ = run("validate", self.out, self.package)
        finally:
            index.write_bytes(kept)
        self.assertEqual(code, 1)
        self.assertIn("index.md", said)
        self.assertEqual(run("validate", self.out, self.package)[0], 0)

    def test_a_refusal_is_one_line_and_the_code_2(self) -> None:
        code, said, errors = run("export", self.package, self.out)
        self.assertEqual((code, said), (2, ""))
        self.assertEqual(len(errors.strip().split("\n")), 1)
        self.assertTrue(errors.startswith("refused: "))

    def test_a_store_that_is_absent_stops_the_check_with_the_code_2(self) -> None:
        code, said, _ = run("validate", self.out, self.root / "no-such-store")
        self.assertEqual(code, 2)
        self.assertIn("the check could not run", said)

    def test_a_fault_of_the_system_is_a_refusal(self) -> None:
        with mock.patch.object(export, "export_data", side_effect=OSError("the disk is full")):
            code, _, errors = run("export", self.package, self.root / "other")
        self.assertEqual((code, errors), (2, "refused: the disk is full\n"))

    def test_an_error_that_the_tool_did_not_expect_is_the_code_2_and_never_1(self) -> None:
        # The code 1 means that the folder differs. A fault of the tool must not say that.
        for command in (("export", self.package, self.root / "other"), ("validate", self.out, self.package)):
            with mock.patch.object(export, "export_data", side_effect=RuntimeError("caf\u00e9")), \
                    mock.patch.object(validate, "validate", side_effect=KeyError("entries")):
                code, said, errors = run(*command)
            self.assertEqual((code, said), (2, ""))
            self.assertEqual(len(errors.strip().split("\n")), 1)
            self.assertTrue(errors.startswith("failed: "), errors)
            self.assertNotIn("\u00e9", errors)

    def test_a_text_outside_ascii_is_written_with_escapes(self) -> None:
        with mock.patch.object(export, "export_data", side_effect=export.Refused("caf\u00e9")):
            _, _, errors = run("export", self.package, self.root / "other")
        self.assertEqual(errors, "refused: caf\\xe9\n")
        with mock.patch.object(export, "export_data", side_effect=export.Refused("a\x1b[2Jb")):
            _, _, errors = run("export", self.package, self.root / "other")
        self.assertEqual(errors, "refused: a\\x1b[2Jb\n")

    def test_a_wrong_command_line_gives_the_code_2(self) -> None:
        self.assertEqual(run("export", self.package)[0], 2)
        self.assertEqual(run("init", self.root / "x")[0], 2)
        self.assertEqual(run()[0], 2)

    def test_the_folder_runs_as_a_program(self) -> None:
        target = self.root / "as-program"
        done = subprocess.run([sys.executable, "tamheed_md", "export", str(self.package), str(target)],
                              cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(done.returncode, 0, done.stderr[-600:].encode("ascii", "replace").decode())
        self.assertEqual(files_of(target), files_of(self.out))

    def test_the_module_runs_as_main(self) -> None:
        with mock.patch.object(sys, "argv", ["tamheed_md", "validate", str(self.out), str(self.package)]):
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as stop:
                runpy.run_module("tamheed_md", run_name="__main__")
        self.assertEqual(stop.exception.code, 0)


# The last line of `validate <out-dir>` says what a clean folder was tested for, and what not.
CLEAN_ALONE = "clean: the format, the built text and the rules of reference/rules.json. The guide has the other rules"


class FolderAloneTest(unittest.TestCase):
    """`validate <out-dir>` with no store, and `rebuild <out-dir>` (FORMAT.md, sections 12 and 15)."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.package = fixtures.full(Path(self.tmp.name) / "store")
        self.out = Path(self.tmp.name) / "out"
        self.assertEqual(run("export", self.package, self.out)[0], 0)

    def edit_the_start_of_a_text(self) -> None:
        """Change the first line of a long value in its block, and leave its cell as it is."""
        record = self.out / "data" / "requirements" / "FR-001.md"
        text = record.read_text(encoding="utf-8")
        self.assertEqual(text.count("-->\n## Scope\n"), 1)
        record.write_bytes(text.replace("-->\n## Scope\n", "-->\n## Another start of this text\n").encode("utf-8"))

    def test_validate_with_the_folder_alone_is_clean_on_what_export_wrote(self) -> None:
        code, said, errors = run("validate", self.out)
        self.assertEqual((code, errors, said.strip().split("\n")[-1]), (0, "", CLEAN_ALONE))

    def test_an_edit_by_hand_then_rebuild_then_clean(self) -> None:
        self.edit_the_start_of_a_text()
        code, said, errors = run("validate", self.out)
        lines = said.strip().split("\n")
        self.assertEqual((code, errors, lines[-1]), (1, "", "the folder differs from its own records"))
        self.assertTrue(any("the preview of statement of FR-001 does not fit its text" in line for line in lines), lines)
        code, said, errors = run("rebuild", self.out)
        self.assertEqual((code, errors), (0, ""))
        self.assertRegex(said.strip().split("\n")[-1], r"^rebuilt: [1-9][0-9]* files$")
        self.assertEqual(run("validate", self.out), (0, CLEAN_ALONE + "\n", ""))
        self.assertEqual(run("rebuild", self.out), (0, "rebuilt: no file differs\n", ""))

    def test_a_status_that_does_not_exist_is_a_finding_of_the_folder_alone(self) -> None:
        record = self.out / "data" / "requirements" / "FR-001.md"
        text = record.read_text(encoding="utf-8")
        self.assertEqual(text.count("| lifecycle_status | Approved |"), 1)
        record.write_bytes(text.replace("| lifecycle_status | Approved |", "| lifecycle_status | Finished |").encode("utf-8"))
        code, said, _ = run("validate", self.out)
        self.assertEqual(code, 1)
        self.assertIn("column lifecycle_status: the value is not one that the schema allows", said)

    def test_the_same_edit_with_the_store_says_that_the_folder_differs_from_the_store(self) -> None:
        self.edit_the_start_of_a_text()
        code, said, _ = run("validate", self.out, self.package)
        self.assertEqual((code, said.strip().split("\n")[-1]), (1, "the folder differs from the store"))

    def test_rebuild_refuses_a_file_that_is_not_in_the_format_and_writes_nothing(self) -> None:
        record = self.out / "data" / "requirements" / "FR-001.md"
        record.write_bytes(record.read_bytes().replace(b"| id | FR-001 |", b"| id | FR-003 |"))
        before = {path: path.read_bytes() for path in self.out.rglob("*") if path.is_file()}
        code, said, errors = run("rebuild", self.out)
        self.assertEqual((code, said), (2, ""))
        self.assertTrue(errors.startswith("refused: "), errors)
        self.assertEqual(len(errors.strip().split("\n")), 1)
        self.assertEqual({path: path.read_bytes() for path in self.out.rglob("*") if path.is_file()}, before)
        self.assertEqual(run("validate", self.out)[0], 1)

    def test_rebuild_prints_each_note_before_its_last_line(self) -> None:
        (self.out / ".settings").mkdir()
        (self.out / ".settings" / "a.json").write_text("{}", encoding="utf-8")
        (self.out / "notes.md").write_text("mine\n", encoding="utf-8")
        code, said, errors = run("rebuild", self.out)
        lines = said.strip().split("\n")
        self.assertEqual((code, errors, lines[-1]), (0, "", "rebuilt: no file differs"))
        self.assertEqual(len(lines), 3)
        self.assertTrue(any(".settings" in line for line in lines[:-1]) and any("notes.md" in line for line in lines[:-1]))
        self.assertEqual((self.out / "notes.md").read_text(encoding="utf-8"), "mine\n")

    def test_a_fault_of_the_system_in_rebuild_is_a_refusal(self) -> None:
        with mock.patch.object(rebuild, "rebuild", side_effect=OSError("the disk is full")):
            code, _, errors = run("rebuild", self.out)
        self.assertEqual((code, errors), (2, "refused: the disk is full\n"))


class InitTest(unittest.TestCase):
    def test_init_writes_an_empty_package_with_each_page(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new"
            code, _, errors = run("init", out, "--name", "trial-pack", "--title", "A trial", "--profile", "rnd")
            self.assertEqual((code, errors), (0, ""))
            found = files_of(out)
            rules = facts.rules()
            for family in rules["families"]:
                self.assertIn(f"data/{family['table']}.md", found)
                self.assertIn(f"guide/families/{family['table']}.md", found)
            for name in ("index.md", "data/package.md", "data/registry.md", "data/omissions.md",
                         "data/trace-edges.md", "reference/schema.sql", "reference/rules.json",
                         "reference/manifest.json", *(f"guide/{page}" for page in GUIDE)):
                self.assertIn(name, found)
            entity_files = [name for name in found if name.startswith("data/") and name.count("/") == 2]
            self.assertEqual(entity_files, [])
            self.assertFalse(any("standup" in name for name in found))
            self.assertIsNone(srv._CURRENT)

    def test_the_snapshot_that_init_gives_validates_clean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new"
            snapshot = export.init(out, "trial-pack", "A trial", "rnd", product.pages_for)
            report = validate.validate_snapshot(out, snapshot, product.pages_for)
            self.assertEqual((report.code, report.findings), (0, []))
            self.assertIsNone(srv._CURRENT)

    def test_a_name_that_the_engine_refuses_is_a_refusal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code, _, errors = run("init", Path(tmp) / "new", "--name", "../x", "--title", "t", "--profile", "rnd")
            self.assertEqual(code, 2)
            self.assertTrue(errors.startswith("refused: "))
            self.assertFalse((Path(tmp) / "new").exists())
            self.assertIsNone(srv._CURRENT)


if __name__ == "__main__":
    unittest.main()
