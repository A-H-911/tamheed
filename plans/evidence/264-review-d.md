# Plan 264, T12 part D: factual review of the write-guard census

Reviewed: `tamheed_md/census/write_guards_upsert.json` (88 entries, 12 exclusions) and
`tamheed_md/census/write_guards_other.json` (50 entries, 7 exclusions), against the engine code on
branch `feat/md-export`. Line numbers with no file name are in
`plugins/tamheed/server/tamheed_server.py`.

## Summary

| Measure | Count |
|---|---|
| WRONG | 10 |
| UNSUPPORTED | 0 (each doubtful claim was settled by a run) |
| MISSING | 4 |
| Entries read against the code | 138 of 138 |
| Exclusions read against the code | 19 of 19 (1 has a false reason) |
| Triggers tied to an entry | 88 of 88 (80 index triggers by `one-id-one-entity`, 8 named ones by 8 entries) |
| Examples replayed | 113 run, 113 passed. 25 entries have no example |

I found no entry that tells a builder to destroy a record. The refusals of the operator's word, the
frozen cells and the auto-advance rule agree with the code.

The three worst items:

1. **W1** Three steps tell the builder to retire a wrong record by its status. Eight families have no
   status column, so the step cannot be done there.
2. **W2** A builder who edits one custom field is told to check the fields that they write. The engine
   checks the whole value, so an old bad field beside it makes the engine refuse the write.
3. **M1** The engine does guard the write of a waiver: it refuses an empty `rule`, `justification` or
   `approver`. No entry says so, and the recorded gap says that there is no such guard.

## WRONG

Ranked by the harm to a builder with no engine.

| # | Entry | The claim | Deciding source | What the engine does | How I know |
|---|---|---|---|---|---|
| W1 | `retire-one-edge`, `id-never-changes`, `one-id-one-entity` (builder steps) | Never remove an entity file: change its `lifecycle_status` in place of that. For a wrong id: change the status of the old record. | the tables of `plugins/tamheed/db/schema.sql`; 2719 | Eight exported entity families have no `lifecycle_status`. Six have no route at all to retire a row: `milestones`, `execution_gates`, `conventions`, `waivers`, `diagrams`, `glossary_terms` (a waiver can at least get a date in `expires`). For `progress_entries` and `audit_verdicts` the route is a new row. The steps should name them and say what to do. | Run: a write of `lifecycle_status` to one row of each of the six was refused as an unknown column. |
| W2 | `family-declared-fields` (builder step), with `field-change-keeps-the-rest` | Check each declared field that you write. Leave each other row as it is. | 2755-2773, 1023-1034 | A write that sets `custom_attributes`, a merge too, is judged on the whole resulting value. A declared field that was already bad, and that the caller did not touch, refuses the write. The statement of the entry is right. The step is narrower. | Run: stored `area: q`, declared `area` with `values: ["a"]`, then merged another key `k`. Refused, and the error names `area`. A write of the title only passed. |
| W3 | `header-verdict-journal` (builder step) | The text is `go_no_go -> '<new>' (was '<old>')`. Only a null old value is written `None`. | 891-892 (`!r`) | The values are Python `repr` texts. A value with an apostrophe and no double quote gets double quotes: `"Don't go"`. A newline is written `\n`. A null new value is also `None` with no quotes. | Run: set `Go`, `Don't go`, a text with a newline, and null, and read the journal row each time. |
| W4 | `json-finite-numbers` (builder step) | Write a number with digits only. | 2310-2311 | Only `NaN`, `Infinity` and `-Infinity` are refused. `-1.5` is legal and is stored. A builder who follows the step cannot write a negative or a decimal number. | Run: `{"n": -1.5}` on a family with a declaration was stored. |
| W5 | `row-insert-or-update` (statement) | For each other family: the write fills no time, an omitted cell of a stored row keeps its value, and a column sent as null becomes empty. | 2953-2954, 2969-2970; the `NOT NULL` columns with a default | (a) False for `feedback`: the same write fills `confirmed_at`, and it sets `lifecycle_status` to `Confirmed` when a `local-tool` arrives on the operator's word, also over a status that the caller sent. The entries `feedback-journal` and `feedback-confirmed-at` say it correctly, so the pages disagree. (b) A null on a `NOT NULL` column is refused, also when the column has a default. `store-constraints` says that part correctly. | Run: a `Rejected` row that became a `local-tool`, sent with `Rejected`, was stored `Confirmed` with a date. A null `sort_order` and a null requirement status were refused. |
| W6 | `declaration-journal`, `declaration-update` (builder steps) | Write the names and the JSON list. For a removal, write `none (the declaration is cleared)`. A null removes the declaration. | 995-1013 | The case of an empty list is absent and differs from the two that are there. `{"fields": []}` is accepted and stored as `{"fields": []}`, not as null, and the journal text is the "cleared" one, with no list. | Run: sent the empty list, read the stored cell and the journal row. |
| W7 | `family-declared-fields` (statement) | When a write sets `custom_attributes`, the value must be an object. | 1029-1030 | A null also passes, on a family that declares fields. So a builder can clear the cell. | Run. |
| W8 | `last-referenced` (statement) | Each family has the column `last_referenced`. | `schema.sql`, `omissions` and `trace_edges`; 4756 | `omissions` and `trace_edges` do not have it. Neither do `packages` and `entity_types`. `work_bind` tests for the column. The use-case entry `tool-work_bind` says it correctly. | Run: `PRAGMA table_info` of each table. |
| W9 | `journal-item-required` (statement) | A missing key or a null refuses the batch, and the empty text passes. | 392-394; the CHECK and the foreign key of `audit_verdicts` | True for `entry` only. An empty `verdict` is refused by the CHECK, and an empty `ac_id` by the foreign key. The builder step asks for values, so the harm is small. | Run for the three. |
| W10 | Exclusion `declaration-no-custom-attributes` | Each family of the registry has the column, so no call reaches the site. | 975-978 | A registry row whose type this engine does not map reaches the site, because `ENTITY_TABLES.get` gives nothing for it. `package_open` accepts such a store. This needs a file edited outside the engine, so the harm is close to none. | Run: added the row `zz-own` to `entity_types.jsonl`, opened the package (accepted), sent a declaration for it. Refused at that site. |

## UNSUPPORTED

None. Each claim that looked wider than its source could be tested on the engine. It was then confirmed,
or it is in the list above.

## MISSING

| # | Where | Condition and effect, in the words of an entry | What the census has now | How I know |
|---|---|---|---|---|
| M1 | `plugins/tamheed/db/schema.sql:573`, `:575`, `:576` | **Waivers have a write guard.** The engine refuses a waiver whose `rule`, `justification` or `approver` is empty text. The three cells also cannot be null. It does NOT check that `rule` names a real rule, that `approver` is a person, or that the operator agreed: one space, an unknown rule and `agent:me` all pass. | No entry of the five files names `approver` or `justification`. `store-constraints` points to the CHECK lines in general. `builders.md` says that the guide has no rule that shows what the engine refuses here. The recorded gap needs a correction. | Run: each empty cell was refused. A blank approver, an unknown rule and an agent as approver were accepted. |
| M2 | `schema.sql:100-102`, and the lines `CHECK (disposition IS NULL ...)` and `CHECK (source_span IS NULL ...)` of the other tables; `plugins/tamheed/db/migrations/005_feedback.sql:43` | **Conditions between two cells.** (a) A requirement of kind `functional` has an `FR-` id, and one of kind `non-functional` an `NFR-` id. No other kind is accepted. (b) In 20 tables, a `disposition` needs a `disposition_reason_ref`. (c) In 21 tables, a `source_span` needs a `source_kind`. (d) Feedback of the kind `local-tool` needs a `tool_path`. The engine refuses the row in each case. | `store-constraints` sends the reader to the CHECK lines of `reference/schema.sql`, so the rule can be found. No entry says any of the four in words. `rules.json` does not hold them: it does not even list the two values of the requirement `kind`. | Run: each of the four was refused. Counted the tables by a script. Read `allowed_values` of `requirements`. |
| M3 | `schema.sql:95` | **Requirement source.** The engine refuses a requirement whose `source_span` is empty text, at the write. One space passes the write, and then the gate G-REQ-SRC fails. | `gate-g-req-src` states the gate and not the refusal at the write. The equal rule for the `reason` of an omission is stated in `gate-g-set`. | Run: the empty text was refused, one space was accepted. |
| M4 | 6946, 6979 | **Two refusals of the standup tool with `error` and no `ok`.** A start that names no legal window is refused, and so is a correction of a report that is not `Approved`. | No entry and no exclusion has these two places. The other internal checks of that tool are entries with no place in the guide. No harm to a builder: the export leaves the family out. It shows that the known blind spot of the counting tool is real. | Read. |

### The other two recorded gaps

- **A guard on the value of `retired_in`: none found.** I searched `tamheed_server.py`, `store.py` and
  `schema.sql` for the column. Each use only reads `IS NULL`, and no CHECK names it. Run: a slice with
  `introduced_in` 5 accepted `-3`, the text `abc` and `0`.
- **A guard on a stale omission record: none found.** I searched the same files for `omission`, and read
  the end of `gate_run`. Run: an omission for `requirement` was accepted in a store that has requirements.

### A gap that is no refusal and no write

`close-needs-readiness` lists what does not stop a close, and it does not name the execution gates. The
report lists the gates that a person must decide (4547-4551). The package scope lists only gates with an
empty `applies_to`, and a phase or a slice lists only gates that name exactly it (4456, 4508, 4543). So a
gate on a slice is not in the report of its phase. No gate changes `ready`, and none stops the close. Run:
`SL-001` with a gate on `Hold` read `ready: true` and closed with no `force`. `tool-readiness_check` says
only that the report names such gates. `package-blocks-lifted` reads `outcome` for another purpose.

## What I checked and how

- **Every entry and exclusion** of the two files was read against its code site and the code around it:
  `entity_upsert` from top to bottom (2508-3371), the two materializers, the declaration and register
  guards, the header and registry writers, `progress_update`, `audit_record`, `work_bind`, `_next_id`,
  `_same_value`, `_commit`, and `PackageStore` with its load and flush in `store.py`.
- **The journal texts.** Each text that a step dictates was compared with the f-string of the engine:
  edge retirement, forced close, lesson confirm, promote, exit and supersession, feedback, skill, the
  declaration, the header verdict and the binding. Only W3 and W6 differ.
- **The triggers.** A script listed 88 triggers in a live store: 80 `_ai` and `_ad` triggers, and 8 named
  ones. Each of the 80 writes or removes a row of `entity_index`. The four that a builder meets
  (`trg_adrs_immutable`, `trg_acceptance_criteria_immutable`, `trg_lessons_immutable` in its form of
  migration 003, and `trg_requirement_auto_advance`) were compared cell by cell with their entries. The
  four standup triggers, one in its form of migration 012, were read. The frozen file `schema.sql` alone
  does not hold the triggers of the lessons and of the later families: the migrations add them.
- **Each SQL write of the server** was listed by a search on the text of the statement, and tied to an
  entry: the write tools here, and `package_create`, `package_verify`, `package_unlock`, `package_adopt`
  and `standup_report` in `use_cases.json`. I found no silent SQL write without an entry.
- **The known blind spots.** The reasons returned through a variable in `entity_upsert`
  (`_register_write_error`, `_declared_problems`, `_create_error`, and the lesson, feedback and
  `expect_unchanged` blocks) have entries. So do the values that Python fills before the SQL
  (`confirmed_at`, and the status of a `local-tool`).
- **Runs.** `census_tool.py run` on both files: 67 and 46 examples, no failure. More calls on copies of
  the `trial` fixture in a temporary folder, for the edges of the statements.

## What I did not check

- The truth of the readiness and gate entries (`readiness_a.json`, `readiness_b.json`) and of
  `use_cases.json`. I searched them for a missing rule only.
- `package_migrate`, the scanner of `package_adopt`, the slate tools and `export_html`.
- The refusals of `standup_report` one by one, except the two of M4. The export leaves that family out.
- In `handoff_emit`, I read the refusals up to the injection screen, and not the build of the note after it.
- `files-moved-under-writer` and `write-stopped-halfway` by reading only. I made no disk failure.
- An item of `entity_upsert` that is no object raises a Python error in place of a refusal. That is the
  shape of a tool call, so it is not in the lists.

## Sign-off

Checked against the files as they are after the correction: 95 entries and 12 exclusions in
`write_guards_upsert.json`, 50 entries and 7 exclusions in `write_guards_other.json`. The comparison base
is commit `8fad32c`.

| Item | Verdict | Entry now | What it says now | How I know |
|---|---|---|---|---|
| W1 | CLOSED | `one-id-one-entity`, `retire-one-edge`, `id-never-changes` | The two other steps send the reader to `one-id-one-entity`. It names the eight tables with no status, the route for the journal, the verdicts and the waivers, and the five tables with no route. | Run: the list of tables with no status, the lists of status values, and an expired waiver, which stopped working. |
| W2 | CLOSED | `family-declared-fields`, `field-change-keeps-the-rest` | Check the whole field table, and correct an old bad field in the same change. | Ran the case again: the merge of another key was refused for `area`. A write of the title passed. |
| W3 | CLOSED | `header-verdict-journal` | The two values are written as Python `repr` writes them, with each case of the quotation marks, and `None` for null, old or new. | Ran the four values again, and read the example with five values. |
| W4 | CLOSED | `json-finite-numbers` | A number is written as JSON writes it, such as `-1.5`. | Ran the case again. |
| W5 | CLOSED | `row-insert-or-update` | `feedback` is named as the exception for the time and the status. A null in a `NOT NULL` column is refused, also with a default. | Ran both cases again. |
| W6 | CLOSED | `declaration-update`, `declaration-journal` | The empty list has its own words: the stored value and the fixed text of the journal row. | Ran the case again. |
| W7 | CLOSED | `family-declared-fields` | The value must be null, or an object that obeys the declaration. | Ran the case again. |
| W8 | CLOSED | `last-referenced` | The edges, the omissions, the package record and the registry do not have the column. | Ran the table list again. |
| W9 | CLOSED | `journal-item-required` | The empty text passes this check only. The store keeps an empty `entry` and refuses the other two. | Ran the three cases again. |
| W10 | CLOSED | exclusion `declaration-no-custom-attributes` | The reason now names the registry row of an unknown type, and how it gets there. | Ran the case again. |
| M1 | CLOSED | `waiver-needs-three-texts` | The three cells refuse null and the empty text, and the entry says what the engine does not check. | Read `schema.sql:573-576`. Ran the cases again. |
| M2 | CLOSED | `requirement-kind-and-prefix`, `disposition-needs-reference`, `source-span-needs-kind`, `local-tool-needs-path` | Each of the four conditions has its own entry. `store-constraints` names them. | Ran the four again. A script compared the family lists with the columns: 20 and 21 tables, no difference. |
| M3 | CLOSED | `requirement-source-text` (and `omission-reason-text`) | The refusal at the write, and the space that passes it. | Run: a space was stored, and then G-REQ-SRC failed. For the omission, G-SET passed. |
| M4 | CLOSED | `tamheed_server-_standup_facts-refusal-1`, `tamheed_server-_standup_correction-refusal-1` | The two places have an entry with no place in the guide. | Read both entries and lines 6946 and 6979. |
| The gap outside the lists | CLOSED | `close-needs-readiness` | An execution gate never stops the close, whatever its `outcome` is. The report of a scope lists only the gates that name it. | Ran the case again: `SL-001` with a gate on `Hold` closed with no `force`. |

**The `retired_in` text of `one-id-one-entity`.** Each of the seven places is right. I wrote a `Superseded`
criterion, a `Superseded` requirement with `mvp` 1 and an open slice, first with an empty cell and then with
a value, and read the reports.

| Place | Line | Empty cell | With a value |
|---|---|---|---|
| `acs-met`, package | 4040 | counted | left out |
| `acs-met`, phase | 4462 | counted | left out |
| `acs-met`, slice | 4513 | counted | left out |
| `G-PROGRESS` | view `g_progress_failures` | counted | left out |
| `requirements-wired` | 3718 | counted | left out |
| `G-TRACE` | view `g_trace_failures` | counted | left out |
| `slices-closed` | 4471 | counted while the status is open | left out |

No rule reads the cell of a phase: no query of the server or view of the schema does. The advisory
`acs-slice-bound` (4181) and the trigger of the auto-advance read the cell of a criterion too. The entry does
not claim a full list, and `requirement-auto-advance` states the second one, so this is no fault.

**New and changed entries.** I read all 23 of them in the two files (7 new, 16 changed), the one changed
exclusion, and the two new standup entries of `use_cases.json`. I found none that is wrong. The three steps
from the second review are right too. The text defaults of `rules.json` do have quotation marks, and each other
default is `0`, `1` or null. A stored `PE-3` did change what `prose-ids-resolve` reports: the rule did
not list `PE-9` of a text before it, and it lists it as a failure after it.

**The tool.** Last lines of the four runs:

- `count T2a`: 100 sites, "entries for a rule that this tool cannot see: 7", "the census file covers each site
  one time".
- `count T2b`: 57 sites, "entries for a rule that this tool cannot see: 0", "the census file covers each site
  one time".
- `run` on `write_guards_upsert.json`: "74 examples, 0 failed, 21 entries with no example".
- `run` on `write_guards_other.json`: "46 examples, 0 failed, 4 entries with no example".

Not checked in this round: the other new and changed entries of `use_cases.json`, the readiness files, and the
totals over all five files.

Signed off: all items closed
