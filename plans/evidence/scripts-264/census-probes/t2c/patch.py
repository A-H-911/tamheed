from pathlib import Path

p = Path(__file__).with_name("build.py")
t = p.read_text(encoding="utf-8")
PAIRS = [
    ('TODAY = {"name": "today", "value": "the date in UTC as `YYYY-MM-DD`, which you supply"}',
     'TODAY = {"name": "today", "value": "the date in UTC as `YYYY-MM-DD`, which you supply"}\n'
     'DATE_PART = {"name": "characters of `expires` that the comparison reads", "value": 10}'),
    ('"constants": [*constants, TODAY],', '"constants": [*constants, TODAY, DATE_PART],'),
    ('"population": population, "test": f"{test} {verdict}",',
     '"population": population,\n        "test": f"{test} {verdict} Beside the result, give the number of all records in the family.",'),
    ('The date in `recorded_at` has no effect.")',
     'The date in `recorded_at` has no effect."\n          " No rule decides between two ids with one number, such as `AV-7` and `AV-07`. Never write such a pair.")'),
    ('to an invariant or a constraint. The status of that row has no effect."',
     'to an invariant or a constraint. The status of that invariant or constraint has no effect."'),
    ('"The engine does the same with a foreign key check and an index of all ids. It compares that index with each table, in both directions."',
     '"The gate of the engine does checks 1 to 5 with a foreign key check. It also compares an index of all ids with each table, in both directions."\n'
     '     " The engine refuses a repeated id at the write, so check 6 replaces that refusal. Check 7 is for this folder only."'),
    ('"Prepare each value first. Replace each code fence of three backticks, from its opening to its closing, with empty lines."',
     '"Prepare each value first. Replace each part from three backticks to the next three backticks with its newlines only."'),
    ('" A fence of tildes stays, and so does a code span that covers two lines. An opening fence with no closing one also stays.',
     '" A fence of tildes stays, and so does a code span that covers two lines. The text after three backticks with no second three also stays.'),
    ('The placeholders are the whole words `TODO`, `TBD` and `FIXME`, the text `<placeholder>`,"\n'
     '     " two braces around text with no closing brace in it, as in `{{name}}`, and the words `lorem ipsum`."',
     'The whole words `TODO`, `TBD` and `FIXME` are placeholders."\n'
     '     " So are the text `<placeholder>` and the words `lorem ipsum`."\n'
     '     " So are two braces around text that holds no closing brace, as in `{{name}}`."'),
    ('"The marker is wrong when the colon and the id do not come directly after the word, or when the id is not an `OQ-` id."',
     '"The marker is wrong when the colon and the id do not come directly after the word. It is wrong when the id is not an `OQ-` id."'),
]
for a, b in PAIRS:
    if t.count(a) != 1:
        print("MISS", t.count(a), a[:70])
    t = t.replace(a, b)
p.write_bytes(t.encode("utf-8"))

q = Path(__file__).with_name("probe.py")
s = q.read_text(encoding="utf-8")
add = '''
with pkg("trial") as c:
    must({"type": "decision", "id": "DEC-010", "title": "t", "lifecycle_status": "Proposed"}, {"type": "decision", "id": "DEC-011", "title": "t", "lifecycle_status": "Proposed"},
         {**W, "id": "WVR-001", "rule": "decisions-approved"}, {**W, "id": "WVR-002", "rule": "decisions-approved"},
         {**W, "id": "WVR-10", "rule": "decisions-approved", "applies_to": "DEC-010"}, {**W, "id": "WVR-9", "rule": "decisions-approved", "applies_to": "DEC-010"},
         {**W, "id": "WVR-99", "rule": "decisions-approved", "applies_to": "DEC-011", "expires": ""})
    eq("waiver ties", {w["entity"]: w["waiver"] for w in rule("decisions-approved")["waived"]}, {"DEC-010": "WVR-9", "DEC-011": "WVR-001"})
    eq("expired list", [w["waiver"] for w in srv.readiness_check()["expired_waivers"]], ["WVR-99"])
    g = gate_ready = srv.gate_run()
    must(req("FR-010"), {**W, "id": "WVR-50", "rule": "requirements-wired"})
    u = srv.gate_run()["gates"]["requirements_unwired"]
    eq("gate list waived", (u["requirements"], u["waived"]), ([], [{"entity": "FR-010", "waiver": "WVR-50"}]))

'''
if "waiver ties" not in s:
    s = s.replace("shutil.rmtree(ROOT", add + "shutil.rmtree(ROOT")
    q.write_bytes(s.encode("utf-8"))
