"""Build tamheed_md/census/write_guards_upsert.json, the lint file and the extra probes."""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path("C:/Users/ahammo/Repos/tamheed")
HERE = Path(__file__).resolve().parent
OUT = REPO / "tamheed_md" / "census" / "write_guards_upsert.json"
listing = subprocess.run([sys.executable, "-X", "utf8", "tests/tamheed_md/census_tool.py", "count", "T2a"],
                         cwd=REPO, capture_output=True, encoding="utf-8", check=True).stdout
SITE = {int(line.split(":")[1]): line.split("\t")[0] for line in listing.splitlines() if line.startswith("server/")}

OPS = "guide/operations.md"
entries, exclusions, probes = [], [], []


def fam(table):
    return f"guide/families/{table}.md"


def up(*items):
    return {"tool": "entity_upsert", "args": {"entities": list(items)}}


def ex(fixture, steps, ok, after, before=None, error=None, result=None):
    expect = {"ok": ok}
    if error:
        expect["error_has"] = error
    if result:
        expect["result"] = result
    return {"fixture": fixture, "steps": steps, "before": before or [], "expect": expect, "after": after}


def n(table, count, **where):
    return {"table": table, "where": where, "count": count}


def has(table, where, **values):
    return {"table": table, "where": where, "has": values}


def rule(line, id_, page, families, statement, step, example=None, no_example=None):
    entry = {"id": id_, "engine_source": SITE[line], "page": page, "families": families,
             "statement": statement, "builder_step": step}
    entry |= {"example": example} if example else {"no_example": no_example}
    entries.append(entry)


def nowhere(line, id_, families, statement, why):
    entries.append({"id": id_, "engine_source": SITE[line], "no_place_here": why, "families": families,
                    "statement": statement,
                    "builder_step": "No step. The exported folder has nothing that this rule reads."})


def skip(line, id_, reason):
    exclusions.append({"id": id_, "engine_source": SITE[line], "reason": reason})


def probe(id_, example):
    probes.append({"id": id_, "example": example})


def edge(a, b, r, **more):
    return {"type": "trace-edge", "from_id": a, "to_id": b, "relation": r, **more}


RISK = {"type": "risk", "id": "RISK-900", "title": "A new risk"}
NO_RISK = n("risks", 0, id="RISK-900")
LESSON = {"type": "lesson", "id": "LL-001", "title": "Read the id before the title",
          "statement": "An id is exact and a title is not.", "kind": "improve"}
APPROVED = {**LESSON, "lifecycle_status": "Approved", "confirmed_by": "human:lead", "operator_confirm": True}
FB = {"type": "feedback", "id": "FB-001", "kind": "question", "title": "Can a label have two words?"}
FB_OK = {**FB, "lifecycle_status": "Confirmed", "confirmed_by": "human:lead", "operator_confirm": True}
ENT = {"type": "register-entry", "id": "ENT-900", "register_id": "REG-001", "title": "A new entry"}
NO_ENT = n("register_entries", 0, id="ENT-900")
PE = {"type": "progress-entry", "id": "PE-900", "entry": "A note by hand."}
NO_PE = n("progress_entries", 0, id="PE-900")
SL2 = {"type": "slice", "id": "SL-002", "title": "Reply", "phase_id": "PH-1", "lifecycle_status": "Implemented"}


def reg(fields, id_="REG-900"):
    attrs = fields if fields is None else {"fields": fields}
    return {"type": "register", "id": id_, "title": "A new register", "custom_attributes": attrs}


NO_REG = n("registers", 0, id="REG-900")
REGS = fam("registers")
NEXT_PE = ("Take the next journal id: the highest number of all `PE-` records plus one, with three digits"
           " at least.")
PE_REST = "Write the time of now in UTC in the `occurred_at` cell, as `2026-12-24T06:00:00Z`."
EXACT = "Write the entry with exactly this text, with your ids in it:"

# ------------------------------------------------------------------ the relation rules
rule(234, "edge-same-family", OPS, ["trace_edges"],
     "The relation `supersedes` joins two entities of one family only. The engine refuses an edge between two"
     " families.",
     "Before you add a `supersedes` row to `data/trace-edges.md`, look at the two links. Both must point into the"
     " same folder of `data/`.",
     ex("trial", [up(edge("DEC-001", "FR-001", "supersedes"))], False, [n("trace_edges", 0, relation="supersedes")],
        error=["requires matching endpoint types"]))
rule(242, "edge-end-families", OPS, ["trace_edges"],
     "Each relation allows some families at its `from_id` end and some at its `to_id` end. The engine refuses an"
     " edge with another family at one end. The relation `relates_to` allows each family at the two ends.",
     "Before you add a row to `data/trace-edges.md`, read the relation under `relations` in `reference/rules.json`."
     " Under `families`, find the `type` of the folder of each link. The type of the first link must be in the `from`"
     " list of the relation. The type of the second link must be in its `to` list. The word `ANY` allows each type. If no typed relation fits, use `relates_to`.",
     ex("trial", [up(edge("TEST-001", "FR-001", "implements"))], False,
        [n("trace_edges", 0, from_id="TEST-001", relation="implements")],
        error=["does not allow test -> requirement", "Use 'relates_to'"]))
skip(3077, "x-edge-rule-result", "This site only returns the text of the relation check. The entries `edge-same-family`"
     " and `edge-end-families` hold the two rules.")

# ------------------------------------------------------------------ the journal
rule(411, "journal-engine-events", fam("progress_entries"), ["progress_entries"],
     "A caller cannot write a journal row with one of four event types: `forced-override`, `lesson-confirmed`,"
     " `lesson-promoted` and `integrity-verified`. The engine writes each of them itself, as the record of a step"
     " that it did.",
     "Never write one of these event types as a free note. `reference/rules.json` lists them under"
     " `server_only_events`. In this folder, write one only when a step of this guide tells"
     " you to. Write it in the same change as that step.",
     ex("full", [up({**PE, "event_type": "forced-override"})], False, [NO_PE],
        error=["is appended by the server only"]))
rule(416, "journal-system-actor", fam("progress_entries"), ["progress_entries"],
     "A caller cannot write a journal row whose actor starts with `system:`. Letter case and spaces at the start"
     " make no difference. Those rows are what the engine saw.",
     "In the `actor` cell of a journal record, write `human:<name>` or `agent:<session>`. Write an actor that starts"
     " with `system:` only when a step of this guide gives you that exact actor.",
     ex("full", [up({**PE, "actor": " System:lesson-guard"})], False, [NO_PE],
        error=["is the engine's own namespace"]))
skip(3090, "x-journal-caller-result", "This site only returns the text of the caller check. The entries"
     " `journal-engine-events` and `journal-system-actor` hold the two rules.")

# ------------------------------------------------------------------ the session and the disk
skip(785, "x-error-helper", "This is the helper that makes each refusal a result. It states no rule.")
nowhere(790, "package-open-first", ["*"], "A write needs an open package.",
        "An exported folder has no open session and no lock. A person edits its files at any time.")
rule(805, "files-moved-under-writer", OPS, ["*"],
     "The engine compares the stored files with what it last read or wrote. If a file changed since"
     " then, the engine refuses the whole batch and writes nothing.",
     "Read each file again immediately before you change it. If it differs from what you read before, stop, take the"
     " new content, and decide your change again. Let only one agent write to the folder at one time.",
     no_example="A stored file must change between two calls, and no tool call changes one behind the engine.")
rule(808, "write-stopped-halfway", OPS, ["*"],
     "When the disk refuses one file, the engine keeps the batch as applied. It names the files that it wrote, the"
     " file that failed and the files that it did not reach. The next write tries them again.",
     "One change often touches many files. After the change, compare the files you meant to write with the files that"
     " changed. If one is missing, write it before you start another change.",
     no_example="The disk must refuse a file, and no tool call causes that.")

# ------------------------------------------------------------------ substitute, merge, create
CALL = "It limits only how a caller writes a tool call. "
nowhere(1077, "substitute-alone", ["*"], "An item with `substitute` holds no other columns.",
        CALL + "A person edits the cells directly, and each other cell stays as it is.")
nowhere(1081, "substitute-no-create", ["*"], "An item with `substitute` cannot have `create` true.",
        CALL + "A Markdown file has no such flag.")
rule(1083, "journal-text-stays", OPS, ["progress_entries", "audit_verdicts"],
     "The engine refuses a `substitute` and a merge on a journal row and on a verdict. Nobody corrects a stored one: a"
     " new row corrects it.",
     "Never replace a text or a custom field in a file of `data/progress_entries/` or `data/audit_verdicts/`. Write a new"
     " record, as the step `journal-insert` says.",
     ex("full", [up({"type": "progress-entry", "id": "PE-002", "substitute": {"entry": ["intake", "reply"]}})], False,
        [has("progress_entries", {"id": "PE-002"}, entry="The intake slice started.")],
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
nowhere(1304, "create-flag-type", ["*"], "The flag `create` of an item is true or false.",
        "The flag is part of a tool call. A Markdown file has no such flag.")
nowhere(1308, "create-with-expect-unchanged", ["*"], "The flags `create` and `expect_unchanged` do not go together.",
        "The two flags are part of a tool call. A Markdown file has no such flags.")
rule(1316, "new-edge-is-new", OPS, ["trace_edges"],
     "When the caller marks an edge as new with `create`, the engine refuses it if the same three values exist.",
     "Before you add a row to `data/trace-edges.md`, search for a row with the same two links and the same relation."
     " If it exists, somebody recorded the relation already. Add nothing.",
     ex("trial", [up(edge("TEST-001", "FR-001", "tests", create=True))], False,
        [n("trace_edges", 1, from_id="TEST-001", to_id="FR-001", relation="tests")], error=["exists"]))
rule(1322, "new-omission-names-family", OPS, ["omissions"],
     "The key of an omission is its `entity_type`. When the caller marks an omission as new with `create`, the engine"
     " refuses it without that key.",
     "In a new record of `data/omissions.md`, fill the `entity_type` cell with the type of one family, as"
     " `reference/rules.json` lists it under `families`. A family has one omission record at most.",
     ex("sparse", [up({"type": "omission", "reason": "None is needed.", "create": True})], False,
        [n("omissions", 0)], error=["create needs the item's entity_type"]))
rule(2727, "new-id-is-free", OPS, ["*"],
     "When the caller marks a row as new with `create`, the engine refuses it if the id exists, and it names that"
     " row. With no mark, the engine updates the existing row and gives no warning.",
     "Before you create `data/<table>/<id>.md`, make sure that the file does not exist. A new file over an old one"
     " destroys the old record. Take the highest number of the family plus one. Never fill a gap in the numbers."
     "",
     ex("full", [up({"type": "risk", "id": "RISK-001", "title": "Another risk", "create": True})], False,
        [has("risks", {"id": "RISK-001"}, title="Personal data leaks")],
        error=["RISK-001 exists (Personal data leaks)", "The next free id of the family is RISK-002"]))

# ------------------------------------------------------------------ JSON
rule(2306, "json-key-one-time", OPS, ["*"],
     "A JSON object with one key two times is not an object for the engine. It refuses such a text in a register, in"
     " a register entry and in a family that declares fields. It also refuses a merge into such a stored text. Elsewhere it stores the text as it is.",
     "Give each custom field one row in the field table. Before you add a field, look for a row with the same key and"
     " change that row.",
     ex("full", [up({**ENT, "custom_attributes": '{"source": "a", "source": "b"}'})], False, [NO_ENT],
        error=["must be a JSON object"]))
rule(2311, "json-finite-numbers", OPS, ["*"],
     "`NaN`, `Infinity` and `-Infinity` are not JSON values for the engine. It refuses JSON text that holds one in the"
     " same places as a key that is there two times.",
     "In a cell of the field table, write a number with digits only. For a number that you do not know, write `null`"
     " or leave the field out.",
     ex("full", [up({**ENT, "custom_attributes": '{"source": NaN}'})], False, [NO_ENT],
        error=["must be a JSON object"]))
deep = []
for _ in range(31):
    deep = [deep]
rule(2739, "json-depth", OPS, ["*"],
     "A value of `custom_attributes` nests 32 levels at most, and the object itself is the first level. The engine"
     " refuses a deeper one in every family.",
     "Keep a custom field flat. If a value needs more than a few levels, put it in a file of the project and write the"
     " path in the field.",
     ex("full", [up({**RISK, "custom_attributes": {"a": deep}})], False, [NO_RISK],
        error=["nests deeper than 32 levels"]))

# ------------------------------------------------------------------ the declaration of a register
BOTH = " The same rule holds for the declaration of a family in `data/registry.md`."


def declared(line, id_, statement, step, fields, error):
    rule(line, id_, REGS, ["registers"], statement + BOTH, step, ex("full", [up(reg(fields))], False, [NO_REG], error=error))


declared(2320, "register-declares-fields",
         "A register declares the fields of its entries in the key `fields` of its `custom_attributes`. The value is a"
         " list. An empty list declares no field.",
         "In the field table of `data/registers/<id>.md`, write a row with the key `fields`. Its value is a JSON list of"
         " objects. Write `[]` when the entries need no field.",
         None, ["declares its fields"])
declared(2326, "declared-field-has-name",
         "Each item of `fields` is an object with a `name`, and the name is text that is not empty.",
         "In the `fields` value of the register, give each object a `name` key with text.",
         [{"required": True}], ["fields[0] must be an object with a text `name`"])
declared(2329, "declared-field-keys",
         "A declared field takes four keys only: `name`, `required`, `values` and `refs`.",
         "In the `fields` value of the register, use only those four keys. Write a note about a field in the `purpose`"
         " cell.",
         [{"name": "a", "type": "text"}], ["has unknown key(s) ['type']"])
declared(2332, "declared-field-one-time",
         "A declaration names each field one time.",
         "Before you add an object to the `fields` value, look for the same `name` in the list.",
         [{"name": "a"}, {"name": "a"}], ["is declared twice"])
declared(2334, "declared-field-not-a-column",
         "A declared field cannot have the name of a column of the rows that it describes.",
         "Compare the new `name` with the columns of `register_entries` under `columns` in `reference/rules.json`. If it"
         " is there, use the column or choose another name. For the declaration of a family, compare with the columns of the family.",
         [{"name": "title"}], ["takes the name of a column"])
declared(2339, "declared-flags-are-boolean",
         "In a declared field, `required` and `refs` are true or false.",
         "In the `fields` value, write `true` or `false` with no quotes.",
         [{"name": "a", "required": "yes"}], ["`required` is true or false"])
declared(2344, "declared-values-list",
         "In a declared field, `values` is a list that is not empty. Its items are all text, or all true and false.",
         "In the `fields` value, write each allowed value in the `values` list. Leave the key out when each value is"
         " allowed.",
         [{"name": "a", "values": []}], ["`values` is a non-empty list"])
declared(2347, "declared-values-or-refs",
         "A declared field has `values`, or it has `refs` true, or it has neither. It never has both.",
         "Decide if the field holds one of a few words or the id of another entity. Then write one of the two keys.",
         [{"name": "a", "values": ["x"], "refs": True}], ["declares both"])

# ------------------------------------------------------------------ the entries of a register, and declared fields
ENTS = fam("register_entries")
rule(2384, "entry-field-is-declared", ENTS, ["register_entries"],
     "Each custom field of a register entry must be a declared field of its register. The refusal names the first five"
     " other keys and gives the count of the rest. In the other families, a key with no declaration is free.",
     "Open the register that the `register_id` cell links to, and read its `fields`. Each row in the field table of"
     " the entry must have one of those names. If a field is missing, change the register first.",
     ex("full", [up({**ENT, "custom_attributes": {"source": "x", "a": 1, "b": 1, "c": 1, "d": 1, "e": 1, "f": 1}})],
        False, [NO_ENT], error=["`a` is not a declared field", "1 more keys are not declared fields"]))
rule(2389, "entry-required-field", ENTS, ["register_entries"],
     "A register entry holds each field that its register declares with `required` true. A null value counts as"
     " missing. An empty list, false and 0 count as values. In the other families, a write does not check `required`.",
     "Read the `fields` of the register. For each one with `required` true, write a row in the field table of the entry"
     " with a value that is not `null`.",
     ex("full", [up({**ENT, "custom_attributes": {"source": None}})], False, [NO_ENT], error=["`source` is required"]))
rule(2396, "declared-field-value", OPS, ["*"],
     "When a declared field has `values`, a value must be one of them, and of the same type. So 1 is not true. A null"
     " value passes this check. This holds for register entries and for each family that declares fields.",
     "Look for the declaration in the register of the entry, or in the record of the family in `data/registry.md`. Copy"
     " the value from its `values` list into the cell, with the same letter case.",
     ex("full", [up({**reg([{"name": "open", "values": [True, False]}])}),
                 up({**ENT, "register_id": "REG-900", "custom_attributes": {"open": 1}})], False, [NO_ENT],
        error=["`open` 1 is not one of: true, false"]))
rule(2402, "declared-field-reference", OPS, ["*"],
     "When a declared field has `refs` true, its value is one id or a list of ids, and each id must exist. The engine"
     " never splits one text into two ids. This holds for register entries and for each family that declares fields.",
     "Write one id as `\"FR-001\"`, or more ids as `[\"FR-001\", \"FR-002\"]`. For each id, find its file under"
     " `data/`. If there is no file, do not write the id.",
     ex("full", [up({**reg([{"name": "about", "refs": True}])}),
                 up({**ENT, "register_id": "REG-900", "custom_attributes": {"about": "FR-001, FR-002"}})], False,
        [NO_ENT], error=["`about` names no row: FR-001, FR-002"]))
rule(2448, "entry-register-is-an-id", ENTS, ["register_entries"],
     "The `register_id` of an entry is the id of a register, as text.",
     "In the `register_id` cell of `data/register_entries/<id>.md`, write a link to the file of the register, such as"
     " `[REG-001](../registers/REG-001.md)`.",
     ex("full", [up({**ENT, "register_id": 5})], False, [NO_ENT], error=["`register_id` is the text id of a register"]))
rule(2453, "entry-fields-are-an-object", ENTS, ["register_entries"],
     "The `custom_attributes` of a register entry is a JSON object. The engine refuses a list, a number and text that"
     " it cannot read as an object.",
     "In the entry file, write `(fields)` in the `custom_attributes` cell and add a field table. Leave the cell empty"
     " only when the register requires no field.",
     ex("full", [up({**ENT, "custom_attributes": "[1]"})], False, [NO_ENT],
        error=["custom_attributes must be a JSON object: the values of the declared fields"]))
rule(2748, "entry-judged-whole", ENTS, ["registers", "register_entries"],
     "The engine judges the whole row that a write leaves, with the stored cells that the write does not change. So a"
     " small change to an old entry can fail after its register changed. One write is free: it changes a stored entry"
     " to `Superseded` or `Obsolete` and changes neither its fields nor its register.",
     "After each change to an entry, check all of its fields against the `fields` of its register, also those you did"
     " not change. To retire an entry that no longer fits, change only its `lifecycle_status` cell.",
     ex("full", [up(reg([{"name": "source", "required": True}, {"name": "granted_by"},
                         {"name": "level", "required": True}], "REG-001")),
                 up({"type": "register-entry", "id": "ENT-001", "register_id": "REG-001", "title": "A new title"})],
        False, [has("register_entries", {"id": "ENT-001"}, title="The mail archive")],
        error=["REG-001 does not admit this entry", "`level` is required"]))
rule(2766, "family-declared-fields", OPS, ["*"],
     "A family can declare fields for its rows. When a write sets `custom_attributes`, the value must be an object that"
     " obeys the declaration. Keys with no declaration are free, and a missing required field passes. A write that"
     " retires a row and keeps its stored fields is not checked.",
     "Read `fields` in the record of the family in `data/registry.md`. Check each declared field that you write in the"
     " field table against its `values` or `refs`. When you see that a required field is missing, tell the operator.",
     ex("full", [up({**RISK, "custom_attributes": "[1]"})], False, [NO_RISK],
        error=["breaks what the risk family declares", "custom_attributes is not a JSON object"]))

# ------------------------------------------------------------------ the batch and the item
nowhere(2562, "batch-not-empty", ["*"], "A call holds a list of one item or more.",
        "The list is the shape of a tool call. An edit of a file has no such shape.")
rule(2573, "package-fields-frozen", OPS, ["packages"],
     "The `custom_attributes` of the package record is frozen. The engine refuses each change of it.",
     "Leave the `custom_attributes` cell of `data/package.md` as it is.",
     ex("empty", [up({"type": "package", "merge_attributes": {"a": 1}})], False,
        [has("packages", {}, custom_attributes=None)], error=["the header's custom_attributes is frozen"]))
nowhere(2579, "package-no-hash", ["packages"], "The engine gives no hash for the package record.",
        "The hash is an answer of a tool call. An exported folder gives no answers.")
rule(2585, "package-one-record", OPS, ["packages"],
     "A package has one header row, and it exists from the start. The engine refuses to create a second one.",
     "Change the one record in `data/package.md`. Never add a second record to that file.",
     ex("empty", [up({"type": "package", "create": True, "title": "Second"})], False,
        [n("packages", 1), n("packages", 0, title="Second")], error=["the header row exists in every package"]))
rule(2603, "family-exists", OPS, ["*"],
     "The engine writes only the families that it knows. It refuses each other type.",
     "Write a record only in a folder of `data/` whose name is a `table` under `families` in `reference/rules.json`."
     " For a new kind of record, make a register in `data/registers/` and put the records in"
     " `data/register_entries/`.",
     ex("full", [up(RISK, {"type": "widget", "id": "W-1"})], False, [NO_RISK], error=["unknown entity type 'widget'"]))
nowhere(2613, "standup-by-its-tool", ["standup_reports"],
        "Only the standup tool writes a standup report.",
        "The export leaves out the standup reports, so the folder holds no such record.")
rule(2636, "id-by-the-writer", OPS, ["*"],
     "Each entity needs an id that is text. The engine refuses an entity with no id, and it never chooses one for the caller.",
     "Choose the id before you create the file. The file name and the `id` cell must agree by the name rule of"
     " `guide/format.md`. Use the prefix of the family from `reference/rules.json`.",
     ex("full", [up({"type": "risk", "title": "A risk with no id"})], False, [n("risks", 0, title="A risk with no id")],
        error=["risk needs a text `id`, such as RISK-001", "Nothing is assigned for you"]))
nowhere(2643, "hash-flag-type", ["*"], "The flag `sha256` of an item is true or false.",
        "The flag is part of a tool call. A Markdown file has no such flag.")
rule(2656, "exact-text-change", OPS, ["*"],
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
rule(2721, "columns-of-the-family", OPS, ["*"],
     "The engine refuses a column that the family does not have, and it names the columns that the family has.",
     "Keep exactly the column rows that `columns` in `reference/rules.json` gives for the table. Put other facts in the"
     " field table of `custom_attributes`.",
     ex("full", [up({**RISK, "severity": "high"})], False, [NO_RISK],
        error=["unknown columns for risk: ['severity']"]))

# ------------------------------------------------------------------ retire an edge
RETIRE = up(edge("TEST-002", "FR-001", "tests", retire=True))
WRONG = {"from_id": "TEST-002", "to_id": "FR-001", "relation": "tests"}
rule(2716, "retire-one-edge", OPS, ["trace_edges"],
     "Only an edge can be removed, and only by its exact three values. The engine refuses the removal of an edge that"
     " does not exist, and of a row of each other family. The relation rules do not apply to a removal.",
     "Find the one row of `data/trace-edges.md` with the exact two links and the relation. If it is not there, stop:"
     " your record of the edge is wrong. Never remove an entity file. Change its status in place of that.",
     ex("trial", [up(edge("TEST-002", "FR-002", "tests", retire=True))], False,
        [n("trace_edges", 6), n("progress_entries", 0, event_type="correction")],
        before=[n("trace_edges", 6)], error=["nothing to retire"]))
rule(2696, "retire-removes-row", OPS, ["trace_edges"],
     "To retire an edge, the engine removes its one row from `trace_edges`. The other relations between the two"
     " entities stay.",
     "Remove that one row from `data/trace-edges.md`. If the edge was wrong, add the right one in the same change. Retire"
     " an edge because it is wrong, never to make a gate pass.",
     ex("trial", [RETIRE], True, [n("trace_edges", 0, **WRONG), n("trace_edges", 5)],
        before=[n("trace_edges", 1, **WRONG), n("trace_edges", 6)],
        result={"applied": 1, "items": [{"write": "retired", "retired": True}]}))
RETIRED_TEXT = ("EDGE RETIRED: TEST-002 -tests-> FR-001 (retire: true on the caller's write) — the corrected edge, if"
                " any, is written in the same batch")
rule(2705, "retire-journal", OPS, ["trace_edges", "progress_entries"],
     "In the same write, the engine adds one journal row for the removed edge. The row has the event type `correction`,"
     " the `from_id` of the edge as its subject and the actor `system:edge-retire`. The other columns stay empty.",
     f"{NEXT_PE} Create that file in `data/progress_entries/`. Write `correction` in `event_type` and"
     f" `system:edge-retire` in `actor`. Write a link to the `from_id` entity in `subject_id`. {PE_REST} {EXACT}"
     f" `{RETIRED_TEXT}`.",
     ex("trial", [RETIRE], True,
        [has("progress_entries", {"event_type": "correction"}, id="PE-<n>", subject_id="TEST-002",
             actor="system:edge-retire", occurred_at="<time>", entry=RETIRED_TEXT, corrects=None, phase_id=None,
             slice_id=None)],
        before=[n("progress_entries", 0, event_type="correction")],
        result={"items": [{"retire_audit": "PE-<n>"}]}))

# ------------------------------------------------------------------ done
rule(2789, "not-born-done", OPS, ["phases", "slices"],
     "A new phase or slice cannot start with the status `Implemented`. The engine refuses it. Only the flag"
     " `force`, on the explicit word of the operator, lets it pass.",
     "In a new file of `data/phases/` or `data/slices/`, write `Proposed` or `Approved` in `lifecycle_status`. Add its"
     " work, and then close it by the rule `close-needs-readiness`.",
     ex("trial", [up({**SL2, "id": "SL-900"})], False, [n("slices", 0, id="SL-900")],
        error=["SL-900 cannot be created as Implemented"]))
rule(2808, "close-needs-readiness", OPS, ["phases", "slices"],
     "When a phase or a slice changes to `Implemented`, the engine runs the readiness rules of that scope. It refuses the"
     " change when a blocking rule fails and the caller sends no `force`. A waived rule does not stop it. A rule with the"
     " result `indeterminate` does not stop it, although the readiness report then says not ready. No other status has"
     " this check.",
     "Before you write `Implemented` in the `lifecycle_status` cell of a phase or slice, open `guide/readiness.md`. Test"
     " each blocking rule for that phase or slice by hand. If one fails, leave the cell and tell the operator which rows"
     " fail. Go past a failure only on the explicit word of the operator, and then do the step `forced-close-journal`.",
     ex("trial", [up(SL2)], False, [has("slices", {"id": "SL-002"}, lifecycle_status="Approved")],
        error=["SL-002 cannot transition to Implemented", "AC-003"]))
rule(3227, "forced-close-journal", OPS, ["phases", "slices", "progress_entries"],
     "When the operator forces a close past a failure, the engine adds one journal row in the same write. The row has the"
     " event type `forced-override`, the phase or slice as its subject and the actor `system:transition-guard`. The text"
     " names each failed rule and its count of rows. A close with no failure adds no row.",
     f"{NEXT_PE} Create that file in `data/progress_entries/`. Write `forced-override` in `event_type`,"
     f" `system:transition-guard` in `actor` and a link to the phase or slice in `subject_id`. {PE_REST} {EXACT}"
     " `FORCED transition: SL-002 -> Implemented past blocking readiness failures (<rule> (<count>); <rule> (<count>)) —"
     " operator-confirmed override`. For a row that starts as `Implemented`, write"
     " `born-Implemented (no readiness measured)` in place of the rules.",
     ex("trial", [up({**SL2, "force": True})], True,
        [has("slices", {"id": "SL-002"}, lifecycle_status="Implemented"),
         has("progress_entries", {"event_type": "forced-override"}, id="PE-<n>", subject_id="SL-002",
             actor="system:transition-guard", occurred_at="<time>", entry="@FORCED@")],
        before=[has("slices", {"id": "SL-002"}, lifecycle_status="Approved"),
                n("progress_entries", 0, event_type="forced-override")],
        result={"items": [{"forced": True, "forced_audit": "PE-<n>"}]}))

# ------------------------------------------------------------------ lessons
LL = fam("lessons")
rule(2865, "lesson-exit-needs-operator", LL, ["lessons"],
     "A lesson with the status `Approved` or `Promoted` binds each later session. The engine refuses two changes to it"
     " without the word of the operator. The first is a move to a status that does not bind. The second is a change of"
     " `superseded_by`.",
     "Before you change the `lifecycle_status` or `superseded_by` cell of an approved or promoted lesson, ask the"
     " operator and wait for the answer. Never do it in a run with no person. When the"
     " status changes, then do the step `lesson-exit-journal`. A change of `superseded_by` alone adds no journal row.",
     ex("full", [up(APPROVED), up({**LESSON, "lifecycle_status": "Rejected"})], False,
        [has("lessons", {"id": "LL-001"}, lifecycle_status="Approved")],
        error=["retiring a lesson that BINDS future sessions is the OPERATOR's word"]))
rule(2909, "lesson-approval", LL, ["lessons"],
     "A lesson becomes `Approved` or `Promoted` only on the word of the operator, also when the row is new. That write"
     " must not change the content of a stored lesson. The content is ten cells: `title`, `statement`, `context`, `recommendation`, `rationale`, `kind`,"
     " `category`, `impact_if_followed`, `impact_if_ignored` and `recorded_at`. An approval must name a person in"
     " `confirmed_by`. A promotion needs a stored `Approved` status and a `promoted_to` that names an existing skill. It"
     " also keeps `confirmed_by` and `confirmed_at`.",
     "Show the operator the lesson and ask for approval. In `data/lessons/<id>.md`, change `lifecycle_status` and fill"
     " `confirmed_by`. Fill `confirmed_at` in the same change, because the engine does not fill it and it is frozen"
     " later. Change no content cell. For `Promoted`, create the skill record first and link it in `promoted_to`. Then"
     " do the step `lesson-confirm-journal`.",
     ex("full", [up({**LESSON, "lifecycle_status": "Approved", "confirmed_by": "human:lead"})], False,
        [has("lessons", {"id": "LL-001"}, lifecycle_status="Proposed", confirmed_by=None)],
        error=["a lesson binds future sessions only on the OPERATOR's words"]))
OLD = {**APPROVED, "superseded_by": "LL-002"}
NEW = {"type": "lesson", "id": "LL-002", "title": "Read the id two times", "statement": "One look is not enough.",
       "kind": "improve"}
CHAIN = [up(NEW), up(OLD), up({**NEW, "lifecycle_status": "Approved", "confirmed_by": "human:lead",
                               "operator_confirm": True})]
rule(3198, "lesson-successor-retires-old", LL, ["lessons"],
     "When a lesson becomes `Approved` or `Promoted`, the engine looks for each other lesson that names it in"
     " `superseded_by`. It sets each one that is `Approved` or `Promoted` to `Superseded`. The pointer alone retires"
     " nothing. If one of these writes fails, none of the changes stays.",
     "After you approve a lesson, search the `superseded_by` cells of `data/lessons/` for a link to it. In each such"
     " record that is `Approved` or `Promoted`, write `Superseded` in `lifecycle_status`.",
     ex("full", CHAIN, True, [has("lessons", {"id": "LL-001"}, lifecycle_status="Superseded")],
        before=[has("lessons", {"id": "LL-001"}, lifecycle_status="Approved")],
        result={"items": [{"id": "LL-002", "superseded": ["LL-001"]}]}))
SUP_TEXT = ("LESSON LL-001 -> Superseded: its successor LL-002 was approved on the operator's word (operator_confirm"
            " attested on that write)")
rule(3201, "lesson-successor-journal", LL, ["lessons", "progress_entries"],
     "For each lesson that a successor retires, the engine adds one journal row. The row has the event type `transition`,"
     " the old lesson as its subject and the actor `system:lesson-supersession`. These rows come before the row of the"
     " approval.",
     f"Do this for each lesson that you retired. {NEXT_PE} Create that file in `data/progress_entries/`. Write"
     " `transition` in `event_type`, `system:lesson-supersession` in `actor` and a link to the old lesson in"
     f" `subject_id`. {PE_REST} {EXACT} `{SUP_TEXT}`.",
     ex("full", CHAIN, True,
        [has("progress_entries", {"actor": "system:lesson-supersession"}, id="PE-<n>", event_type="transition",
             subject_id="LL-001", occurred_at="<time>", entry=SUP_TEXT)],
        before=[n("progress_entries", 0, actor="system:lesson-supersession")]))
skip(3213, "x-lesson-successor-failure", "This site reports an error of the database while the engine retires the old"
     " lessons. The entry `lesson-successor-retires-old` says that all of the changes stay or none.")
CONF_TEXT = "LESSON CONFIRMED: LL-001 (confirmed_by human:lead) — operator_confirm attested"
rule(3245, "lesson-confirm-journal", LL, ["lessons", "progress_entries"],
     "When a lesson becomes `Approved` or `Promoted`, the engine adds one journal row in the same write. The event type"
     " is `lesson-confirmed` for an approval and `lesson-promoted` for a promotion. The subject is the lesson, and the"
     " actor is `system:lesson-guard`.",
     f"{NEXT_PE} Create that file in `data/progress_entries/`. Write the event type in `event_type`,"
     f" `system:lesson-guard` in `actor` and a link to the lesson in `subject_id`. {PE_REST} {EXACT} `{CONF_TEXT}`."
     " For a promotion, the text is"
     " `LESSON PROMOTED: LL-001 (promoted_to SKL-001) — operator_confirm attested`.",
     ex("full", [up(APPROVED)], True,
        [has("lessons", {"id": "LL-001"}, lifecycle_status="Approved", confirmed_by="human:lead", confirmed_at=None),
         has("progress_entries", {"event_type": "lesson-confirmed"}, id="PE-<n>", subject_id="LL-001",
             actor="system:lesson-guard", occurred_at="<time>", entry=CONF_TEXT)],
        before=[has("lessons", {"id": "LL-001"}, lifecycle_status="Proposed"),
                n("progress_entries", 0, event_type="lesson-confirmed")],
        result={"items": [{"lesson_audit": "PE-<n>"}]}))
EXIT_TEXT = ("LESSON LL-001 -> Rejected (was Approved) on the operator's word, by hand — operator_confirm attested;"
             " confirmed_by human:lead")
rule(3259, "lesson-exit-journal", LL, ["lessons", "progress_entries"],
     "When the operator moves a lesson out of `Approved` or `Promoted` by hand, the engine adds one journal row. The row"
     " has the event type `transition`, the lesson as its subject and the actor `system:lesson-guard`. The text names who"
     " approved the lesson, and the successor when the write names one.",
     f"{NEXT_PE} Create that file in `data/progress_entries/`. Write `transition` in `event_type`, `system:lesson-guard`"
     f" in `actor` and a link to the lesson in `subject_id`. {PE_REST} {EXACT} `{EXIT_TEXT}`. When your change also"
     " writes `superseded_by`, add `; superseded_by <id>` at the end.",
     ex("full", [up(APPROVED), up({**LESSON, "lifecycle_status": "Rejected", "operator_confirm": True})], True,
        [has("lessons", {"id": "LL-001"}, lifecycle_status="Rejected"),
         has("progress_entries", {"event_type": "transition", "subject_id": "LL-001"}, id="PE-<n>",
             actor="system:lesson-guard", occurred_at="<time>", entry=EXIT_TEXT)],
        before=[has("lessons", {"id": "LL-001"}, lifecycle_status="Approved"),
                n("progress_entries", 0, event_type="transition", subject_id="LL-001")]))

# ------------------------------------------------------------------ prompts, feedback, skills
rule(2921, "prompt-skill-name", fam("prompts"), ["prompts"],
     "The `plugin_skill` of a prompt is empty, or it is the name of a scenario skill that reads prompt rows.",
     "In the `plugin_skill` cell of `data/prompts/<id>.md`, write a name from `plugin_skills` in `reference/rules.json`,"
     " or leave the cell empty.",
     ex("full", [up({"type": "prompt", "id": "PRT-900", "kind": "situational", "title": "Close", "body": "Close it.",
                     "plugin_skill": "slice-clsoe"})], False, [n("prompts", 0, id="PRT-900")],
        error=["is not a bundled scenario skill", "slice-review"]))
FBP = fam("feedback")
rule(2994, "feedback-needs-operator", FBP, ["feedback"],
     "Feedback binds in three statuses: `Confirmed`, `Reported` and `Resolved`. A row enters them only as `Confirmed`,"
     " on the word of the operator, with a name in `confirmed_by`. It leaves them only on that word. While it is in one"
     " of them, a change of seven cells needs that word too. They are `kind`, `title`, `detail`, `workaround`,"
     " `tool_path`, `tool_or_rule` and `confirmed_by`. A row takes the kind `local-tool` only on that word.",
     "In `data/feedback/<id>.md`, write `Proposed` for a draft and change it freely. Ask the operator before you write"
     " `Confirmed`, and fill `confirmed_by` in the same change. After that, ask again before you change one of the seven"
     " cells or withdraw the row. A move between the three statuses needs no question. Do the step `feedback-journal`"
     " for each status change into, inside or out of the three.",
     ex("full", [up({**FB, "lifecycle_status": "Confirmed", "confirmed_by": "human:lead"})], False,
        [has("feedback", {"id": "FB-001"}, lifecycle_status="Proposed", confirmed_by=None)],
        error=["feedback leaves the package only on the OPERATOR's word"]))
FB_TEXT = ("FEEDBACK FB-001 -> Confirmed (was Proposed; kind question) on the operator's word — operator_confirm attested;"
           " confirmed_by human:lead")
rule(3288, "feedback-journal", FBP, ["feedback", "progress_entries"],
     "When feedback moves into, inside or out of `Confirmed`, `Reported` and `Resolved`, the engine adds one journal row."
     " The row has the event type `transition`, the feedback as its subject and the actor `system:feedback-guard`. On the"
     " way in, the engine also fills an empty `confirmed_at` with the date of now. A row that becomes a `local-tool` on"
     " the operator's word takes the status `Confirmed`, unless it has one of the three.",
     "When you confirm the row, write the date in `confirmed_at`, as `2026-12-24`. For a new `local-tool`, write"
     f" `Confirmed` in `lifecycle_status`. {NEXT_PE} Create that file in `data/progress_entries/`. Write `transition` in"
     " `event_type`, `system:feedback-guard` in `actor` and a link to the feedback in `subject_id`."
     f" {PE_REST} {EXACT} `{FB_TEXT}`. For a new row, write `was new`. For a move between the three statuses, the text is"
     " `FEEDBACK FB-001 -> Reported (was Confirmed; kind question) — bookkeeping, no word required`. Then add"
     " `; resolved_in <text>` and `; upstream_ref <text>` for the cells that you fill.",
     ex("full", [up(FB_OK)], True,
        [has("feedback", {"id": "FB-001"}, lifecycle_status="Confirmed", confirmed_at="2026-12-24"),
         has("progress_entries", {"event_type": "transition", "subject_id": "FB-001"}, id="PE-<n>",
             actor="system:feedback-guard", occurred_at="<time>", entry=FB_TEXT)],
        before=[has("feedback", {"id": "FB-001"}, lifecycle_status="Proposed", confirmed_at=None),
                n("progress_entries", 0, event_type="transition", subject_id="FB-001")],
        result={"items": [{"feedback_audit": "PE-<n>"}]}))
SK_TEXT = "SKILL SKL-001 -> Obsolete (was Approved)"
rule(3298, "skill-journal", fam("skills"), ["skills", "progress_entries"],
     "When a stored skill changes its status, the engine adds one journal row. It also adds one when `upstreamed_to` or"
     " `superseded_by` is empty and the write fills it. The row has the event type `transition`, the skill as its subject and"
     " the actor `system:skill-guard`. A new skill adds no row.",
     f"{NEXT_PE} Create that file in `data/progress_entries/`. Write `transition` in `event_type`, `system:skill-guard` in"
     f" `actor` and a link to the skill in `subject_id`. {PE_REST} {EXACT} `{SK_TEXT}`. For each of the two cells that you"
     " fill, add its name and value at the end, as `; upstreamed_to <text>` and then `; superseded_by <id>`.",
     ex("full", [up({"type": "skill", "id": "SKL-001", "name": "read-the-id", "title": "Read the id first",
                     "lifecycle_status": "Obsolete"})], True,
        [has("skills", {"id": "SKL-001"}, lifecycle_status="Obsolete"),
         has("progress_entries", {"actor": "system:skill-guard"}, id="PE-<n>", event_type="transition",
             subject_id="SKL-001", occurred_at="<time>", entry=SK_TEXT)],
        before=[n("progress_entries", 0, actor="system:skill-guard")], result={"items": [{"skill_audit": "PE-<n>"}]}))

# ------------------------------------------------------------------ the ordinary write
rule(3068, "unchanged-cells-proved", OPS, ["*"],
     "A caller can name the columns that a write must not change, in `expect_unchanged`. The engine then refuses the write"
     " if a named column differs from the stored row, or if the write does not send it. The check works on a stored row"
     " with an id, and never on the journal.",
     "Before you save an entity file, compare it with the file as it was. Each cell and each value block that you did not"
     " mean to change must be the same, character for character. Look with care at long values: a lost paragraph gives no"
     " error.",
     ex("full", [up({"type": "risk", "id": "RISK-001", "title": "Personal data leak", "impact": "low",
                     "expect_unchanged": ["title"]})], False,
        [has("risks", {"id": "RISK-001"}, title="Personal data leaks", impact="high")],
        error=["expect_unchanged — title differ(s) from the stored row"]))
rule(3082, "edge-insert", OPS, ["trace_edges"],
     "The engine adds one row to `trace_edges`: `from_id`, `to_id` and `relation`. The three values together are the key."
     " So a second relation between two entities is a second row and replaces nothing. The same three values a second time"
     " write nothing and give no error. The engine adds no journal row for a new edge.",
     "Add one row to `data/trace-edges.md` with the two links and the relation. Put it in the order of `from_id`, then"
     " `to_id`, then `relation`. Then rebuild the `links` block of the two entities.",
     ex("trial", [up(edge("TEST-002", "FR-002", "tests"), edge("TEST-001", "FR-001", "tests"))], True,
        [n("trace_edges", 1, from_id="TEST-002", to_id="FR-002", relation="tests"), n("trace_edges", 7),
         n("progress_entries", 0)],
        before=[n("trace_edges", 6), n("progress_entries", 0)],
        result={"applied": 1, "items": [{"write": "inserted"}, {"write": "unchanged", "unchanged": True}]}))
rule(3128, "edge-relation-known", OPS, ["trace_edges"],
     "An edge needs its two ends and a relation from the fixed list of 16 relations. The engine refuses each other"
     " relation and an empty value.",
     "In `data/trace-edges.md`, fill the three cells. Take the relation from the keys of `relations` in"
     " `reference/rules.json`.",
     ex("trial", [up(edge("TEST-001", "FR-002", "checks"))], False, [n("trace_edges", 6)],
        error=["row rejected by a constraint", "`relation` 'checks' is not one of: derives_from"]))
rule(3094, "journal-insert", OPS, ["progress_entries", "audit_verdicts"],
     "`entity_upsert` can add a journal row or a verdict, but it never changes a stored one. It fills no time and no id."
     " An `occurred_at` or `recorded_at` that the caller does not send stays empty. An omitted `event_type` becomes"
     " `note`, and an omitted `iteration` of a verdict becomes 1.",
     "Create a new file in `data/progress_entries/` or `data/audit_verdicts/` with the next free number. Never edit an"
     " existing file there. To correct a journal entry, write a new one and link the old one in its `corrects` cell. Fill"
     " `occurred_at` or `recorded_at` with the time of now, because nothing fills it for you.",
     ex("full", [up(PE)], True,
        [has("progress_entries", {"id": "PE-900"}, entry="A note by hand.", event_type="note", occurred_at=None,
             actor=None)],
        before=[NO_PE], result={"applied": 1, "items": [{"write": "inserted"}]}))
rule(3101, "row-insert-or-update", OPS, ["*"],
     "For each other family, the engine inserts the row when its key is new and updates it when the key exists. On a new"
     " row, a column that the caller omits takes the default of the schema, or stays empty. On a stored row, such a column"
     " keeps its value. An update must still send each `NOT NULL` column that has no default. A column that the caller sends as null becomes empty. This write fills no time and does not"
     " change `last_referenced`.",
     "For a new record, create `data/<table>/<id>.md` with a row for each column. Copy each `default` from `columns` in"
     " `reference/rules.json`, and leave the other cells empty. For a stored record, change only the cells you mean to"
     " change. Leave `last_referenced` as it is. The id of a record never changes.",
     ex("full", [up(RISK, {"type": "risk", "id": "RISK-001", "title": "Personal data leaks out"})], True,
        [has("risks", {"id": "RISK-900"}, risk_state="open", lifecycle_status="Draft", impact=None,
             last_referenced=None),
         has("risks", {"id": "RISK-001"}, title="Personal data leaks out", impact="high", probability="low",
             last_referenced=None)],
        before=[NO_RISK, has("risks", {"id": "RISK-001"}, title="Personal data leaks", impact="high")],
        result={"applied": 2, "items": [{"write": "inserted"},
                                        {"write": "updated", "changed_columns": [{"column": "title"}]}]}))
rule(3357, "store-constraints", OPS, ["*"],
     "The schema of the store refuses a row that breaks one of its constraints. A column with a fixed list takes only a"
     " value of the list. A `NOT NULL` column needs a value. A reference must name a row that exists already, and an id"
     " must match the pattern of its family. The id of a journal row or a verdict is never used again. A family must have"
     " its record in the registry. A change of a frozen cell, such as the decision of an approved ADR, fails here too.",
     "Before you save a record, check each cell in `reference/rules.json`. Look at `allowed_values`, at `notnull` under"
     " `columns`, and at `id_patterns`. For each link, open the target file: it must exist, so create the target first."
     " Then read the `CHECK` lines of the table in `reference/schema.sql`, which hold the other conditions. If the family"
     " has no record in `data/registry.md`, write no row of it.",
     ex("full", [up({**RISK, "probability": "extreme", "impact": "huge"})], False, [NO_RISK],
        error=["CHECK constraint failed", "`probability` 'extreme' is not one of: high, medium, low",
               "`impact` 'huge' is not one of"]))
rule(3362, "change-all-or-nothing", OPS, ["*"],
     "A batch is one change. If one item fails, the engine writes none of the items, and it writes none of the journal rows"
     " that go with them.",
     "List each file that your change needs before you start. Check each rule for all of them, and only then write. If one"
     " write fails, put back the files that you changed. Commit the folder before each change, so that you can go back.",
     ex("full", [up(RISK, {"type": "risk", "id": "RISK-901"})], False, [NO_RISK, n("risks", 0, id="RISK-901")],
        error=["batch rolled back", "NOT NULL constraint failed: risks.title"], result={"applied": 0}))
skip(2503, "x-batch-exception", "This site raises an unexpected error again after it removes the batch. The entry"
     " `change-all-or-nothing` holds the rule.")

# ------------------------------------------------------------------ probes: the other rules of a site with many
R1 = {"type": "requirement", "id": "FR-001"}
probe("sub-zero", ex("full", [up({**R1, "substitute": {"title": ["zebra", "x"]}})], False, [], error=["occurs 0 times"]))
probe("sub-id", ex("full", [up({**R1, "substitute": {"id": ["FR", "x"]}})], False, [], error=["never rewrites id"]))
probe("sub-journal", ex("full", [up({"type": "progress-entry", "id": "PE-001", "substitute": {"entry": ["a", "b"]}})],
                        False, [], error=["never substituted"]))
probe("sub-empty", ex("full", [up({**R1, "substitute": {"title": ["", "x"]}})], False, [], error=["is empty"]))
probe("sub-same", ex("full", [up({**R1, "substitute": {"title": ["a", "a"]}})], False, [], error=["nothing to substitute"]))
probe("sub-norow", ex("full", [up({"type": "risk", "id": "RISK-900", "substitute": {"title": ["a", "b"]}})], False, [],
                      error=["no stored row"]))
probe("sub-again", ex("full", [up({**R1, "substitute": {"title": ["email", "email mail"]}}),
                               up({**R1, "substitute": {"title": ["email", "email mail"]}})], False, [], error=["already occurs"]))
probe("merge-journal", ex("full", [up({"type": "progress-entry", "id": "PE-001", "merge_attributes": {"a": 1}})], False, [],
                          error=["never merged"]))
probe("merge-norow", ex("full", [up({"type": "risk", "id": "RISK-900", "merge_attributes": {"a": 1}})], False, [],
                        error=["no stored row"]))
probe("merge-semantics", ex("full", [up({"type": "risk", "id": "RISK-001", "merge_attributes": {
    "owner_team": None, "review": {"round": 3}, "tags": ["x"]}})], True,
    [has("risks", {"id": "RISK-001"}, custom_attributes='{"review": {"by": "sec", "round": 3}, "tags": ["x"]}')]))
probe("merge-noop", ex("full", [up({"type": "risk", "id": "RISK-001", "merge_attributes": {"owner_team": "ops"}})], True,
                       [], result={"applied": 1, "items": [{"write": "unchanged"}]}))
probe("retire-entity", ex("full", [up({**RISK, "id": "RISK-001", "retire": True})], False, [n("risks", 1, id="RISK-001")],
                          error=["trace-edge items only"]))
probe("lesson-pointer", ex("full", [up(NEW), up(APPROVED), up({**LESSON, "superseded_by": "LL-002"})], False, [],
                           error=["pointing a BINDING lesson at a successor"]))
probe("lesson-drift", ex("full", [up({**APPROVED, "title": "x"})], False, [], error=["content drifted on ['title']"]))
probe("lesson-nobody", ex("full", [up({**LESSON, "lifecycle_status": "Approved", "operator_confirm": True})], False, [],
                          error=["attribution lands WITH approval"]))
probe("lesson-promote-early", ex("full", [up({**APPROVED, "lifecycle_status": "Promoted", "promoted_to": "SKL-001"})],
                                 False, [], error=["promotion requires prior approval"]))
probe("lesson-promote-noskill", ex("full", [up(APPROVED), up({**APPROVED, "lifecycle_status": "Promoted",
                                                             "promoted_to": "SKL-9"})], False, [], error=["existing SKL- row"]))
probe("lesson-promote", ex("full", [up(APPROVED), up({**APPROVED, "lifecycle_status": "Promoted", "promoted_to": "SKL-001"})],
                           True, [has("progress_entries", {"event_type": "lesson-promoted"}, actor="system:lesson-guard",
                                      entry="LESSON PROMOTED: LL-001 (promoted_to SKL-001) — operator_confirm attested")]))
probe("lesson-born", ex("full", [up({**NEW, "lifecycle_status": "Approved", "confirmed_by": "h"})], False, [],
                        error=["OPERATOR's words"]))
probe("lesson-exit-successor", ex("full", [up(NEW), up(APPROVED), up({**LESSON, "lifecycle_status": "Superseded",
      "superseded_by": "LL-002", "operator_confirm": True})], True,
      [has("progress_entries", {"event_type": "transition", "subject_id": "LL-001"},
           entry="LESSON LL-001 -> Superseded (was Approved) on the operator's word, by hand — operator_confirm attested;"
                 " confirmed_by human:lead; superseded_by LL-002")]))
probe("fb-reported-first", ex("full", [up({**FB_OK, "lifecycle_status": "Reported"})], False, [], error=["after it was Confirmed"]))
probe("fb-nobody", ex("full", [up({**FB, "lifecycle_status": "Confirmed", "operator_confirm": True})], False, [],
                      error=["set confirmed_by on this write"]))
probe("fb-withdraw", ex("full", [up(FB_OK), up({**FB, "lifecycle_status": "Rejected"})], False, [], error=["withdrawing feedback"]))
probe("fb-drift", ex("full", [up(FB_OK), up({**FB, "title": "x"})], False, [], error=["content drifted on ['title']"]))
probe("fb-tool", ex("full", [up({"type": "feedback", "id": "FB-900", "kind": "local-tool", "title": "t", "tool_path": "p"})],
                    False, [], error=["a local tool over the package exists only on"]))
probe("fb-tool-lands", ex("full", [up({"type": "feedback", "id": "FB-900", "kind": "local-tool", "title": "t",
      "tool_path": "p", "confirmed_by": "h", "operator_confirm": True})], True,
      [has("feedback", {"id": "FB-900"}, lifecycle_status="Confirmed", confirmed_at="2026-12-24"),
       has("progress_entries", {"subject_id": "FB-900"},
           entry="FEEDBACK FB-900 -> Confirmed (was new; kind local-tool) on the operator's word — operator_confirm"
                 " attested; confirmed_by h")]))
probe("fb-move", ex("full", [up(FB_OK), up({**FB, "lifecycle_status": "Resolved", "resolved_in": "7", "upstream_ref": "u"})],
      True, [has("progress_entries", {"subject_id": "FB-001", "event_type": "transition", "entry":
             "FEEDBACK FB-001 -> Resolved (was Confirmed; kind question) — bookkeeping, no word required; resolved_in 7;"
             " upstream_ref u"}, actor="system:feedback-guard")]))
probe("skill-pointers", ex("full", [up({"type": "skill", "id": "SKL-001", "name": "read-the-id", "title": "Read the id first",
      "upstreamed_to": "x"})], True, [has("progress_entries", {"actor": "system:skill-guard"},
      entry="SKILL SKL-001 -> Approved (was Approved); upstreamed_to x")]))
probe("skill-new", ex("full", [up({"type": "skill", "id": "SKL-900", "name": "n", "title": "t"})], True,
                      [n("progress_entries", 0, actor="system:skill-guard")]))
probe("born-forced", ex("trial", [up({**SL2, "id": "SL-900", "force": True})], True,
      [has("progress_entries", {"event_type": "forced-override"}, entry="FORCED transition: SL-900 -> Implemented past"
           " blocking readiness failures (born-Implemented (no readiness measured)) — operator-confirmed override")]))
probe("close-ready", ex("trial", [up({"type": "slice", "id": "SL-001", "title": "Intake", "phase_id": "PH-1",
      "lifecycle_status": "Implemented"})], True, [n("progress_entries", 0, event_type="forced-override"),
      has("slices", {"id": "SL-001"}, lifecycle_status="Implemented")]))
probe("expect-unsent", ex("full", [up({**RISK, "id": "RISK-001", "expect_unchanged": ["impact"]})], False, [],
                          error=["does not carry (impact)"]))
probe("expect-new", ex("full", [up({**RISK, "expect_unchanged": ["title"]})], False, [], error=["no stored row to compare"]))
probe("expect-journal", ex("full", [up({**PE, "expect_unchanged": ["entry"]})], False, [], error=["never updated"]))
probe("fk", ex("full", [up({"type": "milestone", "id": "MS-900", "title": "t", "phase_id": "PH-9"})], False, [],
               error=["phase_id='PH-9' (references phases.id)"]))
probe("fk-edge", ex("trial", [up(edge("TEST-001", "FR-900", "tests"))], False, [], error=["to_id='FR-900'"]))
probe("fk-order", ex("full", [up({"type": "milestone", "id": "MS-900", "title": "t", "phase_id": "PH-9"},
                                 {"type": "phase", "id": "PH-9", "title": "t"})], False, [], error=["references phases.id"]))
probe("id-pattern", ex("full", [up({**RISK, "id": "R-1"})], False, [], error=["CHECK constraint failed"]))
probe("pe-unique", ex("full", [up({**PE, "id": "PE-001"})], False, [], error=["append-only journal"]))
probe("behind", ex("behind", [up(reg([]))], False, [], error=["registry does not know the family 'register'"]))
probe("frozen-adr", ex("full", [up({"type": "adr", "id": "ADR-0002", "title": "t", "context": "c",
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
probe("sub-breaks-json", ex("full", [up({"type": "requirement", "id": "FR-001", "substitute": {
      "custom_attributes": ['"owner"', "owner"]}})], False, [], error=["as invalid JSON"]))
probe("package-attrs-sent", ex("empty", [up({"type": "package", "custom_attributes": {"a": 1}})], False,
      [has("packages", {}, custom_attributes=None)]))
probe("update-not-null", ex("full", [up({"type": "risk", "id": "RISK-001", "impact": "low"})], False, [],
      error=["requires FULL rows"]))
probe("confirmed-at-frozen", ex("full", [up(APPROVED), up({**APPROVED, "confirmed_at": "2026-12-24"})], False, [],
      error=["immutable"]))
probe("waived-close", ex("trial", [up({"type": "waiver", "id": "WVR-001", "rule": "acs-met", "applies_to": "AC-003",
      "justification": "j", "approver": "a"}), up(SL2)], True, [has("slices", {"id": "SL-002"}, lifecycle_status="Implemented"),
      n("progress_entries", 0, event_type="forced-override")]))
probe("merge-deep", ex("full", [up({"type": "risk", "id": "RISK-001", "merge_attributes": {"a": deep}})], False, [],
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
probe("null-clears", ex("full", [up({"type": "risk", "id": "RISK-001", "title": "Personal data leaks", "impact": None})],
                        True, [has("risks", {"id": "RISK-001"}, impact=None, probability="low")]))
probe("verdict-insert", ex("full", [up({"type": "audit-verdict", "id": "AV-900", "ac_id": "AC-001", "verdict": "Partial"})],
                           True, [has("audit_verdicts", {"id": "AV-900"}, iteration=1, recorded_at=None)]))
probe("entry-retire-free", ex("full", [up(reg([{"name": "level", "required": True}], "REG-001")),
      up({"type": "register-entry", "id": "ENT-001", "register_id": "REG-001", "title": "The mail archive",
          "lifecycle_status": "Obsolete"})], True, []))
probe("plain-dup-key", ex("full", [up({"type": "constraint", "id": "CON-900", "title": "t", "custom_attributes": '{"a":1,"a":2}'})],
                          True, [has("constraints", {"id": "CON-900"}, custom_attributes='{"a":1,"a":2}')]))
probe("depth-32-ok", ex("full", [up({**RISK, "custom_attributes": {"a": deep[0]}})], True, []))
probe("family-values", ex("full", [
    up({"type": "entity-type", "type_id": "risk", "operator_confirm": True, "custom_attributes": {"fields": [
        {"name": "lvl", "values": ["a"]}, {"name": "must", "required": True}, {"name": "r", "refs": True}]}}),
    up({**RISK, "custom_attributes": {"lvl": "b", "r": "X-1", "free": 1}})], False, [],
    error=["`lvl` 'b' is not one of: a", "`r` names no row: X-1"]))
probe("family-required-free", ex("full", [
    up({"type": "entity-type", "type_id": "risk", "operator_confirm": True, "custom_attributes": {"fields": [
        {"name": "must", "required": True}]}}),
    up({**RISK, "custom_attributes": {"free": 1}})], True, []))
probe("omission-null-key", ex("sparse", [up({"type": "omission", "reason": "x"})], True, [n("omissions", 1, entity_type=None)]))
# close an empty slice with no defect row in the store: defects-closed is indeterminate
probe("indeterminate-close", ex("sparse", [
    up({"type": "phase", "id": "PH-1", "title": "p", "lifecycle_status": "Approved"},
       {"type": "slice", "id": "SL-001", "title": "s", "phase_id": "PH-1", "lifecycle_status": "Approved"},
       {"type": "acceptance-criterion", "id": "AC-001", "title": "a", "requirement_id": "FR-001", "slice_id": "SL-001",
        "lifecycle_status": "Approved"},
       {"type": "wbs-item", "id": "WBS-001", "title": "w", "phase_id": "PH-1", "slice_id": "SL-001",
        "lifecycle_status": "Implemented"},
       {"type": "decision", "id": "DEC-001", "title": "One decision", "lifecycle_status": "Approved"}),
    {"tool": "audit_record", "args": {"verdicts": [{"ac_id": "AC-001", "verdict": "Met", "evidence": "It ran."}]}},
    up({"type": "slice", "id": "SL-001", "title": "s", "phase_id": "PH-1", "lifecycle_status": "Implemented"})], True,
    [n("progress_entries", 0, event_type="forced-override")]))

forced = json.loads((HERE / "forced.json").read_text(encoding="utf-8")) if (HERE / "forced.json").exists() else "?"
census = json.loads(json.dumps({"entries": entries, "exclusions": exclusions}, ensure_ascii=False)
                    .replace('"@FORCED@"', json.dumps(forced, ensure_ascii=False)))
ids = [e["id"] for e in census["entries"] + census["exclusions"]]
assert len(ids) == len(set(ids))
order = {key: k for k, key in enumerate(SITE.values())}
for group in census.values():
    group.sort(key=lambda e: order[e["engine_source"]])
OUT.write_bytes((json.dumps(census, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
(HERE / "probes.json").write_text(json.dumps({"entries": probes}), encoding="utf-8")
prose = [e[k] for e in census["entries"] + census["exclusions"]
         for k in ("statement", "builder_step", "no_place_here", "no_example", "reason") if e.get(k)]
(HERE / "lint.md").write_text("\n\n".join(prose) + "\n", encoding="utf-8", newline="\n")
print(len(entries), "entries", len(exclusions), "exclusions", sum("example" in e for e in entries), "examples")
