import json, os, sys, tempfile
from pathlib import Path
R = Path(r"C:\Users\ahammo\Repos\tamheed"); sys.dont_write_bytecode = True
sys.path[:0] = [str(R / "tests" / "tamheed_md"), str(R)]
import fixtures
srv = fixtures.srv; store = srv.store
def snap(root): return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
def step(label, fn, root):
    a = snap(root); out = fn(); b = snap(root)
    new = sorted(set(b) - set(a)); gone = sorted(set(a) - set(b)); ch = sorted(k for k in a.keys() & b.keys() if a[k] != b[k])
    if len(new) > 14: new = new[:14] + [f"+{len(new)-14}"]
    if len(gone) > 6: gone = gone[:6] + [f"+{len(gone)-6}"]
    print("==", label, "ok" if isinstance(out, dict) and out.get("ok") else out if not isinstance(out, dict) else ascii(out.get("error"))[:230], "\n  new", new, "\n  gone", gone, "\n  changed", ch)
    return out
with tempfile.TemporaryDirectory() as t:
    root = Path(t); srv.PACKAGE_ROOT = root; srv._WIRE_ROOT = True
    (root / "AGENTS.md").write_text("agents", encoding="utf-8")
    step("create", lambda: srv.package_create("demo", "Demo", "rnd"), root)
    print("  root:", ascii((root / "CLAUDE.md").read_text(encoding="utf-8")[-90:]))
    print("  package rows", srv._CURRENT.conn.execute("select mode,iteration,package_version from packages").fetchall(), srv._CURRENT.conn.execute("select count(*) from entity_types").fetchall())
    step("create twice", lambda: srv.package_create("demo2", "Demo", "rnd"), root)
    step("bad profile entity_query", lambda: srv.entity_query("nope"), root)
    k = {"type": "prompt", "id": "PRT-001", "kind": "kickoff", "title": "Start", "body": "Read the plan.", "lifecycle_status": "Proposed"}
    print(ascii(step("row", lambda: srv.entity_upsert([k, {"type": "requirement", "id": "FR-001", "kind": "functional", "title": "A", "statement": "The tool reads.", "source_kind": "brief", "source_span": "x"}]), root))[:400])
    step("handoff no entry", lambda: srv.handoff_emit(str(root)), root)
    print(ascii(step("approve", lambda: srv.entity_upsert([{**k, "lifecycle_status": "Approved", "operator_confirm": True}, {"type": "package", "entry_point": "PRT-001"}]), root))[:300])
    print(ascii(step("handoff", lambda: srv.handoff_emit(str(root)), root).get("written")))
    step("handoff again", lambda: srv.handoff_emit(str(root)), root)
    step("bind", lambda: srv.work_bind("abc", ["FR-001"]), root)
    print("  bind row", ascii(srv._CURRENT.conn.execute("select event_type,actor,custom_attributes from progress_entries order by rowid desc limit 1").fetchone()), srv._CURRENT.conn.execute("select last_referenced from requirements").fetchall())
    step("handoff entry", lambda: srv.progress_update([{"entry": "Resume here", "event_type": "handoff"}]), root)
    for ty, col in (("tests", "TEST"),): pass
    step("export", lambda: srv.entity_export("r.json", args={"type": "requirement"}), root)
    step("export into data", lambda: srv.entity_export(str(root / "demo/data/x.json")), root)
    step("html", srv.export_html, root)
    sl = {"name": "s-one", "title": "T", "rounds": [{"id": "R1", "title": "r", "questions": [{"id": "Q1", "question": "q?", "options": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}]}]}]}
    step("slate", lambda: srv.slate_export(sl), root)
    step("slate_read", lambda: srv.slate_read("s-one"), root)
    step("standup draft", lambda: srv.standup_report(utc_offset="+03:00"), root)
    step("standup discard", lambda: srv.standup_report(action="discard"), root)
    step("verify", lambda: srv.package_verify(record=True), root)
    print(ascii(step("info", lambda: srv.server_info(detail=True), root).keys()))
    # unflushed
    real = store._replace
    def bad(a, b):
        if Path(b).name == "requirements.jsonl": raise OSError(13, "held")
        return real(a, b)
    store._replace, slp, store._sleep = bad, store._sleep, lambda s: None
    print(ascii(step("write with a held file", lambda: srv.entity_upsert([{"type": "requirement", "id": "FR-002", "kind": "functional", "title": "B", "statement": "The tool writes.", "source_kind": "brief", "source_span": "x"}]), root).get("flush")))
    print(ascii(step("close with a held file", srv.package_close, root))[:300])
    store._replace, store._sleep = real, slp
    (root / "demo/data/requirements.jsonl.writing").write_text("x")
    print(ascii(step("open", lambda: srv.package_open("demo"), root).get("warning")))
    srv.package_close()
    (root / "demo/data/requirements.jsonl.unflushed").unlink()
    lk = {"pid": 999999, "host": __import__("socket").gethostname(), "taken_at": "2026-01-01T00:00:00+00:00"}
    (root / "demo/data/.lock").write_text(json.dumps(lk))
    print(ascii(step("unlock report", lambda: srv.package_unlock("demo"), root).get("observed")))
    step("unlock confirm", lambda: srv.package_unlock("demo", confirm=True), root)
    step("unlock none", lambda: srv.package_unlock("demo"), root)
    step("migrate current", lambda: srv.package_migrate("demo"), root)
    (root / "demo/prompts").mkdir(); (root / "demo/prompts/mine.md").write_text("# Mine\n\nText.\n", encoding="utf-8")
    step("migrate preview", lambda: srv.package_migrate("demo"), root)
    step("migrate confirm", lambda: srv.package_migrate("demo", confirm=True), root)
    src = root / "src"; src.mkdir(); (src / "README.md").write_text("# X\n\n- It reads the mail box daily\n", encoding="utf-8")
    step("adopt preview", lambda: srv.package_adopt(str(src)), root)
    step("adopt confirm", lambda: srv.package_adopt(str(src), name="ad", confirm=True), root)
    (root / "CLAUDE.md").unlink(); step("open unwired", lambda: srv.package_open("demo"), root)
    print(ascii(srv.trace_query(entity_id="NOPE-1").get("warning"))[:120]); print(ascii(srv.readiness_check("slice", "SL-9").get("error")))
    srv.package_close()
    os.environ["TAMHEED_HOOK_LOG"] = str(root / "hook.log"); (root / "hook.log").write_text("")
    import resume_hook; sys.stdin = open(os.devnull)
    a = snap(root); print([ascii(x)[:90] for x in resume_hook.build_lines(root)]); 
    step("hook", lambda: resume_hook.main([str(root)]), root)
    # a closed or damaged store
    (root / "demo/data/requirements.jsonl").write_text('{"id":"FR-1"}\n')
    step("open behind", lambda: srv.package_open("demo"), root)
