from pathlib import Path

D = Path(__file__).resolve().parent


def sub(name, pairs):
    p = D / name
    t = p.read_text("utf-8")
    for a, b in pairs:
        assert t.count(a) == 1, (t.count(a), a[:70])
        t = t.replace(a, b)
    p.write_bytes(t.encode("utf-8"))


sub("build.py", [
    ('f" It refuses the change on a `fail`. It accepts the change when `{rule}` is `indeterminate`, with no `force` and"\n'
     '        " no journal row.',
     'f" It refuses the change on a `fail`. With `force: true`, on the word of the operator, it accepts a `fail` and"\n'
     '        f" writes a journal row. When `{rule}` is `indeterminate` and no rule fails, it accepts the change with no"\n'
     '        " `force` and no journal row.'),
    ('"The gate applies from stage 8, where the scope is locked."', '"X"') if False else
    ('" settle a conflict between them. The gate applies from stage 8, where the scope is locked."',
     '" settle a conflict between them. The gate applies after stage 8, where the scope is locked."'),
    ('["The stage from which the gate applies: 8."],\n     ["Before stage 8 an open contradiction is legal, and it goes to the clarification stage."]',
     '["The stage after which the gate applies: 8."],\n     ["Up to stage 8 an open contradiction is legal, and it goes to the clarification of stage 7."]'),
    ('"No row holds the result by itself. A gate with no recorded answer is not a pass."]\nWARN',
     '"The result exists only when a person records it."]\nWARN'),
    ('"No row holds the result by itself. A gate with no recorded answer is not a pass."]\nNOEX',
     '"The result exists only when a person records it."]\nNOEX'),
    ('" first digits with the smallest such count among the known ids of that prefix. A token with fewer digits"\n            " goes to `not_well_formed`. A family with no known id has the width 0.")',
     '" first digits with the smallest such count among the known ids of that prefix. Use only the known ids that the"\n            " pattern matches as a whole. A token with fewer digits goes to `not_well_formed`. A prefix with no such id has"\n            " the width 0.")'),
    ('NOT_OBJECT = ("The cell must be empty or `(fields)`. Another cell gives the one problem `custom_attributes is not a JSON"\n              " object`.")',
     'NOT_OBJECT = ("The whole value must be null or one JSON object with no key two times. An object stands as `(fields)`, or as"\n              " its JSON text when `guide/format.md` says so. Another value gives the one problem"\n              " `custom_attributes is not a JSON object`.")\n'
     'LINES = ("A line ends at a newline. It ends also at a carriage return, U+000B, U+000C, U+001C, U+001D, U+001E, U+0085,"\n         " U+2028 or U+2029.")'),
    ('absent("no record of `data/registry.md` has custom fields")', 'absent("`custom_attributes` is empty in each record of `data/registry.md`")'),
    ('"`indeterminate`: a record has custom fields, and no live row', '"`indeterminate`: a record of the registry has custom fields, and no live row'),
    ('Code in a title has the same rule as in"\n               " `prose-ids-resolve`: a span stays on one line.", TODAY]',
     'In a title, a code span"\n               " stays on one line: `` " + srv._INLINE_CODE_RE.pattern + " ``.", LINES, TODAY]'),
    ('"A line that stands two times in one handoff counts one time, at its first number.", TODAY]',
     '"A line that stands two times in one handoff counts one time, at its first number.", LINES, TODAY]'),
    ('It drops code blocks, quoted lines, HTML comments and horizontal lines. It reads',
     'It drops code blocks, quoted lines, HTML comments and horizontal lines. When the text starts with a line of `---`, it'
     '"\n    " reads only the `description` of that first part. It reads'),
    ('The endings `s`, `es`, `ed`, `d` and `ing` count too. For a word that ends in `y`, the"\n        " endings `ies`, `ied` and `ying` count. First remove each name of `plain_words.names` from the text. Then remove"\n        " each `term` of `data/glossary_terms/`: as written, in lower case, and with one capital at its start.",',
     'It must be a whole word. The endings `s`, `es`, `ed`, `d` and `ing` count too. A"\n        " word that ends in `y` has the endings `ies`, `ied` and `ying` in their place. Before the search, take each name of"\n        " `plain_words.names` out of the text. Take each `term` of `data/glossary_terms/` out too: as written, in lower case,"\n        " and in lower case with one capital at its start.",'),
    ('A sentence ends at a `.`, `!` or `?` with white space after it."',
     'A sentence ends at a `.`, a `!` or a question mark, also the Arabic one, with white space after it."'),
])
sub("probe.py", [
    ('st("trial", handoffs(1) + [av({"ac_id": "AC-003", "verdict": "Met", "evidence": "x"})],\n      "handoff-current")[0], "fail")',
     'st("empty", handoffs(1) + EXAMPLES[R + "package:feedback-unanswered"]["steps"][:-1],\n      "handoff-current", keys=("status", "population"))[0], "fail")'),
    ('# --- G-INJECT: which', '''S1 = {"type": "slice", "id": "SL-001", "title": "S", "phase_id": "PH-1"}
P1 = {"type": "phase", "id": "PH-1", "title": "P"}
FULL = BASE + [up(ac("AC-001", "SL-001"), wbs("WBS-001", slice_id="SL-001", lifecycle_status="Implemented") if False else
                  wbs("WBS-001", slice_id="SL-001", lifecycle_status="Superseded")),
               av({"ac_id": "AC-001", "verdict": "Met", "evidence": "x"})]
r = run("empty", FULL, check("slice", "SL-001"))
claim("slice: only defects-closed is indeterminate", (r["ready"], r["indeterminate"]), (False, ["defects-closed"]))
claim("slice: it closes", run("empty", FULL, close("slice", S1))["ok"], True)
FP = FULL + [close("slice", S1)]
r = run("empty", FP, check("phase", "PH-1"))
claim("phase: only defects-closed is indeterminate", (r["ready"], r["indeterminate"]), (False, ["defects-closed"]))
claim("phase: it closes", run("empty", FP, close("phase", P1))["ok"], True)
claim("phase: no journal row for that close", run("empty", FP, PE_COUNT) == run("empty", FP + [close("phase", P1)], PE_COUNT), True)
FORCED = run("trial", [], up({**P1, "title": "MVP", "lifecycle_status": "Implemented", "force": True}))
claim("force closes a failing phase", FORCED["ok"], True)
claim("force writes a row", run("trial", [up({**P1, "title": "MVP", "lifecycle_status": "Implemented", "force": True})],
      lambda c: c.execute("SELECT COUNT(*) FROM progress_entries WHERE event_type='forced-override'").fetchone()[0]), 1)
claim("G-COMPLETE fails on a marker of a resolved question", run("sparse", [up({**OQ, "resolution": "Two."}),
      up(req("FR-002", statement="A [NEEDS-CLARIFICATION: OQ-001] b."))], {"tool": "gate_run", "args": {}})["gates"]["G-COMPLETE"]["status"], "fail")
claim("an advisory failure in the package leaves the blocking list alone", "acs-slice-bound" in run("trial", [RET], check())["indeterminate"], False)
claim("plain: frontmatter", plain([up(req("FR-001", statement="---\\nname: a; b\\ndescription: a b\\n---\\nc d"))])[0], "pass")
claim("attributes: a key written twice", st("empty", [up({**OPEN_RISK, "custom_attributes": '{"a":1,"a":2}'}), up(declare("risk", {"name": "a"}))],
      "declared-attributes")[0], "fail")

# --- G-INJECT: which'''),
])
