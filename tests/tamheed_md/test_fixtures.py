"""The fixtures build, keep their promises and leave the engine as they found it (plan 264, T0)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fixtures  # noqa: E402
import store  # noqa: E402  (fixtures put the engine on the path)

srv = fixtures.srv


def _stored(package: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in sorted((package / "data").glob("*.jsonl"))}


class FixturesTest(unittest.TestCase):
    def test_each_fixture_builds_two_times_with_equal_bytes(self):
        root_before, now_before = srv.PACKAGE_ROOT, srv._now
        for name, build in fixtures.ALL.items():
            with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
                first, second = build(Path(one)), build(Path(two))
                self.assertEqual(first.name, name)
                self.assertEqual(_stored(first), _stored(second), name)
                self.assertTrue(_stored(first), name)
                self.assertFalse((first / "data" / ".lock").exists(), name)
            self.assertIsNone(srv._CURRENT, name)
            self.assertIs(srv.PACKAGE_ROOT, root_before, name)
            self.assertIs(srv._now, now_before, name)

    def test_full_fills_each_table_of_its_own_list(self):
        # The list is the fixture's own (no tracking): a family that a later release adds
        # has no row here, and this test still passes.
        with tempfile.TemporaryDirectory() as tmp:
            stored = _stored(fixtures.full(Path(tmp)))
        conn = store.connect()
        known = set(store._tables(conn))
        conn.close()
        self.assertTrue(set(fixtures.FULL_TABLES) <= known)
        for table in fixtures.FULL_TABLES:
            self.assertIn(f"{table}.jsonl", stored)

    def test_the_trial_store_is_ready_for_its_jobs_today(self):
        with tempfile.TemporaryDirectory() as tmp:
            faults = fixtures.trial_ready(fixtures.trial(Path(tmp)))
        # A fault here is news about the engine, not a broken fixture: the trial needs to know.
        # So this test does not ask for an empty list (no tracking). It asks that the function
        # gives texts and leaves no open package behind.
        self.assertIsInstance(faults, list)
        self.assertTrue(all(isinstance(fault, str) and fault for fault in faults))
        self.assertIsNone(fixtures.srv._CURRENT)

    def test_behind_lacks_the_newest_families(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry = (fixtures.behind(Path(tmp)) / "data" / "entity_types.jsonl").read_text(encoding="utf-8")
        for family in fixtures.NEWEST:
            self.assertNotIn(f'"type_id":"{family}"', registry)
        self.assertIn('"type_id":"requirement"', registry)

    def test_hostile_ids_reach_the_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = (fixtures.hostile(Path(tmp)) / "data" / "requirements.jsonl").read_text(encoding="utf-8")
        for entity_id in ("FR-9/x", "FR-10|x", "FR-12."):
            self.assertIn(f'"id":"{entity_id}"', text)

    def test_a_refused_write_stops_the_build(self):
        with self.assertRaises(AssertionError) as caught:
            fixtures._must({"ok": False, "items": [{"ok": False, "id": "FR-1", "error": "refused"}]})
        self.assertIn("refused", str(caught.exception))
        self.assertEqual(fixtures._must({"ok": True}), {"ok": True})


if __name__ == "__main__":
    unittest.main()
