import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, "C:/Users/ahammo/Repos/tamheed/tests/tamheed_md")
import fixtures as fx
srv = fx.srv
with tempfile.TemporaryDirectory() as t:
    fx.trial(Path(t))
    with fx._package(Path(t), "p", "p"):
        q = lambda s: srv._CURRENT.conn.execute(s).fetchall()
        up = lambda **k: srv.entity_upsert([k])["ok"]
        print("last_referenced sent:", up(type="risk", id="RISK-001", title="t", last_referenced="2020"), q("select last_referenced from risks"))
        b = {"type": "feedback", "kind": "question", "title": "t", "id": "FB-001", "confirmed_by": "o", "operator_confirm": True}
        print(up(**b, lifecycle_status="Confirmed", confirmed_at="2026-01-02"), up(**b, lifecycle_status="Rejected"),
              up(**b, lifecycle_status="Confirmed"), "stored date, column omitted:", q("select confirmed_at from feedback"))
        def nest(levels):   # the object is level 1, `fields` 2, the field 3, `values` 4
            v = "x"
            for _ in range(levels - 2):
                v = [v]
            return {"fields": [v]}
        for lv in (32, 33):
            r = srv.entity_upsert([{"type": "entity-type", "type_id": "risk", "operator_confirm": True, "custom_attributes": nest(lv)}])
            print("levels", lv, "too deep:", "nests deeper" in r["items"][0]["error"])
    srv.PACKAGE_ROOT, old = Path(t), srv.PACKAGE_ROOT
    srv.package_open("trial")
    srv.entity_upsert([{"type": "slice", "id": "SL-002", "title": "Reply", "phase_id": "PH-1", "lifecycle_status": "Implemented", "force": True}])
    print(ascii(srv._CURRENT.conn.execute("select entry from progress_entries").fetchone()[0]))
    srv.package_close(); srv.PACKAGE_ROOT = old
