"""Probe facts that no census example can show. Prints ids and counts only."""
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "C:/Users/ahammo/Repos/tamheed/tests/tamheed_md")
import census_tool as ct
import fixtures as fx

srv = fx.srv
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    fx.full(root)
    fx.trial(root)
    saved = (srv.PACKAGE_ROOT, srv._now)
    srv.PACKAGE_ROOT, srv._now = root, (lambda: fx.CLOCK)
    try:
        srv.package_open("full")
        conn = srv._CURRENT.conn
        types = [r[0] for r in conn.execute("SELECT type_id FROM entity_types")]
        print("types with no table:", [t for t in types if t not in srv.ENTITY_TABLES])
        print("types with no custom_attributes:", [t for t in types if t in srv.ENTITY_TABLES
              and "custom_attributes" not in srv._columns(srv.ENTITY_TABLES[t])])
        fam = sorted(set(srv.ENTITY_TABLES.values()) - set(srv._NON_ID_TABLES))
        print("families without last_referenced:", [t for t in fam if "last_referenced" not in srv._columns(t)])
        globs = {}
        for t in fam:
            sql = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone()[0]
            globs[t] = re.findall(r"\bid\s+GLOB\s+'([^']+)'", sql)
        print("no glob:", [t for t in fam if not globs[t]])
        heads = [(g.split("[")[0], t) for t in fam for g in globs[t]]
        print("prefix clash:", [(a, b) for a in heads for b in heads if a < b and a[0] == b[0]])
        print("fk on:", conn.execute("PRAGMA foreign_keys").fetchone())
        for table, eid in (("requirements", "FR-001"), ("glossary_terms", "GT-001")):
            conn.execute("SAVEPOINT p")
            try:
                conn.execute(f"DELETE FROM {table} WHERE id = ?", (eid,))
                left = conn.execute("SELECT count(*) FROM entity_index WHERE id = ?", (eid,)).fetchone()[0]
                print("delete", eid, "accepted, index rows", left)
            except Exception as exc:
                print("delete", eid, "refused", type(exc).__name__, ascii(str(exc)))
            conn.execute("ROLLBACK TO p"); conn.execute("RELEASE p")
        for t in types:
            idx = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name GLOB ?",
                                             (f"trg_{srv.ENTITY_TABLES[t]}_a[id]",))]
            if len(idx) != 2:
                print("index triggers", t, idx)
        r = srv.entity_upsert([{"type": "entity-type", "type_id": "test", "operator_confirm": True,
                                "custom_attributes": {"fields": [{"name": "\ud800"}]}}])
        print("surrogate declaration:", r["ok"], ascii(r["items"][0].get("error"))[:120] if "items" in r else ascii(r)[:200])
        r = srv.entity_upsert([{"type": "requirement", "id": "FR-001", "kind": "functional", "title": "x"}])
        r = srv.progress_update([{"entry": ""}]); print("empty entry:", r["ok"])
        r = srv.work_bind("", ["PE-001"]); print("empty ref:", r["ok"])
        r = srv.work_bind("c", ["PE-001"], note={"a": 1}); print("dict note:", r["ok"], ascii(r.get("error"))[:100])
        srv.package_close()
        srv.package_open("trial")
        conn = srv._CURRENT.conn
        st = lambda i: conn.execute("SELECT lifecycle_status FROM requirements WHERE id=?", (i,)).fetchone()[0]
        n0 = conn.execute("SELECT count(*) FROM progress_entries").fetchone()[0]
        # a third criterion, Draft and then Rejected, with no retired_in, holds the requirement back
        base = {"type": "acceptance-criterion", "id": "AC-009", "title": "t", "requirement_id": "FR-002"}
        print(srv.entity_upsert([{**base, "lifecycle_status": "Rejected"}])["ok"])
        srv.audit_record([{"ac_id": "AC-003", "verdict": "Met"}])
        print("rejected AC, no retired_in:", st("FR-002"))
        print(srv.entity_upsert([{**base, "retired_in": 1}])["ok"], "after retired_in alone:", st("FR-002"))
        srv.audit_record([{"ac_id": "AC-003", "verdict": "Met"}])
        print("next Met verdict:", st("FR-002"), "new journal rows", conn.execute("SELECT count(*) FROM progress_entries").fetchone()[0] - n0)
        # approve a requirement after its verdicts
        print(srv.entity_upsert([{"type": "requirement", "id": "FR-050", "kind": "functional", "title": "t", "source_kind": "brief", "source_span": "b"},
              {"type": "acceptance-criterion", "id": "AC-050", "title": "t", "requirement_id": "FR-050"}])["ok"])
        srv.audit_record([{"ac_id": "AC-050", "verdict": "Met"}]); a = st("FR-050")
        print(srv.entity_upsert([{"type": "requirement", "id": "FR-050", "kind": "functional", "title": "t", "lifecycle_status": "Approved"}])["ok"], "draft:", a, "approved later:", st("FR-050"))
        # the ADR trigger does not guard the status
        srv.entity_upsert([{"type": "adr", "id": "ADR-0009", "title": "t", "lifecycle_status": "Approved"}])
        print("ADR back to Draft:", srv.entity_upsert([{"type": "adr", "id": "ADR-0009", "title": "t", "lifecycle_status": "Draft"}])["ok"])
        # the number that decides the id
        srv.entity_upsert([{"type": "progress-entry", "id": "PE-1200", "entry": "x"}])
        print("next id:", srv.progress_update([{"entry": "y"}])["ids"])
    finally:
        if srv._CURRENT is not None:
            srv.package_close()
        srv.PACKAGE_ROOT, srv._now = saved
