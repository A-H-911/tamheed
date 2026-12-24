"""`source.read` gives one store as a `Snapshot`, or refuses it (plan 264, T4).

Each expectation comes from the engine at test time or from the fixtures. No test holds a
count or a text of the engine.
"""
from __future__ import annotations

import contextlib
import functools
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Callable, Iterator
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fixtures  # noqa: E402
import store  # noqa: E402  (fixtures put the engine on the path)
import tamheed_md as md  # noqa: E402
from tamheed_md import source  # noqa: E402

srv = fixtures.srv
REPORTS = md.LEFT_OUT_TABLE
FAMILIES = {table: kind for kind, table in srv.ENTITY_TABLES.items()
            if table not in srv._NON_ID_TABLES and table != REPORTS}


def _bytes(package: Path) -> dict[str, bytes]:
    return {p.relative_to(package).as_posix(): p.read_bytes()
            for p in sorted(package.rglob("*")) if p.is_file()}


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line]


def _save(path: Path, rows: list) -> None:
    path.write_bytes("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8"))


@contextlib.contextmanager
def _session(package: Path) -> Iterator[None]:
    """Hold a package open in the engine, then close it and restore the engine."""
    saved = srv.PACKAGE_ROOT
    srv.PACKAGE_ROOT = package.parent
    try:
        fixtures._must(srv.package_open(package.name))
        yield
    finally:
        if srv._CURRENT is not None:
            srv.package_close()
        srv.PACKAGE_ROOT = saved


_opened: list[str] | None = None


def _on_event(event: str, args: tuple) -> None:
    if event == "open" and _opened is not None:
        _opened.append(str(args[0]))


@functools.lru_cache(maxsize=None)
def _install_hook() -> None:
    """Add the hook one time, at its first use. Python has no way to remove a hook."""
    sys.addaudithook(_on_event)


@contextlib.contextmanager
def _opens() -> Iterator[list[str]]:
    """Give the list of each path that the process opens in this block."""
    global _opened
    _install_hook()
    _opened = paths = []
    try:
        yield paths
    finally:
        _opened = None


def _link(target: Path, link: Path) -> None:
    """Make a symbolic link. On Windows with no right to make one, make a junction to a folder."""
    try:
        os.symlink(target, link, target_is_directory=target.is_dir())
    except OSError:
        if not target.is_dir():
            raise unittest.SkipTest("this system lets no user link a file") from None
        import _winapi
        _winapi.CreateJunction(str(target), str(link))


def _expected(package: Path) -> tuple[dict[str, dict], set[tuple]]:
    """Give each exported row by its key, and the left-out items, from the engine's own load."""
    conn = store.load(package / "data")
    try:
        reports = {row[0] for row in conn.execute(f"SELECT id FROM {REPORTS}")}
        left = {(REPORTS, key, None, "a standup report") for key in reports}
        tables: dict[str, dict] = {}
        for table in set(store._tables(conn)) - {REPORTS}:
            columns, keys = store._columns(conn, table), store._pk_columns(conn, table)
            references = {r[3] for r in conn.execute(f"PRAGMA foreign_key_list({table})")}
            tables[table] = {}
            for values in conn.execute(f"SELECT {', '.join(columns)} FROM {table}"):
                row = dict(zip(columns, values))
                key = tuple(row[c] for c in keys)
                if table == "trace_edges" and reports & {row["from_id"], row["to_id"]}:
                    left.add((table, " ".join(key), None, "an edge of a standup report"))
                    continue
                for column in references:
                    if row[column] in reports:
                        left.add((table, key[0], column, "a reference to a standup report"))
                if "custom_attributes" in row:
                    row["custom_attributes"] = md.normal(row["custom_attributes"])
                tables[table][key] = row
        return tables, left
    finally:
        conn.close()


class SourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.packages = {name: build(Path(tmp.name)) for name, build in fixtures.ALL.items()}

    def setUp(self) -> None:
        self.before = (srv._CURRENT, srv.PACKAGE_ROOT)
        self.assertIsNone(srv._CURRENT)

    def tearDown(self) -> None:
        self.assertEqual((srv._CURRENT, srv.PACKAGE_ROOT), self.before)

    def _copy(self, name: str) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Path(shutil.copytree(self.packages[name], Path(tmp.name) / name))

    def _refused(self, package: Path) -> str:
        with self.assertRaises(source.WrongShape) as caught:
            source.read(package)
        return str(caught.exception)

    # ----------------------------------------------------------------- what read gives

    def test_each_row_of_each_fixture_is_in_the_snapshot_with_its_types(self) -> None:
        for name, package in self.packages.items():
            tables, left = _expected(package)
            snapshot = source.read(package)
            self.assertIsInstance(snapshot, md.Snapshot)
            self.assertEqual(set(snapshot.tables), set(tables), name)
            for table, expected in tables.items():
                rows = snapshot.tables[table]
                self.assertEqual(len(rows), len(expected), (name, table))
                for row in rows:
                    key = next(k for k, r in expected.items() if r == row)
                    want = expected.pop(key)
                    self.assertEqual(list(row), list(want), (name, table))
                    self.assertEqual([type(v) for v in row.values()],
                                     [type(v) for v in want.values()], (name, table))
            self.assertEqual({tuple(item) for item in snapshot.left_out}, left, name)
            self.assertEqual(len(snapshot.left_out), len(left), name)

    def test_the_rows_have_the_order_of_the_format(self) -> None:
        for name, package in self.packages.items():
            tables = source.read(package).tables
            for table in FAMILIES:
                ids = [row["id"] for row in tables[table]]
                self.assertEqual(ids, md.in_id_order(reversed(ids)), (name, table))
            edges = [(r["from_id"], r["to_id"], r["relation"]) for r in tables["trace_edges"]]
            self.assertEqual(edges, sorted(edges), name)
            for table, key in (("entity_types", "type_id"), ("omissions", "entity_type")):
                keys = [row[key] for row in tables[table]]
                self.assertEqual(keys, sorted(keys), (name, table))

    def test_full_leaves_the_standup_report_out_and_lists_it(self) -> None:
        snapshot = source.read(self.packages["full"])
        self.assertNotIn(REPORTS, snapshot.tables)
        journal = [r for r in snapshot.tables["progress_entries"]
                   if r["entry"] == "The standup draft is ready."]
        defect = [r for r in snapshot.tables["defects"] if r["id"] == "DEF-002"]
        self.assertEqual([journal[0]["subject_id"], defect[0]["found_in"]], ["RPT-001", "RPT-001"])
        with contextlib.closing(store.load(self.packages["full"] / "data")) as conn:
            edges = sorted(conn.execute("SELECT from_id, to_id, relation FROM trace_edges"))
        self.assertIn(("RPT-001", "FR-001", "relates_to"), edges)
        self.assertEqual(snapshot.left_out, [
            md.LeftOut(REPORTS, "RPT-001", None, "a standup report"),
            *[md.LeftOut("trace_edges", " ".join(edge), None, "an edge of a standup report")
              for edge in edges if "RPT-001" in edge[:2]],
            md.LeftOut("defects", "DEF-002", "found_in", "a reference to a standup report"),
            md.LeftOut("progress_entries", journal[0]["id"], "subject_id",
                       "a reference to a standup report")])

    def test_an_edge_with_a_report_at_each_end_is_left_out(self) -> None:
        ends = [("FR-1", "FR-2"), ("FR-1", "RPT-1"), ("RPT-1", "FR-1"), ("RPT-1", "RPT-1")]
        edges = [{"from_id": a, "to_id": b, "relation": "relates_to"} for a, b in ends]
        self.assertEqual([source._touches(edge, {"RPT-1"}) for edge in edges],
                         [False, True, True, True])
        made_up = {REPORTS: [{"id": "RPT-1"}], "trace_edges": edges}
        with contextlib.closing(store.connect()) as conn, \
                mock.patch.object(source, "_rows", lambda conn, table, is_family: made_up.get(table, [])):
            snapshot = source._snapshot(conn)
        self.assertEqual(snapshot.tables["trace_edges"], edges[:1])
        self.assertEqual([item.key for item in snapshot.left_out],
                         ["RPT-1", *[f"{a} {b} relates_to" for a, b in ends[1:]]])

    def test_a_report_is_found_by_its_table_and_not_by_the_letters_of_its_id(self) -> None:
        package = self._copy("sparse")
        with _session(package):
            fixtures._must(srv.entity_upsert([fixtures._req("FR-001", title="RPT-001")]))
        snapshot = source.read(package)
        self.assertEqual(snapshot.left_out, [])
        self.assertEqual(snapshot.tables["requirements"][0]["title"], "RPT-001")

        package = self._copy("full")  # the DDL also admits a report id with a tail
        for path in (package / "data").glob("*.jsonl"):
            path.write_bytes(path.read_bytes().replace(b"RPT-001", b"RPT-1 x"))
        want = [(i.table, i.key.replace("RPT-001", "RPT-1 x"), i.column)
                for i in source.read(self.packages["full"]).left_out]
        self.assertEqual([tuple(i[:3]) for i in source.read(package).left_out], want)

    def test_a_reference_in_a_column_that_is_never_null_keeps_its_id_too(self) -> None:
        package = self._copy("full")
        with _session(package):
            fixtures._must(srv.entity_upsert([
                {"type": "scope-change", "id": "SC-009", "decision_ref": "RPT-001",
                 "description": "A change that names a report.", "iteration": 1}]))
        snapshot = source.read(package)
        row = next(r for r in snapshot.tables["scope_changes"] if r["id"] == "SC-009")
        self.assertEqual(row["decision_ref"], "RPT-001")
        self.assertIn(("scope_changes", "SC-009", "decision_ref", "a reference to a standup report"),
                      snapshot.left_out)

    def test_the_registry_status_follows_the_registry_rows(self) -> None:
        for name, package in self.packages.items():
            stored = {r["type_id"] for r in _rows(package / "data" / "entity_types.jsonl")}
            want = {table: "registered" if kind in stored else "not-registered"
                    for table, kind in FAMILIES.items()}
            self.assertEqual(source.read(package).registry_status, want, name)
        status = source.read(self.packages["behind"]).registry_status
        self.assertEqual({t for t, s in status.items() if s == "not-registered"},
                         {srv.ENTITY_TABLES[kind] for kind in fixtures.NEWEST} - {REPORTS})

    def test_a_table_with_no_row_has_an_empty_list(self) -> None:
        self.assertEqual(source.read(self.packages["sparse"]).tables["risks"], [])

    def test_text_in_an_integer_column_stays_text(self) -> None:
        rows = source.read(self.packages["hostile"]).tables["requirements"]
        self.assertEqual([r["introduced_in"] for r in rows if r["id"] == "FR-025"],
                         [fixtures._HOSTILE_TEXT["FR-025"]["introduced_in"]])

    def test_read_leaves_the_folder_as_it_found_it(self) -> None:
        for name, package in self.packages.items():
            before = _bytes(package)
            source.read(str(package))
            self.assertEqual(_bytes(package), before, name)
            self.assertFalse((package / "data" / store.LOCK_NAME).exists(), name)

    def test_read_takes_no_lock_so_an_open_session_does_not_stop_it(self) -> None:
        package = self._copy("sparse")
        with _session(package):
            self.assertEqual(source.read(package), source.read(self.packages["sparse"]))

    # ----------------------------------------------------------------- what read refuses

    def test_a_float_in_an_integer_column_is_refused(self) -> None:
        package = self._copy("sparse")
        with _session(package):
            fixtures._must(srv.entity_upsert([fixtures._req("FR-050", introduced_in=1.5)]))
        reason = self._refused(package)
        for part in ("requirements", "FR-050", "introduced_in"):
            self.assertIn(part, reason)
        self.assertNotIn("1.5", reason)

    def test_a_file_that_the_engine_does_not_load_is_refused(self) -> None:
        row = _rows(self.packages["sparse"] / "data" / "requirements.jsonl")[0]
        broken = {"a broken line": b"{broken\n",
                  "bytes that are not UTF-8": b"\xff\n",
                  "a line with a number": b"5\n",
                  "a line with an empty list": b"[]\n"}
        changes = {"an unknown key": {"from_the_future": 1}, "a value that is a list": {"title": [1]},
                   "an integer that is too large": {"introduced_in": 2 ** 70},
                   "a value that a CHECK refuses": {"lifecycle_status": "?"}}
        broken.update({what: json.dumps({**row, **change}).encode() + b"\n"
                       for what, change in changes.items()})
        for what, data in broken.items():
            with self.subTest(what):
                package = self._copy("sparse")
                (package / "data" / "requirements.jsonl").write_bytes(data)
                with self.assertRaises(source._NOT_LOADED):
                    store.load(package / "data")
                self._refused(package)

    def test_a_line_that_two_readers_read_in_two_ways_is_refused(self) -> None:
        for what, wrong in (("NaN", "NaN"), ("Infinity", "Infinity"), ("-Infinity", "-Infinity"),
                            ("a number that is too large", "1e999"), ("two keys", '"SECRET","{}":"SECRET"')):
            with self.subTest(what):
                package = self._copy("full")
                path = package / "data" / "glossary_terms.jsonl"
                line = path.read_text(encoding="utf-8")
                column = [c for c, v in _rows(path)[0].items() if v is None][-1]
                second = line.replace("GT-001", "GT-002").replace("triage", "label").replace(
                    f'"{column}":null', f'"{column}":{wrong.replace("{}", column)}')
                path.write_bytes((line + second).encode("utf-8"))
                store.load(package / "data").close()  # the engine's loader accepts the line
                reason = self._refused(package)
                self.assertIn("glossary_terms.jsonl:2:", reason)
                for text in ("SECRET", "NaN", "Infinity", "1e999"):
                    self.assertNotIn(text, reason)

    def test_a_line_that_only_a_carriage_return_ends_is_refused(self) -> None:
        package = self._copy("full")
        path = package / "data" / "requirements.jsonl"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r", 1))
        store.load(package / "data").close()  # the engine's loader also ends a line there
        self.assertIn("requirements.jsonl:1:", self._refused(package))

    def test_a_table_file_that_is_cut_is_refused(self) -> None:
        whole = (self.packages["full"] / "data" / "glossary_terms.jsonl").read_bytes()
        for what, data in (("no last newline", whole[:-1]), ("no byte", b""), ("no row", b"\n \r\n")):
            with self.subTest(what):
                package = self._copy("full")
                (package / "data" / "glossary_terms.jsonl").write_bytes(data)
                store.load(package / "data").close()  # the engine's loader accepts the file
                self.assertIn("glossary_terms.jsonl", self._refused(package))

    def test_an_absent_table_file_is_a_table_with_no_row(self) -> None:
        package = self._copy("full")
        (package / "data" / "glossary_terms.jsonl").unlink()
        self.assertEqual(source.read(package).tables["glossary_terms"], [])

    def test_windows_line_ends_give_the_same_rows(self) -> None:
        package = self._copy("full")
        for path in (package / "data").glob("*.jsonl"):
            path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(source.read(package), source.read(self.packages["full"]))

    def test_a_half_written_store_is_refused(self) -> None:
        package = self._copy("sparse")
        write = store._write_atomic

        def failing(path: Path, data: bytes) -> int:
            if path.name == "decisions.jsonl":
                raise OSError("no room")
            return write(path, data)

        with _session(package), mock.patch.object(store, "_write_atomic", failing):
            srv.entity_upsert([fixtures._req("FR-002"),
                               {"type": "decision", "id": "DEC-002", "title": "Two", "lifecycle_status": "Proposed"}])
            srv.package_close()
        sidecar = package / "data" / "decisions.jsonl.unflushed"
        self.assertTrue(sidecar.is_file())
        reason = self._refused(package)
        self.assertIn(sidecar.name, reason)
        self.assertIn("engine", reason)
        sidecar.unlink()
        source.read(package)

    # ----------------------------------------------------------------- links

    def _refused_unread(self, package: Path, name: str) -> None:
        """Prove that the store is refused by the name of the link, and that no file was opened."""
        with _opens() as paths:
            reason = self._refused(package)
        self.assertIn(name, reason)
        self.assertEqual([p for p in paths if package.name in p or "victim" in p], [])

    def test_a_data_folder_that_is_a_link_is_refused_unread(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            victim = Path(shutil.copytree(self.packages["full"], Path(tmp) / "victim"))
            package = Path(tmp) / "linked"
            package.mkdir()
            _link(victim / "data", package / "data")
            store.load(package / "data").close()  # the engine's loader follows the link
            self._refused_unread(package, "data")
            shutil.rmtree(victim)  # a link that leads nowhere
            self._refused_unread(package, "link")

    def test_a_file_of_data_that_is_a_link_is_refused_unread(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            victim = Path(shutil.copytree(self.packages["full"], Path(tmp) / "victim"))
            package = Path(shutil.copytree(self.packages["full"], Path(tmp) / "linked"))
            path = package / "data" / "requirements.jsonl"
            path.unlink()
            _link(victim / "data" / path.name, path)
            self._refused_unread(package, path.name)

    def test_a_folder_in_data_that_is_a_link_is_refused_unread(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            victim = Path(shutil.copytree(self.packages["full"], Path(tmp) / "victim"))
            package = Path(shutil.copytree(self.packages["full"], Path(tmp) / "linked"))
            _link(victim, package / "data" / "away")
            self._refused_unread(package, "away")

    def test_a_package_that_is_reached_through_a_link_is_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _link(self.packages["full"], Path(tmp) / "alias")
            with _opens() as paths:
                snapshot = source.read(Path(tmp) / "alias")
            self.assertEqual(snapshot, source.read(self.packages["full"]))
            self.assertTrue([p for p in paths if "alias" in p])  # the record of opened files works

    def test_a_plain_folder_in_data_is_not_read(self) -> None:
        package = self._copy("sparse")
        (package / "data" / "sub").mkdir()
        (package / "data" / "sub" / "requirements.jsonl").write_bytes(b"{broken\n")
        self.assertEqual(source.read(package), source.read(self.packages["sparse"]))

    def test_the_reason_names_the_file_of_a_broken_line(self) -> None:
        package = self._copy("sparse")
        (package / "data" / "decisions.jsonl").write_bytes(b"{broken\n")
        with self.assertRaises(ValueError) as caught:
            store.load(package / "data")
        reason = self._refused(package)
        self.assertIn(str(caught.exception), reason)
        self.assertIn("decisions.jsonl", reason)

    def test_a_store_of_another_shape_is_refused(self) -> None:
        def older(rows: list[dict]) -> list:
            return [{**rows[0], "package_version": "3.2.1"}]

        def two(rows: list[dict]) -> list:
            return [rows[0], {**rows[0], "name": "second"}]

        cases: dict[str, Callable[[list[dict]], list]] = {
            "a pre-v4 store": older, "two package rows": two, "no package row": lambda rows: [],
            "a package row that is no object": lambda rows: [5]}
        for what, change in cases.items():
            with self.subTest(what):
                package = self._copy("sparse")
                path = package / "data" / "packages.jsonl"
                _save(path, change(_rows(path)))
                self._refused(package)

    def test_no_packages_file_and_a_broken_one_are_refused(self) -> None:
        package = self._copy("sparse")
        path = package / "data" / "packages.jsonl"
        path.write_bytes(b"{broken\n")
        self.assertIn("packages.jsonl", self._refused(package))
        path.unlink()
        self._refused(package)

    def test_a_row_that_lacks_a_column_is_refused_as_the_engine_refuses_it(self) -> None:
        package = self._copy("sparse")
        path = package / "data" / "requirements.jsonl"
        rows = _rows(path)
        absent = next(column for column, value in rows[0].items() if value is None)
        _save(path, [{k: v for k, v in r.items() if k != absent} for r in rows])
        self.assertIn(f"requirements.{absent}", self._refused(package))

    def test_a_row_with_null_in_its_primary_key_is_refused(self) -> None:
        # no other row of the fixture names these two rows, so the store still loads
        for table, column in (("progress_entries", "id"), ("packages", "name")):
            with self.subTest(table):
                package = self._copy("sparse")
                path = package / "data" / f"{table}.jsonl"
                rows = _rows(path)
                _save(path, [*rows[1:], {**rows[0], column: None}])
                store.load(package / "data").close()  # the engine's loader accepts the row
                reason = self._refused(package)
                self.assertIn(f"table {table}", reason)
                self.assertIn(f"column {column}", reason)

    def test_a_jsonl_file_that_is_no_table_of_this_build_is_refused(self) -> None:
        derived = sorted(store.DERIVED_TABLES)[0]
        for name in ("from_a_later_release.jsonl", "UPPER.JSONL", f"{derived}.jsonl"):
            with self.subTest(name):
                package = self._copy("sparse")
                (package / "data" / name).write_bytes(b"")
                store.load(package / "data").close()  # the engine's loader ignores the file
                self.assertIn(name, self._refused(package))

    def test_a_file_with_another_extension_is_not_refused(self) -> None:
        package = self._copy("sparse")
        for name in (store.LOCK_NAME, "notes.txt", "risks.jsonl.writing"):
            (package / "data" / name).write_bytes(b"x")
        self.assertEqual(source.read(package), source.read(self.packages["sparse"]))

    def test_a_folder_with_no_data_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._refused(Path(tmp))
            self._refused(Path(tmp) / "absent")

    # ----------------------------------------------------------------- a store that moves

    def _moved(self, change: Callable[[Path], object], after_load: bool = True) -> str:
        package, load = self._copy("sparse"), store.load

        def moving(data_dir: Path) -> object:
            if after_load:
                conn = load(data_dir)
                self.addCleanup(conn.close)
                change(Path(data_dir))
                return conn
            change(Path(data_dir))
            return load(data_dir)

        with mock.patch.object(source.store, "load", moving), \
                self.assertRaises(source.Moved) as caught:
            source.read(package)
        return str(caught.exception)

    def test_a_file_that_changes_during_the_read_is_named(self) -> None:
        self.assertEqual(self._moved(lambda d: (d / "requirements.jsonl").write_bytes(b"")),
                         "requirements.jsonl")

    def test_a_file_that_appears_or_leaves_during_the_read_is_named(self) -> None:
        self.assertEqual(self._moved(lambda d: (d / "risks.jsonl").write_bytes(b"")), "risks.jsonl")
        self.assertEqual(self._moved(lambda d: (d / "decisions.jsonl").unlink()), "decisions.jsonl")

    def test_a_change_that_also_stops_the_load_is_a_move(self) -> None:
        self.assertEqual(self._moved(lambda d: (d / "decisions.jsonl").write_bytes(b"{half"), False),
                         "decisions.jsonl")

    def test_a_file_that_leaves_before_its_fingerprint_is_a_move(self) -> None:
        with mock.patch.object(Path, "read_bytes", side_effect=FileNotFoundError), \
                self.assertRaises(source.Moved):
            source.read(self.packages["sparse"])


if __name__ == "__main__":
    unittest.main()
