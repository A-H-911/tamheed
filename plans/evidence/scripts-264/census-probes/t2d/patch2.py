from pathlib import Path

D = Path(__file__).resolve().parent


def sub(name, pairs):
    p = D / name
    t = p.read_text("utf-8")
    for a, b in pairs:
        assert t.count(a) == 1, (t.count(a), a[:80])
        t = t.replace(a, b)
    p.write_bytes(t.encode("utf-8"))


sub("build.py", [
    ('SLICE_FOUND = "', '''DIFF = {
    ("acs-met", "phase"): "The slice rule of this name reads one slice, and this rule reads each slice of the phase. The"
                          " package rule reads every active criterion, one with an empty `slice_id` included.",
    ("acs-met", "slice"): "The phase rule of this name reads each slice of the phase, and this rule reads one slice. The"
                          " package rule reads every active criterion, one with an empty `slice_id` included.",
    ("wbs-done", "phase"): "The slice rule of this name leaves out a work item that names only the phase, and this rule reads"
                           " it. The package scope has no rule of this name.",
    ("wbs-done", "slice"): "The phase rule of this name also reads a work item that names only the phase. The package scope has"
                           " no rule of this name.",
    ("defects", "phase"): "The slice rule of this name reads only the defects of one slice. A defect whose `found_in` is the"
                          " phase is in the phase, and in none of its slices. The package rule reads every defect, and it"
                          " does not read `found_in`.",
    ("defects", "slice"): "The phase rule of this name reads the defects of the phase and of each of its slices. A defect whose"
                          " `found_in` is the phase is not in this slice. The package rule reads every defect, and it does"
                          " not read `found_in`.",
}


def differs(rule, kind):
    return "What differs between the scopes: " + DIFF[rule, kind]


SLICE_FOUND = "'''),
    ('waiver("defects-closed", scoped=True), *', 'differs("defects", kind), waiver("defects-closed", scoped=True), *'),
    ('waiver("defects-minor", scoped=True), NO_READY', 'differs("defects", kind), waiver("defects-minor", scoped=True), NO_READY'),
    ('waiver("acs-met", scoped=True), *', 'differs("acs-met", kind), waiver("acs-met", scoped=True), *'),
    ('waiver("wbs-done", scoped=True), *', 'differs("wbs-done", kind), waiver("wbs-done", scoped=True), *'),
    # the gates: name the source of each question
    ('def gate(name, critical, population', '''MORE_SOURCES = {
    "G-CONFLICT": ["workflow.md: stages 6 and 8"], "G-EXEC": ["workflow.md: stage 16", "safeguards.md: row 10"],
    "G-HANDOFF": ["workflow.md: stage 20", "handoff.md", "prompt-templates.md"],
    "G-INJECT": ["handoff.md: Assembly steps", "safeguards.md: row 18"],
    "G-OQ": ["safeguards.md: row 7", "standup_facts.OQ_UNRESOLVED"],
    "G-ASM-VISIBLE": ["safeguards.md: row 2"], "G-CLAIM": ["safeguards.md: row 4", "research-depth.md"],
    "G-BLOAT": ["safeguards.md: row 11"], "G-CMD-THIN": ["safeguards.md: row 12"],
    "G-COUPLING": ["safeguards.md: rows 13 and 15"], "G-RISK": ["workflow.md: stage 15"]}
START = ("The definition of the gate is one line in the engine's documents. The questions of this entry make it a check that"
         " a person can do, and a builder can add their own.")


def gate(name, critical, population'''),
    ('helpers=[SECTION, *helpers], population=population', 'helpers=[SECTION, *MORE_SOURCES[name], *helpers], population=population'),
    ('else WARN), *more], constants', 'else WARN), *more, START], constants'),
    ('The gate passes when no two rows that hold contradict each other.', 'The gate passes when no two live rows contradict each other.'),
    ('A question has no answer when `resolution` is empty', 'Start with the list of the rule'
     ' `open-questions-resolved`. In it, a question has no answer when `resolution` is empty'),
])
sub("setups.py", [
    ('"trial", [], "acs-met", scope="phase", rid="PH-1", ready=False,\n        before=[count("audit_verdicts", 0, ac_id="AC-003")],',
     '"trial", [av({"ac_id": "AC-001", "verdict": "Not-met", "evidence": "It failed on a long subject."})],\n'
     '        "acs-met", scope="phase", rid="PH-1", ready=False,\n'
     '        before=[count("audit_verdicts", 0, ac_id="AC-003"), count("audit_verdicts", 2, ac_id="AC-001")],'),
    ('status="fail", entities=["AC-003"],\n        population={"table": "acceptance_criteria", "rows": 3, "scoped": True}',
     'status="fail", entities=["AC-001", "AC-003"],\n        population={"table": "acceptance_criteria", "rows": 3, "scoped": True}'),
    ('"trial", [], "slices-closed", scope="phase", rid="PH-1", ready=False,',
     '"trial", [up(NEW_SLICE), up({**NEW_SLICE, "lifecycle_status": "Implemented"})], "slices-closed", scope="phase",\n'
     '        rid="PH-1", ready=False,'),
    ('population={"table": "slices", "rows": 2, "scoped": True}', 'population={"table": "slices", "rows": 3, "scoped": True}'),
])
sub("probe.py", [
    ('# --- G-INJECT: which', '''# --- what differs between the scopes, and the small rules
D3 = [up(defect("DEF-002", "high"), defect("DEF-003", "high", found_in="PH-1"), defect("DEF-004", "high", found_in="SL-001"),
         ac("AC-004"), wbs("WBS-002", phase_id="PH-1"))]
claim("defects-closed by scope", [st("trial", D3, "defects-closed", s, i)[1] for s, i in (("package", None), ("phase", "PH-1"), ("slice", "SL-001"))],
      [["DEF-002", "DEF-003", "DEF-004"], ["DEF-003", "DEF-004"], ["DEF-004"]])
claim("acs-met by scope", [st("trial", D3, "acs-met", s, i)[1] for s, i in (("package", None), ("phase", "PH-1"), ("slice", "SL-001"))],
      [["AC-003", "AC-004"], ["AC-003"], []])
claim("wbs-done by scope", [st("trial", D3, "wbs-done", s, i) for s, i in (("package", None), ("phase", "PH-1"), ("slice", "SL-001"))],
      [None, ("fail", ["WBS-002"]), ("pass", [])])
claim("attributes that are no JSON are one text", pid("x", custom_attributes="see DEC-888")[0], ["FR-003.custom_attributes -> DEC-888"])
claim("width: an id with a tail does not count", rule_of(run("trial", [up({"type": "risk", "id": "RISK-1x", "title": "t"},
      {"type": "risk", "id": "RISK-010", "title": "t"}, req("FR-003", statement="RISK-20"))], check()), "prose-ids-resolve")["not_well_formed"],
      ["FR-003.statement -> RISK-20"])
claim("waivers in text order", st("empty", [up(waiver("WVR-9", "a"), waiver("WVR-10", "b"))], "waivers-open-ended")[1], ["WVR-10", "WVR-9"])
claim("register: 5 undeclared keys and the count", rule_of(run("empty", [up(reg(*[{"name": k} for k in "abcdefg"])),
      up(entry("ENT-001", {k: 1 for k in "abcdefg"})), up(reg())], check()), "register-entries-conform")["problems"]["ENT-001"][5:],
      ["2 more keys are not declared fields"])
r = rule_of(run("empty", [up(reg({"name": "a"})), up(entry("ENT-001", {"a": [f"DEC-{i}" for i in range(7)]})),
                          up(reg({"name": "a", "refs": True}))], check()), "register-entries-conform")
claim("register: 5 wrong references and the count", "(+2 more)" in r["problems"]["ENT-001"][0], True)
claim("plain: a table header has no limit, a cell has", plain([up(req("FR-001", statement=f"| {LONG} |\\n| --- |\\n| {LONG} |"))])[1],
      ["FR-001.statement: long-sentence x1"])
claim("plain: abbreviation", plain([up(req("FR-001", statement=" ".join(["word"] * 20) + " e.g. " + " ".join(["word"] * 10) + "."))])[1],
      ["FR-001.statement: long-sentence x1"])
claim("plain: a sentence of code spans has no limit", plain([up(req("FR-001", statement=" ".join(["`a`", "word"] * 15) + "."))])[0], "pass")
claim("a line ends at U+2028", prt("one\\u2028DEC-888")[1], ["PRT-001.body:2 -> DEC-888"])
claim("a waiver changes no gate of the engine", [run("sparse", [up(waiver("WVR-001", g))] if g else [], {"tool": "gate_run", "args": {}})["gates"]["G-TRACE"]["status"]
      for g in (None, "G-TRACE")][0:1] * 2, [run("sparse", [up(waiver("WVR-001", "G-TRACE"))], {"tool": "gate_run", "args": {}})["gates"]["G-TRACE"]["status"]] * 2)

# --- G-INJECT: which'''),
])
