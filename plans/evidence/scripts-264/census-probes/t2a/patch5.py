from pathlib import Path
p = Path(__file__).parent / "build.py"
s = p.read_text(encoding="utf-8")


def swap(start, end, new):
    """Replace the text from the one `start` up to the next `end`."""
    global s
    assert s.count(start) == 1, start
    a = s.index(start)
    b = s.index(end, a)
    s = s[:a] + new + s[b:]


swap('rule(1143, ', 'nowhere(1304, ', '''CALL = "It limits only how a caller writes a tool call. "
nowhere(1077, "substitute-alone", ["*"], "An item with `substitute` holds no other columns.",
        CALL + "A person edits the cells directly, and each other cell stays as it is.")
nowhere(1081, "substitute-no-create", ["*"], "An item with `substitute` cannot have `create` true.",
        CALL + "A Markdown file has no such flag.")
rule(1083, "journal-text-stays", OPS, ["progress_entries", "audit_verdicts"],
     "The engine refuses a `substitute` and a merge on a journal row and on a verdict. Nobody corrects a stored one: a"
     " new row corrects it.",
     "Never replace a text or a custom field in a file of `data/progress_entries/` or `data/audit_verdicts/`. Write a new"
     " record, as the step `journal-insert` says.",
     ex("full", [up({"type": "progress-entry", "id": "PE-001", "substitute": {"entry": ["intake", "reply"]}})], False,
        [has("progress_entries", {"id": "PE-001"}, entry="The intake slice started.")],
        error=["never substituted (append-only)"]))
skip(1191, "x-merge-journal", "This site is the same rule for a merge. The entry `journal-text-stays` holds it.")
rule(1086, "edge-is-its-key", OPS, ["trace_edges", "omissions"],
     "A `substitute` works only on a row with an `id`. An edge and an omission have none. The three values of an edge are"
     " its key, so an edge is never changed.",
     "To correct a row of `data/trace-edges.md`, do not edit its cells. Retire the wrong row by the step"
     " `retire-one-edge`, and add the right one. You can edit the `reason` cell of a record in `data/omissions.md`.",
     ex("trial", [up({"type": "trace-edge", "id": "x", "substitute": {"relation": ["tests", "verifies"]}})], False,
        [n("trace_edges", 6), n("trace_edges", 0, relation="verifies")],
        error=["substitute needs an id-keyed row, not trace-edge"]))
nowhere(1091, "substitute-shape", ["*"], "A `substitute` gives one pair of texts, old and new, for each column.",
        CALL + "An edit of a file has no such shape.")
skip(1095, "x-substitute-no-id", "Only an empty text as the id comes to this site. The entry `id-by-the-writer` holds the"
     " rule that each entity needs an id.")
rule(1101, "id-never-changes", OPS, ["*"],
     "The engine refuses a `substitute` on the `id` column. The id is the identity of the row.",
     "Never edit the `id` cell of a stored record, and never rename its file. Links in other files point to that name. If an"
     " id is wrong, create a new record and change the status of the old one.",
     ex("full", [up({"type": "risk", "id": "RISK-001", "substitute": {"id": ["RISK-001", "RISK-002"]}})], False,
        [n("risks", 1, id="RISK-001"), n("risks", 0, id="RISK-002")], error=["substitute never rewrites id"]))
skip(1104, "x-substitute-unknown-column", "This site is the same rule for a `substitute`. The entry"
     " `columns-of-the-family` holds it.")
nowhere(1106, "substitute-text-columns", ["*"], "A `substitute` works on text columns only.",
        CALL + "In a number column, a person writes the new number in the cell.")
nowhere(1108, "substitute-old-not-empty", ["*"], "The old text of a `substitute` is not empty.",
        CALL + "A person who edits a cell sees the text that they change.")
nowhere(1110, "substitute-changes-something", ["*"], "The old text and the new text of a `substitute` differ.",
        CALL + "An edit that changes nothing leaves the file as it is.")
rule(1113, "change-needs-stored-row", OPS, ["*"],
     "A `substitute` and a merge change a stored row. The engine refuses them for an id that does not exist, and creates"
     " no row.",
     "Before you change a record, open `data/<table>/<id>.md`. If the file does not exist, stop: the id is wrong. Do not"
     " create the file to make the change possible.",
     ex("full", [up({"type": "risk", "id": "RISK-900", "substitute": {"title": ["a", "b"]}})], False, [NO_RISK],
        error=["no stored row to substitute in"]))
skip(1230, "x-merge-no-row", "This site is the same rule for a merge. The entry `change-needs-stored-row` holds it.")
rule(1120, "old-text-is-there", OPS, ["*"],
     "The old text of a `substitute` must occur in the value one time or more, letter for letter. The engine refuses it"
     " when the text occurs zero times.",
     "Search for the exact old text in the cell or the value block of that column. If it is not there, the record is not"
     " what you think. Read the whole value again before you write.",
     ex("full", [up({"type": "risk", "id": "RISK-001", "substitute": {"title": ["personal data", "Mail"]}})], False,
        [has("risks", {"id": "RISK-001"}, title="Personal data leaks")], error=["occurs 0 times in 'title'"]))
rule(1126, "no-change-inside-an-id", OPS, ["*"],
     "The engine refuses a `substitute` when the old text touches a digit on one side in the value. It also refuses one"
     " when a dot and a digit follow the old text. So `DEC-20` never changes a part of `DEC-208` or `DEC-20.1`.",
     "For each place where the old text occurs, look at the character before it and the two after it. If a digit touches"
     " it, or a dot and a digit follow it, it is part of a longer id. Leave that place as it is.",
     ex("full", [up({"type": "risk", "id": "RISK-001", "title": "Personal data leaks", "description": "See DEC-208."}),
                 up({"type": "risk", "id": "RISK-001", "substitute": {"description": ["DEC-20", "DEC-30"]}})], False,
        [has("risks", {"id": "RISK-001"}, description="See DEC-208.")],
        error=["also matches inside a longer token ('DEC-208.')"]))
rule(1135, "change-not-two-times", OPS, ["*"],
     "When the new text holds the old text, a second run adds the new part again. So the engine refuses such a"
     " `substitute` when the new text is already in the value.",
     "When your new text holds the old one, search for the new text first. If it is there, an earlier change did the work"
     " already. Change nothing until you read the whole value.",
     ex("full", [up({"type": "risk", "id": "RISK-001", "substitute": {"title": ["data", "data of staff"]}}),
                 up({"type": "risk", "id": "RISK-001", "substitute": {"title": ["data", "data of staff"]}})], False,
        [has("risks", {"id": "RISK-001"}, title="Personal data of staff leaks")],
        before=[has("risks", {"id": "RISK-001"}, title="Personal data of staff leaks")],
        error=["A re-run would compound it"]))
rule(1143, "fields-stay-a-structure", OPS, ["*"],
     "After a `substitute`, `custom_attributes` must be a JSON object or a JSON array. The engine refuses a lone number,"
     " text, true, false or null there.",
     "When the `custom_attributes` cell holds `(fields)`, keep `(fields)` and its field table. Never write one plain value"
     " in that cell.",
     ex("hostile", [up({"type": "requirement", "id": "FR-030", "substitute": {"custom_attributes": ["[1, 2]", "5"]}})],
        False, [has("requirements", {"id": "FR-030"}, custom_attributes="[1, 2]")], error=["as invalid JSON"]))
rule(1145, "fields-stay-json", OPS, ["*"],
     "After a `substitute` in `custom_attributes`, the text must still be valid JSON. If not, the engine refuses it.",
     "Change a custom field in its own row of the field table, or in its value block. The new cell must be a JSON"
     " value. In a cell of the field table, text keeps its double quotes.",
     ex("full", [up({"type": "requirement", "id": "FR-001", "substitute": {"custom_attributes": ['"owner"', "owner"]}})],
        False, [has("requirements", {"id": "FR-001"}, custom_attributes='{"owner":"ops","weight":3}')],
        error=["as invalid JSON"]))
rule(1194, "no-fields-on-an-edge", OPS, ["trace_edges", "omissions"],
     "An edge and an omission have no custom fields. The engine refuses a merge into them.",
     "Add no column to `data/trace-edges.md` and no field table to `data/omissions.md`. Put a fact about a relation in one"
     " of its two entities, or in a journal record.",
     ex("trial", [up(edge("TEST-001", "FR-001", "tests", merge_attributes={"why": "x"}))], False, [n("trace_edges", 6)],
        error=["merge_attributes needs an id-keyed row, not trace-edge"]))
nowhere(1197, "merge-alone", ["*"], "An item with `merge_attributes` holds no other columns.",
        CALL + "A person edits the cells directly, and each other cell stays as it is.")
nowhere(1201, "merge-no-create", ["*"], "An item with `merge_attributes` cannot have `create` true.",
        CALL + "A Markdown file has no such flag.")
skip(1204, "x-merge-no-column", "No call comes to this site. Only edges and omissions have no `custom_attributes` column,"
     " and the entry `no-fields-on-an-edge` refuses them first.")
nowhere(1207, "merge-patch-object", ["*"], "The value of `merge_attributes` is a JSON object.",
        CALL + "A person changes one row of the field table, and there is no patch.")
skip(1215, "x-merge-too-deep", "This site is the same limit for the patch of a merge. The entry `json-depth` holds it.")
nowhere(1217, "merge-key-text", ["*"], "Each key of the patch of a merge is text.",
        "Each key of a JSON object is text already, and so is each key in a field table.")
nowhere(1221, "merge-guard-list", ["*"], "In a merge, `expect_unchanged` is a list of column names that is not empty.",
        CALL + "The entry `unchanged-cells-proved` gives the check that a person does.")
nowhere(1223, "merge-guard-columns", ["*"], "In a merge, `expect_unchanged` names only columns of the family.",
        CALL + "The entry `unchanged-cells-proved` gives the check that a person does.")
skip(1227, "x-merge-no-id", "Only an empty text as the id comes to this site. The entry `id-by-the-writer` holds the rule"
     " that each entity needs an id.")
rule(1234, "merge-needs-an-object", OPS, ["*"],
     "A merge changes only a stored `custom_attributes` that is empty or a JSON object. The engine refuses it when the"
     " stored value is another thing, because the merge would destroy that value.",
     "If the `custom_attributes` cell holds a value and it is not `(fields)`, do not replace it with a field table. Show"
     " the value to the operator and ask what to keep.",
     ex("hostile", [up({"type": "requirement", "id": "FR-030", "merge_attributes": {"a": 1}})], False,
        [has("requirements", {"id": "FR-030"}, custom_attributes="[1, 2]")],
        error=["the stored custom_attributes is not a JSON object"]))
''')
swap('rule(2656, ', 'rule(2721, ', '''rule(2656, "exact-text-change", OPS, ["*"],
     "A `substitute` replaces the old text at each place where it occurs in the column, and changes no other column. The"
     " result is then a normal write, so each other rule of the family judges the whole row.",
     "To replace a text, change each place where it occurs in that value, and nothing else. Obey the entries"
     " `old-text-is-there`, `no-change-inside-an-id` and `change-not-two-times`. Then check the record as after each other"
     " change.",
     ex("full", [up({"type": "risk", "id": "RISK-001", "title": "Personal data leaks", "description": "Mail in, Mail out."}),
                 up({"type": "risk", "id": "RISK-001", "substitute": {"description": ["Mail", "Post"]}})], True,
        [has("risks", {"id": "RISK-001"}, description="Post in, Post out.", title="Personal data leaks", impact="high")],
        before=[has("risks", {"id": "RISK-001"}, description="Mail in, Mail out.")],
        result={"items": [{"write": "updated", "substituted": {"description": 2}}]}))
rule(2666, "field-change-keeps-the-rest", OPS, ["*"],
     "A merge changes some keys of `custom_attributes` and keeps the others. A null removes the key. An object merges into"
     " the stored object, and a list replaces the whole list. The result is then a normal write. A merge that changes"
     " nothing writes nothing.",
     "To change one custom field, change only its row in the field table. Leave each other row as it is. To remove a"
     " field, remove its row and its value block. Obey the entry `merge-needs-an-object`.",
     ex("full", [up({"type": "risk", "id": "RISK-001", "merge_attributes": {
         "owner_team": None, "review": {"round": 3}, "tags": ["x"]}})], True,
        [has("risks", {"id": "RISK-001"}, custom_attributes='{"review": {"by": "sec", "round": 3}, "tags": ["x"]}')],
        before=[has("risks", {"id": "RISK-001"},
                    custom_attributes='{"owner_team": "ops", "review": {"by": "sec", "round": 2}}')],
        result={"items": [{"merged": {"set": ["review", "tags"], "removed": ["owner_team"], "absent": []}}]}))
''')
old = "The type of the second link must be in its `to` list."
assert s.count(old) == 1
s = s.replace(old, old + " The word `ANY` allows each type.")
s = s.replace('probe("null-clears"', '''probe("merge-deep", ex("full", [up({"type": "risk", "id": "RISK-001", "merge_attributes": {"a": deep}})], False, [],
      error=["merge_attributes nests deeper than 32"]))
probe("sub-unknown-column", ex("full", [up({"type": "risk", "id": "RISK-001", "substitute": {"nope": ["a", "b"]}})], False, [],
      error=["unknown column for risk: 'nope'"]))
probe("sub-empty-id", ex("full", [up({"type": "risk", "id": "", "substitute": {"title": ["a", "b"]}})], False, [],
      error=["substitute needs the item's id"]))
probe("merge-empty-id", ex("full", [up({"type": "risk", "id": "", "merge_attributes": {"a": 1}})], False, [],
      error=["merge_attributes needs the item's id"]))
probe("glued-dot", ex("full", [up({"type": "risk", "id": "RISK-001", "title": "See DEC-20.1 now"}),
      up({"type": "risk", "id": "RISK-001", "substitute": {"title": ["DEC-20", "DEC-30"]}})], False, [],
      error=["('DEC-20.1')"]))
probe("glued-before", ex("full", [up({"type": "risk", "id": "RISK-001", "title": "See 120 now"}),
      up({"type": "risk", "id": "RISK-001", "substitute": {"title": ["20", "30"]}})], False, [], error=["('120')"]))
probe("merge-into-null", ex("full", [up(RISK), up({"type": "risk", "id": "RISK-900", "merge_attributes": {"a": 1}})], True,
      [has("risks", {"id": "RISK-900"}, custom_attributes='{"a": 1}')]))
probe("null-clears"''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
