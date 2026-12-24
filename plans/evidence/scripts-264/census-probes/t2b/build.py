"""Build write_guards_other.json and the prose file for the lint."""
import json
from pathlib import Path

OUT = Path("C:/Users/ahammo/Repos/tamheed/tamheed_md/census/write_guards_other.json")
PROSE = Path(__file__).with_name("prose.md")
S = "server/tamheed_server.py:"
OPS = "guide/operations.md"
BUILT = " Then rebuild the built text by the rebuild rule of `guide/format.md`."
PE = "`data/progress_entries/PE-<n>.md`"
WORD = "Ask the operator, and write only after the explicit confirmation."
entries, exclusions = [], []


def ex(fixture, steps, before=None, after=None, **expect):
    return {"fixture": fixture, "steps": [{"tool": t, "args": a} for t, a in steps],
            "before": before or [], "expect": expect, "after": after or []}


def entry(id_, source, families, statement, step=None, example=None, page=OPS, no_place=None):
    item = {"id": id_, "engine_source": source}
    item.update({"no_place_here": no_place} if no_place else {"page": page})
    item.update({"families": families, "statement": statement})
    if step:
        item["builder_step"] = step
    if example:
        item["example"] = example
    entries.append(item)


def exclude(id_, source, reason):
    exclusions.append({"id": id_, "engine_source": source, "reason": reason})


def up(*items):
    return ("entity_upsert", {"entities": list(items)})


def journal(*items):
    return ("progress_update", {"entries": list(items)})


def audit(*items):
    return ("audit_record", {"verdicts": list(items)})


def bind(ref, ids, **more):
    return ("work_bind", {"ref": ref, "entity_ids": ids, **more})


def n(table, count, **where):
    return {"table": table, "where": where, "count": count}


def has(table, where, **values):
    return {"table": table, "where": where, "has": values}


def header(**cols):
    return {"type": "package", **cols}


def declare(family, attrs, **more):
    return {"type": "entity-type", "type_id": family, "custom_attributes": attrs, **more}


# --------------------------------------------------------------- the items of the journal tools
J = ["progress_entries", "audit_verdicts"]
entry("journal-item-is-an-object", S + "386:8", J,
      "Each item that `progress_update` or `audit_record` takes is an object. An item of another type refuses the call.",
      no_place="This is the shape of a tool call. In the folder, a row is a file, and `guide/format.md` gives its shape.",
      example=ex("empty", [journal("a line of text")], after=[n("progress_entries", 0)],
                 ok=False, error_has=["not an object"]))
entry("journal-item-keys", S + "389:8", J,
      "A caller of `progress_update` sends only `entry`, `event_type`, `subject_id`, `actor`, `corrects`, `phase_id` and "
      "`slice_id`. A caller of `audit_record` sends only `ac_id`, `verdict`, `evidence`, `verified_by`, "
      "`verification_method` and `against_commit`. One other key refuses the batch.",
      f"In {PE} and `data/audit_verdicts/AV-<n>.md`, choose a value for those cells only. The id, the time and the "
      "iteration follow their own rules. Leave `custom_attributes` and `last_referenced` empty in a new row of your own.",
      ex("empty", [journal({"entry": "A note.", "custom_attributes": {"a": 1}})], after=[n("progress_entries", 0)],
         ok=False, error_has=["unknown key(s) ['custom_attributes']", "Batch NOT applied"]))
entry("journal-item-required", S + "393:12", J,
      "A journal row needs `entry`. A verdict needs `ac_id` and `verdict`. A missing key or a null refuses the batch, "
      "and the empty text passes.",
      f"Before you create {PE}, make sure that the cell `entry` has text. Before you create "
      "`data/audit_verdicts/AV-<n>.md`, make sure that `ac_id` and `verdict` have values.",
      ex("trial", [audit({"ac_id": "AC-003", "evidence": "It ran."})], after=[n("audit_verdicts", 0, ac_id="AC-003")],
         ok=False, error_has=["`verdict` is required"]))

# --------------------------------------------------------------- the package header
exclude("header-row-missing", S + "845:15",
        "The site fires when a store has no row in `packages`. `package_create` writes that row and no tool removes it. "
        "It states no rule of a write.")
entry("header-columns", S + "874:15", ["packages"],
      "A write of the package header takes only `title`, `mode`, `iteration`, `mvp_definition`, `entry_point` and "
      "`go_no_go`. It needs one of them, and `iteration` must be a whole number. The engine refuses a change of `name`. "
      "It refuses each write that names `profile`, `package_version`, `created_at` or `custom_attributes`. A write that names `go_no_go` needs the word of "
      "the operator, also when the value stays the same.",
      "In `data/package.md`, change only the cells of those six columns. Write digits in the cell `iteration`. Before you "
      "write the cell `go_no_go`, ask the operator and wait for the explicit confirmation.",
      ex("empty", [up(header(name="other"), header(profile="legacy"), header(owner="ops"), header(),
                      header(iteration="two"), header(go_no_go="Go"))],
         before=[has("packages", {}, name="empty", profile="rnd", iteration=1, go_no_go=None)],
         after=[has("packages", {}, name="empty", profile="rnd", iteration=1, go_no_go=None), n("progress_entries", 0)],
         ok=False, error_has=["name is frozen", "header column(s) ['profile']", "unknown header column(s) ['owner']",
                              "nothing to write", "iteration must be an integer", "only on the OPERATOR's word"]))
entry("header-update", S + "880:12", ["packages"],
      "The engine changes only the header columns that the write names, and it keeps each other column. A header write "
      "adds no journal row, except when `go_no_go` changes.",
      "Change the cell in `data/package.md` and nothing else in that record. When you change `entry_point`, rebuild the "
      "block `start-here` of `index.md`. Write no journal row, except for a change of `go_no_go`.",
      ex("empty", [up(header(mvp_definition="One inbox.", mode="plan"))],
         before=[has("packages", {}, mvp_definition=None, mode="full", title="An empty package"), n("progress_entries", 0)],
         after=[has("packages", {}, mvp_definition="One inbox.", mode="plan", title="An empty package"),
                n("progress_entries", 0)], ok=True))
GO = "PACKAGE empty go_no_go -> 'Go' (was None) on the operator's word — operator_confirm attested"
entry("header-verdict-journal", S + "888:16", ["packages", "progress_entries"],
      "When the value of `go_no_go` changes, the engine appends one journal row with the new value and the old one. A "
      "write of the same value appends no row.",
      f"After you change `go_no_go` in `data/package.md`, create {PE}. Write `transition` in `event_type` and "
      "`system:package-guard` in `actor`. Write this text in `entry`, with your values: "
      "`PACKAGE <name> go_no_go -> '<new>' (was '<old>') on the operator's word — operator_confirm attested`. For an old "
      "value of null, write `None` with no quotation marks." + BUILT,
      ex("empty", [up(header(go_no_go="Go", operator_confirm=True))],
         before=[has("packages", {}, go_no_go=None), n("progress_entries", 0)],
         after=[has("packages", {}, go_no_go="Go"),
                has("progress_entries", {"actor": "system:package-guard"}, id="PE-<n>", event_type="transition",
                    entry=GO, subject_id=None, occurred_at="<time>")],
         ok=True, result={"items": [{"package_audit": "PE-<n>"}]}))
entry("header-values", S + "898:15", ["packages"],
      "The database refuses a header value that its column does not take. `title` cannot be null. `mode` is `full`, "
      "`intake`, `plan`, `resume`, `update`, `migrate`, `adopt`, or a text that starts with `stage:`.",
      "Before you change `data/package.md`, compare the new value of `mode` with that list. Never leave the cell `title` "
      "empty.",
      ex("empty", [up(header(mode="fast"), header(title=None))],
         after=[has("packages", {}, mode="full", title="An empty package")],
         ok=False, error_has=["CHECK constraint failed", "NOT NULL constraint failed: packages.title"]))

# --------------------------------------------------------------- the family declaration
R = "`data/registry.md`"
entry("declaration-columns", S + "967:15", ["entity_types"],
      "A write to a family's row of the registry changes `custom_attributes` only. The engine owns `label`, `id_prefix` "
      "and `generation_class`.",
      f"In {R}, change only the cell `custom_attributes` of a record, and its field table. Never change `type_id`, "
      "`label`, `id_prefix` or `generation_class`.",
      ex("empty", [up(declare("risk", {"fields": []}, label="Danger", operator_confirm=True))],
         after=[has("entity_types", {"type_id": "risk"}, label="Risk", custom_attributes=None)],
         ok=False, error_has=["not ['label']"]))
entry("declaration-known-family", S + "972:15", ["entity_types"],
      "A declaration needs a family that the registry of this package holds. An older package can lack a newer family, "
      "and a declaration never adds one.",
      f"Find the record in {R} whose `type_id` is the family. When there is none, stop and tell the operator. Never add a "
      "record to the registry.",
      ex("behind", [up(declare("register-entry", {"fields": []}, operator_confirm=True))],
         after=[n("entity_types", 0, type_id="register-entry"), n("progress_entries", 0)],
         ok=False, error_has=["no such entity type 'register-entry'"]))
entry("declaration-refused-families", S + "974:15", ["registers", "register_entries", "progress_entries",
                                                     "audit_verdicts", "standup_reports"],
      "Five families take no declaration: `register`, `register-entry`, `progress-entry`, `audit-verdict` and "
      "`standup-report`. A register declares the fields of its own entries in its own row.",
      f"In {R}, leave `custom_attributes` empty for those five families. To declare the fields of register entries, change "
      "the key `fields` in the record of the register, `data/registers/REG-<n>.md`.",
      ex("empty", [up(*[declare(t, {"fields": []}, operator_confirm=True) for t in
                        ("register", "register-entry", "progress-entry", "audit-verdict", "standup-report")])],
         after=[n("progress_entries", 0), n("entity_types", 0, custom_attributes='{"fields": []}')],
         ok=False, error_has=["register: a register has its own", "register-entry: an entry", "progress-entry: the journal",
                              "audit-verdict: the journal", "standup-report: standup"]))
exclude("declaration-no-custom-attributes", S + "978:15",
        "The site fires for a family whose table has no column `custom_attributes`. Each family of the registry has that "
        "column, so no call reaches the site.")
entry("declaration-key-sent", S + "980:15", ["entity_types"],
      "A declaration item must name `custom_attributes`, with an object or with null.",
      no_place="This is the shape of a tool call. In the folder, a change of the cell names the column by itself.",
      example=ex("empty", [up({"type": "entity-type", "type_id": "risk", "operator_confirm": True})],
                 after=[has("entity_types", {"type_id": "risk"}, custom_attributes=None)],
                 ok=False, error_has=["send custom_attributes"]))
DEEP = json.loads("[" * 40 + "]" * 40)
entry("declaration-depth", S + "989:15", ["entity_types"],
      "A declaration nests 32 levels deep at most. Each object and each list is one level. The engine refuses text that is not JSON "
      "in the same way.",
      f"Before you write the field table of a family in {R}, count the levels of the value of `fields`. The object around "
      "it is one more level. The total is 32 at most.",
      ex("empty", [up(declare("risk", {"fields": DEEP}, operator_confirm=True),
                      declare("risk", "{no json", operator_confirm=True))],
         after=[has("entity_types", {"type_id": "risk"}, custom_attributes=None)],
         ok=False, error_has=["nests deeper than 32 levels, or is no JSON"]))
entry("declaration-shape", S + "994:19", ["entity_types"],
      "A declaration is an object whose key `fields` is a list. Each field is an object with a text `name`, and it can "
      "have `required`, `values` and `refs`. A name occurs one time, and it is not the name of a column of the family. "
      "`required` and `refs` are true or false. `values` is a list that is not empty, and it holds only texts, or only "
      "true and false. A field does not have `values` together with `refs` as true.",
      f"Before you write the field table of a family in {R}, check each field against those rules. Compare each name with "
      "the columns of the family in `reference/rules.json`, under `columns`.",
      ex("empty", [up(*[declare("risk", a, operator_confirm=True) for a in (
          {"owner": "ops"}, {"fields": [{"required": True}]}, {"fields": [{"name": "team", "kind": "text"}]},
          {"fields": [{"name": "team"}, {"name": "team"}]}, {"fields": [{"name": "title"}]},
          {"fields": [{"name": "team", "required": "yes"}]}, {"fields": [{"name": "team", "values": []}]},
          {"fields": [{"name": "team", "values": ["a"], "refs": True}]})])],
         after=[has("entity_types", {"type_id": "risk"}, custom_attributes=None), n("progress_entries", 0)],
         ok=False, error_has=["a family declares its fields", "must be an object with a text `name`",
                              "unknown key(s) ['kind']", "is declared twice", "takes the name of a column",
                              "`required` is true or false", "`values` is a non-empty list", "both `values` and `refs`"]))
entry("declaration-operator-word", S + "997:15", ["entity_types"],
      "A declaration, and the removal of one, needs the word of the operator. It constrains later writes of the family.",
      f"{WORD} Then change the record of the family in {R}.",
      ex("empty", [up(declare("risk", {"fields": [{"name": "team"}]}))],
         after=[has("entity_types", {"type_id": "risk"}, custom_attributes=None), n("progress_entries", 0)],
         ok=False, error_has=["only on the OPERATOR's word"]))
entry("declaration-update", S + "1003:21", ["entity_types"],
      "The engine replaces the whole declaration of the family, and it keeps the key `fields` only. It drops each other "
      "key of the object with no message. A null removes the declaration.",
      f"In the record of the family in {R}, write `(fields)` in the cell `custom_attributes`. Give the field table one row, "
      "`fields`, with the whole new list. To remove the declaration, leave the cell empty and remove the field table. Then "
      "rebuild the block `table` of the family table, because it has one column for each declared field.",
      ex("empty", [up(declare("test", {"fields": [{"name": "stage"}], "note": "extra"}, operator_confirm=True))],
         before=[has("entity_types", {"type_id": "test"}, custom_attributes=None)],
         after=[has("entity_types", {"type_id": "test"}, custom_attributes='{"fields": [{"name": "stage"}]}')],
         ok=True, result={"items": [{"declared": ["stage"], "write": "updated"}]}))
CLEARED = ("DECLARED: the test family's custom_attributes fields -> none (the declaration is cleared)"
           " on the operator's word. operator_confirm attested")
SET = ("DECLARED: the test family's custom_attributes fields -> stage, team"
       ' [{"name": "stage"}, {"name": "team"}] on the operator\'s word. operator_confirm attested')
entry("declaration-journal", S + "1007:12", ["entity_types", "progress_entries"],
      "Each accepted declaration appends one journal row, also when it removes the declaration or changes nothing. The row "
      "holds the names of the fields and the JSON text of the list, cut at 2,000 characters.",
      f"After you change a declaration in {R}, create {PE}. Write `note` in `event_type` and `system:declaration` in "
      "`actor`. Write this text in `entry`, with your values: `DECLARED: the <family> family's custom_attributes fields -> "
      "<name>, <name> <the JSON list> on the operator's word. operator_confirm attested`. For a removal, write "
      "`none (the declaration is cleared)` in place of the names and the list." + BUILT,
      ex("empty", [up(declare("test", {"fields": [{"name": "stage"}, {"name": "team"}]}, operator_confirm=True)),
                   up(declare("test", None, operator_confirm=True))],
         before=[n("progress_entries", 1), n("progress_entries", 1, entry=SET)],
         after=[n("progress_entries", 2), n("entity_types", 1, type_id="test", custom_attributes=None),
                has("progress_entries", {"entry": CLEARED}, id="PE-<n>", event_type="note", subject_id=None,
                    actor="system:declaration", occurred_at="<time>")],
         ok=True, result={"items": [{"declaration_audit": "PE-<n>"}]}))
exclude("declaration-database-failure", S + "1018:15",
        "The site passes on a failure of the database after each check passed. It states no rule. A measured case is a "
        "field name that has no UTF-8 form.")

# --------------------------------------------------------------- progress_update
entry("journal-empty-batch", S + "4625:15", J,
      "`progress_update` and `audit_record` refuse a call with no item.",
      no_place="This is the shape of a tool call. In the folder, a write with no row is no write.",
      example=ex("empty", [journal()], after=[n("progress_entries", 0)], ok=False, error_has=["non-empty array"]))
entry("journal-all-or-nothing", S + "4632:19", J,
      "One bad item refuses the whole batch of journal rows or verdicts. The engine checks each item before it writes the "
      "first one.",
      "Make the full list of new rows first, and check each one. When one row breaks a rule, create no file. Correct the "
      "row, and then create all of the files.",
      ex("empty", [journal({"entry": "A good row."}, {"entry": None})], after=[n("progress_entries", 0)],
         ok=False, error_has=["entries[1]", "Batch NOT applied"]))
entry("journal-append", S + "4640:16", ["progress_entries"],
      "`progress_update` appends one row for each item. An absent `event_type` becomes `note`. The other absent columns stay "
      "null. `progress_update` never changes a row that exists: a correction is a new row that names the old one in "
      "`corrects`. Only a binding can write `last_referenced` on an old row.",
      f"Create {PE} with each column of the table. Write `note` in `event_type` when no other type fits. Leave each cell "
      "with no value empty. Never remove an old file of this folder, and change only its `last_referenced`, for a binding. To correct one, create a new row with "
      "`correction` in `event_type` and a link to the old row in `corrects`. For a `handoff`, rebuild `start-here` in "
      "`index.md`." + BUILT,
      ex("full", [journal({"entry": "The intake waits.", "subject_id": "SL-001"})],
         before=[n("progress_entries", 0, entry="The intake waits.")],
         after=[has("progress_entries", {"entry": "The intake waits."}, id="PE-<n>", event_type="note",
                    subject_id="SL-001", actor=None, corrects=None, phase_id=None, slice_id=None, occurred_at="<time>",
                    custom_attributes=None, last_referenced=None)],
         ok=True, result={"ids": ["PE-<n>"]}))
entry("journal-values", S + "4653:15", ["progress_entries"],
      "The database refuses an `event_type` outside its set. It also refuses a `subject_id`, `corrects`, `phase_id` or "
      "`slice_id` that names no row. `corrects` names a journal row, `phase_id` a phase and `slice_id` a slice.",
      "Before you create the row, compare `event_type` with `event_types` in `reference/rules.json`. Make sure that the file "
      "of each link exists, in the folder that `references` gives for the column.",
      ex("full", [journal({"entry": "A good row."}, {"entry": "A bad row.", "event_type": "done"})],
         after=[n("progress_entries", 0, entry="A good row."), n("progress_entries", 0, entry="A bad row.")],
         ok=False, error_has=["entries[1]", "`event_type` 'done' is not one of", "Batch NOT applied"]))

# --------------------------------------------------------------- audit_record
exclude("audit-empty-batch", S + "4699:15", "The entry `journal-empty-batch` states this rule for the two journal tools.")
exclude("audit-item-check", S + "4702:19",
        "The entry `journal-all-or-nothing` states this rule for the two journal tools. The entries `journal-item-keys` and "
        "`journal-item-required` state what the check reads.")
entry("verdict-append", S + "4711:16", ["audit_verdicts"],
      "`audit_record` appends one verdict row for each item, and it never changes a verdict that exists. The verdict with the "
      "highest number is the current one of its criterion. The engine appends no journal row for a verdict. A later "
      "verdict that is not `Met` never moves the requirement back.",
      "Create `data/audit_verdicts/AV-<n>.md` with a link to the criterion in `ac_id`. Never change or remove an older "
      "verdict file. Add the line of the new verdict to the block `links` of the criterion. Write no journal row. Leave the "
      "`lifecycle_status` of the requirement as it is when the verdict is not `Met`." + BUILT,
      ex("trial", [audit({"ac_id": "AC-003", "verdict": "Met", "evidence": "It ran."}),
                   audit({"ac_id": "AC-003", "verdict": "Not-met", "evidence": "It broke.", "verified_by": "ci"})],
         before=[n("audit_verdicts", 1, ac_id="AC-003"),
                 has("requirements", {"id": "FR-002"}, lifecycle_status="Implemented"), n("progress_entries", 0)],
         after=[n("audit_verdicts", 2, ac_id="AC-003"),
                has("audit_verdicts", {"ac_id": "AC-003", "verdict": "Not-met"}, id="AV-<n>", evidence="It broke.",
                    verified_by="ci", verification_method=None, against_commit=None, iteration=1, recorded_at="<time>"),
                has("requirements", {"id": "FR-002"}, lifecycle_status="Implemented"), n("progress_entries", 0)],
         ok=True, result={"ids": ["AV-<n>"]}))
entry("verdict-values", S + "4723:15", ["audit_verdicts"],
      "The database refuses an `ac_id` that names no acceptance criterion. `verdict` is `Met`, `Partial`, `Not-met` or "
      "`Pending`. `verified_by` is `human`, `agent` or `ci`, or null. `verification_method` is `auto-test`, `manual` or "
      "`inspection`, or null.",
      "Before you create the verdict, make sure that the file of the criterion exists under `data/acceptance_criteria/`. "
      "Compare each value with `allowed_values` in `reference/rules.json`.",
      ex("trial", [audit({"ac_id": "AC-003", "verdict": "Met"}, {"ac_id": "AC-999", "verdict": "Met"})],
         after=[n("audit_verdicts", 0, ac_id="AC-003"), has("requirements", {"id": "FR-002"}, lifecycle_status="Approved")],
         ok=False, error_has=["verdicts[1]", "FOREIGN KEY constraint failed", "Batch NOT applied"]))

# --------------------------------------------------------------- work_bind
entry("bind-needs-an-entity", S + "4740:15", ["*"],
      "A binding of a commit or a pull request names one entity at least.",
      "Before you record a binding, make the list of the ids that the commit satisfies. With no id, record no binding.",
      ex("empty", [bind("abc123", [])], after=[n("progress_entries", 0)], ok=False, error_has=["non-empty array"]))
entry("bind-known-entities", S + "4751:23", ["*"],
      "Each id of a binding must name an entity. One unknown id refuses the whole binding, and the engine then writes no time.",
      "Before the first write, make sure that `data/<table>/<id>.md` exists for each id of the binding. When one file is "
      "missing, write nothing.",
      ex("full", [bind("abc123", ["FR-001", "FR-999"])],
         before=[has("requirements", {"id": "FR-001"}, last_referenced=None)],
         after=[has("requirements", {"id": "FR-001"}, last_referenced=None), n("progress_entries", 0, actor="system:work-bind")],
         ok=False, error_has=["unknown entity id 'FR-999'"]))
exclude("bind-unmapped-type", S + "4755:23",
        "The site fires for an id whose family has no table in the engine. Each family of the registry has one, so no call "
        "reaches the site.")
entry("bind-stamp", S + "4757:29", ["*"],
      "`work_bind` writes the time of the binding in `last_referenced` of each entity that it names. It changes no other "
      "column, and it never changes a status. It writes the time on an approved ADR or criterion too.",
      "For each id of the binding, write the time in the cell `last_referenced` of `data/<table>/<id>.md`. Use one time for "
      "all of them, and the same time in the journal row of the binding. Leave `lifecycle_status` as it is. Then rebuild "
      "the row of each entity in its family table.",
      ex("trial", [bind("abc123", ["FR-001", "AC-003"])],
         before=[has("requirements", {"id": "FR-001"}, last_referenced=None),
                 has("acceptance_criteria", {"id": "AC-003"}, last_referenced=None)],
         after=[has("requirements", {"id": "FR-001"}, last_referenced="<time>", lifecycle_status="Implemented"),
                has("acceptance_criteria", {"id": "AC-003"}, last_referenced="<time>", lifecycle_status="Approved")],
         ok=True, result={"bound": ["FR-001", "AC-003"]}))
entry("bind-journal", S + "4764:12", ["progress_entries"],
      "Each binding appends one journal row. The row keeps the commit or the pull request in `custom_attributes.ref`, and "
      "the ids in `custom_attributes.binds`. Without a note from the caller, the text is `<ref> satisfies <id>, <id>`.",
      f"After the times, create {PE}. Write `note` in `event_type` and `system:work-bind` in `actor`. Leave `subject_id` "
      "empty. Write your note in `entry`, or the text `<ref> satisfies <id>, <id>`. Write `(fields)` in "
      "`custom_attributes`, and a field table with the rows `ref` and `binds`, in that order. The value of `binds` is the "
      "JSON list of the ids." + BUILT,
      ex("full", [bind("abc123", ["FR-001", "DEC-001"])],
         before=[n("progress_entries", 0, actor="system:work-bind")],
         after=[has("progress_entries", {"actor": "system:work-bind"}, id="PE-<n>", event_type="note",
                    entry="abc123 satisfies FR-001, DEC-001", subject_id=None, occurred_at="<time>",
                    custom_attributes='{"ref": "abc123", "binds": ["FR-001", "DEC-001"]}')],
         ok=True, result={"progress_entry": "PE-<n>"}))
exclude("bind-database-failure", S + "4771:15",
        "The site passes on a failure of the database or of the JSON writer. It states no rule. A measured case is a `note` "
        "that is an object.")

# --------------------------------------------------------------- the named triggers
AC2 = {"type": "acceptance-criterion", "id": "AC-003", "title": "A draft names its sender", "requirement_id": "FR-002",
       "slice_id": "SL-002", "lifecycle_status": "Approved"}
entry("criterion-immutable", "trigger:trg_acceptance_criteria_immutable", ["acceptance_criteria"],
      "When a criterion is `Approved` or `Implemented`, no write changes its `title`, `statement`, `requirement_id` or "
      "`slice_id`. The other columns can change.",
      "Before you change `data/acceptance_criteria/<id>.md`, read its cell `lifecycle_status`. When it is `Approved` or "
      "`Implemented`, leave those four cells as they are. Create a new criterion with the new text. Then write a link to it "
      "in `superseded_by` of the old file, and `Superseded` in its `lifecycle_status`." + BUILT,
      ex("trial", [up(AC2)], before=[has("acceptance_criteria", {"id": "AC-003"}, title="A draft names its email")],
         after=[has("acceptance_criteria", {"id": "AC-003"}, title="A draft names its email")],
         ok=False, error_has=["approved acceptance criteria are immutable"]),
      page="guide/families/acceptance_criteria.md")
ADR = {"type": "adr", "id": "ADR-0001", "title": "Run the model on the premises", "lifecycle_status": "Approved"}
entry("adr-immutable", "trigger:trg_adrs_immutable", ["adrs"],
      "When an ADR is `Approved` or `Implemented`, no write changes its `title`, `context`, `decision`, `consequences` or "
      "`confirmation`. The other columns can change.",
      "Before you change `data/adrs/<id>.md`, read its cell `lifecycle_status`. When it is `Approved` or `Implemented`, "
      "leave those five cells and their value blocks as they are. Create a new ADR with the new text. Then write a link to "
      "it in `superseded_by` of the old file, and `Superseded` in its `lifecycle_status`." + BUILT,
      ex("full", [up(ADR), up({**ADR, "decision": "The model runs in a cloud."})],
         before=[has("adrs", {"id": "ADR-0001"}, lifecycle_status="Approved",
                     decision="The model runs on our own hardware.")],
         after=[has("adrs", {"id": "ADR-0001"}, lifecycle_status="Approved", decision="The model runs on our own hardware.")],
         ok=False, error_has=["approved ADRs are immutable"]), page="guide/families/adrs.md")
LL = {"type": "lesson", "id": "LL-001", "title": "Read the id before the title",
      "statement": "An id is exact and a title is not.", "kind": "improve"}
LLA = {**LL, "lifecycle_status": "Approved", "confirmed_by": "human:operator", "operator_confirm": True}
LLP = {**LLA, "lifecycle_status": "Promoted", "promoted_to": "SKL-001"}
entry("lesson-immutable", "trigger:trg_lessons_immutable", ["lessons"],
      "When a lesson is `Approved` or `Promoted`, no write changes its content, `recorded_at`, `confirmed_by` or "
      "`confirmed_at`. The content is `title`, `statement`, `context`, `recommendation`, `rationale`, `kind`, `category`, "
      "`impact_if_followed` and `impact_if_ignored`. When the lesson is `Promoted`, no write changes `promoted_to`.",
      "Before you change `data/lessons/<id>.md`, read its cell `lifecycle_status`. When it is `Approved` or `Promoted`, "
      "leave those twelve cells and their value blocks as they are. When it is `Promoted`, leave `promoted_to` too. For a "
      "new text, create a new lesson, and follow the rules for the end of an approved lesson.",
      ex("full", [up(LLA), up({**LLA, "category": "ids"})],
         before=[has("lessons", {"id": "LL-001"}, lifecycle_status="Approved", category=None)],
         after=[has("lessons", {"id": "LL-001"}, lifecycle_status="Approved", category=None)],
         ok=False, error_has=["approved/promoted lessons are immutable"]), page="guide/families/lessons.md")
entry("requirement-auto-advance", "trigger:trg_requirement_auto_advance",
      ["requirements", "acceptance_criteria", "audit_verdicts"],
      "A new verdict `Met` can move the requirement of its criterion from `Approved` to `Implemented`. The move happens "
      "when the latest verdict of each criterion of the requirement is `Met`. A criterion counts when its `retired_in` is "
      "null, whatever its status, and one with no verdict counts as `Pending`. The engine writes no journal row for the "
      "move, and it never moves the requirement back.",
      "After you write a verdict `Met`, open the requirement that the criterion names in `requirement_id`. Stop when its "
      "`lifecycle_status` is not `Approved`. Find each file of `data/acceptance_criteria/` that names the requirement and "
      "has an empty `retired_in`. For each one, take the verdicts whose `ac_id` names it, and read the one with the highest number. A criterion with no verdict is not `Met`. When every one is `Met`, "
      "write `Implemented` in `lifecycle_status` of `data/requirements/<id>.md`. Write no journal row. Do this check only "
      "after a verdict `Met`, and never write `Approved` back." + BUILT,
      ex("trial", [audit({"ac_id": "AC-003", "verdict": "Met", "evidence": "It ran."})],
         before=[has("requirements", {"id": "FR-002"}, lifecycle_status="Approved"),
                 n("audit_verdicts", 0, ac_id="AC-003"), n("progress_entries", 0)],
         after=[has("requirements", {"id": "FR-002"}, lifecycle_status="Implemented"),
                n("audit_verdicts", 1, ac_id="AC-003"), n("progress_entries", 0)], ok=True))
NO_RPT = "The export leaves out each standup report, so the folder has no row that this rule can judge."
for name, text in (
        ("draft_moves", "A draft standup report becomes `Approved` or leaves the store. It never becomes `Superseded`."),
        ("immutable", "After the draft, no write changes a standup report, except its `last_referenced` and the move from "
                      "`Approved` to `Superseded`."),
        ("keep", "The store refuses the removal of a recorded standup report in three cases. Another report names it as its base, or it corrects a report that still exists, or a later daily report exists."),
        ("successor", "A recorded standup report becomes `Superseded` only when another report names it in `supersedes`.")):
    entry("standup-" + name.replace("_", "-"), "trigger:trg_standup_reports_" + name, ["standup_reports"], text,
          no_place=NO_RPT)
entry("one-id-one-entity", "trigger:index", ["*"],
      "The engine keeps an index of the ids of all families, with the family of each id. A new entity adds its id, and one "
      "id names one entity in the whole package. A reference to any family must name an id of the index. The database refuses "
      "the removal of an entity that another row names, and no tool removes an entity of an exported family.",
      "Before you create `data/<table>/<id>.md`, make sure that no folder under `data/` has a file with that name. Compare "
      "the id with `id_patterns` in `reference/rules.json`. Before you write a link, make sure that its file exists. Never "
      "remove or rename an entity file: change its `lifecycle_status`." + BUILT,
      ex("full", [up({"type": "risk", "id": "RISK-777", "title": "The mail server stops"})],
         before=[n("entity_index", 0, id="RISK-777")],
         after=[has("entity_index", {"id": "RISK-777"}, entity_type="risk"), n("risks", 1, id="RISK-777")], ok=True))

# --------------------------------------------------------------- the columns that the engine fills
NUMBER = ("The number is one more than the highest number in the family. It has three digits at least. The engine compares "
          "the numbers, not the texts, and it never fills a gap.")
entry("verdict-id", "filled:audit_verdicts.id", ["audit_verdicts"],
      "`audit_record` gives each verdict its id, `AV-` and a number. " + NUMBER,
      "List the files of `data/audit_verdicts/`. Take the highest number after `AV-`, as a number, and add one. So "
      "`AV-1000` comes after `AV-999`. Write the id in the cell `id`, in the heading and in the file name.",
      ex("trial", [audit({"ac_id": "AC-003", "verdict": "Pending"})],
         before=[n("audit_verdicts", 2), n("audit_verdicts", 0, id="AV-003")],
         after=[n("audit_verdicts", 3), n("audit_verdicts", 1, id="AV-003")], ok=True, result={"ids": ["AV-<n>"]}))
entry("verdict-iteration", "filled:audit_verdicts.iteration", ["audit_verdicts"],
      "`audit_record` copies the `iteration` of the package header into each verdict. A later change of the header does not "
      "change the verdicts that exist.",
      "Read the cell `iteration` of `data/package.md`. Write the same number in the cell `iteration` of the new "
      "`data/audit_verdicts/AV-<n>.md`. Never change it in an older verdict.",
      ex("trial", [up(header(iteration=3)), audit({"ac_id": "AC-003", "verdict": "Pending"})],
         before=[n("audit_verdicts", 0, iteration=3), n("audit_verdicts", 2, iteration=1)],
         after=[has("audit_verdicts", {"ac_id": "AC-003"}, iteration=3), n("audit_verdicts", 2, iteration=1)], ok=True))
UTC = "in UTC, with the form `YYYY-MM-DDTHH:MM:SSZ`"
entry("verdict-time", "filled:audit_verdicts.recorded_at", ["audit_verdicts"],
      f"`audit_record` writes the time of the write in `recorded_at`, {UTC}. A caller of the tool cannot choose it.",
      f"Read the clock of the computer. Write that time in the cell `recorded_at` of the new verdict file, {UTC}. Never "
      "guess a time.",
      ex("trial", [audit({"ac_id": "AC-003", "verdict": "Pending"})], before=[n("audit_verdicts", 0, ac_id="AC-003")],
         after=[has("audit_verdicts", {"ac_id": "AC-003"}, recorded_at="<time>")], ok=True))
FB = {"type": "feedback", "id": "FB-001", "kind": "question", "title": "Can a label have two words?",
      "lifecycle_status": "Confirmed", "confirmed_by": "human:operator", "operator_confirm": True}
entry("feedback-confirmed-at", "filled:feedback.confirmed_at", ["feedback"],
      "When a feedback row enters `Confirmed` from `Proposed` or `Rejected`, or starts there, the engine writes the "
      "date of today in `confirmed_at`. It does so when the write gives no date, and it then replaces an older stored date. "
      "The form is `YYYY-MM-DD`, in UTC. A date that the write gives stays.",
      "When you write `Confirmed` in `lifecycle_status` of `data/feedback/<id>.md`, and the old status was `Proposed` or "
      "`Rejected`, also write `confirmed_at`. Write the date that the operator gave, or the date of today in UTC, with the "
      "form `YYYY-MM-DD`. Do not keep the date of an earlier confirmation." + BUILT,
      ex("full", [up(FB)], before=[has("feedback", {"id": "FB-001"}, lifecycle_status="Proposed", confirmed_at=None)],
         after=[has("feedback", {"id": "FB-001"}, lifecycle_status="Confirmed", confirmed_at="2026-12-24")], ok=True),
      page="guide/families/feedback.md")
NEW = [("package_close", {}), ("package_create", {"name": "fresh", "title": "A fresh package", "profile": "legacy"})]
for col, value, wrong, statement, step in (
        ("created_at", "<time>", "2020-01-01T00:00:00Z",
         f"`package_create` writes the time of the birth of the package in `created_at`, {UTC}. No later header write changes it.",
         "Never change the cell `created_at` of `data/package.md`."),
        ("name", "fresh", "other",
         "`package_create` writes the name of the package one time. No later header write changes it.",
         "Never change the cell `name` of `data/package.md`, also when you rename the folder of the export."),
        ("package_version", "4.0.0", "9.9.9",
         "`package_create` writes `4.0.0` in `package_version`. It is the version of the shape of the store, not of your "
         "project. No later header write changes it.",
         "Never change the cell `package_version` of `data/package.md`. Keep the version of your project in another place."),
        ("profile", "legacy", "enterprise",
         "`package_create` writes the profile that its caller chose. No later header write changes it.",
         "Never change the cell `profile` of `data/package.md`.")):
    entry("package-" + col.replace("_", "-"), "filled:packages." + col, ["packages"], statement, step,
          ex("empty", NEW + [up(header(**{col: wrong}))], before=[n("packages", 1), has("packages", {}, **{col: value})],
             after=[has("packages", {}, **{col: value})], ok=False, error_has=["frozen"]))
entry("journal-id", "filled:progress_entries.id", ["progress_entries"],
      "The engine gives each journal row that a tool appends its id, `PE-` and a number. " + NUMBER,
      "List the files of `data/progress_entries/`. Take the highest number after `PE-`, as a number, and add one. So "
      "`PE-1000` comes after `PE-999`. Write the id in the cell `id`, in the heading and in the file name.",
      ex("empty", [up({"type": "progress-entry", "id": "PE-999", "entry": "An old row."},
                      {"type": "progress-entry", "id": "PE-1200", "entry": "An old row."}), journal({"entry": "A new row."})],
         before=[n("progress_entries", 2), n("progress_entries", 0, id="PE-1201")],
         after=[n("progress_entries", 3), n("progress_entries", 1, id="PE-1201", entry="A new row.")], ok=True))
entry("journal-time", "filled:progress_entries.occurred_at", ["progress_entries"],
      f"The engine writes the time of the write in `occurred_at` of each row that a tool appends, {UTC}. It is not the time "
      "of the event that the text tells.",
      f"Read the clock of the computer. Write that time in the cell `occurred_at` of the new row, {UTC}. When the event was "
      "earlier, say so in `entry`.",
      ex("empty", [journal({"entry": "A new row."})], before=[n("progress_entries", 0)],
         after=[has("progress_entries", {}, entry="A new row.", occurred_at="<time>")], ok=True))
entry("last-referenced", "filled:*.last_referenced", ["*"],
      "Each family has the column `last_referenced`. The engine itself fills it only in `work_bind`. `entity_upsert` accepts "
      "a value from a caller, but it never asks for one. A later write that omits the column keeps the time.",
      "Leave the cell `last_referenced` empty in a new entity file. When you change another cell of the file, leave this one "
      "as it is. Write it only for a binding.",
      ex("full", [bind("abc123", ["RISK-001"]), up({"type": "risk", "id": "RISK-001", "title": "Personal data gets out"})],
         before=[has("risks", {"id": "RISK-001"}, title="Personal data leaks", last_referenced="<time>")],
         after=[has("risks", {"id": "RISK-001"}, title="Personal data gets out", last_referenced="<time>")], ok=True))

# --------------------------------------------------------------- the events that only the engine writes
NOT_CALLER = " `progress_update` refuses this event type from a caller."
entry("event-forced-override", "event:forced-override", ["slices", "phases", "progress_entries"],
      "A phase or a slice can become `Implemented` past failed blocking readiness rules only with `force`. The engine then "
      "appends one row `forced-override` that names each failed rule. It also appends the row when a forced write creates "
      "the phase or the slice as `Implemented`. `package_unlock` uses the same event type for a lock." + NOT_CALLER,
      "Run the readiness rules of `guide/readiness.md` first. When a blocking rule fails, stop. " + WORD + f" Then create {PE} "
      "beside the change of the status. Write `forced-override` in `event_type` and `system:transition-guard` in `actor`. "
      "Link `subject_id` to the phase or the slice. Start `entry` with `FORCED transition: <id> -> Implemented past "
      "blocking readiness failures`. Then put the list of the failed rules in parentheses, and end with "
      "`— operator-confirmed override`. Write each rule as `<rule> (<count of entities>)`, with a semicolon and a space between two rules. For a phase or a slice that starts as `Implemented`, the list is `born-Implemented (no readiness measured)`. When an existing one has no failed rule, write no such row. The folder has no lock." + BUILT,
      ex("trial", [up({"type": "slice", "id": "SL-002", "title": "Reply", "phase_id": "PH-1",
                       "lifecycle_status": "Implemented", "force": True})],
         before=[has("slices", {"id": "SL-002"}, lifecycle_status="Approved"), n("progress_entries", 0)],
         after=[has("slices", {"id": "SL-002"}, lifecycle_status="Implemented"),
                has("progress_entries", {}, id="PE-<n>", event_type="forced-override", subject_id="SL-002",
                    entry="FORCED transition: SL-002 -> Implemented past blocking readiness failures (acs-met (1))"
                          " — operator-confirmed override",
                    actor="system:transition-guard", occurred_at="<time>")],
         ok=True, result={"items": [{"forced": True, "forced_audit": "PE-<n>"}]}))
entry("event-integrity-verified", "event:integrity-verified", ["progress_entries"],
      "`package_verify` with `record` appends one row `integrity-verified`, and only after the stored files pass its "
      "round trip. The row holds a digest of the files of the store." + NOT_CALLER,
      f"Never create {PE} with `integrity-verified` in `event_type`. The folder does not hold the files that this check "
      "reads. Keep each row of this type that the export holds. For a check of your own, write a row with `note`.",
      ex("full", [("package_verify", {"record": True})], before=[n("progress_entries", 0, event_type="integrity-verified")],
         after=[has("progress_entries", {"event_type": "integrity-verified"}, id="PE-<n>", subject_id=None,
                    actor="system:package-verify", occurred_at="<time>")],
         ok=True, result={"verified": True, "recorded": "PE-<n>"}))
LTXT = "LESSON CONFIRMED: LL-001 (confirmed_by human:operator) — operator_confirm attested"
entry("event-lesson-confirmed", "event:lesson-confirmed", ["lessons", "progress_entries"],
      "When a lesson becomes `Approved` on the word of the operator, the engine appends one row `lesson-confirmed`. It fills "
      "`confirmed_by` and `confirmed_at` of the lesson from the write only, and a missing date stays null." + NOT_CALLER,
      WORD + " In the write that makes `data/lessons/<id>.md` `Approved`, also write `confirmed_by`, and `confirmed_at` when "
      f"you know it. No later write can add them. Then create {PE}. Write `lesson-confirmed` in `event_type` and "
      "`system:lesson-guard` in `actor`. Link `subject_id` to the lesson. Write this text in `entry`: "
      "`LESSON CONFIRMED: <id> (confirmed_by <name>) — operator_confirm attested`." + BUILT,
      ex("full", [up(LLA)],
         before=[has("lessons", {"id": "LL-001"}, lifecycle_status="Proposed"),
                 n("progress_entries", 0, event_type="lesson-confirmed")],
         after=[has("lessons", {"id": "LL-001"}, lifecycle_status="Approved", confirmed_at=None),
                has("progress_entries", {"event_type": "lesson-confirmed"}, id="PE-<n>", entry=LTXT, subject_id="LL-001",
                    actor="system:lesson-guard", occurred_at="<time>")],
         ok=True, result={"items": [{"lesson_audit": "PE-<n>"}]}))
entry("event-lesson-promoted", "event:lesson-promoted", ["lessons", "skills", "progress_entries"],
      "When an approved lesson becomes `Promoted` on the word of the operator, the engine appends one row "
      "`lesson-promoted`. The row names the skill of `promoted_to`." + NOT_CALLER,
      WORD + " Make sure that the skill of `promoted_to` has a file under `data/skills/`. After you change "
      f"`data/lessons/<id>.md`, create {PE}. Write `lesson-promoted` in `event_type` and `system:lesson-guard` in `actor`. "
      "Link `subject_id` to the lesson. Write this text in `entry`: "
      "`LESSON PROMOTED: <id> (promoted_to <skill id>) — operator_confirm attested`." + BUILT,
      ex("full", [up(LLA), up(LLP)],
         before=[has("lessons", {"id": "LL-001"}, lifecycle_status="Approved", promoted_to=None),
                 n("progress_entries", 0, event_type="lesson-promoted")],
         after=[has("lessons", {"id": "LL-001"}, lifecycle_status="Promoted", promoted_to="SKL-001"),
                has("progress_entries", {"event_type": "lesson-promoted"}, id="PE-<n>",
                    entry="LESSON PROMOTED: LL-001 (promoted_to SKL-001) — operator_confirm attested",
                    subject_id="LL-001", actor="system:lesson-guard", occurred_at="<time>")],
         ok=True, result={"items": [{"lesson_audit": "PE-<n>"}]}))

assert len({e["id"] for e in entries + exclusions}) == len(entries) + len(exclusions)
OUT.write_bytes((json.dumps({"entries": entries, "exclusions": exclusions}, ensure_ascii=False, indent=2) + "\n")
                .encode("utf-8"))
texts = [e[k] for e in entries for k in ("statement", "builder_step", "no_place_here") if k in e]
PROSE.write_bytes(("\n\n".join(texts + [x["reason"] for x in exclusions]) + "\n").encode("utf-8"))
print(len(entries), "entries", len(exclusions), "exclusions", sum("example" in e for e in entries), "examples")
