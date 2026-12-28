"""Probe the halves of a statement that its one judged step does not show. Prints ok and ids only."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "C:/Users/ahammo/Repos/tamheed/tests/tamheed_md")
import census_tool as ct
import fixtures as fx

srv = fx.srv
FAILED = []


def check(name, cond):
    print("ok  " if cond else "BAD ", name)
    if not cond:
        FAILED.append(name)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    fx.full(root)
    fx.trial(root)
    saved = (srv.PACKAGE_ROOT, srv._now)
    srv.PACKAGE_ROOT, srv._now = root, (lambda: fx.CLOCK)
    up = lambda *i: srv.entity_upsert(list(i))
    one = lambda sql, *p: srv._CURRENT.conn.execute(sql, p).fetchone()[0]
    pes = lambda: one("SELECT count(*) FROM progress_entries")
    try:
        srv.package_open("full")
        for col, bad in (("subject_id", "FR-999"), ("corrects", "FR-001"), ("phase_id", "SL-001"), ("slice_id", "PH-1")):
            r = srv.progress_update([{"entry": "x", col: bad}])
            check(f"journal {col} reference", not r["ok"] and "FOREIGN KEY" in r["error"])
        for col, bad in (("verdict", "Done"), ("verified_by", "robot"), ("verification_method", "guess")):
            r = srv.audit_record([{"ac_id": "AC-001", "verdict": "Met", **{col: bad}}])
            check(f"verdict {col} set", not r["ok"] and "is not one of" in r["error"])
        for ev in srv._SERVER_ONLY_EVENTS:
            check(f"caller event {ev} refused", not srv.progress_update([{"entry": "x", "event_type": ev}])["ok"])
        check("empty audit batch refused", not srv.audit_record([])["ok"])
        H = {"type": "package", "go_no_go": "Go", "operator_confirm": True}
        up(H); before = pes(); r = up(H)
        check("same verdict, no row", r["ok"] and pes() == before)
        check("same verdict, no word", not up({"type": "package", "go_no_go": "Go"})["ok"])
        check("stage mode", up({"type": "package", "mode": "stage:4"})["ok"])
        for c in ("custom_attributes",):
            check(f"header {c} frozen", not up({"type": "package", c: None})["ok"])
        # feedback: a date that the caller gives stays
        F = {"type": "feedback", "id": "FB-009", "kind": "question", "title": "t", "lifecycle_status": "Confirmed",
             "confirmed_by": "o", "confirmed_at": "2026-01-02", "operator_confirm": True}
        up(F); check("given date stays", one("SELECT confirmed_at FROM feedback WHERE id='FB-009'") == "2026-01-02")
        # the frozen columns, each alone
        A = {"type": "adr", "id": "ADR-0001", "title": "Run the model on the premises"}
        up({**A, "lifecycle_status": "Approved"})
        for c in ("title", "context", "decision", "consequences", "confirmation"):
            check(f"adr {c}", not up({**A, c: "new"})["ok"])
        check("adr other column", up({**A, "source_kind": "brief"})["ok"])
        C = {"type": "acceptance-criterion", "id": "AC-001", "title": "A triaged email has a label"}
        for c, v in (("title", "n"), ("statement", "n"), ("requirement_id", "FR-002"), ("slice_id", None)):
            check(f"criterion {c}", not up({**C, c: v})["ok"])
        check("criterion other column", up({**C, "retired_in": 2})["ok"])
        L = {"type": "lesson", "id": "LL-001", "title": "Read the id before the title",
             "statement": "An id is exact and a title is not.", "kind": "improve", "confirmed_by": "o",
             "operator_confirm": True}
        twelve = ("title", "statement", "context", "recommendation", "rationale", "kind", "category",
                  "impact_if_followed", "impact_if_ignored", "recorded_at", "confirmed_by", "confirmed_at")
        for status in ("Approved", "Promoted"):
            up({**L, "lifecycle_status": status, **({"promoted_to": "SKL-001"} if status == "Promoted" else {})})
            for c in twelve:
                r = up({**L, c: "sustain" if c == "kind" else "new"})
                check(f"lesson {status} {c}", not r["ok"] and "immutable" in r["items"][0]["error"])
        r = up({**L, "promoted_to": None}); check("lesson promoted_to", not r["ok"] and "immutable" in r["items"][0]["error"])
        # declaration changes nothing: a row all the same; and it constrains a later write
        D = {"type": "entity-type", "type_id": "test", "custom_attributes": {"fields": [{"name": "s", "values": ["a"]}]},
             "operator_confirm": True}
        up(D); before = pes(); up(D); check("same declaration, one row", pes() == before + 1)
        check("no word for removal", not up({**D, "custom_attributes": None, "operator_confirm": False})["ok"])
        r = srv.work_bind("c9", ["ADR-0001"], note="My note."); check("bind note, approved ADR stamped", r["ok"]
              and one("SELECT entry FROM progress_entries WHERE id=?", r["progress_entry"]) == "My note."
              and one("SELECT last_referenced FROM adrs") == fx.CLOCK)
        srv.package_close()

        srv.package_open("trial")
        st = lambda i: one("SELECT lifecycle_status FROM requirements WHERE id=?", i)
        R = {"type": "requirement", "id": "FR-050", "kind": "functional", "title": "t", "source_kind": "brief",
             "source_span": "b"}
        up(R, {"type": "acceptance-criterion", "id": "AC-050", "title": "t", "requirement_id": "FR-050"})
        srv.audit_record([{"ac_id": "AC-050", "verdict": "Met"}])
        check("draft requirement stays", st("FR-050") == "Draft")
        check("approval after the verdict", up({**R, "lifecycle_status": "Approved"})["ok"] and st("FR-050") == "Approved")
        srv.audit_record([{"ac_id": "AC-050", "verdict": "Met"}])
        check("the next Met advances (a Draft criterion counts)", st("FR-050") == "Implemented")
        # forced with no failed blocking rule: no row
        before = pes()
        r = up({"type": "slice", "id": "SL-001", "title": "Intake", "phase_id": "PH-1", "lifecycle_status": "Implemented",
                "force": True})
        check("force on a ready slice, no row", r["ok"] and pes() == before)
        r = up({"type": "slice", "id": "SL-050", "title": "n", "phase_id": "PH-1", "lifecycle_status": "Implemented", "force": True})
        print("     ", ascii(r.get("items", r))[:200])
        check("forced birth, one row", r["ok"] and pes() == before + 1)
    finally:
        if srv._CURRENT is not None:
            srv.package_close()
        srv.PACKAGE_ROOT, srv._now = saved
print(len(FAILED), "bad")
