# Plan 264, T12 part A: factual review of `format.md` and `builders.md`

Reviewed: `tamheed_md/guide_static/format.md` and `tamheed_md/guide_static/builders.md`, at commit `8fad32c`.
The two pages of the assembled export are equal to the sources (compared by a script).

## Summary

| List | Count |
|---|---|
| WRONG | 12: 5 that a run contradicts (W1-W5), 5 recipe rows that say less than the rule that they name (W6-W10), 1 misleading example (W11), 1 wrong source of a rule (W12) |
| UNSUPPORTED | 0 |
| MISSING | 9 |

The three worst items for a builder:

1. **No page says that a file starts with a heading line** (M1). An entity file written by `format.md` alone is refused at line 1.
2. **"Copy each `default`" gives a value that the engine refuses** (W1). The defaults in `rules.json` are SQL text, so the cell becomes `'Draft'` with its quotation marks. The reader accepts the file without a word.
3. **The rules for "ends in an open code fence" and for a long string of a custom field are incomplete** (W2, W3). They send correct text to the wrong form. The reader refuses the file, or in one case it loses a character and reports nothing.

Two rules of the engine are absent from the census: which slices and feedback the hook reads as open (M2), and the execution gates of the readiness report (M3).

"Run" means that I wrote the case into a copy of the export and called `mdparse.parse`, or that I called the engine's tool on a store of `fixtures.full` or `fixtures.trial`. "Read" means that I read the code.

## WRONG

| # | Page, line | The claim | What decides it | What the code really does | How I know |
|---|---|---|---|---|---|
| W1 | `builders.md` 236-238 (also the step of `row-insert-or-update` in `operations.md`) | "Copy each `default`" | `reference/rules.json`, `columns.*.default`. `schema.sql` CHECK lines. | Each text default is an SQL literal with its quotation marks: `'Draft'`, `'Proposed'`, `'open'`, `'Pending'`, `'note'`, `'project'`. The copied cell holds seven characters. The reader accepts it. The engine refuses it: ``CHECK constraint failed ... `lifecycle_status` "'Draft'" is not one of``. The family pages say "The default is SQL text", and step 7 would catch the value, but step 6 orders the wrong one. Number defaults (`0`, `1`) are right. | Run, both sides |
| W2 | `format.md` 167-170, used by line 120 | A line "opens a fence when it starts with three or more backticks". A line closes it when it has "nothing after it". | `__init__.py` 123-139 (`ends_in_fence`). `FORMAT.md` 50-54. | Two conditions are absent. (a) After backticks, the rest of the opening line must hold no backtick. So a line that starts with the code span ```` ```run --all``` ```` opens nothing. (b) Spaces and tabs can follow a closing run. By the page, both texts "end in an open fence" and get `(fenced)`. The reader refuses both with the word `form`. It accepts both as `(long)`. | Run, both cases, both forms |
| W3 | `format.md` 218 | Custom field: "Another string: `(long)`, and a value block" | `codec.py` 57-65. `FORMAT.md` 274-275. | Only a string that is plain text takes `(long)`. A string that ends in an open fence, or that holds `<!-- tamheed:`, takes `(fenced)` with a `json` fence. The reader refuses the `(long)` form of both. A string with a newline and a carriage return is worse: the reader accepts `(long)` and removes the carriage return. The value changes and nothing reports it. | Run, three cases. The third gave a changed value. |
| W4 | `format.md` 217 with 225 | "Its JSON text has 120 characters at most": write the JSON text | `codec.py` 59-61. `FORMAT.md` 273, 281-282. | The limit applies to the cell, after each `\|` became `\u007c`. A JSON text of 117 characters with one bar gives a cell of 122. The reader refuses it inline and accepts it as `(long)`. | Run |
| W5 | `format.md` 182-183 and 223-224 | A JSON string "with the control character as an escape". "Keep letters outside ASCII as they are." | `codec.py` 105-111 (`_json_text`). `FORMAT.md` 277-281. | When the text holds U+0080 to U+009F, U+2028 or U+2029, the writer escapes **every** character outside ASCII. The reader refuses `"café\u0085x"` and accepts `"caf\u00e9\u0085x"`. The same holds for a field cell. The form of an escape is fixed too: four lower-case hexadecimal digits, and the short forms `\r`, `\b`, `\f`. The reader refuses `\u001F` and `\u000d`. No page says so. | Run, six cases |
| W6 | `builders.md` 424 | "A lesson to `Approved` or `Promoted`: ask the operator. Fill `confirmed_by` in the same change." | `tamheed_server.py` 2873-2907. `schema.sql` `trg_lessons_immutable`. | This is right for `Approved` only. For `Promoted`, `confirmed_by` and `confirmed_at` must stay as they are: the engine refuses a new value ("content drifted on ['confirmed_by']"). A promotion also needs a stored `Approved` status and a `promoted_to` that names a skill. The engine refuses `Proposed` to `Promoted`. The row names none of the three. The row also does not say that an approval is the last chance to write `confirmed_at`: a later write is refused. The page of the family has all of this. | Run, three refusals |
| W7 | `builders.md` 265-267, 279-280 | A change of `custom_attributes` in `data/registry.md` needs the word of the operator. Then rebuild "the row in the family table". | `tamheed_server.py` 1003-1014. Census `declaration-journal`. `FORMAT.md` 541. | The engine also writes one journal entry (`note`, `system:declaration`) for each declaration. The recipe does not name it, and "Change a status" does not list it. The rebuild of this change is the columns of the whole family table, and not one row. `operations.md` has the journal step, and `format.md` 343 has the columns. A builder who follows the recipe gets neither. | Run: the engine changed `registry.md`, the table of `risks`, and added a `PE-` file |
| W8 | `builders.md` 283-297 and 428 | "Change a reference" names no journal entry. The table has it for "a skill to another status" only. | `tamheed_server.py` 3003-3014, 3293-3304. Census `skill-journal`. | The first value in `superseded_by` or `upstreamed_to` of a skill also writes a journal entry, with no change of the status. The page of the family has it. | Run: one `PE-` file with the status unchanged |
| W9 | `builders.md` 427 | "Feedback into or out of `Confirmed`, `Reported` and `Resolved`: ask the operator" | `tamheed_server.py` 2955-2959. Census `feedback-needs-operator`. | From outside, the only way in is `Confirmed`. The engine refuses `Proposed` to `Reported` on the word of the operator too: "only after it was Confirmed". The row reads as if the word were enough. The page of the family has the rule. | Run |
| W10 | `builders.md` 343 and 364 (also the steps of `verdict-id` and `journal-id`) | The id is "the highest number after `AV-`, as a number, plus one" | `tamheed_server.py` 1388-1399 (`_next_id`, `width=3`) | The engine writes three digits at least. After `AV-002` it writes `AV-003`. The step says nothing about the width, so `AV-3` obeys it. The schema admits both, so nothing catches it. The rule `prose-ids-resolve` takes its smallest width from the stored ids, so one short id also changes what that rule reports. The statement of the two census entries says "three digits at least", and their steps do not. | Read, and one run (`AV-003`). The effect on `prose-ids-resolve` is read (`tamheed_server.py` 661-681). |
| W11 | `format.md` 316 with 322-328 | The example of a preview ends at "...the shared inbox within…" | `__init__.py` 97-103 | The example text has 57 characters. The four steps cut at 60 with no regard for words. A longer title in one line gives "...within tw" or "...within 5". The example is right only when the first line of the title ends there. A builder can take from it that the cut is at a word, and then each rebuilt cell differs. | Run of `preview` on three titles |
| W12 | `builders.md` 78-80 | "The hook withholds the text of a handoff that reads as an instruction", with the rule `hook-resume_hook._screened` | `resume_hook.py` 213-223 and 154-157 | The behaviour is real, and the named rule is not its source. `_screened` screens the line of a failure only. `build_lines` screens the handoff itself. The census entry has the same error. The harm is small: the advice to the builder is right. | Read |

## UNSUPPORTED

None. I found no rule on the two pages without a code line, a contract sentence or a census entry behind it. General advice (commit first, one writer at a time) has a `builder_step` behind it.

## MISSING

I searched all of `t12\export\guide` and `index.md` before each entry.

| # | The rule | Where it is | What a builder does without it | How I know |
|---|---|---|---|---|
| M1 | An entity file starts with the line `# <name>`, where the name is the file name without `.md` (so `# FR-9%2Fx`, and not the id). Each other file under `data/` has a fixed first line too. The heading must be line 1. | `FORMAT.md` 316, 386-391. `mdparse.py` 96-98, 253. | `format.md` 76-82 lists the parts of a record from the hidden line, and no example shows a heading. "Add an entity" does not name it either. The reader refuses the file: line 1, word `heading`. Only the steps of `verdict-id` and `journal-id` say "in the heading", and they do not say what the heading is. A builder who copies a stored file is safe. | Run |
| M2 | The hook reads a slice as open when its status is `Approved` or `Review`, ten at most. It reads feedback as open when its status is not `Resolved` or `Rejected` and its kind is not `local-tool`. | `tamheed_server.py` 1830-1837 (`_resume_block`). The census has no entry for it. | `builders.md` 75 says "This guide has no rule that says which status the hook reads as open", and then points to four closed statuses. A builder's start then lists `Draft`, `Proposed` and `Deferred` slices too, which the engine leaves out. The open feedback has no definition at all. | Read. Line numbers of the function: 1796-1888. |
| M3 | The readiness report of the engine also lists the declared execution gates of the scope under `human_required`, with the outcome of each. A gate counts for a phase or a slice when `applies_to` is exactly that id, and for the package when `applies_to` is empty. The list never changes `ready` and never stops a close. | `tamheed_server.py` 4547-4551. The census has no entry with this name or rule. | The row "a phase or a slice to `Implemented`" (`builders.md` 423) and the obligation at 455 name the readiness rules only. `workflows.md` 642 and 872 tell a person to read the gates at the close of a phase and of a release. No page says it for a slice, and none gives the rule that selects the gates. So a slice with an approval gate and no outcome is closed with nobody asked. | Run: a gate on `SL-001` is in the slice report and in neither other report |
| M4 | A number in a custom field has one written form, the one that Python's `json.dumps` gives. `1.50` is `1.5`, and `1e3` is `1000.0`. An escape that JSON permits and that `json.dumps` does not write (`\/`) is refused too. | `codec.py` 68-73. `FORMAT.md` 277, 297. | The page says that the type is part of the value, and nothing about the form. The reader refuses each of the three. | Run |
| M5 | A line that holds only spaces is not an empty line. | `FORMAT.md` 364. `mdparse.py` 100-104, 521. | An editor that indents an empty line makes the record unreadable: word `part`. | Run |
| M6 | The path of an entity file has 200 characters at most. Two names in one family must differ in more than letter case. | `FORMAT.md` 80-81. `mdrender.py` 75-85. | The reader does not refuse either, so the folder reads well, and no other export of the same rows is possible. A file system that ignores letter case, as Windows does by default, cannot hold the two files (not run). An id of 44 characters with 40 accented letters gives a path of 265. | Read. The length is from a run of `file_name`. |
| M7 | A `custom_attributes` object also stays plain text when it nests more than 64 levels, holds an integer of more than 1000 digits, or repeats a key. An empty object is `(fields)` with a field table that has no row. | `__init__.py` 228-245. `FORMAT.md` 241-250, 266-267. | `format.md` 232 gives one cause only, a key that is not simple text. The empty object needs a header row and a delimiter row. | Read. The empty object: run. |
| M8 | The exact order and choice of two kinds of built text. In the third group of `links`, the rows of one reference are in id order. In `register_entries`, the columns of the declared fields are those of the family first, then those of each register in id order, each name one time, and only a name that is simple text and no column of the table. | `FORMAT.md` 443-445, 490-502. `mdrender.py` 203-223. | Part 2 of the manual audit asks the builder to build each block again and compare the two texts. Without these rules, two right builders get two texts. | Read |
| M9 | The gate report also counts each active criterion whose latest verdict is graded and has no evidence (`audit_evidence`, "narrated"). | `tamheed_server.py` 3818-3841. | `builders.md` 549-552 says what to report beside the eight gates, and names two warnings. This third fact, which is never a failure, is on no page. Low harm. | Read |

## What I checked and how

- **Read fully:** the two pages, `FORMAT.md`, `__init__.py`, `mdparse.py`, `mdrender.py`, `codec.py`, `resume_hook.py`, `hooks.json`, and the first migration `schema.sql`.
- **Census:** the 125 entries that the two pages name, each one read in full and compared with the step that names it.
- **Engine, read against those entries:** `entity_upsert` (2508-3370), the header and declaration writes (829-1018), the substitute, the register guards, `progress_update`, `audit_record`, `work_bind`, `_next_id`, `_resume_block`, `_relation_rule_error`, `gate_run`, the content gate, the lesson trigger, the auto-advance trigger, and the rules of the readiness report that the pages name, in the three scopes.
- **"Recording obligations":** compared row by row with `tamheed_server.py` 5692-5735. The engine has 12 rows. The page has 13, because it splits the row of the feedback and the script in two. Each row of the engine is there, and I found none whose meaning changed. The two added facts (`severity` of deferred work, `Draft` as the start of a question) are right by the schema.
- **Claims that held under test:** the order of the parts, `(left out)`, the four examples of blocks and fields on `format.md`, the eight gates and their order, the two gate warnings, the frozen cells of the three families, the meaning of `applies_to`, the order of the hook's lines, the version rules, the twelve keys of `rules.json`, and the order of the columns in `schema.sql` against `columns`.
- **Runs of the reader:** 38 copies of the export, one case each. One of them is a control that must pass, and it passed.
- **Runs of the engine:** 21 writes on fresh stores. For each accepted write I exported before and after, and compared the list of changed files and blocks with the rebuild list of the recipe. The lists agree for a new entity, a verdict with the auto-advance, a handoff, a binding, a retired edge, an approved lesson and a new register. They differ for W7 and W8.
- **Links:** each link and anchor of `builders.md` and of the prose of `format.md` has its target in the assembled export.
- **Ids:** each id that `builders.md` names is a census id. The 15 ids with no heading on another page are the version rules and the hook rules, which line 8-9 says are on that page.

## What I did not check

- No recipe was followed by hand from its first step to its last and then compared by `mdparse.built` or `validate`. My changes by hand were files of one record. I checked the rebuild lists from the side of the engine only: an export before and after.
- The census entries that the two pages do not name (635 of 760), and the other pages of the export, except as a target of a search.
- The behaviour of Obsidian, and each claim of `format.md` about what a viewer shows.
- `index.md` built blocks after a write: `export_data` without the page builder does not write them. I read those rules only.
- The recipes for a criterion or ADR that is superseded, and for a scope change, as a full sequence by hand. I checked their steps against the code.
- The engine's rules for a waiver, a value of `retired_in` and a stale omission: the authors recorded these limits already.

## Sign-off

Checked on 2026-12-24 against the working tree and the rebuilt export (one page for each rule). The two pages of the export are equal to the sources.

"Run" here means two runs. I ran my own cases again: the reader still accepts and refuses the same forms, so the code did not move. I then ran the owner's script `t12a-fix/prove.py`, which I read first. It writes files by the words of the page and reads them with the tool, and all of its checks pass.

| # | Verdict | Line now | What it says now | How I know |
|---|---|---|---|---|
| W1 | CLOSED | `builders.md` 245-252, census `row-insert-or-update` | A default is SQL text, and a text loses its quotation marks: `'Draft'` gives `Draft`. | Read. The engine refused the quoted value in my first run. |
| W2 | CLOSED | `format.md` 218-229 | Both absent conditions are there, with the code span as an example. | Run |
| W3 | CLOSED | `format.md` 332-333, 339-341 | `(long)` is for plain text only. The loss of a carriage return has a warning here and at 37-39. | Run |
| W4 | CLOSED | `format.md` 331, 337-338 | The limit applies to the cell, after the change of each bar. | Run |
| W5 | CLOSED | `format.md` 283-306 | The seven short escapes, lower-case digits, and the all-ASCII form with its cause. | Run |
| W6 | CLOSED | `builders.md` 493-494 | Two rows. `Approved` fills `confirmed_by` and `confirmed_at`. `Promoted` leaves both, needs a stored `Approved` and a skill. | Read, against the three refusals of my first run |
| W7 | CLOSED | `builders.md` 288-291 and step 11 of the same recipe | The journal entry of a declaration, and the rebuild of the whole table. | Read, against the export before and after of my first run |
| W8 | CLOSED | `builders.md` 325-327, 500, step 10 of "Change a value" | The first value in `superseded_by` or `upstreamed_to` needs a journal entry. | Read, against my first run |
| W9 | CLOSED | `builders.md` 497-499 | `Confirmed` is the only way in, on the word of the operator too. | Read, against my first run |
| W10 | CLOSED | `builders.md` 397-399 and 421-423, census `verdict-id` and `journal-id` | Three digits at least, and what a short id changes. | Read |
| W11 | CLOSED | `format.md` 493-510 | The example has 60 characters and is cut inside a word. | Run |
| W12 | CLOSED | `builders.md` 83-86, census `hook-resume_hook._screened` and `hook-resume_hook.build_lines` | Each entry now has the screen that its function does. | Read |
| M1 | CLOSED | `format.md` 12-25, 48-53, 104-105, 116-163 | The first line of each file, the name and not the id, and one whole file as an example. | Run |
| M2 | CLOSED | `builders.md` 79-82, census `hook-resume_hook.build_lines-open-slices` and `-open-feedback` | The two filters, and ten slices at most by the lowest numbers. | Read, `tamheed_server.py` 1831-1837 |
| M3 | CLOSED | `builders.md` 492, 507-521, census `slice-`, `phase-` and `rule-human-required` | Which gates each scope lists, and that they stop nothing. | Run |
| M4 | CLOSED | `format.md` 285-295 | The form of a number, with four examples. No `\/`. | Run |
| M5 | CLOSED | `format.md` 170-171 | A line of spaces is not empty, and a reader refuses it. | Run |
| M6 | CLOSED | `format.md` 55-59 | The 200 characters and the letter case, and that no reader checks them. | Run |
| M7 | CLOSED | `format.md` 370-390 | Six causes for text with no field table, and the empty object. | Run |
| M8 | CLOSED | `format.md` 459, 476-486 | Id order in the third group. The order and the conditions of the declared columns. | Run |
| M9 | CLOSED | `builders.md` 661-663, census `gate-audit-evidence` | The three groups of the evidence report. | Read, `tamheed_server.py` 3818-3841 |

Each link and anchor of each guide page and of `index.md` has its target in the rebuilt export (a script, 0 faults).

### New faults that the fixes brought

| # | Page, line | The claim | What the code does | How I know |
|---|---|---|---|---|
| N1 | `builders.md` 384, in the new recipe "Retire an entity" (also `one-id-one-entity`) | Write `Obsolete` or `Superseded`. "For a criterion the status is not enough." | The status is not enough for two other families. (a) A risk: `risks-discharged` is a **blocking** rule and reads `risk_state` only. An `Obsolete` risk whose `risk_state` is `open` still fails it. Neither the recipe nor `one-id-one-entity` names `risk_state`. (b) A requirement with `mvp` 1 and an empty `retired_in` still fails `G-TRACE`. `one-id-one-entity` says this, and the row of the recipe names the criterion alone. | Run: an `Obsolete` risk and an `Obsolete` MVP requirement, each named as a failure. `tamheed_server.py` 4054, `schema.sql` view `g_trace_failures`. |
| N2 | `builders.md` 447, at the end of "Add a journal entry" | "Before you write a `handoff`, make the checks that the engine makes at that moment" | The engine makes these three checks in the tool `handoff_emit`, which writes the note of the project. A journal entry of the type `handoff` comes from `progress_update`, and that write makes none of them. The three rule pages name `handoff_emit` correctly. The harm is small: a builder makes more checks than the engine does. | Run: the result of a `handoff` entry holds `ids`, `ok` and `skill` only. |

### The last look at N1 and N2

| # | Verdict | Line now | What it says now | How I know |
|---|---|---|---|---|
| N1 | CLOSED | `builders.md`, "Retire an entity", steps 4 and 5 and the table after step 7. `guide/operations/one-id-one-entity.md`. | A criterion, a requirement, a slice and a phase get the closed status and `retired_in`. A risk also gets `risk_state`. The recipe and the entry agree on what each rule reads. One small difference stays: the entry tells the builder to write `retired`, and the recipe says to ask the operator which of `retired`, `mitigated` and `accepted` is true. The entry names the same three as values that pass, so each choice passes the rule. | Run, 13 records. The blocking rule names an `Obsolete` risk that is `open` or `materialized`. It names none with one of the three states or with a link in `discharged_by`. `G-TRACE` names the `Obsolete` MVP requirement with an empty `retired_in`, and not the one with a number. The same holds for a criterion in `acs-met` and `G-PROGRESS`. `slices-closed` names no slice with a closed status. |
| N2 | CLOSED | `builders.md`, end of "Add a journal entry" | A `handoff` entry needs no more checks than each other entry. The three checks belong to `handoff_emit`, and a builder makes them before the folder goes to another agent. | Read, against the run of the first sign-off |

Signed off: all items closed
