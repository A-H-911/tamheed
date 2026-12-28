"""Read the exact text of a forced close of SL-002, and what an indeterminate close reports."""
import json
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, "C:/Users/ahammo/Repos/tamheed/tests/tamheed_md")
import fixtures as f
srv = f.srv
with tempfile.TemporaryDirectory() as tmp:
    f.trial(Path(tmp))
    srv.PACKAGE_ROOT, srv._now = Path(tmp), lambda: f.CLOCK
    f._must(srv.package_open("trial"))
    f._must(srv.entity_upsert([{"type": "slice", "id": "SL-002", "title": "Reply", "phase_id": "PH-1",
                                "lifecycle_status": "Implemented", "force": True}]))
    text = srv._CURRENT.conn.execute("SELECT entry FROM progress_entries WHERE event_type='forced-override'").fetchone()[0]
    srv.package_close()
(Path(__file__).parent / "forced.json").write_text(json.dumps(text), encoding="utf-8")
print(ascii(text))
