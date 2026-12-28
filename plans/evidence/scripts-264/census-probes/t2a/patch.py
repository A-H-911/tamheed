from pathlib import Path
p = Path(__file__).parent / "build.py"
s = p.read_text(encoding="utf-8")
PAIRS = [
    ("""longer token ('DEC-208')"]""", """longer token ('DEC-208.')"]"""),
    ("for _ in range(32):", "for _ in range(31):"),
    ("Never use a number between two others\"\n     \" again.", "Never fill a gap in the numbers.\"\n     \""),
    ("\"Nobody changes the `custom_attributes` of the package record.\"",
     "\"The `custom_attributes` of the package record is frozen. The engine refuses each change of it.\""),
    ("the engine deletes its one row from `trace_edges`", "the engine removes its one row from `trace_edges`"),
    ("Never delete an entity file. Change its status in place of that.",
     "Never remove an entity file. Change its status in place of that."),
    ("The engine refuses it unless the caller sends\"\n     \" `force`, which needs the explicit word of the operator.",
     "The engine refuses it. Only the flag\"\n     \" `force`, on the explicit word of the operator, lets it pass."),
    ("It refuses such a value in a register, in\"\n     \" a register entry, in a merge and in a family that declares fields. Elsewhere it stores the text as it is.",
     "It refuses such a text in a register, in\"\n     \" a register entry and in a family that declares fields. It also refuses a merge into such a stored text."
     " Elsewhere it stores the text as it is."),
    ("It refuses them in the same four places as\"\n     \" a key that is there two times.",
     "It refuses JSON text that holds one in the\"\n     \" same places as a key that is there two times."),
    ("empty and gets a value", "empty and the write fills it"),
    ("omits gets the default of the schema, or stays empty.", "omits takes the default of the schema, or stays empty."),
    (" A column that the caller sends as null becomes empty.",
     " An update must still send each `NOT NULL` column that has no default. A column that the caller sends as null"
     " becomes empty."),
    ("A row gets the kind `local-tool` only on that word.", "A row takes the kind `local-tool` only on that word."),
    ("the operator's word gets the status `Confirmed`, unless it has one of the three.",
     "the operator's word takes the status `Confirmed`, unless it has one of the three."),
    (" A family must have\"\n     \" its record in the registry.",
     " A family must have\"\n     \" its record in the registry. A change of a frozen cell, such as the decision of an approved ADR, fails here too."),
    ('probe("null-clears"', """probe("frozen-adr", ex("full", [up({"type": "adr", "id": "ADR-0002", "title": "t", "context": "c",
      "decision": "d", "lifecycle_status": "Approved"}), up({"type": "adr", "id": "ADR-0002", "title": "t", "context": "c",
      "decision": "e"})], False, [], error=["approved ADRs are immutable"]))
probe("really-indeterminate", ex("sparse", [
    up({"type": "phase", "id": "PH-1", "title": "p", "lifecycle_status": "Approved"},
       {"type": "slice", "id": "SL-001", "title": "s", "phase_id": "PH-1", "lifecycle_status": "Approved"},
       {"type": "acceptance-criterion", "id": "AC-001", "title": "a", "requirement_id": "FR-001", "slice_id": "SL-001",
        "lifecycle_status": "Approved"},
       {"type": "wbs-item", "id": "WBS-001", "title": "w", "phase_id": "PH-1", "slice_id": "SL-001",
        "lifecycle_status": "Implemented"},
       {"type": "decision", "id": "DEC-001", "title": "One decision", "lifecycle_status": "Approved"}),
    {"tool": "audit_record", "args": {"verdicts": [{"ac_id": "AC-001", "verdict": "Met", "evidence": "It ran."}]}},
    {"tool": "readiness_check", "args": {"scope": "slice", "id": "SL-001"}}], True, [],
    result={"ready": False, "indeterminate": ["defects-closed"]}))
probe("null-clears\""""),
]
for old, new in PAIRS:
    assert s.count(old) >= 1 or old == new, old[:70]
    s = s.replace(old, new)
p.write_text(s, encoding="utf-8", newline="\n")
