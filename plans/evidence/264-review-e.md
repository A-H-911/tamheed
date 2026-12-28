# Plan 264, T12 part E: factual review of the readiness, gate and use-case census

Files: `tamheed_md/census/readiness_a.json`, `readiness_b.json`, `use_cases.json`. Engine: the working tree.
In this file, `srv` is `plugins/tamheed/server/tamheed_server.py`.

## Summary

| List | Count |
|---|---|
| WRONG | 7 (none changes a blocking rule, a gate result or `ready` in `readiness.md` or `gates.md`) |
| UNSUPPORTED | 1 |
| MISSING | 7 |

- **Readiness and gate entries checked against the code: 62 of 62.** 50 of them by a differential run: 42 readiness
  rules and the 8 mechanical gates. 2 more by a run in part (`package-prose-plain-english`, `g-inject`). The other 10
  are judgment gates, compared with `references/quality-gates.md`.
- **No rule and no gate is absent.** The code holds 43 rule names over the three scopes (33 package, 5 phase, 5 slice)
  and 8 gates. Each has an entry, and no entry names a rule that the code lacks. `check.py` holds 11 other gate names,
  and each has an entry.
- **Use-case entries: the 241 with a page, one by one,** against the code at their site. This was by reading. A few
  were also run, where this file says so. All 319 with `no_place_here` and the 46 exclusions were read for their
  reason, and the code was opened at each site of `slate*.py`, `standup*.py`, `adopt.py`, `export_html.py` and
  `migrate_v3to4.py`.
- **The three worst items:** the execution gates of a readiness report have no entry (M1). The guide has no rule for
  "open slice" at a session start, and it points to a wider set than the engine uses (M2). The size limit of a
  prompt is on no page (M3).

## WRONG

| # | Entry | The claim | What decides it | What the code does | How I know |
|---|---|---|---|---|---|
| W1 | `package-register-entries-conform`, `package-declared-attributes` | The value must be "one JSON object with no key two times" | `srv` 2286-2311 (`_attrs`, `_unique_keys`, `_no_constant`) | The rule on repeated keys holds at **every level**, and the entry does not say that. `NaN` and `Infinity` also make the value no object. A builder who looks at the top-level keys only, or who uses a lenient JSON reader, says pass where the engine says fail. The two rules are advisory. | Run: two `risk` rows with `{"a":NaN}` and `{"a":{"b":1,"b":2}}`, then a declaration for `risk`. Both fail with `custom_attributes is not a JSON object` |
| W2 | `tool-readiness_check` (page `operations.md`) | "A blocking rule that fails means that the scope is not done" | `srv` 4557-4560 | Too narrow: a blocking rule that is `indeterminate` also makes `ready` false. `readiness.md` is right, so the harm is for a reader of `operations.md` alone. | Run on an empty slice: `ready` false, `indeterminate` is `acs-met` and `wbs-done`, and no rule fails |
| W3 | `package-prose-plain-english` | The linter "drops code blocks, quoted lines, HTML comments" | `server/ste_lint.py`, `extract_markdown_prose` and `_inline` | A comment is dropped only when it starts its line. `Text <!-- a; b --> more.` gives the finding `semicolon`. An indented code block is not dropped, only a fenced one. The target of a link **is** dropped, and the entry does not say so: a semicolon or a rejected word in `[page](url)` gives no finding, and a bare URL does. The words of a target do not count for the 25-word limit. (The entry itself says that a hand check can differ on a few texts.) | Run: `ste_lint.lint_text` in strict mode with the package vocabulary, one text for each case |
| W4 | `gate-g-ids` | "The engine refuses a repeated id at the write, so check 6 replaces that refusal" | `srv` 3103-3112 (`ON CONFLICT ... DO UPDATE`) | `entity_upsert` with an id that exists **updates that row**. It refuses only with `create: true`, and for a journal row or a verdict. A second row with one id is refused at the load of the files (`db/store.py` 507-514). Check 6 stays right, but its reason is false. `parameter-entity_upsert.entities` says it correctly. | Run on `trial`: upsert `DEC-001` with a new title. The answer is ok, `write: updated` |
| W5 | `g-inject` | On a match "nothing is written" (also "A handoff with a finding is not written") | `srv` 5407 (`_emit_prompt_library`) runs before the screen at 5444-5460 | The note and `.mcp.json` are not written. The stock `README.md` of the package is written before the screen. With `refresh_stock`, old stock files are replaced or removed before it too. | Run: an Approved prompt with instruction text, `README.md` removed, then `handoff_emit`. The answer is the refusal `G-INJECT`, and `README.md` is back |
| W6 | `parameter-entity_query.columns` | "Without it, the tool returns every column" | `srv` 3428-3431, and the registered description | For `standup-report`, a default read leaves out `facts` and `state_delta`, and names them in `omitted_columns`. | Run on `full`: 20 of 22 columns come back |
| W7 | `parameter-package_unlock.confirm` | It "removes a lock whose holder is dead. It refuses in every other case" | `srv` 6527-6553 | It also refuses with a dead holder: when a staging file is left, when the store does not load, or when the lock changed. `tamheed_server-package_unlock-file_write-1` says it correctly. (`tool-package_unlock` says that it records the removal. For a store older than version 4 it does not.) | Read |

W6 and W7 cost a builder nothing, because the folder has no standup family and no lock.

## UNSUPPORTED

| # | Entry | The claim | What the code does | How I know |
|---|---|---|---|---|
| U1 | `package-register-entries-conform`, `package-declared-attributes` (the rest of W1) | A value that is "no JSON object" gives the one problem | Text that nests too deep for the JSON reader is also no object. The entry has no limit, and I did not find the depth. A write refuses more than 32 levels, so only a file that was changed by hand can hold it. Not sure if it can matter. | Read (`srv` 2286-2300) |

## MISSING

| # | What is absent | Engine source | Why a builder needs it | How I know |
|---|---|---|---|---|
| M1 | **The execution gates of a readiness report (`human_required`).** No entry in the three files, and no word in `readiness.md`. `tool-readiness_check` says only that the tool names "gates that a person confirms". | `srv` 4456, 4508, 4543-4562 | The selection is by scope. A phase or a slice report lists the gates whose `applies_to` is **that id only**. A package report lists **only** the gates with an empty `applies_to`. A phase report does not list the gates of its slices. All four kinds are listed, with their `outcome`. They never change `ready` and never stop a close, not even with `Hold`. `workflows.md` says to read the gates at a phase close and at the release close-out. Its `slice-review` part has no such step, so a builder can close a slice and never see its gate. | Run on `trial`: `GATE-001` on `SL-001` with the outcome `Hold`. The slice report has `ready: true` and lists the gate. The package report does not list it. The close of `SL-001` is accepted with no force |
| M2 | **Which slices and which feedback the start of a session names.** `builders.md` says: "This guide has no rule that says which status the hook reads as open". It then points to the four closed statuses of `slices-closed`. | `srv` 1831-1836, for `hook-resume_hook.build_lines` and `tool-package_open` | The engine lists only slices with the status `Approved` or `Review`, 10 at most, lowest numbers first. `Draft`, `Proposed` and `Deferred` slices are not named. With the substitute in the guide, an agent can take an unapproved slice as open work. Open feedback is each row that is not `Resolved` or `Rejected` and whose kind is not `local-tool`. | Read |
| M3 | **The size limit of a prompt.** | `srv` 1740-1741, 5436-5445 | An Approved prompt with more than 300 lines or 24,576 bytes gives a warning at `handoff_emit`: it carries state that belongs in a handoff entry. It has no refusal, so the census tool saw no site. No readiness rule names it, and no page holds either number. | Run: a kickoff of 301 lines is named in `oversized_prompts`. No rule names it |
| M4 | **The evidence split of `gate_run` (`audit_evidence`).** Only the tool entry names it, with no rule. | `srv` 3812-3839 | For each criterion with an empty `retired_in`, take the latest verdict. `Pending` is *ungraded*. A graded verdict with an empty `evidence` (no value, or the empty text) is *narrated*. Each other one is *evidenced*. It is advisory. The `integrity-check` part of `workflows.md` (line 505) asks for the same report, so the harm is small. `gates.md` and the census do not hold it, so a gate report by hand leaves it out. | Run on `trial`: one `Met` with no evidence and one `Pending`. The answer is 1 evidenced, 1 narrated, 1 ungraded |
| M5 | **The scan for copied register content in prompt rows.** The entries `_agent_control_files-file_read-1` and `-2` cover the agent files only. | `srv` 5091-5180, 5641-5651 | The same scan reads the body of each Approved prompt. It names three or more lines in a row that start with an id, a tally of verdicts, and a paragraph with six or more ids of one family. In a kickoff it also names a status word beside an id. It is advice, and it never refuses. | Read |
| M6 | **Feedback that waits before it is `Reported`.** | `srv` 5550-5567 | `handoff_emit` names each `Proposed` row (it waits for the operator) and each `Confirmed` row that is no `local-tool` (it has not gone upstream). The rule `feedback-unanswered` does not cover them: it passes with a `Proposed` row. `workflows.md` 426 asks about `Proposed` rows. I found nothing in the census for the `Confirmed` ones. | Run for the `Proposed` case. Read for the warnings |
| M7 | **The two halves of a package.** | `srv` 1857-1887 | An empty `entry_point` means that the package is in its planning half, and the next step is to continue the planning. With a value it is in execution. No entry tells a builder how to read this from the header. | Read |

M3, M5 and M6 have one cause: a warning of a tool is no refusal, so the counting tool gives it no site. The other
warnings of `handoff_emit` are about stock files, old copies in the target and the note itself. They need no page.

## What I checked and how

1. **A differential test** for 42 readiness rules and the 8 mechanical gates. I wrote each rule again in Python from the
   sentences of its entry: the population, the test, the special results, the waivers and the constants. I then compared
   it with `_readiness_report` and `gate_run` on 4,060 random stores (seeds 1, 2, 3, 4, and a biased run with seed 9),
   for the package scope and for each phase and slice. The comparison covers the failed ids, the status, the waived ids
   with the waiver that is named, `ready`, the two gate warnings and the list `requirements_unwired`. **No difference.**
   The stores hold each allowed status, empty and blank text, expired and undated waivers, whole-rule and one-id
   waivers, omissions, retired rows, markers, code spans, dangling ids and register declarations.
   The limits of this test: foreign keys and CHECK conditions were off. The regular expressions are those that the
   entries print. For `G-IDS` and `G-REL` I compared the count of failures, and an index that disagrees with a table was
   not made. The texts of the notes, `population`, `in_code_spans`, `not_well_formed`, `missing`, `lifted` and the
   discharge candidates were checked by reading only.
2. **Constants.** The 16 relations of `gate-g-rel` equal `RELATION_RULES`. The 11 `Always` families equal the registry
   of the engine. `plain_words.rejected` and `plain_words.names` in `reference/rules.json` equal the vocabulary that the
   engine loads.
3. **Names.** I took the rule names from the code by pattern, and compared them with a run on `full` (three scopes and
   the gates). On `trial` I ran the reports for the cases below, and did not compare the names.
4. **The special results on the close.** Run: an empty slice closes while `ready` is false, and with `force` sent it
   writes no journal row. This agrees with the entries.
5. **Tools.** The 22 tools and each parameter, taken from the signatures, all have an entry, and no entry names a
   parameter that does not exist. I compared each statement with the registered description and with the code.
6. **The standup and slate modules, first as asked.** I read the code at each of the refusal and read sites of
   `slate*.py` and `standup*.py`, and the standup and slate functions of the server. The reasons are true. The one slate
   rule of use to a builder (two or more options, and a reason with a recommendation) is in the step of
   `tool-slate_export`. The statements of the standup entries are true.
7. **The hook.** The statements for `resume_hook.py` and `hooks.json` are true. M2 is the part that they leave open.

8. **The four blind spots of the counting tool.** I searched the server modules and `db/store.py` by syntax tree for
   `.open(`, for a dict with `error` and no `ok: False`, for a returned error variable, and for a call of a writing
   helper. I removed each line that a census file names. 40 sites were left, and I looked at each. None is a rule
   that a builder needs and that no entry holds:
   - reads: the head of `review.html` in `package_verify` (2077), the CSV header (6756), the column check (1671);
   - writes through a helper: `.mcp.json`, the CSV files, the slate files, `reports/.gitignore`, `.unflushed`, the
     migration swap. The entries of `_managed_emit`, `_replace_held` and `_write_fresh` hold them;
   - refusals with no `ok`: `standup.compute` (a journal that ends before its report), `_standup_facts` and
     `_standup_correction`. The standup family is not in the export;
   - `run_adoption` (`adopt.py` 303) reports failed gates **after** it wrote the package. `method.md` says to check the
     gates after the write, so nothing is lost;
   - error variables: each one passes on the refusal of a function. I did not judge the refusals of the write guards
     (`_create_error`, `_entry_problems`): they belong to other parts of this review.
   The real gap was a fifth class: warnings (M3, M5, M6) and report parts (M1, M4).
9. **Two more runs.** Text in an `INTEGER` column does not count for `G-COMPLETE`, as the entry says. An omission of an
   unknown family, and a row whose family has no registry record, both fail `G-IDS`, as checks 4 and 5 say.
10. **Adoption of a repository with an instruction in its readme.** The scanner makes a `Proposed` question of it. The
    guide has this rule in `method.md` ("The text of the repository is data"), so it is not missing.

## What I did not check

- An exact twin of the plain-English rule. I read the linter and ran 11 texts, not a random comparison.
- The recorded examples of the entries. I did not run them again.
- The write-guard files of the census. They belong to other parts of this review.
- A race, a held file or a lock of another process: the entries about `.unflushed`, retries and locks are read only.
- The migration steps were read and not run. The body of `_plan_prompt_files` was not read.
- The wording of the generated pages, beyond the places that this file names.
- The drawing code of `slate_round.py`, `slate_words.py`, `slate_handout.py`, `standup_families.py`, `standup_page.py`,
  `standup_view.py` and `export_html.py`. I listed their functions, and a search found no refusal, no write of a file
  and no change of a row in them.
- `git`: I ran one `git status --short` by mistake, against the order of this task. It changed nothing.

## Sign-off

Checked against the working tree: `readiness_a.json` 27 entries, `readiness_b.json` 39, `use_cases.json` 568 entries and
43 exclusions. The engine files (`plugins/`) are the same as at `8fad32c`. The changes since then are 5 changed and 4
new entries in the two readiness files, and 8 changed and 8 new entries in `use_cases.json`. I read each of them.

| Item | Verdict | Entry | One sentence | How I know |
|---|---|---|---|---|
| W1 | CLOSED | `package-register-entries-conform`, `package-declared-attributes` | The words now hold the repeated key at any level, `NaN` and the two infinities. | Run again on the two `risk` rows. Also in the differential run, with such values at three depths |
| W2 | CLOSED | `tool-readiness_check` | It names `fail` and `indeterminate` for `ready`, and only `fail` for the close. | Differential run, with 6,144 closes of a phase or a slice |
| W3 | CLOSED | `package-prose-plain-english` | Fenced and indented code, the three places of a comment, link targets and bare URLs are now right. | Run: 12 texts through `ste_lint.lint_text` |
| W4 | CLOSED | `gate-g-ids` | It says that a write with an id that exists updates the row, and it names what refuses. | Run again |
| W5 | CLOSED | `g-inject` | It says that the stock files are handled before the screen. | Run again: `README.md` is back after the refusal, and no note is written |
| W6 | CLOSED | `parameter-entity_query.columns` | It names the two columns of `standup-report`. | Run again |
| W7 | CLOSED | `parameter-package_unlock.confirm`, `tool-package_unlock` | The five refusals with a dead holder and the old store with no journal entry are there. | Read (`srv` 6527-6568) |
| U1 | CLOSED | as W1 | The entry names the depth case and says that the engine states no number. | Read |
| M1 | CLOSED | `rule-human-required`, `phase-human-required`, `slice-human-required` | The exact list for each scope, the order, and no effect on `ready` or on a close are right. | Differential run, below |
| M2 | CLOSED | `hook-resume_hook.build_lines-open-slices`, `-open-feedback` | The statuses, the limit of ten and the order are right, and `builders.md` now uses them. | Run: 1,500 random stores against `_resume_block`, no difference |
| M3 | CLOSED | `tamheed_server-handoff_emit-prompt-size` | Both limits, the exact edge, bytes in UTF-8 and the title that does not count are right. | Run: bodies of 300 and 301 lines, of 24,576 and 24,577 bytes, one of 24,578 bytes in 12,289 characters, one `Draft`, one long title |
| M4 | CLOSED | `gate-audit-evidence` | The population, the three groups and the order of the ids are right. | Differential run |
| M5 | **STILL OPEN** | `tamheed_server-handoff_emit-copied-content` | The entry is there and its four checks are right with one exception: the engine does not read an `NFR-` id as "an id of a family". | Run, below |
| M6 | CLOSED | `tamheed_server-handoff_emit-feedback-waits` | The two groups are right. | Run: `FB-001` `Proposed`, `FB-002` `Confirmed`, and a `Confirmed` `local-tool` that is not named |
| M7 | CLOSED | `hook-package_open-resume-half` | The half depends on an empty or a filled `entry_point` only. | Run: the same 1,500 stores. The next steps: read (`srv` 1857-1887) |

### What is still open in M5

`_PREFIX_TYPE` (`srv` 5076) is made from the registry list, where the requirements have the one prefix `FR-`. Checks
1, 3 and 4 accept only a prefix in it. So three lines that start with `| NFR-001`, a paragraph with six `NFR-` ids, and
`NFR-1 is Met` in a kickoff give **no** finding. The entry says "an id of a family", and `NFR-001` is one for a reader.
In check 3 a reader also counts `FR-` and `NFR-` ids together as one family, and the engine does not.
Run: 4,000 random bodies against `_restated_findings`. With `NFR-` as an id of a family, 1,209 differ. Without it, 0
differ. One sentence closes it: "The engine does not read an `NFR-` id in these checks." The harm is small: a hand check
is stricter than the engine.

### New or changed entries that are wrong

None but the one of M5. The two standup refusals with `no_place_here` are true, and so are `hook-resume_hook._screened`,
`hook-resume_hook.build_lines`, `tool-gate_run` and `tool-handoff_emit`.

One new fault stands outside the census, in `guide/builders.md` (line 447): "Before you write a `handoff`, make the
checks that the engine makes at that moment." The engine makes those three checks in the tool `handoff_emit`, which
connects a project to the package. It makes none when `progress_update` writes a journal entry of the type `handoff`
(`srv` 4600-4664), and that is what the words in code marks name. Read.

The `slice-review` part of `guide/workflows.md` still has no step for the gates of the slice. `builders.md` has one now
("The execution gates of a close"), so M1 is closed. A step or a link there would help a reader who opens that page only.

### The differential run

The whole of the two readiness files as they are now, on **4,040 random stores: 0 differences.** Seeds 1 (40 stores), 2,
3 and 4 (1,000 each), and the biased run with seed 9 (1,000). It holds what the first run held, and now also:

- the three `human_required` lists: the exact list with the id, the kind, the definition and the outcome, in order;
- `ready` with the gates and again after all gates were removed: always equal;
- a close through `entity_upsert` for each phase and slice that was not `Implemented`: refused only with a blocking
  `fail`, whatever the gates hold;
- the groups and the ids of `audit_evidence`;
- values with `NaN`, an infinity and a repeated key at a deeper level;
- text in an `INTEGER` column, which the first run did not make.

The other limits of the first run stand (foreign keys and CHECK conditions off). `package-prose-plain-english` is still
checked by texts and not by this run.

### Index rows that read false or lead to a wrong result

The cause is one: a row is a sentence of the `test`, and the `population` is not in it. The line above the table says to
open the page first, and that limits the harm. The worst rows are the first two groups.

| Index | Rows | What a reader takes from it | What is true |
|---|---|---|---|
| `readiness.md` | `phase-defects-closed`, `slice-defects-closed` (blocking), `phase-defects-minor`, `slice-defects-minor` | Each open defect blocks. The blocking and the advisory row have the same sentence, so nothing tells them apart. | The blocking rule reads `critical` and `high` only. Run: an open `low` defect on `SL-001` passes `defects-closed` in both scopes |
| `readiness.md` | `rule-requirements-wired` | One leg is enough. | An `Implemented` requirement fails when it lacks one of three legs |
| `gates.md` | `gate-g-complete` | Only a placeholder fails. | A wrong `[NEEDS-CLARIFICATION]` marker fails too |
| `gates.md` | `gate-g-trace` (blocking) | Each requirement needs three legs. | Only with `mvp` 1 and an empty `retired_in`. Run: `FR-010` with `mvp` 0 and no edge is not named |
| `gates.md` | `gate-g-set` (blocking) | Each empty family needs an omission. | Only a family of the class `Always`. Run: the empty `kpi` family is not named |
| `readiness.md` | `rule-risks-discharged` (blocking) | Each risk needs `discharged_by`. | Only an `open` or `materialized` one. Run: a `mitigated` risk is not named |
| `readiness.md` | `rule-acs-met`, `phase-acs-met`, `slice-acs-met` (blocking) | Each criterion needs `Met`. | A criterion with a value in `retired_in` does not count |
| `readiness.md` | `rule-open-questions-overdue`, `rule-assumptions-current`, `rule-hypotheses-measurable`, `rule-risk-liveness`, `package-feedback-unanswered` | The cell alone decides. | An answered question, a `Rejected` assumption, a `Draft` hypothesis, a risk that is not high and a `local-tool` row do not count. Run for the first three |
| `readiness.md` | `rule-open-questions-resolved` | A question needs `resolved_by`. | A text in `resolution` is enough |

These rows say nothing about the check, because the sentence points at words that are not in the row: `gate-g-ids` (it
ends with a colon), `gate-g-progress`, `g-exec` and `g-handoff` (the same sentence), `g-cmd-thin`, `g-claim`,
`rule-decisions-look-architectural`, `package-lessons-superseded-binding`. The other rows read true.

A sentence written for the row, with the population in it, closes both tables. The four defect rows need it most.

### Second reading: M5, the summaries and the two guide pages

| Item | Verdict | Entry | One sentence | How I know |
|---|---|---|---|---|
| M5 | CLOSED (it replaces the row above) | `tamheed_server-handoff_emit-copied-content` | The entry now says that the engine does not read an `NFR-` id in checks 1, 3 and 4. | Run again: 4,000 random bodies against `_restated_findings`, 0 differences |

`guide/builders.md` now ties the three checks to `handoff_emit`, and that is right. The `slice-review` part of
`guide/workflows.md` now states the gates of a slice as a fact about the engine, with the link, and that is right.

**Summaries read: 66 of 66,** each against its entry and the code. All 66 stand in the index, and none has more than 25
words. False: 0. Misleading: 1.

| Entry | What is wrong | Code |
|---|---|---|
| `gate-g-trace` (blocking) | "fails when it lacks an edge to a decision or ADR, to work, or a test" can be read as "lacks all three". `rule-requirements-wired` in the other index has nearly the same words ("with no decision (or ADR), work or test edge") and there they do mean all three. With that reading, a failing MVP requirement passes. | `db/schema.sql` 851-859: each of the three is needed |

A sentence of 25 words that closes it: "A requirement with `mvp` 1 and an empty `retired_in` fails unless it has edges to a decision or ADR, to work
and to a test."

**The summaries as rules.** I coded 40 of them from the summary alone (25 package rules, the 10 rules of a phase and a
slice, and 5 gates) and compared the failed ids with the engine, before a waiver, on 3,000 random stores (seeds 2 and 3,
and the biased run with seed 9): **0 differences.** `gate-g-trace` agrees when it is read as "needs each of the three".
Read as "has none of the three", it differs on 942 of the 3,000 stores. The other 26 summaries were checked by reading:
the 3 lists of execution gates, `gate-audit-evidence`, `gate-g-ids`, `gate-g-complete`, `gate-g-rel`, the 8 other
package rules and the 11 judgment gates.

The full differential run of the entries was made again on 1,000 stores (seed 4): 0 differences.

**The rows that I named before:**

| Group | Rows | Answered |
|---|---|---|
| The four defect rows | `phase-defects-closed`, `slice-defects-closed`, `phase-defects-minor`, `slice-defects-minor` | Yes, all 4. Each names its severities, and the advisory ones say "this never blocks" |
| A false pass | `rule-requirements-wired`, `gate-g-complete` | Yes, both. The three legs of an `Implemented` requirement and the wrong marker are there |
| Stricter than the engine | `gate-g-set`, `rule-risks-discharged`, `rule-acs-met`, `phase-acs-met`, `slice-acs-met`, `rule-open-questions-overdue`, `rule-open-questions-resolved`, `rule-assumptions-current`, `rule-hypotheses-measurable`, `rule-risk-liveness`, `package-feedback-unanswered` | Yes, all 11. Each names the records that it reads |
| Stricter than the engine | `gate-g-trace` | In part: `mvp` 1 and `retired_in` are there. The list of the three legs is the open item above |
| Said nothing | `gate-g-ids`, `gate-g-progress`, `g-exec`, `g-handoff`, `g-cmd-thin`, `g-claim`, `rule-decisions-look-architectural`, `package-lessons-superseded-binding` | Yes, all 8 |

**The summaries that send the reader to the page** (`gate-g-ids`, `gate-g-complete`, `package-clarifications-open`,
`package-prose-ids-resolve`, `package-prompt-ids-resolve`, `package-prose-plain-english`, `package-handoff-repeated`):
`gate-g-ids` says that more checks are there. In the others, what is left out only takes texts away from the check. So
none of them makes a failing check look like a pass.

**A remark, and not an open item.** No summary of a blocking readiness rule says that an empty scope is `indeterminate`.
A reader who judges by the row alone finds no failure in a slice with no work item, and the engine says that the slice is
not ready. The part "The results" above the table says that `indeterminate` makes `ready` false, and it tells the reader
to open the page first, so I do not count it.

### Last reading: the summary of `gate-g-trace`

| Item | Verdict | Entry | One sentence | How I know |
|---|---|---|---|---|
| Summary | CLOSED (it replaces the open item above) | `gate-g-trace` | "fails unless it has edges to a decision or ADR, to work and to a test" can only mean each of the three, and it no longer reads like `rule-requirements-wired`. | Read beside the other row. Run: the summary alone as a rule on 300 random stores (seed 21), 0 differences |

Signed off: all items closed
