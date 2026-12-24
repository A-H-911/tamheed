from pathlib import Path

p = Path(__file__).with_name("build.py")
t = p.read_text(encoding="utf-8")
PAIRS = [
    # advisory examples do not assert `ready`
    ('"expect": {"ok": True, "result": {"ready": False, "rules": [\n',
     '"expect": {"ok": True, "result": {**({"ready": False} if severity == "blocking" else {}), "rules": [\n'),
    # gate signature: ready None = not asserted, after checks, the note is a special status
    ('special=(), fixture="trial", ready=False, note=None, before=()):',
     'special=(), fixture="trial", ready=False, note=None, before=(), after=()):\n'
     '    if note:\n        special = [*special, {"status": "the example shows a pass", "condition": note}]'),
    ('"result": {"ready": ready, "gates": {name: result}}}, "after": []}}\n    if note:\n        entry["example_note"] = note\n',
     '"result": {**({} if ready is None else {"ready": ready}), "gates": {name: result}}}, "after": list(after)}}\n'),
    ('    prose += [e["population"], e["test"], e.get("example_note", "")]\n', '    prose += [e["population"], e["test"]]\n'),
    ('note="No tool of the engine stores a broken reference, so the example shows a pass.")',
     'note="The tool `entity_upsert` refuses a broken reference, so no write makes a failure to show."\n'
     '          " A broken reference in a stored row reads `defects row 1 -> entity_index` in the report."\n'
     '          " A row that the index lacks reads `TEST-002 in tests but not in entity_index`.")'),
    ('note="The schema refuses a wrong status at the write, so no tool stores one. The example shows a pass.")',
     'ready=None,\n     note="The schema refuses a wrong status at the write, so no write makes a failure to show."\n'
     '          " A decision with the status `Draft` reads `DEC-050: \'Draft\'` in the report.")'),
    ('" Count an empty cell as a failure, because the schema admits none.',
     '" The engine does not list an empty status here, because the schema admits none. Count an empty cell as a failure in your own check.'),
    ('note="Every tool of the engine refuses a wrong relation at the write, so no tool stores one. The example shows a pass.")',
     'ready=None,\n     note="The tool `entity_upsert` refuses a wrong relation, so no such write makes a failure to show."\n'
     '          " The tool `package_adopt` writes its rows without that check, so a store can still hold one."\n'
     '          " A failed row reads `TEST-001 (test) \u2014implements\u2192 FR-001 (requirement)` in the report.")'),
    # expires "" is expired
    ('An empty `expires` cell means that it never expires."',
     'An empty `expires` cell means that it never expires. The cell `\\"\\"` means that it has expired."'),
    # G-COMPLETE population
    ('"Every text value of every record under `data/`, with these limits:\\n\\n"\n'
     '     "1. Read the entity records and `data/omissions.md`. Do not read `data/package.md` or `data/registry.md`.\\n"',
     '"Every text value under `data/`, with these limits:\\n\\n"\n'
     '     "1. Read the entity records, `data/omissions.md` and the three columns of `data/trace-edges.md`."\n'
     '     " Do not read `data/package.md` or `data/registry.md`.\\n"'),
    ('     "5. The engine also reads some columns',
     '     "5. Read only a column whose `type` is `TEXT` under `columns` in `reference/rules.json`. Text in an `INTEGER` column does not count.\\n"\n'
     '     "6. The engine also reads some columns'),
    ('A record of `data/omissions.md` has its `entity_type` as its id."',
     'A record of `data/omissions.md` has its `entity_type` as its id. A row of `data/trace-edges.md` has its `from_id`."'),
    # view checks: these prove what is absent
    ('helpers=["g_trace_failures", "v_req_links"],',
     'helpers=["g_trace_failures", "v_req_links"], after=[{"table": "g_trace_failures", "count": 1}],'),
    ('     helpers=["g_set_failures"],\n',
     '     helpers=["g_set_failures"],\n     after=[{"table": "g_set_failures", "count": 6}, {"table": "g_set_failures", "where": {"type_id": "risk"}, "count": 0}],\n'),
    ('helpers=["g_progress_failures"],', 'helpers=["g_progress_failures"], after=[{"table": "g_progress_failures", "count": 1}],'),
]
for a, b in PAIRS:
    if t.count(a) != 1:
        print("MISS", t.count(a), ascii(a[:80]))
    t = t.replace(a, b)
p.write_bytes(t.encode("utf-8"))

q = Path(__file__).with_name("probe.py")
s = q.read_text(encoding="utf-8")
add = '''
with pkg("trial") as c:
    must(req("FR-50 TBD"), edge("FR-50 TBD", "FR-001", "relates_to"), req("FR-051", introduced_in="TODO"))
    eq("complete: edge read, integer column not read",
       sorted((f["id"], f["column"]) for f in gate("G-COMPLETE")["failures"]), [("FR-50 TBD", "from_id"), ("FR-50 TBD", "id")])

'''
if "integer column not read" not in s:
    s = s.replace("shutil.rmtree(ROOT", add + "shutil.rmtree(ROOT")
    q.write_bytes(s.encode("utf-8"))
