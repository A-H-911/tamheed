import sys, tempfile
from pathlib import Path
sys.path.insert(0, "C:/Users/ahammo/Repos/tamheed/tests/tamheed_md")
import fixtures as fx
srv = fx.srv
with tempfile.TemporaryDirectory() as t:
    with fx._package(Path(t), "p", "p"):
        b = {"type": "feedback", "kind": "question", "title": "t", "confirmed_by": "o", "operator_confirm": True}
        for i, s in (("FB-001", "Confirmed"), ("FB-002", "Rejected"), ("FB-002", "Confirmed")):
            print(srv.entity_upsert([{**b, "id": i, "lifecycle_status": s}])["ok"])
        print(srv._CURRENT.conn.execute("select id, confirmed_at from feedback").fetchall())
