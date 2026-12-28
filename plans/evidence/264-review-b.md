# Plan 264, task T12 part B: the factual review of `guide/workflows.md`

Reviewed: `tamheed_md/guide_static/workflows-a.md` (short form `a:`) and `workflows-b.md` (`b:`), each
with its line number. Decided by: `plugins/tamheed/skills/<name>/SKILL.md` (short form: the skill name and
its line number). Page names such as `readiness.md` mean the assembled export in the scratchpad folder
`t12/export/guide/`.

## Summary

| List | Count |
|---|---|
| WRONG | 9 |
| UNSUPPORTED | 0 |
| MISSING | 22 |
| Not sure | 3 |

Kept rules read one by one against the cited place: **208 of 208** citations, and each of the 26 rows of
the `register-liveness` table (one citation stands for that whole table).

The three worst items:

1. **W1 with M1.** The page says that the table of obligations is "not in this export". It is:
   `builders.md`, "What to record, and when". The page never sends the reader there, and it drops the rule
   that each obligation binds.
2. **M2.** No rule on the page names the event type `work-done`, or the cells `subject_id`, `phase_id`
   and `actor`, for the entry that records work. The page's own test "has this slice started" reads
   `slice_id`, and `handoff-current` reads the event type.
3. **W2.** For drift, the page sends the reader to the family table of the journal to find the bound
   commits. That table hides the commit: it shows `(fields)`.

The cited rules are, as a group, faithful: no rule is invented, and each quoted heading exists. The faults
are in the "What does not carry over" parts, in the turn of a tool call into an act on the folder, and in
what was cut in silence.

## WRONG

Ranked by the harm to a builder.

| # | Page | The claim | Decided by | What is true, and how I know |
|---|---|---|---|---|
| W1 | a:483-484 | "the emitted note with its table of obligations need the plugin. They are not in this export" | `package-onboarding` step 7 (52-53): "Every one of them binds you from the first minute" | The table is in the export. `builders.md:435`, "What to record, and when", says that its source is the note's table "Recording obligations". I compared its rows with the note text in `tamheed_server.py` from line 5692: the same obligations. The linked page `not-in-this-export.md` does not hold the word "obligation". A cold builder is told that the main duty list does not exist here. |
| W2 | b:233-235 | "Read the journal [the family table] ... instead" of the tool that lists the bound commits | `drift-register` step 2 (23-26): each commit against "the recorded `work_bind` refs" | The act fails on that target. A binding keeps the commit in `custom_attributes.ref` (`operations.md:1842`, `bind-journal`; engine `work_bind`, lines 4764-4766). A family table shows that cell only as a link `[(fields)]` (`format.md:305`). When the binding has a note, the sha is nowhere in the table. Each such commit then looks like drift, and the builder binds it a second time. The entity files in `data/progress_entries/` hold it. |
| W3 | a:176-177 | "One refusal is not a limit on what you can do" | `operator-interview`, "What you cannot see" (178-182 of the file) | The skill limits this to one case: "For an act that is **NOT destructive**". The page drops those words, and the rule stands directly after the rule about acts that destroy. Read alone, it invites a second try of a refused push or removal. |
| W4 | b:308-309 | step 15 (`lessons-note-budget`) is "not in this export" | `register-liveness` step 15 (131-144) | The rule is in the export with a use for this reader. `readiness.md:1354-1360`: "A builder uses the rule as a limit for the text that their own agent always loads." |
| W5 | a:9, a:92, a:132, a:222, a:443, a:483, a:531; b:37, b:84, b:123, b:197-198, b:234, b:264, b:309, b:389, b:439 | "not in this export", with a link to `not-in-this-export.md` | The link target | I name only the parts that the target does not hold. The queries (a:92, a:132, a:483). The emitted note, of which it holds only the refresh of stock files (a:132, a:531). The resume block and the session hook, of which it holds only small helpers (a:222, a:443). The server information (a:443). The digest (a:531, b:84). The run of the gates (b:37, b:264). The guard of a close and the row of a force (b:84, b:123). The refusal of a used id (b:197-198). The list of bound commits (b:234). The engine that lists the findings (b:309). The scan of skill files (b:389). A loop, and the skills that need one (a:9, b:439). For most of them the folder has a step by hand on another page: used id (`operations.md:508`), guard of a close (`:1663`), queries (`:3245`), gates (`:3353`), server information (`:3233`), emitted note and scan (`:2700`), session hook (`builders.md`, "Start each session the same way"). The reader is told "you do not have it" and does not find that step. The other named parts (the lock, the review page, the interview tools, the checker, the write flags, the hash) are there. |
| W6 | b:230, b:344 | "commit `data/`" | `drift-register` step 5 (60), `release-close-out` step 8 (52-54) | Right for the store and incomplete for the folder. The counts and `start-here` are built text in `index.md`, outside `data/`. `operations.md:3126`: "commit `data/` and `index.md`". With only `data/` committed, the next clone starts from an old handoff link. |
| W7 | a:84-85 | "Move records that belong together in one change. A requirement and its deferred work are such a pair" | `package-writes` 12 (312-314): "When you move one, **check** the other in the same breath" | Stronger than the skill for this pair. The skill asks for a check of the other row, not for a move of it. The second pair (work item and deferred work) is right (315). |
| W8 | a:382 | "Use the active voice and name the actor" | `plain-english` step 2 (45-47): "The passive is legal when the actor is unknown or does not matter" | Stronger than the skill. Beside a:393 ("Never add a fact") it asks a rewriter to name an actor that the source does not give. |
| W9 | a:11-17 | Part 3 is "The rules that still hold on this folder", and part 4 is "What does not carry over" | Every skill | The two parts read as a full split. They are not: rules that hold here were cut and are in neither part. No page of the export says that the list is a selection (I searched `workflows.md`, `builders.md`, `coverage.md`, `method.md`, `not-in-this-export.md`). It is sharpest at a:365, "Nothing in this skill needs the engine": the page keeps 10 rules, and the skill has about 34. One sentence at a:15 corrects it. |

## UNSUPPORTED

None. Each of the 208 citations names a heading that exists (checked by a program), and the cited step
holds the rule or a stronger or weaker form of it. The stronger and weaker forms are in WRONG.

## MISSING

Each rule is dropped in silence: it is not under "What does not carry over". Ranked by harm, but M21 and M22 were added last. The last
column says if another page of the export holds the rule. In those cases one link repairs the page.

| # | Where on the page | The rule that a builder needs | The skill | Elsewhere in the export |
|---|---|---|---|---|
| M1 | `package-onboarding`, a:473-481 | The recording obligations: read the table, and each one binds from the first minute. 14 of the 23 skills point at that table in their head line. | `package-onboarding` step 7 (52-53), and the head line "Recording obligations: the note's table" of each scenario skill | `builders.md:435`. The page never links to it. |
| M2 | b:24-25, b:57, b:136-139, b:187, b:223 | An entry for work has the event type `work-done`, a `subject_id`, the `phase_id` and `slice_id`, and the actor `agent:<session>`. The closing entry of a slice also has `phase_id` and `slice_id`. | `progress-sync` step 2 (23-25), `slice-kickoff` step 5 (39-40), `slice-review` step 4 (40-41), `defect-triage` step 6 (41-42), `drift-register` step 3 (42-43) | `builders.md:451`. `operations.md:2054` gives `note` as the default. An entry of the type `note` is not seen by `handoff-current` (`readiness.md:1400`), and one with no `slice_id` breaks signal 1 of a:434. |
| M3 | `integrity-check`, a:493-529 | Read each Approved prompt whose `plugin_skill` is `integrity-check`. Each other scenario section of the page has this rule. | `integrity-check` step 1 (32) | No. |
| M4 | a:214-215 | (Not the known question about the order. This is the dropped last commit.) After the entry that binds the commit, commit again. That last commit stays unbound by rule. The page's order stops at the bind, and it leaves the tree dirty. The next checkout can destroy the binding. | `session-handoff`, last rule (107-110): "and commit the bind with the page"; `package-writes` 4 (155-156, 159-161): "Then bind → commit the binding" | In part: `operations.md:3126`. |
| M5 | `package-writes`, a:84-88 | A placeholder says so. A test row that exists only to satisfy a trace gate says in its own text that it is planned and not written. A builder who applies G-TRACE by hand meets this at once. | `package-writes` 12 (320-321) | No. |
| M6 | `package-writes`, a:86-88; b:32 | A work item that is claimed done names the criteria that it satisfies, or records why it has none. Without that, nobody can review it. | `package-writes` 12 (317-319) | No. |
| M7 | `orient-resume`, a:412-416 | Read the journal entries written after the latest handoff. The page reads the handoff and its corrections only, and then asks for "the last activity". `package-onboarding` also drops the last 10 journal entries and verdicts. | `orient-resume` steps 0 and 4 (25-27, 61-64), `package-onboarding` step 5 (44-45) | `builders.md`, "Start each session the same way", step 3 (three entries). |
| M8 | b:255-257 | A new work item or slice carries its `phase_id` and `slice_id`. When every carrier is `Implemented`, the deferred row is `Done`. | `replan-deferred` step 4 (37-41) | The effect is in `readiness.md:1832`: a work item with no `slice_id` is not in the slice, so `wbs-done` does not see it. |
| M9 | b:424-429 | A successor of a criterion that was `Met` starts unverified. `acs-met` reads it as open until a new verdict. The page asks the builder to show "the consequence of the write" and does not give this one. | `ste-rewrite` step 3 (38-40) | In part, in `rule-acs-met`. |
| M10 | b:277-303 | `lessons-superseded-binding`. The table has no row for this advisory rule, and "What does not carry over" does not name it. A `superseded_by` pointer alone retires nothing: the old lesson binds until its status is `Superseded`. | `register-liveness` step 14 (114-119) | `readiness.md:1061` and `families/lessons.md`. |
| M11 | `integrity-check`, a:495-533 | The check of the folder itself. The skill starts with a check of the stored files. The page gives this up, but the folder has its own form: each link has its file, each built block agrees with its records, and no strange file stands in `data/`. | `integrity-check` step 1 (20-24) | `builders.md:506`, "Check a folder by hand", and `operations.md:3133`. No link. |
| M12 | b:436-439 | The stop conditions of `loop-guard`. The page says that they need an HTML page or a loop that is not here. A builder's agent can run unattended, and most of the conditions need no engine. Stop when a gate that passed now fails. Stop when one criterion is `Not-met` two times in a row. Stop when a scope change is necessary. Stop when one pass adds more than two open defects. Never approve a lesson, and never start again on your own. | `loop-guard` 1-6 and the standing rule (22-46) | No: `not-in-this-export.md` has no word on loops. |
| M13 | b:285 | When the ADR is drafted, set `promoted_to` on the decision. Without it, the finding does not clear. | `register-liveness` step 7 (50-51) | `readiness.md:505` shows that the rule reads that cell. |
| M14 | a:246, "fix every hit" | The limits of that act. A pushed commit message is not rewritten: say so in a `correction` entry. A dated record keeps its text. As written, the rule can send a builder into approved or dated records. a:252 protects the journal only. | `written-claims` step 5 (69-71, 94-95) | In part: the guards of each family. |
| M15 | `reading-the-record`, a:122-126 | A status can be load-bearing. Equal statuses over a group are the sign of a decision. Check what constraint reads the status before you "correct" it, and do not make a change that cannot be undone on a cause that you did not verify. | `reading-the-record`, "Before you call something stale" (120-125) | No. |
| M16 | `ci-evidence`, a:309-327 | Two runs of the same code that disagree are a defect, and not "flaky". A job that stopped early says nothing about its later steps. An unfinished run or a transport error is unknown, and not a pass. | `ci-evidence` steps 7, 4 and 1 (97-98, 67-68, 38-40) | No. |
| M17 | a:207-209 | What to do when the mark `carried, not re-measured` has lasted its one handoff. Measure the line again, or move it to an open question with an owner and a date. | `session-handoff`, "The rules" (78-81) | No. |
| M18 | `measurement-evidence`, a:344-363 | Of the cut rules, three have real harm. A fix that no observation can prove wrong is a mitigation. A hit on the wrong spelling is worse than a zero. An equal value does not prove who wrote it. | `measurement-evidence` 1, 3, 4 (31-35, 83-85, 119-125) | No. |
| M19 | b:281-282 | Do not move a due date only to clear the finding. Check the row again, and write the new date from that act. b:282 says it for assumptions. b:281 says only "set a new date" for questions. | `package-writes` 11 (295-297) | No. |
| M20 | `orient-resume`, a:426 | Confirmed feedback that is not yet `Reported` is owed to the maintainer. | `orient-resume` step 4 (58-59) | In part: `builders.md`, "What to record, and when". |
| M21 | b:287, b:326-327 | A superseded criterion also needs a value in `retired_in`. The page repeats the skill: supersede the criterion to clear `acs-slice-bound` or `acs-met`. The rules do not read the status. They read `retired_in` only (`tamheed_server.py` lines 4040, 4181 and 4513). So the act as written leaves the finding, and `acs-met` blocks. The gap starts in the skills. By harm, this row stands beside M4. | `register-liveness` step 9 (69-72), `release-close-out` step 2 (27-29) | `readiness.md:109` and `:770`, `builders.md:498`. No link. |
| M22 | b:294 | An approval of a lesson writes `confirmed_by` in the same write, "never later". The cell is frozen after the approval. Read the lesson again first, and change no content. | `register-liveness` step 14 (108-111) | `families/lessons.md`, `lesson-approval`. The row has no link to it. |

Cuts that I judged and do not count, because the harm is small: the order of findings and attributions
(`written-claims` step 1), the sweep of dependents (step 4), the word sweep after a change of meaning (step
5), the exception-type notes and the race note of `test-evidence`, the `Kept as-is:` line of `plain-english`
and `ste-rewrite`, the message-file rules of `package-writes` 7, the backticks for quoted ids in prompts,
the pin question of `skill-promote`, and `corrects` with `subject_id` on its corrections.

Skills with no row in MISSING, or with one small cut in the paragraph above: I read each one in full in this
direction too, and I found no other cut with harm. They are `operator-interview` (its rules on one verdict
for each item and on a rejection with no reason are close to a:161 and a:159), `test-evidence`,
`plain-english`, `phase-close`, `skill-promote` and `release-close-out`.

## Not sure

| Page | The doubt |
|---|---|
| b:414-416 | The old row becomes `Superseded` while its successor is still `Proposed`. This is what `ste-rewrite` step 6 (57-60) says. For a lesson, `register-liveness` step 14 (115-117) and `families/lessons.md` (`lesson-successor-retires-old`) say that the old one retires when the successor is approved. In the order of the page, no lesson binds for a time, and the move of the old one needs the operator's word. The two skills disagree. |
| b:108 | "each execution gate of the phase". The skill says `human_required` gates (43). The engine (from line 4547) puts every kind of gate there, so the page is right on the content. The page does not say how to find them (`applies_to`). |
| a:323-324 | "add the occurrence to it". The defect record has no column for text (`families/defects.md`). The page does not say that the occurrence goes in a custom field. |

## What I checked and how

- I read both page files in full. A program confirmed that the assembled `guide/workflows.md` holds the
  same words as the two files, and that it has 208 citations.
- The program compared each cited heading with the headings of the skill: all 208 exist. It opened each
  link target: every file exists. I read the target against the sentence for each link to `format.md`,
  `operations.md`, `builders.md`, `gates.md`, `readiness.md`, `not-in-this-export.md`, `index.md`, the links into `data/` that
  give an act (W2 came from that), and the family pages. For `method.md` I proved only that it exists.
- I read the 23 skills in full, and `generate-report`, `loop-guard` and `loop-iteration` too. I compared
  each kept rule with the cited step, word by word where the sense was close.
- For the acts on the folder, I read in full: `format.md`, `builders.md`, the text of each entry of
  `operations.md`, 23 of the family pages, the eight mechanical gates, and most of `readiness.md`. I left
  out the JSON examples of those pages.
- Event types: the page asks for `handoff`, `correction`, `transition`, `gate-decision` and `note`. All five are
  in `event_types` of `reference/rules.json`, and none is in `server_only_events`. The two acts that need a
  server-only type (a force, a promotion) point at a page that holds the exact text to write (b:123-124
  and b:389-390). That is right.
- The closing section: 23 skills with a section, 4 named with none, and `tamheed`. That is all 28 folders of
  `plugins/tamheed/skills/`. The four descriptions are true. The reason given for the two loop skills is the
  weak point (M12, and W5 for the link).
- For the engine, I read the lines of `work_bind`, `human_required`, the obligations note and the filters on
  `retired_in` only.

## What I did not check

- `standup`: I read the first 40 lines, and not the rest.
- The phase and slice entries of `readiness.md` (I read `slice-wbs-done` in full) and the last judgement gates of `gates.md`: read in part. The last
  rows of `not-in-this-export.md`: searched, and not read in full.
- The 16 family pages that I did not open, such as `narrative_documents`, `invariants`, `constraints`,
  `phases` and `requirements`. The page links to those five only as "read these records".
- The JSON examples, and if the other guide pages are true to the engine. That is the other part of T12.
- I did not carry out a workflow on the folder from start to end. The findings come from reading.
- The items that the brief names as already recorded.

## Sign-off

Checked against the files as they are after the fixes. The line numbers here are the new ones. All the text
above this heading keeps the old line numbers. The `workflows.md` of the rebuilt export has the same words as the two halves.

| Item | Verdict | Line now | What it says now |
|---|---|---|---|
| W1 | CLOSED | a:22-23, a:553-556, a:566-567 | The table of obligations is named and linked at the top and in onboarding, and each row binds. |
| W2 | CLOSED | b:265-268 | The reader searches the record files for the field `ref`, and is told that the family table hides it. |
| W3 | CLOSED | a:203-206 | The condition "does NOT destroy anything" is back. |
| W4 | CLOSED | b:336 | `lessons-note-budget` has its own row, with a link to the rule and its use here. |
| W5 | CLOSED | a:109-112, a:156-159, a:256-263, a:513-517, a:564-567, a:623-627; b:44, b:93-98, b:137-139, b:181, b:225-227, b:263-270, b:304, b:359, b:442-449, b:502-504, b:508-517 | Each part with a step by hand now links to the page of that step. The links left to `not-in-this-export.md` hold what they promise. |
| W6 | CLOSED | a:250-252, b:258-260, b:397-398 | `index.md` is committed with `data/`. |
| W7 | CLOSED | a:95-99 | A requirement: check the other row. A work item: close the other row in the same change. |
| W8 | CLOSED | a:445-446 | The passive is allowed when the actor is unknown or does not matter. |
| W9 | CLOSED | a:20, a:427-428 | "The lists of rules are a selection." |
| M1 | CLOSED | a:22-23, a:553-556, b:34-35 | As W1. |
| M2 | CLOSED | b:24-30, b:65-67, b:129-131, b:151-156, b:177-179, b:213-217, b:251 | The event type, the subject, the phase, the slice and the actor are in each place. |
| M3 | CLOSED | a:583-585 | `integrity-check` reads its bound prompts. |
| M4 | CLOSED | a:66-67, a:246-248 | The entry that binds is committed too, and that commit stays unbound by rule. |
| M5 | CLOSED | a:103-104 | A placeholder test says that it is planned and not written. |
| M6 | CLOSED | a:100-102, b:40-42 | A claimed item names its criteria, or records why it has none. |
| M7 | CLOSED | a:481-483, a:547-549 | The entries after the handoff, and the last 10 entries and verdicts, are read. |
| M8 | CLOSED | b:290-296, b:301-302 | The new work has its phase and slice, and the row is `Done` when each carrier is `Implemented`. |
| M9 | CLOSED | b:481-483 | The successor starts unverified, and the operator sees that. |
| M10 | CLOSED | b:335 | `lessons-superseded-binding` has its row. |
| M11 | CLOSED | a:578-582, a:624-625 | The check of the files is the first rule, with a link to the audit by hand. |
| M12 | CLOSED | b:521-546 | Six stop conditions, the last entry `escalation`, and the ban on approval and on a restart. |
| M13 | CLOSED | b:325 | `promoted_to` is filled, and the reason is given. |
| M14 | CLOSED | a:286-294 | A merged hit becomes a defect, a pushed message stays, and a dated record keeps its text. |
| M15 | CLOSED | a:145-149 | The deliberate status, and the change that nobody can undo. |
| M16 | CLOSED | a:360-361, a:368-369, a:377-378 | The three rules are there. |
| M17 | CLOSED | a:239-241 | Measure the marked line, or move it to an open question with an owner and a date. |
| M18 | CLOSED | a:400-403, a:410-411, a:414-415 | The three rules are there. |
| M19 | CLOSED | a:90-92, b:321, b:350-351 | A date is not moved only to clear a finding. |
| M20 | CLOSED | a:496-498 | Confirmed feedback is reported as owed. |
| M21 | CLOSED | b:327, b:353-357, b:377-380, b:499-500 | The page names `retired_in`. Stage 21 of `method.md` (lines 329-362 of the export) gives the steps, and `builders.md` agrees. |
| M22 | CLOSED | b:334 | `confirmed_by` is in the same write, never later, with a link. |
| Not sure 1 | CLOSED | b:477-480 | For a lesson, the old one stays `Approved` until the operator approves the successor. |
| Not sure 2 | CLOSED | b:121-125 | The gates of a phase are the ones that name it in `applies_to`. The engine agrees (line 4508). |
| Not sure 3 | CLOSED | a:374-376 | The occurrence goes in a custom field, and the page says that the skill names no column. |

### The new and changed rules

A program compared the lists of the two halves with commit `8fad32c`: **62** new or changed rules and table
rows (31 in each half). I checked all 62 against the cited heading and step, and the new sentences outside the
lists too (the facts at b:177, b:301, b:350 and b:353, and the end of b:540-546). All 245 citations name a
heading that exists. All 67 link targets exist, with their anchors. I read each target page of a rule under
`operations/`, `readiness/` and `gates/`, and each linked section of `builders.md` and `method.md`: each one holds
what the sentence promises. No rule of the first review was lost in the change.

Two faults are left:

| # | Line | Kind | The fault | The words that decide |
|---|---|---|---|---|
| N1 | a:499 (the same act at a:606 and b:265) | In a changed rule | "Search the files ... for the sha of each recent commit" does not say which form of the sha. The engine stores `ref` as the caller gave it, so an exported journal can hold short ones. A search for the full sha does not find a short one, and a bound commit then looks like drift. This is the harm of W2 in a smaller form. The old text had the gap too, and I missed it. | `orient-resume` step 5 (68-69): "match each commit's **short AND full sha**". |
| N2 | b:391-393 | Not a change: I missed it in the first review | `release-close-out` says "Read each execution gate to the operator". The skill means the `human_required` gates of the package report. Those are the gates with an empty `applies_to` (engine line 4456, and the new page `readiness/rule-human-required.md`). As written, the reader asks again about each gate of a closed phase or slice. b:121 has the right form for a phase. | `release-close-out` step 5 (45). |

One remark, and no fault: a:578 also asks for a check for strange files in `data/`. The linked audit in
`builders.md` has no such part. The rule itself gives the check, so the act can be done.

### The last two items

The first sign-off left N1 and N2 open. I read the places again after their fix. The line numbers of this
part are the newest ones.

| Item | Verdict | Line now | What it says now |
|---|---|---|---|
| N1 | CLOSED | a:500-503, a:607-610, b:270-275 | Search for the short sha and for the full sha of each commit, in the record files and not in the family table. This is `orient-resume` step 5 (68-69). |
| N2 | CLOSED | b:398-401 | The gates of the package only: "the ones whose `applies_to` is empty", with a link to `readiness/rule-human-required.md`. This is `release-close-out` step 5 (45) and the engine (line 4456). |

Two other sentences changed after the first sign-off, and both are right. The introduction (a:29-30) says what
`builders.md` holds, and its headings agree. The `slice-review` section (b:93-96) states the execution gates of a
slice as a fact about the engine, and it says that the skill has no such rule. The engine (line 4543) and the page
`readiness/slice-human-required.md` agree.

Signed off: all items closed
