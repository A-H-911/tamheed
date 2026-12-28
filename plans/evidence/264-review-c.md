# Plan 264, T12 part C: the factual review of `method.md`

Reviewed: `tamheed_md/guide_static/method.md` (485 lines, byte-equal to `t12/export/guide/method.md`).
"Page" means that file. "Guide" means the pages of `t12/export/guide/`. Paths with no folder are under
`plugins/tamheed/references/`. "Run" means a call of the engine's own tools on a scratch store.
The 14 differences of `264-method-sources.md` are not reported again.

## Summary

| List | Count |
|---|---|
| WRONG | 8 |
| UNSUPPORTED | 3 |
| MISSING | 9 |
| Not sure (outside the three lists) | 1 |

The three worst items:

1. **MISSING 1.** The scope change has no iteration step. No guide page says how to fill `iteration`,
   `introduced_in`, `retired_in` or the `void` disposition. The page's recipe for a superseded criterion
   leaves the old one counting: `acs-met` and `G-PROGRESS` then fail (run).
2. **WRONG 1.** The page freezes an `Approved` ADR or criterion. The engine freezes an `Implemented` one
   too. By the page alone, a builder edits a record that the engine refuses to change (run).
3. **MISSING 2.** No page says how to choose the families that are not Always. Stages 2 and 17 rest on that
   choice.

No family is invented, no named status or event type is outside its set, and no relation that the page
names with both ends is in the wrong direction.

## WRONG

| # | Page line | The claim | What decides it | What it really is | How I know |
|---|---|---|---|---|---|
| 1 | 361 | "This holds for an approved ADR ... and for an approved acceptance criterion" | `db/schema.sql`, `trg_adrs_immutable` and `trg_acceptance_criteria_immutable`: `OLD.lifecycle_status IN ('Approved','Implemented')` | Both freeze at `Implemented` too. The page claims fewer. `builders.md` "Change a status" and the two family pages are right, so the guide disagrees with itself. | Run: an edit of an `Implemented` ADR and of an `Implemented` criterion are both refused |
| 2 | 436 | Adopt rule 2: "Each record names its evidence. Set `source_kind` to `code`, and `source_span` ..." | `rules.json` `columns`; `server/adopt.py` `extract` | 17 of the 39 families have no `source_kind`. Two of them receive adopt records: `narrative_documents` and `document_sections`. The engine keeps the path of the readme in `custom_attributes` of the document (`{"adopt": {"path": ...}}`). The page repeats `adopt.md` rule 2 here: the source differs from the engine. | Run: a document with `source_kind` is refused, "unknown columns" |
| 3 | 461 | The readme goes "in narrative_documents" | `db/schema.sql`, `narrative_documents`; `server/adopt.py` `extract` | That family has no column for text. The engine writes one document (`doc_kind` `readme`) and one `document_sections` record for each heading. Item 8 of the sources file repaired this for stages 1, 10, 11 and 17, not here. The page repeats the table of `adopt.md` here: the source is short, not the page's reading. | Run of the real adoption: 1 document, 1 section |
| 4 | 434 | Adopt rule 1: an inferred record "enters as `Proposed`, or it becomes an assumption or an open question" | `db/schema.sql`, `deferred_work` CHECK; `server/adopt.py` `extract` | `deferred_work` has no `Proposed`: the engine writes `Open`. The readme document enters as `Draft`, and a section has no live status. The page's own table (line 465) sends `TODO` comments to `deferred_work`. The half "never `Approved` or `Implemented`" is right. `adopt.md` rule 1 says this only of requirements, constraints and decisions. | Run: `DW-` with `Proposed` is refused; the adoption gave `Open` and `Draft` |
| 5 | 293-295 | The engine moves the requirement "when the latest verdict of each of its active criteria is `Met`" | `db/schema.sql`, `trg_requirement_auto_advance`: `AFTER INSERT ON audit_verdicts WHEN NEW.verdict = 'Met'`, `ac.retired_in IS NULL` | The move happens only at the write of a new `Met`. It does not happen when the last unmet criterion is retired. "Active" means an empty `retired_in`, whatever the status, and the page does not say so. The page of the family is right. | Run: after the unmet criterion was retired, each counted criterion was `Met`, and the requirement stayed `Approved` |
| 6 | 32, 311 | "Only stage 21 writes it as part of its own work"; the journal line of stage 22 names only the `note` | `server/tamheed_server.py`, `_write_package_header` | A change of `go_no_go` at stage 22 writes a `transition` entry by `system:package-guard`. By hand the builder must write it (`operations.md`, `header-verdict-journal`). A retired edge at any stage writes a `correction` entry too. | Run: the write of `go_no_go` added `PE-001`, `transition`. The edge: read |
| 7 | 473, 477 | The step that "screens the prompts" is in the list of parts that need the engine | Guide `gates.md` `g-inject`: "A builder with no engine runs the patterns on each text that their agent loads", with the five patterns; `quality-gates.md`: G-INJECT is "Critical at emission" | The screen can be done by hand, and the guide has it. Stage 20 (lines 263-272), where the prompts are written, does not point to it. A builder meets it only when they check all of `gates.md` at stages 19 and 22, and stage 19 comes before the prompts exist. | Read |
| 8 | 23 | "`builders.md` gives the recipes for agents, commands and skills of your own" | Guide `builders.md`, "The recipes" | It holds eight recipes, and all are for records (entity, value, reference, edge twice, verdict, journal, status). For an agent it has one part, the note at the start of a session. It has no recipe for a command or a skill. `workflows.md` makes the same promise. | Read, and a search of the page |

## UNSUPPORTED

The three contents are true. The cited place does not hold them, so a check of the citation fails.

| # | Page line | The claim | What the cited source holds | Where it is | How I know |
|---|---|---|---|---|---|
| 1 | 376-388 | The 11 families that are always present, and "Never write an empty record", from `artifact-catalog.md`, `Generation classes` | That heading only defines the word Always. It has no list, and no rule about an empty record. | The list: the class column under `Entity families`. The rule: `artifact-rules.md`, `Selection algorithm`, step 4 | Read. The 11 names equal the Always families of `rules.json` (run) |
| 2 | 359-363 | The steps of a supersession, from `governance.md`, `Versioning` | That heading says "never edit in place, supersede". It has no steps, no `superseded_by` and no "the old record stays". | `governance.md`, `Supersession & deprecation` | Read |
| 3 | 430, 459-469 | The table of sources and records, and the sentence on ids of the project's own, from `adopt.md`, `The four non-negotiable rules` and `The staged UX (mirrors migration)` | Neither heading holds the table or the sentence. | `adopt.md`, `Extraction sources` | Read |

## Not sure

Lines 106 and 130, the journal lines of stages 6 and 8. Stage 6 asks for a `note` on `G-CONFLICT`, and
stage 8 says "none". The author follows `workflow.md`, which names the gate on the Check line of stage 6
and is authoritative for a stage. But the gate reads "past scope lock" (`quality-gates.md`), and the
guide's own `gates.md` says "The gate applies after stage 8": before that, an open contradiction is legal.
So the note of stage 6 can hold an interim result only, and no line asks for one at stage 8. I do not call
the page wrong. A builder who reads both pages meets two answers. A line at stage 8 would settle it.

## MISSING

I searched all pages of the guide, except `coverage.md`, for the words of each item with no limit on the
hits, and read the hits outside the column tables and the examples. I did not read each page in full.

| # | Page line | What a builder needs | Source | What the guide has | How I know |
|---|---|---|---|---|---|
| 1 | 296-298, 361-363 | The iteration of a scope change. `iteration` of the `SC-` record is the current one plus 1. Raise `iteration` in the package record. New rows take that number in `introduced_in`, retired ones in `retired_in`. A cancelled criterion takes `disposition` `void` and `disposition_reason_ref`. | `modes.md`, "3. Agile scope change", steps 2 to 4; `state.md`, "Iteration refs" | Only the column tables. `builders.md` "Change a status", step 4, sees the trap of `retired_in` and then says that the guide "has no rule for the value". The method has that rule. | Run: an `SC-` with no `iteration` is refused (NOT NULL). After the page's supersession and a `Met` on the successor, `acs-met` failed on the old criterion at package and slice scope, `G-PROGRESS` failed, and the requirement did not move. With `retired_in` set, the rule and the gate passed |
| 2 | 59-61, 232 | How to choose the families. The trigger of each Conditional family, for example two or more technology options for a comparison, or an external party for a dependency. | `artifact-rules.md`, "Conditional (trigger → families)" and "Selection algorithm" | A family page says `Class: Conditional` and no trigger. Stage 17 says "each family that you chose", and no stage has a step that chooses. | Read, search |
| 3 | 184 | The name of the relation from an experiment, and from a proof of concept, to its hypothesis | `tamheed_server.py` `RELATION_RULES`; `workflow.md` stage 13 does not name it either | The page says "Add an edge" and names none. It names only the experiment, not the proof of concept. The answer can be derived from the relation table: `verifies` is the only typed one. | Run: `verifies` and `relates_to` are accepted from `EXP-`, `verifies` from `POC-`. `tests`, `derives_from` and `discharges` from `EXP-` are refused |
| 4 | 264-267 | The shape of a prompt body. The kickoff: orientation, one bounded task, a stop for approval, the invariants by id, the prerequisites. The phase prompt: the exit criteria of the phase before, the tasks with pass or fail, the exit gate, and `phase_id`. | `prompt-templates.md`, "Initial prompt — shape" and "Follow-up prompts — shape"; `handoff.md`, "Principles" | `gates.md` `g-handoff` asks three questions about a finished prompt. Nothing gives the shape. The engine accepts a phase prompt with no `phase_id`, so nothing else catches it (run). | Read, search, run |
| 5 | 53 | What each mode means: where `intake`, `plan`, `update`, `resume` and `stage:<id>` start and stop. The operator is asked to confirm a mode. | `modes.md`, the first table | `operations.md` lists the values of `mode` with no meaning. The list "What this page leaves out" (lines 473-482) does not name the modes, so it is not complete. | Read, search |
| 6 | 276-298 | The impact pass. A changed record can make its dependents wrong. Read the edges and the reference columns that point at it, show the set, and then change only those. | `modes.md`, "1. Diff-aware re-derivation", and step 5 of "3. Agile scope change" | Nothing. The search for "impact", "dependents" and "derive" finds no such step. | Read, search |
| 7 | 218 | The meaning of `Go`, `Hold`, `Redirect` and `Kill`, and the rule never to write "No-go" | `governance.md`, "Execution gate outcomes — four words (v6.5)" | The four words with no meaning. `workflows.md` `phase-close` gives a part of one: `Hold` for a no-go that will be put again. Nothing separates `Redirect` from `Kill`. | Read, search |
| 8 | 217-218 | A criterion binds by its columns `requirement_id` and `slice_id`. Never copy that link into an edge. | `traceability.md`, "Representation" | The family page lists the two columns, and `workflows.md` `slice-review` says to find a criterion by `slice_id`, "not by an edge". No page says that the copy is wrong. Right after "bind", the page lists the edges to add, so a builder can write both. | Read, search |
| 9 | 124, 471-482 | The sections of the narrative documents: charter, architecture, research plan, comparison | `plugins/tamheed/templates/*.template.md`, which `workflow.md` names at stages 8, 11 and 17 | Stages 8 and 11 give a part of the content in one sentence each. The list of what is left out does not name the templates. | Read, search |

## What I checked and how

### The stages

- **All 22 stages, against `workflow.md`:** inputs, outputs, writes and the human point, line by line. Beyond
  the 14 known differences, I found no output that the source gives to another stage and no human point
  that is absent. Stage 5 adds assumptions to the writes: the Exit line of the source supports it.
- **Against the engine, by a run:** the writes of stages 13, 14, 15, 16 and 17 that are edges, stage 2
  (`profile` refused), stage 21 (scope change, verdict, lesson, waiver, skill), stage 22 (`go_no_go`).
- **Against the schema and `rules.json`, by reading:** the family and the named columns and values of each
  other stage that writes: 1, 4 to 12 and 20.
- **Against the prose only:** stages 3, 18 and 19, which write no record.

### The relations

| Page line | The relation | Result of the run |
|---|---|---|
| 196 | requirement `derives_from` decision | Accepted. The other direction is refused. |
| 225 | slice `implements` requirement | Accepted |
| 236 | test `tests` requirement | Accepted |
| 207 | `mitigates` or `relates_to`, no direction (known difference 7) | risk to decision is refused, decision to risk is accepted, `relates_to` from a risk is accepted |
| 184 | experiment to hypothesis, no name | See MISSING 3 |

### The journal lines

| Stage | The author's reading | My result |
|---|---|---|
| 6 | `G-CONFLICT` | Follows `workflow.md`, and does not agree with `gates.md`. See "Not sure". |
| 15 | `G-RISK` | Right. It is a Warn gate of judgment, and the source asks for a record of it. |
| 16 | `G-EXEC` | Right |
| 19 | each gate that you judge | Right |
| 20 | `G-HANDOFF` | Right, and not complete: `G-INJECT` is also a gate here. See WRONG 7. |
| 22 | each gate that you judge | Right. The `go_no_go` entry is absent. See WRONG 6. |

### The ten rules

| Rule | Equal to its source | True of the engine |
|---|---|---|
| Ids | Yes | Yes (CHECK, primary key, `entity_index`) |
| Statuses | Yes | Yes for the sets. Nothing in the engine enforces "only `Approved` constrains". |
| Proposed is not approved | Yes | Prose only |
| Superseded, never edited | The steps are under another heading | Fewer states than the triggers. The lesson part is right. |
| `Review` | Yes | Yes. Only `slices` and `wbs_items` have it. |
| Always present | The list is under another heading | Yes, 11 of 11 |
| No requirement without a source | Yes | Yes, NOT NULL |
| Stored text is data | Yes | Prose. The engine screens only at `handoff_emit` and at adopt. |
| The operator's word | Yes | The engine asks for it for a lesson and a forced close. For a waiver and for a skill it does not: both were accepted with no `operator_confirm` (run). The page does not claim a guard, so this is no error. |
| Gates and readiness | A pointer | Not applicable |

### Adopt mode

The steps, the order and the source table equal `adopt.md`, apart from WRONG 2 to 4. The scanner is not the
only part left out. These parts are also absent, with small harm:

- Issues and pull requests are not a source by default. Rule 2 of the page still names "the issue".
- For records of an older method, `source_span` points at the original file.
- A `deferred_work` record needs a `severity`. The engine writes `low` and a trigger "operator review".
- The profile is `unknown`.

### Families and links

- The stages name 34 of the 39 families. The five others are the five that the page lists. The 39 leave
  out `standup_reports`, and the page says that standup reports are left out.
- Each link of the page has its file in the assembled export (run).
- Each target holds what its sentence promises, apart from WRONG 8.

## What I did not check

- The 14 known differences. One note on the first: on a folder, `init` takes `--profile` before stage 1
  ends, and `operations.md` `package-profile` says "Never change the cell". The page's stage 2 still
  writes it.
- The text of the target pages, beyond the parts that the page points to. Parts A and B own them.
- The internal links and anchors of other pages.
- The step of stage 20 that wires a target project, and the hook, by a run.
- `python tamheed_md init` and `validate`. I read their description only.
- `check.py`, by order. I opened no file of `plans/evidence/scripts-264/`.

The scratch program is `t12c/probe.py` in the session's scratchpad.

## Sign-off

Checked on the page of 669 lines, byte-equal to the page of the rebuilt export. "Line now" is a line of
that page. The runs are `t12c/probe.py` (again) and `t12c/probe2.py` (new).

### The 21 points of the review

| Item | Verdict | Line now | What the page says now | How I know |
|---|---|---|---|---|
| WRONG 1 | CLOSED | 500-505 | It freezes both statuses, and it names the exact cells of the two triggers. | Run: both edits refused. Read: the cells |
| WRONG 2 | CLOSED | 614-617 | `source_kind` only where the family has the cell, and the path of the readme in a custom field `adopt`. | Run: that document is accepted |
| WRONG 3 | CLOSED | 642 | One document, and one section for the text under each heading. | Run: accepted, and equal to the real adoption |
| WRONG 4 | CLOSED | 609-613 | `Proposed`, with the three exceptions of the engine. | Run: `Open` and `Draft` accepted, `Proposed` refused for `DW-` |
| WRONG 5 | CLOSED | 320-324 | Only a new `Met` moves the requirement, and each criterion with an empty `retired_in` counts. | Run: retirement left it `Approved`; a new `Met` moved it |
| WRONG 6 | CLOSED | 33-44, 386-387 | The `transition` for `go_no_go` and the `correction` for a retired edge are named, with links. | Run: the `go_no_go` entry. Read: the edge |
| WRONG 7 | CLOSED | 276, 281, 660-661 | Stage 20 sends the builder to `g-inject` and asks for its note. | Read |
| WRONG 8 | CLOSED | 23-24 | The sentence now names what `builders.md` holds. The same old promise stands on another page: see new fault 5. | Read, search |
| UNSUPPORTED 1 | CLOSED | 524-525 | It cites the two headings that hold the list and the rule. | Read |
| UNSUPPORTED 2 | CLOSED | 498 | It cites `Supersession & deprecation` too. | Read |
| UNSUPPORTED 3 | CLOSED | 604-605 | It cites `Extraction sources` too. | Read |
| MISSING 1 | CLOSED | 329-362, 507-513 | The iteration and the four cells, for criteria. What is still absent for other families is new fault 1. | Run: the recipe, below |
| MISSING 2 | CLOSED | 409-438 | The trigger table and the selection steps. The four families with no trigger are the right four. | Read, against `artifact-rules.md` and the classes of `rules.json` |
| MISSING 3 | CLOSED | 193-194 | `verifies`, from each experiment and each proof of concept. | Run: both accepted, the other typed relations that I tried refused |
| MISSING 4 | CLOSED | 286-299 | The shapes of the kickoff and of the phase prompt, and `phase_id`. | Read, against `prompt-templates.md` |
| MISSING 5 | CLOSED | 390-407 | Purpose, start and stop of each mode, equal to `modes.md`. | Read |
| MISSING 6 | CLOSED | 364-375 | The pass, with its order. One detail is new fault 4. | Read |
| MISSING 7 | CLOSED | 547-562 | The four meanings, and the rule on "No-go". | Read. Run: the four words accepted, "No-go" refused |
| MISSING 8 | CLOSED | 226-227, 539-545 | Bind by the two cells and add no edge. | Read |
| MISSING 9 | CLOSED | 440-452, 659 | The sections equal the headings of the four templates, and the list of what is left out names the templates. | Read |
| Not sure | CLOSED | 112-113, 138-139 | The `G-CONFLICT` note is at stage 8. It agrees with `gates/g-conflict.md`. | Read |

### The recipe of a scope change, run step by step

A fresh store with three approved criteria: one `Met`, one to cancel, one to replace.

- **Each write of steps 1 to 9 was accepted.** The early `scope_adds` that step 4 warns about was refused,
  as the page says. The late one was accepted. G-REL and G-IDS passed.
- **At the end of step 9, `acs-met` and `G-PROGRESS` failed.** They named only the successor, which had no
  verdict. They no longer named the cancelled criterion or the superseded one.
- **After a `Met` on the successor, both passed**, at the scopes package, phase and slice, and the
  requirement moved to `Implemented`.

### New faults

| # | Kind | Place | The fault | What decides it | How I know |
|---|---|---|---|---|---|
| 1 | MISSING | `method.md` 351-357 | "One that leaves the plan" takes `retired_in`. Ten of the 14 families that `scope_removes` accepts have no such cell, work items among them. The page says only that the cell does not exist there, and not what to write. A work item left as it is keeps its slice open. It needs a closed status, such as `Obsolete`. | `rules.json`, `relations` and `columns`; `readiness/slice-wbs-done.md` | Run: `retired_in` on a `WBS-` is refused, and `wbs-done` fails on it |
| 2 | WRONG, a contradiction between pages | `builders.md`, "Retire an entity", first row of the table; `builders.md`, "The steps of a scope change", step 5; `method.md` 357 | Three answers for a requirement, a slice or a phase that is retired. The table of "Retire an entity" gives the status only, and names the criterion as the one exception. The two scope-change recipes give the number only. `operations/one-id-one-entity.md` asks for both in the same change, and that is the safe answer. | `db/schema.sql`, `g_trace_failures` reads `retired_in`; the content gate reads the status | Run: an MVP requirement set to `Obsolete` with no number still fails `G-TRACE`. One with the number and the status `Approved` passes `G-TRACE`, but `G-COMPLETE` still grades its text |
| 3 | MISSING | `method.md` 348, 361-362; `builders.md`, "The steps of a scope change" | Step 8 says "Check gates.md". Once a verdict exists, a new criterion with no verdict makes `G-PROGRESS` fail there, though each step was right. No line says that this is expected until the first verdict of that criterion. | `db/schema.sql`, `g_progress_failures` | Run, above |
| 4 | WRONG, small harm | `method.md` 370 | The `links` block names "each edge and each reference cell" that points at a record. It leaves out four cells of the journal: `corrects`, `phase_id`, `slice_id` and `subject_id`. | `rules.json`, `references` with `in_links` false; `format.md`, "The `links` block" | Read by a program. A journal entry is not changed in this pass, so little is lost |
| 5 | WRONG | `workflows.md` 29 | "`builders.md` says how to build your own agents and commands on this folder". It has no recipe for a command, and for an agent only the note at the start. It is the old WRONG 8 on another page. | `builders.md`, its headings | Read, search |

The rest of the new text holds: each edge direction, status and gate word that it names is in its set, each
cited heading exists, and all 156 links of the page have their file and their anchor.

### The three pages on a scope change and on `retired_in`

- **A criterion:** `method.md`, `builders.md` and `workflows.md` agree on the order (edges, approval,
  changes, second read, `Merged`), and on the fact that the status does not take a criterion out of the
  count. `method.md` and `builders.md` agree on the cells and on the late `scope_adds`. `workflows.md`
  does not repeat those two and points to the other pages.
- **Other records:** they did not agree at this check. See new faults 1 and 2, and the last look below.
- The impact pass is in `method.md` only. That is a gap of `builders.md` and no contradiction.

Of the 21 points: 21 closed, 0 still open, 0 changed for the worse. New faults: 5.

### The last look at the five new faults

Read on the export that was rebuilt after the fixes. The run is `t12c/probe3.py`. It retires one record of
each of the 14 families by the table of the page, and lists each rule and gate that names the record before
and after.

| New fault | Verdict | Line now | One sentence | How I know |
|---|---|---|---|---|
| 1 | CLOSED | `method.md` 352-371 | The table covers the 14 families of `scope_removes`, and each write that it asks for is accepted. | Run: after the retirement no blocking rule and no gate names any of the 14. The work item left `wbs-done` |
| 2 | CLOSED | `method.md` 361, 373-375; `builders.md`, "Retire an entity", step 4, and "The steps of a scope change", step 5 | A requirement, a slice, a phase and a criterion take the closed status and the number, on these pages and on `operations/one-id-one-entity.md`. | Run: the status only fails `G-TRACE`, the number only fails `G-COMPLETE`, both together fail nothing |
| 3 | CLOSED | `method.md` 348-350; `builders.md`, "The steps of a scope change", step 5 | Both pages say that a new criterion counts at once, and they give the two checks separately. | Run: with no verdict both fail; after `Not-met` only `acs-met` fails; after `Met` both pass |
| 4 | CLOSED | `method.md` 383-386 | The `links` block names each reference cell outside the journal. | Read, against `in_links` of `rules.json` |
| 5 | CLOSED | `workflows.md` 29-30 | It now names what `builders.md` holds, and it promises no recipe for an agent or a command. | Read |

**One disagreement between pages is left, on the retirement of a risk.** It came with the fixes.

- `operations/one-id-one-entity.md` says: "In the same change, write `retired` in `risk_state`". It asks
  nobody.
- `method.md` 365 and `builders.md`, "Retire an entity", step 5, say that the operator chooses the state.
  `builders.md` names `retired`, `mitigated` and `accepted`.
- The engine passes `risks-discharged` with each of the three (run), so it does not decide the point. A
  builder who follows the entry page records a state that the operator did not give. The entry needs the
  words "ask the operator which of the three is true".

A remark, not counted: `method.md` 365 says that a risk blocks while the cell is `open`. A `materialized` one
blocks too, and a risk with a link in `discharged_by` does not (run). `builders.md` has this in full. An
`Obsolete` question past its `due_by`, with no answer, stays in the advisory `open-questions-overdue` (run).
Its own page says so.

On a scope change, `method.md`, `builders.md` and `workflows.md` do not contradict each other. The links of the
three pages (157, 383 and 182) all have their file and their anchor (run).

### The last item

| Item | Verdict | Place now | One sentence | How I know |
|---|---|---|---|---|
| The state of a retired risk | CLOSED | `tamheed_md/census/write_guards_other.json`, `one-id-one-entity`; `method.md` 365; `builders.md`, "Retire an entity", step 5 | The three agree: the operator says which of `retired`, `mitigated` and `accepted` is true, and a risk that is `open` or `materialized` with an empty `discharged_by` still blocks. | Read, in the source files. The engine's side is the earlier run of `probe3.py` |

The remark on `method.md` 365 is settled too. The assembled export in the scratchpad was built before this
last fix: its entry page still has the old sentence. The next build brings the new one.

Signed off: all items closed
