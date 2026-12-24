"""Probe what the engine's tools accept, for the fixtures of plan 264. Prints ok/refused and
a short ASCII reason only.

usage: python probe_engine.py <repo-root>
"""
import sys
import tempfile
from pathlib import Path

repo = Path(sys.argv[1])
sys.path.insert(0, str(repo))
import tamheed_md as md  # noqa: E402

md.use_engine()
import tamheed_server as srv  # noqa: E402

tmp = tempfile.TemporaryDirectory()
srv.PACKAGE_ROOT = Path(tmp.name)
print("create:", srv.package_create("probe", "Probe", "rnd")["ok"])


def show(label: str, out: dict) -> None:
    reason = ""
    if not out.get("ok"):
        items = out.get("items") or []
        reason = (out.get("error") or next((i.get("error") for i in items if not i.get("ok")), "") or "")
    print(f"{label}: {'ok' if out.get('ok') else 'REFUSED'} {ascii(reason)[:150] if reason else ''}")


base = {"type": "requirement", "kind": "functional", "title": "t", "source_kind": "brief", "source_span": "x"}
show("plain FR-001", srv.entity_upsert([dict(base, id="FR-001")]))
for label, extra in (
        ("id with a slash", {"id": "FR-9/x"}),
        ("id with a pipe", {"id": "FR-10|x"}),
        ("id with a space and a percent", {"id": "FR-11 a%"}),
        ("id with a dot at the end", {"id": "FR-12."}),
        ("id with a newline", {"id": "FR-13\nx"}),
        ("id FR-1a and FR-1A", {"id": "FR-14a"}),
        ("title with CR", {"id": "FR-020", "title": "a\rb"}),
        ("title with NUL", {"id": "FR-021", "title": "a\x00b"}),
        ("title with marker text", {"id": "FR-022", "title": "x <!-- tamheed:end column=title -->"}),
        ("statement with a fence that never closes", {"id": "FR-023", "statement": "```\nopen"}),
        ("statement with tamheed marker line", {"id": "FR-024", "statement": "a\n<!-- tamheed:end column=statement -->\nb"}),
        ("text in an integer column", {"id": "FR-025", "introduced_in": "SL-033"}),
        ("float in an integer column", {"id": "FR-026", "introduced_in": 1.5}),
        ("empty statement", {"id": "FR-027", "statement": ""}),
        ("attrs compact", {"id": "FR-028", "custom_attributes": '{"b":1,"a":true}'}),
        ("attrs as a dict", {"id": "FR-029", "custom_attributes": {"k": [1, 1.0, None], "ar": "\u0646\u0635"}}),
        ("attrs not an object", {"id": "FR-030", "custom_attributes": "[1, 2]"}),
        ("attrs plain text", {"id": "FR-031", "custom_attributes": "not json"}),
        ("attrs key twice", {"id": "FR-032", "custom_attributes": '{"a":1,"a":2}'}),
        ("attrs key with a pipe", {"id": "FR-033", "custom_attributes": {"a|b": 1}}),
        ("attrs ascii escapes", {"id": "FR-034", "custom_attributes": '{"ar":"\\u0646\\u0635"}'}),
        ("title 300 chars, Arabic", {"id": "FR-035", "title": "\u0646\u0635 " * 100}),
        ("title with trailing space", {"id": "FR-036", "title": "a "}),
        ("statement ending in newline", {"id": "FR-037", "statement": "a\n"}),
        ("title with U+2028", {"id": "FR-038", "title": "a\u2028b"}),
):
    show(label, srv.entity_upsert([dict(base, **extra)]))

conn = srv._CURRENT.conn
print("stored attrs:", [(r[0], ascii(r[1])) for r in conn.execute(
    "SELECT id, custom_attributes FROM requirements WHERE custom_attributes IS NOT NULL ORDER BY id")])
print("typeof introduced_in:", conn.execute(
    "SELECT id, typeof(introduced_in) FROM requirements WHERE typeof(introduced_in) <> 'integer'").fetchall())

draft = srv.standup_report(utc_offset="+03:00")
show("standup draft", draft)
rpt = conn.execute("SELECT id, lifecycle_status FROM standup_reports").fetchall()
print("standup rows:", rpt)
if rpt:
    rid = rpt[0][0]
    show("edge RPT -> FR", srv.entity_upsert([{"type": "trace-edge", "from_id": rid, "to_id": "FR-001",
                                                "relation": "relates_to"}]))
    show("edge FR -> RPT", srv.entity_upsert([{"type": "trace-edge", "from_id": "FR-001", "to_id": rid,
                                                "relation": "relates_to"}]))
    show("journal subject RPT", srv.progress_update([{"entry": "about the report", "subject_id": rid}]))
    show("defect found_in RPT", srv.entity_upsert([{"type": "defect", "id": "DEF-001", "title": "d",
                                                     "severity": "low", "found_in": rid}]))
    print("refs to RPT in journal:", conn.execute(
        "SELECT id, subject_id FROM progress_entries WHERE subject_id = ?", (rid,)).fetchall())
show("close", srv.package_close())
tmp.cleanup()
