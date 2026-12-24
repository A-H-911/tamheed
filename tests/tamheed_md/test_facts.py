"""The two reference files of an export (plan 264, T3): `schema.sql` and `rules.json`.

Each expectation comes from the engine at test time, or from the golden `rules.json`. No test
pins a count, a version or a list of the real engine.
"""
from __future__ import annotations

import ast
import json
import re
import sqlite3
import sys
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

import tamheed_md as md  # noqa: E402

md.use_engine()
import ste_lint  # noqa: E402
import store  # noqa: E402
import tamheed_server as srv  # noqa: E402

from tamheed_md import facts  # noqa: E402

GOLDEN = Path(__file__).resolve().parent / "golden" / "export" / "reference" / "rules.json"
KEYS = {"columns", "families", "references", "id_patterns", "allowed_values", "allowed_patterns",
        "relations", "event_types", "server_only_events", "plugin_skills", "plain_words", "versions"}
LEFT_OUT_TYPE = next(kind for kind, table in srv.ENTITY_TABLES.items() if table == md.LEFT_OUT_TABLE)

# A family that no engine has. It shows that `rules()` follows the engine and holds no list.
PROBE_SQL = f"""
CREATE TABLE probes (
  id     TEXT PRIMARY KEY CHECK (id IN ('PRB-x') OR id GLOB 'PRB-[0-9]*'),  -- CHECK (id GLOB 'NO-*')
  state  TEXT NOT NULL DEFAULT 'a--b' CHECK (state IN
    ('a--b', 'it''s', 'c)', 'd')),  -- a comment: CHECK (ghost IN ('x'))
  level  INTEGER CHECK (level IN (-1, 0,2)),
  mood   TEXT CHECK (mood IN ('m') OR mood GLOB 'it''s:*'
                     OR mood GLOB 'n)*'),
  note   TEXT CHECK (note GLOB 'x*'),
  parent TEXT REFERENCES probes(id),
  about  TEXT REFERENCES entity_index(id),
  kind   TEXT REFERENCES entity_types(type_id),
  report TEXT REFERENCES {md.LEFT_OUT_TABLE}(id)
);
"""


def _master(conn: sqlite3.Connection) -> list[tuple]:
    return conn.execute("SELECT type, name, tbl_name, sql FROM sqlite_master ORDER BY rowid").fetchall()


def _engine_tables() -> list[str]:
    with closing(store.connect()) as conn:
        return [t for t in store._tables(conn) if t != md.LEFT_OUT_TABLE]


def _rules_with_probe() -> dict:
    """Give the rules of an engine that has one more family."""
    connect = store.connect

    def with_probe() -> sqlite3.Connection:
        conn = connect()
        conn.executescript(PROBE_SQL)
        return conn

    with mock.patch.object(store, "connect", with_probe), \
            mock.patch.dict(srv.ENTITY_TABLES, {"probe": "probes"}), \
            mock.patch.object(srv, "BASELINE_ENTITY_TYPES",
                              [("probe", "Probe", "PRB-", "Always"), *srv.BASELINE_ENTITY_TYPES]):
        return facts.rules()


class SchemaTest(unittest.TestCase):
    def test_the_text_rebuilds_the_same_database(self):
        text = facts.schema_sql()
        with closing(store.connect()) as engine, closing(sqlite3.connect(":memory:")) as copy:
            copy.executescript(text)
            self.assertTrue(_master(engine) == _master(copy), "the two sqlite_master differ")

    def test_each_statement_ends_with_a_semicolon_and_a_newline(self):
        with closing(store.connect()) as conn:
            want = "".join(row[3] + ";\n" for row in _master(conn) if row[3] is not None)
        self.assertTrue(facts.schema_sql() == want, "the text differs")


class ShapeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = facts.rules()

    def test_the_keys_are_those_of_the_contract(self):
        self.assertEqual(set(self.rules), KEYS)

    def test_two_calls_give_equal_json(self):
        again = facts.rules()
        self.assertTrue(self.rules == again)
        texts = [json.dumps(r, ensure_ascii=False, indent=2, sort_keys=True) for r in (self.rules, again)]
        self.assertTrue(texts[0] == texts[1])
        self.assertTrue(json.loads(texts[0]) == self.rules)  # no tuple and no key that is not text

    def test_a_change_of_one_result_does_not_reach_the_next(self):
        spoiled = facts.rules()
        spoiled["server_only_events"].clear()
        spoiled["plain_words"].clear()
        spoiled["relations"].clear()
        self.assertTrue(facts.rules() == self.rules)

    def test_the_standup_report_is_in_no_key(self):
        text = json.dumps(self.rules)
        self.assertNotIn(md.LEFT_OUT_TABLE, text)
        self.assertNotIn(LEFT_OUT_TYPE, text)

    def test_the_source_types_no_engine_name(self):
        tree = ast.parse(Path(facts.__file__).read_text(encoding="utf-8"))
        typed = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        with closing(store.connect()) as conn:
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            columns = {c for t in tables for c in store._columns(conn, t)}
        allowed = {v for t in self.rules["allowed_values"].values() for vals in t.values() for v in vals}
        names = (tables | columns | set(self.rules["relations"]) | srv.PE_EVENT_TYPES | set(srv.ENTITY_TABLES)
                 | allowed | {self.rules["versions"]["engine"]})
        # Some keys of the contract are also column names of the engine.
        contract = KEYS | {key for name in ("columns", "families", "references")
                           for item in (self.rules[name] if name != "columns" else
                                        next(iter(self.rules[name].values()))) for key in item}
        self.assertEqual((typed & names) - contract, set())


class TablesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = facts.rules()

    def test_columns_follow_the_schema(self):
        columns = self.rules["columns"]
        self.assertEqual(sorted(columns), sorted(_engine_tables()))
        with closing(store.connect()) as conn:
            for table, items in columns.items():
                want = [{"name": name, "type": kind, "notnull": bool(notnull), "default": default,
                         "pk": bool(pk)}
                        for _, name, kind, notnull, default, pk in conn.execute(f"PRAGMA table_info({table})")]
                self.assertEqual(items, want)
                self.assertLessEqual({item["type"] for item in items}, {"TEXT", "INTEGER"})

    def test_families_follow_the_registry(self):
        want = [{"type": kind, "table": srv.ENTITY_TABLES[kind], "label": label, "prefix": prefix,
                 "class": group}
                for kind, label, prefix, group in srv.BASELINE_ENTITY_TYPES if kind != LEFT_OUT_TYPE]
        self.assertEqual(self.rules["families"], want)

    def test_references_agree_with_the_engine(self):
        tables = set(_engine_tables())
        with closing(store.connect()) as conn:
            read, skipped = srv._fk_columns(conn)
        got = self.rules["references"]
        for in_links, pairs in ((True, read), (False, skipped)):
            self.assertEqual([(r["table"], r["column"]) for r in got if r["in_links"] is in_links],
                             [pair for pair in pairs if pair[0] in tables])
        self.assertEqual({r["table"] for r in got if not r["in_links"]}, {"progress_entries"})
        self.assertEqual(got, sorted(got, key=lambda r: (r["table"], r["column"])))

    def test_reference_targets_are_the_parents(self):
        with closing(store.connect()) as conn:
            for ref in self.rules["references"]:
                parents = {row[3]: row[2] for row in conn.execute(f"PRAGMA foreign_key_list({ref['table']})")}
                self.assertEqual(ref["target"], parents[ref["column"]])

    def test_the_golden_tables_agree(self):
        golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
        for table, items in golden["columns"].items():
            self.assertEqual(self.rules["columns"][table], items)
        families = self.rules["families"]
        places = [families.index(family) for family in golden["families"]]
        self.assertEqual(places, sorted(places))
        for ref in golden["references"]:
            self.assertIn(ref, self.rules["references"])

    def test_each_prefix_of_a_family_is_in_a_pattern_of_its_table(self):
        for family in self.rules["families"]:
            patterns = self.rules["id_patterns"][family["table"]]
            self.assertTrue(any(p.startswith(family["prefix"]) for p in patterns), family["table"])
        self.assertLessEqual(set(self.rules["id_patterns"]), set(self.rules["columns"]))

    def test_no_check_set_of_the_schema_is_missed(self):
        # The count of the word IN inside a CHECK, for each table, by a plain scan of the text.
        with closing(store.connect()) as conn:
            for table in self.rules["columns"]:
                sql = conn.execute("SELECT sql FROM sqlite_master WHERE name = ?", (table,)).fetchone()[0]
                bare = re.sub(r"--[^\n]*", "", sql)
                sets = self.rules["allowed_values"].get(table, {})
                self.assertEqual(len(re.findall(r"\bIN\s*\(", bare)), len(sets), table)
                self.assertTrue(all(sets.values()), table)

    def test_no_pattern_of_the_schema_is_missed(self):
        with closing(store.connect()) as conn:
            for table in self.rules["columns"]:
                sql = conn.execute("SELECT sql FROM sqlite_master WHERE name = ?", (table,)).fetchone()[0]
                bare = re.sub(r"--[^\n]*", "", sql)
                patterns = self.rules["allowed_patterns"].get(table, {})
                got = [*self.rules["id_patterns"].get(table, []), *(p for ps in patterns.values() for p in ps)]
                self.assertEqual(sorted(re.findall(r"\bGLOB\s+'([^']*)'", bare)), sorted(got), table)
                self.assertLessEqual(set(patterns), set(self.rules["allowed_values"].get(table, {})), table)

    def test_a_column_with_a_pattern_is_the_mode_of_the_package(self):
        self.assertTrue(self.rules["allowed_patterns"]["packages"]["mode"])
        self.assertTrue(all(ps for t in self.rules["allowed_patterns"].values() for ps in t.values()))
        self.assertTrue(all(self.rules["allowed_patterns"].values()))

    def test_the_engine_accepts_each_default(self):
        for table, sets in self.rules["allowed_values"].items():
            defaults = {c["name"]: c["default"] for c in self.rules["columns"][table]}
            for column, values in sets.items():
                if defaults[column] is not None:
                    self.assertIn(defaults[column], [repr(v) for v in values], (table, column))


class RegistersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = facts.rules()

    def test_relations_are_the_rules_and_the_untyped_ones(self):
        relations = self.rules["relations"]
        self.assertEqual(sorted(relations), sorted(self.rules["allowed_values"]["trace_edges"]["relation"]))
        for name, rule in relations.items():
            engine = srv.RELATION_RULES.get(name, "ANY")
            want = engine if isinstance(engine, str) else {
                side: "ANY" if types is None else sorted(types) for side, types in zip(("from", "to"), engine)}
            self.assertEqual(rule, want, name)
        self.assertEqual(relations["relates_to"], "ANY")
        self.assertEqual(relations["supersedes"], "SAME_TYPE")

    def test_events(self):
        self.assertEqual(self.rules["event_types"], sorted(srv.PE_EVENT_TYPES))
        self.assertEqual(self.rules["event_types"],
                         sorted(self.rules["allowed_values"]["progress_entries"]["event_type"]))
        self.assertEqual(self.rules["server_only_events"], srv._SERVER_ONLY_EVENTS)

    def test_plugin_skills(self):
        self.assertEqual(self.rules["plugin_skills"], sorted(srv._plugin_skill_names()))
        self.assertTrue(self.rules["plugin_skills"])

    def test_plain_words(self):
        path = REPO / "plugins" / "tamheed" / "references" / "vocabulary.md"
        self.assertEqual(self.rules["plain_words"], ste_lint.load_vocabulary(path))

    def test_versions(self):
        manifest = REPO / "plugins" / "tamheed" / ".claude-plugin" / "plugin.json"
        with closing(store.connect()) as conn:
            head = conn.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(self.rules["versions"],
                         {"tool": md.TOOL_VERSION, "schema": head,
                          "engine": json.loads(manifest.read_text(encoding="utf-8"))["version"]})


class FollowsTheEngineTest(unittest.TestCase):
    """A change of the engine reaches the result with no change of `facts.py`."""

    def test_a_new_family(self):
        rules = _rules_with_probe()
        self.assertEqual([c["name"] for c in rules["columns"]["probes"]],
                         ["id", "state", "level", "mood", "note", "parent", "about", "kind", "report"])
        self.assertEqual(rules["families"][0], {"type": "probe", "table": "probes", "label": "Probe",
                                                "prefix": "PRB-", "class": "Always"})
        self.assertEqual(rules["id_patterns"]["probes"], ["PRB-[0-9]*"])
        self.assertEqual(rules["allowed_values"]["probes"],
                         {"id": ["PRB-x"], "state": ["a--b", "it's", "c)", "d"], "level": [-1, 0, 2],
                          "mood": ["m"]})
        # Not here: the primary key, and `note`, which has a pattern and no closed set.
        self.assertEqual(rules["allowed_patterns"]["probes"], {"mood": ["it's:*", "n)*"]})
        # A parent that is no exported family gives no item: the registry and the left-out table.
        self.assertEqual([r for r in rules["references"] if r["table"] == "probes"],
                         [{"table": "probes", "column": "about", "target": "entity_index", "in_links": True},
                          {"table": "probes", "column": "parent", "target": "probes", "in_links": True}])

    def test_a_relation_with_one_side_open(self):
        rules = {"tests": (None, {"b", "a"}), "supersedes": ({"c"}, None)}
        with mock.patch.dict(srv.RELATION_RULES, rules):
            relations = facts.rules()["relations"]
        self.assertEqual(relations["tests"], {"from": "ANY", "to": ["a", "b"]})
        self.assertEqual(relations["supersedes"], {"from": ["c"], "to": "ANY"})

    def test_new_constants(self):
        words = {"approved": {"a": "b"}, "extra": {"z", "y"}}
        with mock.patch.object(srv, "PE_EVENT_TYPES", {"b", "a"}), \
                mock.patch.object(srv, "_SERVER_ONLY_EVENTS", {"b": "a tool"}), \
                mock.patch.object(srv, "RELATION_RULES", {"tests": ({"y", "x"}, {"z"})}), \
                mock.patch.object(srv, "_plugin_skill_names", lambda: ["b", "a"]), \
                mock.patch.object(srv, "_plugin_version", lambda: "x.y"), \
                mock.patch.object(store, "schema_version", lambda: -1), \
                mock.patch.object(ste_lint, "load_vocabulary", lambda path: words):
            rules = facts.rules()
        self.assertEqual(rules["event_types"], ["a", "b"])
        self.assertEqual(rules["server_only_events"], {"b": "a tool"})
        self.assertEqual(rules["relations"]["tests"], {"from": ["x", "y"], "to": ["z"]})
        self.assertEqual(rules["relations"]["supersedes"], "ANY")
        self.assertEqual(rules["plugin_skills"], ["a", "b"])
        self.assertEqual(rules["versions"], {"tool": md.TOOL_VERSION, "engine": "x.y", "schema": -1})
        self.assertEqual(rules["plain_words"], {"approved": {"a": "b"}, "extra": ["y", "z"]})


if __name__ == "__main__":
    unittest.main()
