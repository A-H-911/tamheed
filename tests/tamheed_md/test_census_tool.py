"""The census tool counts a made-up engine rightly, normalizes a result, and runs examples.

No test here reads the code of the real engine, so a later engine change breaks none of them
(plan 264: no tracking). The examples of the last class run on the engine's tools, and they
assert structure only: a refused write, and the trigger that advances a requirement.
"""
import ast
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import census_tool as ct  # noqa: E402

FAKE_SERVER = '''
def _err(message):
    return {"ok": False, "error": message}                    # line 3: refusal (a dict)


def entity_upsert(items):
    if not items:
        return _err("nothing to write")                       # line 8: refusal (a call of _err)
    for item in items:
        if item.get("type") == "package":
            _write_package_header(item)
        if err := _shape_error(item):
            return {"ok": False, "error": err}                # line 13: refusal (a dict)
        _insert(item)
    return {"ok": True}


def _shape_error(item) -> str | None:
    if "id" not in item:
        return "an item needs an id"                          # line 20: refusal (a reason)
    if len(item["id"]) > 9:
        return (f"the id {item['id']} is too long"            # line 22: refusal (a reason)
                " for this family")
    return None


def _insert(item):
    def refuse(message):
        return {"ok": False, "error": message}                # not a site: the calls count

    if item.get("bad"):
        return refuse("bad item")                             # line 32: refusal (a call of refuse)
    if item.get("worse"):
        raise ValueError("worse")                             # line 34: refusal (a raise)
    conn.execute("INSERT INTO t (id) VALUES (?)", (item["id"],))          # line 35: sql_write
    conn.execute(f"UPDATE {item['table']} SET x = 1")                     # line 36: sql_write
    conn.execute("SELECT 1")
    note = "Insert the row by hand"
    return shared(_pair(note))


def shared(value) -> list[str]:
    problems = []
    if not value:
        problems.append("no value")                           # line 45: refusal (a reason in a list)
    problems.append(value)
    return problems


def progress_update(entries):
    for entry in entries:
        if not entry:
            return _err("an empty entry")                     # line 53: refusal
        conn.execute("INSERT INTO journal VALUES (?)", (shared(entry),))   # line 54: sql_write
        _journal_only(entry)
    return {"ok": True}


def _journal_only(entry):
    conn.execute("DELETE FROM drafts")                        # line 60: sql_write


def _write_package_header(item):
    if "name" in item:
        return {"ok": False, "error": "the name is frozen"}   # line 65: refusal
    conn.execute("UPDATE packages SET title = ?", (item["title"],))        # line 66: sql_write


def audit_record(verdicts):
    return {"ok": True}


def work_bind(ref):
    return {"ok": True}


def _write_entity_type(item):
    return {"ok": True}


def export_html(path):
    if not path:
        return _err("no path")                                # line 83: refusal, outside the write code
    path.write_text("<html>")                                 # line 84: file_write
    with open(path) as fh:                                    # line 85: file_read
        fh.read()
    with open(path, "w") as fh:                               # line 87: file_write
        fh.write("x")
    os.replace(path, path)                                    # line 89: file_write
    text = "a.b".replace("a", "b")
    return [p for p in path.glob("*")]                        # line 91: file_read


def _pair(value):
    if not value:
        return None, "no value to pair"                       # line 96: refusal (text in a tuple)
    return value, None
'''


def _fake_engine(root: Path) -> Path:
    (root / "server").mkdir(parents=True)
    (root / "db").mkdir()
    (root / "hooks").mkdir()
    (root / "server" / "tamheed_server.py").write_text(FAKE_SERVER, encoding="utf-8")
    (root / "server" / "resume_hook.py").write_text("def main():\n    return 0\n\n\ndef _find():\n    return 1\n",
                                                    encoding="utf-8")
    (root / "db" / "store.py").write_text(
        "class Stale(RuntimeError):\n    pass\n\n\ndef commit(path):\n    raise Stale('moved')\n"
        "\n\nMIGRATIONS = sorted(path.glob('*.sql'))\n", encoding="utf-8")
    (root / "hooks" / "hooks.json").write_text(json.dumps(
        {"hooks": {"SessionStart": [{"matcher": "startup", "hooks": [{"type": "command", "command": "x"}]}]}}),
        encoding="utf-8")
    return root


def _lines(sites: list, kind: str) -> list[int]:
    return [int(s.key.split(":")[1]) for s in sites if s.kind == kind]


class CountTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.engine = _fake_engine(Path(self._tmp.name))
        functions = ct.functions_of(ast.parse(FAKE_SERVER))
        t2a, t2b = ct.write_split(functions)
        self.scope = {"write": {"T2a": t2a, "T2b": t2b}, "named": {"T2b": ["trigger:index", "event:x"]},
                      "readiness": {"T2c": [{"scope": "package", "rule": "a"}, {"scope": "package", "rule": "a"}],
                                    "T2d": [{"scope": "slice", "rule": "a"}]}}

    def tearDown(self):
        self._tmp.cleanup()

    def test_each_function_of_the_write_code_has_one_owner(self):
        t2a, t2b = self.scope["write"]["T2a"], self.scope["write"]["T2b"]
        self.assertEqual(t2a, ["_err", "_insert", "_pair", "_shape_error", "entity_upsert", "shared"])
        self.assertEqual(t2b, ["_journal_only", "_write_entity_type", "_write_package_header",
                               "audit_record", "progress_update", "work_bind"])
        self.assertFalse(set(t2a) & set(t2b))
        self.assertNotIn("export_html", t2a + t2b)

    def test_the_sites_of_the_first_write_task(self):
        sites = ct.scope_sites(self.scope, "T2a", engine=self.engine)
        self.assertEqual(_lines(sites, "refusal"), [3, 8, 13, 20, 22, 32, 34, 45, 96])
        self.assertEqual(_lines(sites, "sql_write"), [35, 36])
        self.assertEqual(ct.totals(sites), {"refusal": 9, "sql_write": 2})

    def test_the_sites_of_the_second_write_task_and_its_named_sites(self):
        sites = ct.scope_sites(self.scope, "T2b", engine=self.engine)
        self.assertEqual(_lines(sites, "refusal"), [53, 65])
        self.assertEqual(_lines(sites, "sql_write"), [54, 60, 66])
        self.assertEqual([s.key for s in sites if s.kind in ("trigger", "event")], ["trigger:index", "event:x"])

    def test_a_site_has_one_owner_over_the_three_code_tasks(self):
        real_tools = ct._tool_sites
        ct._tool_sites = lambda: []
        try:
            rest = ct.scope_sites(self.scope, "T2e", engine=self.engine)
        finally:
            ct._tool_sites = real_tools
        server = [s for s in rest if s.key.startswith("server/tamheed_server.py")]
        self.assertEqual(_lines(server, "refusal"), [83])
        self.assertEqual(_lines(server, "file_write"), [84, 87, 89])
        self.assertEqual(_lines(server, "file_read"), [85, 91])
        self.assertEqual(_lines(server, "sql_write"), [])
        store = [s for s in rest if s.key.startswith("db/store.py")]
        self.assertEqual([(s.kind, s.function) for s in store], [("refusal", "commit"), ("file_read", "<module>")])
        self.assertEqual([s.key for s in rest if s.kind == "hook"],
                         ["hook:hooks.json:SessionStart:1", "hook:resume_hook.main", "hook:resume_hook._find"])
        first = {s.key for s in ct.scope_sites(self.scope, "T2a", engine=self.engine)}
        second = {s.key for s in ct.scope_sites(self.scope, "T2b", engine=self.engine)}
        self.assertFalse(first & second or first & {s.key for s in rest} or second & {s.key for s in rest})

    def test_the_tool_sites_follow_the_engine_they_read(self):
        _, srv = ct._engine()
        sites = ct._tool_sites()
        self.assertEqual(ct.totals(sites)["tool"], len(srv.TOOLS))
        self.assertIn("param:entity_upsert.entities", [s.key for s in sites])

    def test_the_readiness_sites_and_a_rule_name_two_times(self):
        self.assertEqual([s.key for s in ct.scope_sites(self.scope, "T2c")],
                         ["readiness:package:a", "readiness:package:a#2"])
        self.assertEqual([s.key for s in ct.scope_sites(self.scope, "T2d")], ["readiness:slice:a"])
        with self.assertRaises(SystemExit):
            ct.scope_sites(self.scope, "T9")

    def test_a_census_file_against_its_scope(self):
        sites = ct.scope_sites(self.scope, "T2b", engine=self.engine)
        keys = [s.key for s in sites]
        good = {"entries": [{"id": f"E{n}", "engine_source": key, "page": "guide/operations.md"}
                            for n, key in enumerate(keys[:-1])],
                "exclusions": [{"id": "X1", "engine_source": keys[-1], "reason": "the engine's own"}]}
        self.assertEqual(ct.check_census(good, sites), [])
        bad = {"entries": [{"id": "E0", "engine_source": keys[0], "page": "p", "no_place_here": "r"},
                           {"id": "E1", "engine_source": keys[0], "page": "p"},
                           {"id": "", "engine_source": "server/other.py:1:0", "no_place_here": "r"}],
               "exclusions": [{"id": "X1", "engine_source": keys[1]}]}
        faults = ct.check_census(bad, sites)
        self.assertIn(f"missing: {keys[2]}", faults)
        self.assertIn("not a site of this scope: server/other.py:1:0", faults)
        self.assertIn(f"named 2 times: {keys[0]}", faults)
        self.assertIn("an entry needs an id and one of page, no_place_here: 'E0'", faults)
        self.assertIn("an entry needs an id and one of page, no_place_here: ''", faults)
        self.assertIn("an exclusion needs an id and a reason: 'X1'", faults)

    def test_a_rule_that_the_tool_cannot_see_has_an_entry_of_its_own(self):
        # The factual review found rules with no site: a list of a report, a CHECK of the
        # schema. Such an entry names its place with the word `unseen:` before it.
        sites = ct.scope_sites(self.scope, "T2b", engine=self.engine)
        base = {"entries": [{"id": f"E{n}", "engine_source": s.key, "page": "guide/operations.md"}
                            for n, s in enumerate(sites)], "exclusions": []}
        more = {"id": "N1", "engine_source": "unseen:server/tamheed_server.py:4547", "page": "guide/readiness.md"}
        good = {"entries": base["entries"] + [more], "exclusions": []}
        self.assertEqual(ct.check_census(good, sites), [])
        self.assertEqual(ct.unseen(good), 1)
        self.assertEqual(ct.unseen(base), 0)
        twice = {"entries": good["entries"] + [dict(more, id="N2")], "exclusions": []}
        self.assertIn("named 2 times: unseen:server/tamheed_server.py:4547", ct.check_census(twice, sites))
        left = {"entries": base["entries"],
                "exclusions": [{"id": "X9", "engine_source": "unseen:db/schema.sql:1", "reason": "r"}]}
        self.assertIn("an exclusion cannot name a rule that the tool cannot see: 'X9'", ct.check_census(left, sites))
        bare = {"entries": base["entries"] + [dict(more, engine_source="unseen:")], "exclusions": []}
        self.assertIn("not a site of this scope: unseen:", ct.check_census(bare, sites))


class NormalizeTest(unittest.TestCase):
    def test_an_id_and_a_time_are_normalized(self):
        result = {"ok": True, "id": "PE-012", "at": ct.CLOCK, "items": [{"id": "AV-3", "ac": "AC-003"}],
                  "note": f"PE-7 corrects PE-6 at {ct.CLOCK}", "n": 5, "kept": "FR-001 SPE-1 PE-x"}
        self.assertEqual(ct.normalize(result), {
            "ok": True, "id": "PE-<n>", "at": "<time>", "items": [{"id": "AV-<n>", "ac": "AC-003"}],
            "note": "PE-<n> corrects PE-<n> at <time>", "n": 5, "kept": "FR-001 SPE-1 PE-x"})

    def test_contains_compares_with_type(self):
        self.assertTrue(ct.contains({"a": 1, "b": [{"c": "x", "d": 2}]}, {"b": [{"c": "x"}]}))
        self.assertFalse(ct.contains({"a": 1}, {"a": True}))
        self.assertFalse(ct.contains({"a": 1}, {"a": 1.0}))
        self.assertFalse(ct.contains({"a": [1]}, {"a": [2]}))
        self.assertFalse(ct.contains([1], {"a": 1}))

    def test_a_result_against_what_an_example_expects(self):
        result = {"ok": False, "error": "batch refused", "items": [{"ok": False, "error": "FR-001: no title"}]}
        self.assertEqual(ct.check_result(result, {"ok": False, "error_has": ["no title", "batch"]}), [])
        self.assertEqual(ct.check_result(result, {"ok": True, "error_has": ["absent"], "result": {"x": 1}}),
                         ["ok is False, not True", "the error does not hold 'absent'",
                          "the result does not hold the expected part"])


class ScopeFileTest(unittest.TestCase):
    """The committed scope file is whole. It is not compared with the engine (no tracking)."""

    def test_each_function_and_each_rule_site_is_assigned_one_time(self):
        scope = ct.load_scope()
        t2a, t2b = scope["write"]["T2a"], scope["write"]["T2b"]
        self.assertEqual(len(set(t2a + t2b)), len(t2a) + len(t2b))
        self.assertTrue(set(ct.ROOTS_A) <= set(t2a) and set(ct.ROOTS_B) <= set(t2b))
        first, second = scope["readiness"]["T2c"], scope["readiness"]["T2d"]
        keys = ct.readiness_keys(first) + ct.readiness_keys(second)
        self.assertEqual(len(set(keys)), len(keys))
        self.assertEqual(len(first), ct.FIRST_READINESS)
        self.assertEqual({site["scope"] for site in first}, {"package"})
        self.assertEqual({site["scope"] for site in second}, {"package", "phase", "slice"})
        named = [key for keys in scope["named"].values() for key in keys]
        self.assertEqual(len(set(named)), len(named))
        self.assertIn("trigger:index", scope["named"]["T2b"])


class RunTest(unittest.TestCase):
    CENSUS = {"entries": [
        {"id": "refused-write", "engine_source": "x", "page": "p", "example": {
            "fixture": "empty",
            "steps": [{"tool": "entity_upsert", "args": {"entities": [
                {"type": "risk", "id": "RISK-001", "title": "t", "probability": "extreme"}]}}],
            "expect": {"ok": False},
            "after": [{"table": "risks", "count": 0}]}},
        {"id": "auto-advance", "engine_source": "y", "page": "p", "example": {
            "fixture": "trial",
            "steps": [{"tool": "progress_update", "args": {"entries": [{"entry": "a note"}]}},
                      {"tool": "audit_record", "args": {"verdicts": [
                          {"ac_id": "AC-003", "verdict": "Met", "evidence": "It ran."}]}}],
            "before": [{"table": "requirements", "where": {"id": "FR-002"}, "has": {"lifecycle_status": "Approved"}}],
            "expect": {"ok": True},
            "after": [{"table": "requirements", "where": {"id": "FR-002"}, "has": {"lifecycle_status": "Implemented"}},
                      {"table": "audit_verdicts", "where": {"ac_id": "AC-003"}, "count": 1},
                      {"table": "audit_verdicts", "where": {"ac_id": "AC-003"},
                       "has": {"recorded_at": "<time>", "id": "AV-<n>", "verdict": "Met"}}]}},
        {"id": "no-example", "engine_source": "z", "no_place_here": "the engine's own"},
    ]}

    def _run(self, census: dict) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "census.json"
            path.write_text(json.dumps(census), encoding="utf-8")
            out = io.StringIO()
            return ct.run_file(path, out=out), out.getvalue()

    def test_the_examples_run_on_the_engine(self):
        code, text = self._run(self.CENSUS)
        self.assertEqual(code, 0, text)
        self.assertIn("pass refused-write", text)
        self.assertIn("pass auto-advance", text)
        self.assertIn("2 examples, 0 failed, 1 entries with no example", text)

    def test_a_wrong_expectation_fails_and_names_the_fault(self):
        wrong = json.loads(json.dumps(self.CENSUS))
        wrong["entries"][0]["example"]["expect"] = {"ok": True}
        wrong["entries"][1]["example"]["after"][0]["has"] = {"lifecycle_status": "Approved"}
        wrong["entries"][1]["example"]["before"] = [{"table": "requirements", "where": {"nope": 1}, "count": 1}]
        code, text = self._run(wrong)
        self.assertEqual(code, 1, text)
        self.assertIn("FAIL refused-write\n     ok is False, not True", text)
        self.assertIn("FAIL auto-advance", text)
        self.assertIn("before: no such table or column", text)
        self.assertIn("after: requirements {'id': 'FR-002'}: no single row with", text)

    def test_the_run_leaves_the_engine_as_it_found_it(self):
        _, srv = ct._engine()
        before = (srv.PACKAGE_ROOT, srv._now, srv._CURRENT)
        self._run(self.CENSUS)
        self.assertEqual((srv.PACKAGE_ROOT, srv._now, srv._CURRENT), before)

    def test_the_command_line(self):
        saved = sys.stdout
        sys.stdout = io.StringIO()
        try:
            self.assertEqual(ct.main([]), 2)
            self.assertEqual(ct.main(["count", "T2c"]), 0)
            listed = sys.stdout.getvalue()
        finally:
            sys.stdout = saved
        self.assertIn("readiness:package:", listed)
        self.assertRegex(listed, r"T2c: \d+ sites")


if __name__ == "__main__":
    unittest.main()
