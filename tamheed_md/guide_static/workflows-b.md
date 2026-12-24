## slice-kickoff

This skill opens the work on the next slice. You read what the slice must satisfy and
propose a plan. You write code only after the operator approves the plan.

**When to use it:** to start execution of the next open slice.

**The rules that still hold:**

- Read the approved rows of [the prompts](../data/prompts.md) with `slice-kickoff` in
  `plugin_skill`. They say what is true of this project. Check [the gates](gates.md) too, and
  fix or explain a failed gate before new work starts.
  (`slice-kickoff`, "Slice kickoff: start the next slice, plan-first", step 1)
- Take the first slice in roadmap order that is "not in a terminal status whose phase is
  active". A slice with journal entries that the latest handoff also names has started. It
  resumes at the handoff's resume point. When only one of the two signs holds, ask the operator.
  (`slice-kickoff`, "Slice kickoff: start the next slice, plan-first", step 2)
- Read the contract of the slice: its execution plan, each criterion whose `slice_id` names it,
  and the invariants in force.
  (`slice-kickoff`, "Slice kickoff: start the next slice, plan-first", step 3)
- Propose a bounded plan. For each criterion, name the failing test, the step that implements it
  and the result that shows pass or fail. **Stop for the operator's approval before any code.**
  (`slice-kickoff`, "Slice kickoff: start the next slice, plan-first", step 4)
- For each unit of work: failing test, code, journal entry, verdict with evidence, binding of the
  commit. [operations.md](operations.md) says how to write the last three.
  (`slice-kickoff`, "Slice kickoff: start the next slice, plan-first", step 5)
- Record what you discover. A defect or a deviation needs its row first. Work out of scope becomes
  a [deferred-work](families/deferred_work.md) row with a trigger. For a real ambiguity, write an
  [open question](families/open_questions.md) and the marker `[NEEDS-CLARIFICATION: OQ-NNN]` at
  the spot. Never assume.
  (`slice-kickoff`, "Slice kickoff: start the next slice, plan-first", step 6)
- Set a finished work item to `Review`, not to `Implemented`. `Review` claims that the work is
  done, and readiness counts it as open. Then comes the slice review.
  (`slice-kickoff`, "Slice kickoff: start the next slice, plan-first", step 7)

**What does not carry over:** the tool calls that open the package, run the gates and find the
criteria. They are [not in this export](not-in-this-export.md). You read the files instead.

## slice-review

This skill checks a slice that someone claims is done. Each criterion receives a verdict against
its own text. This review moves the work from `Review` to `Implemented`.

**When to use it:** when a slice is believed complete.

**The rules that still hold:**

- Read the approved prompt rows with `slice-review` in `plugin_skill`. Find the criteria by their
  column `slice_id`, not by an edge.
  (`slice-review`, "Slice completion review", step 1)
- Quote the criterion from its record file, read again just before the review. Never paraphrase it
  and never type it again. Verify it against the real code and tests, then write
  [a verdict](families/audit_verdicts.md) with its evidence, verifier, method and commit.
  `Partial` and `Not-met` are legitimate. Record reality, not aspiration.
  (`slice-review`, "Slice completion review", step 2)
- Bind each commit of the slice to the entities that it satisfies. Then write a closing journal
  entry of type `transition`, with the slice as its subject.
  (`slice-review`, "Slice completion review", steps 3 and 4)
- Record what the slice taught as a [lesson](families/lessons.md) with the status `Proposed`, and
  a `learned_from` edge. Only an approved lesson binds, and the operator confirms it.
  (`slice-review`, "Slice completion review", step 5)
- Record a scope deviation as a proposed [scope change](families/scope_changes.md) before anything
  else moves. Change the rows after the operator approves it, and then set it to `Merged`.
  (`slice-review`, "Slice completion review", step 6)
- Judge the slice by the slice rules of [readiness.md](readiness.md), and resolve each blocking
  failure. You can defer the item or change the scope, each with its row. Never lower a severity
  to pass.
  (`slice-review`, "Slice completion review", step 7)
- A waiver or a forced transition needs the operator's explicit words. This folder cannot give
  them.
  (`slice-review`, "Slice completion review", step 7)
- A slice closes on at least one bound work item. With none, `wbs-done` is `indeterminate` and the
  slice is not ready. Add a row for work that was verified, on the operator's word. Never add a
  row only to turn the rule green.
  (`slice-review`, "Slice completion review", step 7)
- Once auditing has started, every criterion has a verdict. Report the result, and stop for the
  operator's approval before the next slice.
  (`slice-review`, "Slice completion review", step 8)

One recorded fact about the engine: `ready` is false while a blocking rule is `indeterminate`, but
only a `fail` stops the close.

**What does not carry over:** the export file with its digest, the guard on the transition and the
HTML review page. They are [not in this export](not-in-this-export.md). No tool moves a requirement
when its criteria are met: [operations.md](operations.md) gives that step.

## phase-close

This skill closes a phase on purpose. It resolves what blocks the phase, takes the human decisions
and then sets the phase to `Implemented`. It is not the slice review: it comes at phase level.

**When to use it:** to close a phase.

**The rules that still hold:**

- Read the approved prompt rows with `phase-close` in `plugin_skill`.
  (`phase-close`, "Phase close: the guarded exit, done deliberately", step 1)
- Judge the phase by the phase rules of [readiness.md](readiness.md), and resolve each blocking
  failure. Work in `Review` counts as open. Record each resolution in its row. Never lower a
  severity to pass. A phase with no work item at all reads `wbs-done` as `indeterminate`.
  (`phase-close`, "Phase close: the guarded exit, done deliberately", step 2)
- Look for an expired [waiver](families/waivers.md) that touches the phase. Resolve the item under
  it, or ask the operator for fresh words. Never carry one silently past the phase.
  (`phase-close`, "Phase close: the guarded exit, done deliberately", step 3)
- A milestone is a label with no lifecycle, and never a gate. Report which ones read as reached.
  An unreached one is a talk with the operator or a scope change.
  (`phase-close`, "Phase close: the guarded exit, done deliberately", step 4)
- Read each [execution gate](families/execution_gates.md) of the phase to the operator, and take
  their explicit decision. Write it in `outcome`, and add a `gate-decision` journal entry. Write
  `Hold` for a no-go that will be put again.
  (`phase-close`, "Phase close: the guarded exit, done deliberately", step 5)
- Only then set the phase to `Implemented`. When a rule fails, the blocker is real. A waiver for
  one item, or a force for the whole transition, needs the operator's explicit words.
  (`phase-close`, "Phase close: the guarded exit, done deliberately", step 6)
- Check [the gates](gates.md), then write a closing journal entry of type `transition` that sums up
  the phase.
  (`phase-close`, "Phase close: the guarded exit, done deliberately", step 7)

The same recorded fact holds here: an `indeterminate` blocking rule makes `ready` false, but only a
`fail` stops the close.

**What does not carry over:** the guard that refuses the transition, the audit row that the server
writes for a force, and the HTML page. They are [not in this export](not-in-this-export.md). For a
force, [operations.md](operations.md) tells you how to write that row yourself.

## progress-sync

This skill records what happened after some work, so that the records match the project.

**When to use it:** after implementation work.

**The rules that still hold:**

- Read the approved prompt rows with `progress-sync` in `plugin_skill`.
  (`progress-sync`, "Progress sync: record what actually happened", step 1)
- Write one [journal entry](families/progress_entries.md) for each meaningful unit of work. Make it
  concrete, not a summary. Set a work item that you believe finished to `Review`. Read the record
  again first, and leave its other cells as they are.
  (`progress-sync`, "Progress sync: record what actually happened", step 2)
- Bind each commit to the entities that it satisfies, as [operations.md](operations.md) says.
  (`progress-sync`, "Progress sync: record what actually happened", step 3)
- Write a verdict for each criterion that you can now verify. Never record `Met` without pointing
  at the proof.
  (`progress-sync`, "Progress sync: record what actually happened", step 4)
- When scope changed, write the proposed scope change first, with its edges to the affected rows.
  Use `amends` for an exception to a decision or an ADR. After the operator approves it, change the
  rows and read them again. Set it to `Merged` last.
  (`progress-sync`, "Progress sync: record what actually happened", step 5)
- Record a durable lesson now, as `Proposed`, with a `learned_from` edge to its source. Its
  statement opens with its rule. The operator confirms it later.
  (`progress-sync`, "Progress sync: record what actually happened", step 6)
- Give a new requirement its trace edges in the same sync. A binding of a commit adds no edge.
  Retire a wrong edge, as [operations.md](operations.md) says, and write the correct one in the same
  change. Never leave both.
  (`progress-sync`, "Progress sync: record what actually happened", step 7)
- Check [the gates](gates.md) at the end, and report what changed.
  (`progress-sync`, "Progress sync: record what actually happened", step 8)

**What does not carry over:** the store's own check that a write changed no other column, and the
HTML page. They are [not in this export](not-in-this-export.md). After each write, rebuild the built
text by the rule in [format.md](format.md).

## defect-triage

This skill handles a bug. The record comes before the fix, so it survives when the session ends in
the middle of the fix.

**When to use it:** when a bug is reported or discovered during execution.

**The rules that still hold:**

- Read the approved prompt rows with `defect-triage` in `plugin_skill`.
  (`defect-triage`, "Defect triage: register FIRST, then fix", step 1)
- Reproduce the symptom as a minimal failing test. Do not fix anything yet.
  (`defect-triage`, "Defect triage: register FIRST, then fix", step 2)
- Create the [defect](families/defects.md) record with the next free id, the status `Open` and the
  place in `found_in`. The severity is the honest impact. `critical` and `high` block readiness.
  Never pick a severity to pass a gate.
  (`defect-triage`, "Defect triage: register FIRST, then fix", step 3)
- Find the requirement, invariant or criterion that it touches. When an invariant is at stake, say
  so loudly.
  (`defect-triage`, "Defect triage: register FIRST, then fix", step 4)
- Fix until the test passes, with minimal scope. The part that is out of scope becomes a
  deferred-work row with an activation trigger.
  (`defect-triage`, "Defect triage: register FIRST, then fix", step 5)
- Close the loop. Write a verdict for each affected criterion, bind the fix commit, change the
  status of the defect and write a journal entry. Read the defect's prose again in the same write,
  so that no sentence still reads as open work.
  (`defect-triage`, "Defect triage: register FIRST, then fix", step 6)
- A ruling of the operator about the defect is a [decision](families/decisions.md) record with a
  `relates_to` edge. It is never prose inside the closed defect.
  (`defect-triage`, "Defect triage: register FIRST, then fix", step 6)
- When the defect taught a class of mistake, record a proposed lesson with a `learned_from` edge.
  Then check [the gates](gates.md), and report what changed.
  (`defect-triage`, "Defect triage: register FIRST, then fix", steps 7 and 8)

**What does not carry over:** the refusal of an id that exists already. It is
[not in this export](not-in-this-export.md), so look in [the defects](../data/defects.md) before you
choose an id.

## drift-register

This skill brings the records back to the truth after work that nobody recorded.

**When to use it:** when work happened without recording, such as a rushed session or a hotfix.

**The rules that still hold:**

- Read the approved prompt rows with `drift-register` in `plugin_skill`.
  (`drift-register`, "Drift register: everything the package does not know yet", step 1)
- List all the work, decisions and problems before you write anything. Compare the recent commits
  with the commits that the journal binds. A commit that holds only package writes stays unbound by
  rule, and it is not drift.
  (`drift-register`, "Drift register: everything the package does not know yet", step 2)
- Record each item by its class, in the order of this table.
  (`drift-register`, "Drift register: everything the package does not know yet", step 3)

| What you found | What you write |
|---|---|
| A bug that exists | A defect, `Open`, with `found_in`. |
| Needed work out of scope | A deferred-work row with a severity and an activation trigger. |
| A deviation from the approved plan | A proposed scope change first. It names its decision, and you create a proposed one when none exists. Its edges name the affected rows. Stop for approval. Then change the rows, read them again and set it to `Merged` last. |
| Work that nobody recorded | A journal entry for each unit, a binding for each orphan commit, and a verdict for each criterion that was really verified. |
| A wrong older journal entry | A new entry that names it in `corrects`. Never edit the journal. |
| A new requirement | Its trace edges, now. |
| A durable lesson | A proposed lesson with a `learned_from` edge. The operator confirms it later. |
| A real ambiguity | An open question with an owner and a date, and its marker at the exact spot. Never a guessed record. |

- Then check [the gates](gates.md) and the package rules of [readiness.md](readiness.md). Report
  what you recorded and what now blocks. Remind the operator to commit `data/`.
  (`drift-register`, "Drift register: everything the package does not know yet", steps 4 and 5)

**What does not carry over:** the tools that list bound commits and unwired requirements. They are
[not in this export](not-in-this-export.md). Read [the journal](../data/progress_entries.md) and
[the edges](../data/trace-edges.md) instead.

## replan-deferred

This skill looks at the work that was put off, and brings back the part whose time has come.

**When to use it:** when the activation trigger of deferred work may have fired.

**The rules that still hold:**

- Read the approved prompt rows with `replan-deferred` in `plugin_skill`.
  (`replan-deferred`, "Replan deferred work: activate what fired", step 1)
- For each [deferred-work](../data/deferred_work.md) row that is `Open` or `Scheduled`, judge its
  trigger against the current state. Report fired, not fired or unclear, with reasons. For each
  fired one, name the words of the trigger that match, and what matches them.
  (`replan-deferred`, "Replan deferred work: activate what fired", step 2)
- For each item to activate, write a proposed [scope change](families/scope_changes.md) first. Name
  the deciding decision in `decision_ref`, and create a proposed one when none exists. Add edges to
  the rows that it will touch. **Stop for the operator's approval of the scope.**
  (`replan-deferred`, "Replan deferred work: activate what fired", step 3)
- After approval, keep this order. Set the row to `Activated`, create its work items or slices, and
  write their trace edges. Add a `carries` edge from each new work item to the deferred row. Set the
  scope change to `Merged` last.
  (`replan-deferred`, "Replan deferred work: activate what fired", step 4)
- Check that the new scope breaks no [gate](gates.md). Report what was activated before you execute
  any of it.
  (`replan-deferred`, "Replan deferred work: activate what fired", step 5)

**What does not carry over:** the tool calls that write the rows and run the gates. They are
[not in this export](not-in-this-export.md). [builders.md](builders.md) and
[operations.md](operations.md) help you do each write by hand.

## register-liveness

This skill works through the advisory findings. They never block, so they rot when nobody reads
them. Resolve each one, or carry it on purpose and say so.

**When to use it:** periodically during execution, not only at a close.

**The rules that still hold:** each one comes from `register-liveness`, "Register liveness: work the
amber list". The last column gives the step. [readiness.md](readiness.md) says how to test each rule.

| Finding | What to do | Step |
|---|---|---|
| Where to start | Read the approved prompt rows with `register-liveness` in `plugin_skill`. Work each advisory rule that fails. When a rule is `indeterminate` because its column is empty everywhere, fill the column. Leave the blocking failures to the closes. | 1 |
| `clarifications-open` | Resolve the question if you can, then remove the marker. If it is still open, leave both. | 2 |
| `open-questions-overdue`, `open-questions-resolved` | Take the overdue ones first. Answer, set a new date, or record the cost of the silence as a risk. A question with no owner or date receives both. | 3 |
| `assumptions-current` | Check that it still holds, then set a new date. If not, record the risk or the scope change, and set the assumption to `Rejected`. | 4 |
| `risk-liveness` | Give each risk that the rule lists an owner and a response strategy. Fill `probability` and `impact` first when every open risk lacks them. | 5 |
| `hypotheses-measurable` | Set the metric and the threshold before the experiment runs, or go back to `Draft`. | 6 |
| `decisions-look-architectural` | Is it hard to reverse, broad or debated again? Then draft an ADR, and stop for the operator's approval. If not, say why in `rationale`. | 7 |
| `scope-changes-merged` | Change the rows that the edges name, then read them again. Correct each sentence that the change makes untrue. Set `Merged` last. | 8 |
| `acs-slice-bound` | Give the criterion its slice. An approved criterion is superseded instead. Or record the choice to verify it at package scope only. | 9 |
| `defects-minor` | Search all of `data/` for the defect id before you ask the operator: a ruling is often in another record. Fix the quick ones. Defer the others, or propose a waiver. | 10 |
| `waivers-open-ended` | Show the operator what the waiver absorbs today. Ask for an end date or a narrower `applies_to`. It is their decision. | 10 |
| `deferred-work-reviewed` | When a trigger fired, say so. Activation is the operator's decision. When it did not, write nothing. | 11 |
| `deferred-work-carried` | Put each row to the operator: close it as `Done`, or bind the item that carries it. | 11 |
| `execution-plans-approved` | Finish the plans of the active slices, and stop for the operator's approval. | 12 |
| `requirements-wired` | Write the real edges. Use `relates_to` only when no typed relation fits. Retire a wrong edge in the same change. | 13 |
| `lessons-confirmed` | Walk through each proposed lesson with the operator. They approve, reject or refine it. Never approve one yourself. | 14 |
| `prose-ids-resolve`, `prompt-ids-resolve` | Correct the id, or record the missing row. Correct an immutable row by supersession, never by an edit. | 16, 17 |
| `feedback-unanswered` | Set it to `Resolved` when the maintainer answered. `Rejected` needs the operator's word. Otherwise carry it and say so. | 18 |
| `handoff-current` | Write the handoff last, at the end of the session. Correct a stale one with a new entry. | 19 |
| `handoff-repeated` | Measure each repeated line again at its source. Do not reword a line to clear the rule. | 20 |
| `lessons-stranded` | On the operator's word, fill `superseded_by` or `upstreamed_to` on the skill row. The lessons stay `Promoted`. | 21 |
| `prose-plain-english` | Write new text in plain English. Do not rewrite old rows on your own: see `ste-rewrite` below. | 22 |
| `register-entries-conform`, `declared-attributes` | Correct the values of the row. Change a declaration only on the operator's word. | 23, 25 |
| `blocks-lifted` | Start the work, or record what it waits on now as a new edge. Keep the old edge. | 24 |
| The end of the sweep | Write one `note` journal entry with the tally. Judge the rules again, and report what waits for the operator. | 26 |

A waiver is the operator's only. Never write one without their words.
(`register-liveness`, "Register liveness: work the amber list", step 10)

**What does not carry over:** the engine that lists the findings, and step 15 (`lessons-note-budget`).
That step limits the lessons in a note that the plugin writes. Both are [not in this export](not-in-this-export.md).

## release-close-out

This skill closes a release for the whole package. Nothing that blocks stays open without a record,
and each human decision is taken.

**When to use it:** to close out a release.

**The rules that still hold:**

- Read the approved prompt rows with `release-close-out` in `plugin_skill`.
  (`release-close-out`, "Release close-out: package scope, blocking-clean", step 1)
- Judge the package rules of [readiness.md](readiness.md). Resolve every blocking failure before
  anything else.
  (`release-close-out`, "Release close-out: package scope, blocking-clean", step 2)
  - A proposed decision or ADR is approved, rejected or superseded.
  - A criterion that is not `Met` needs a verdict with evidence, or is retired or superseded on
    purpose.
  - A critical or high defect is fixed, given a disposition or deferred. When that changes scope,
    the scope change comes first. Never lower its severity.
  - A risk is discharged by the criterion or test that proves it, only on the operator's word. Or
    you move its `risk_state` deliberately.
  - A rule that cannot be met needs a waiver, on the operator's explicit words only.
- For each expired [waiver](families/waivers.md), prefer to resolve the item now. A renewal needs
  fresh words from the operator.
  (`release-close-out`, "Release close-out: package scope, blocking-clean", step 3)
- Review each advisory finding and say what you decided. You can carry one, but not in silence.
  (`release-close-out`, "Release close-out: package scope, blocking-clean", step 4)
- Read each [execution gate](families/execution_gates.md) to the operator, and take their explicit
  decision. Write it in `outcome` and in a `gate-decision` journal entry.
  (`release-close-out`, "Release close-out: package scope, blocking-clean", step 5)
- [The gates](gates.md) must pass.
  (`release-close-out`, "Release close-out: package scope, blocking-clean", step 6)
- Write the release notes from [the journal](../data/progress_entries.md) since the last release.
  Bind the release commit to the phase and to the main entities. Commit `data/` with the release.
  (`release-close-out`, "Release close-out: package scope, blocking-clean", steps 7 and 8)

One recorded fact about the engine: `ready` is false while a blocking rule is `indeterminate`.

**What does not carry over:** the HTML review page that ships with the release, and the check that it
is current. They are [not in this export](not-in-this-export.md).

## skill-promote

This skill turns approved lessons into a skill file that an agent loads in each later session. It is
an interview: the operator decides at every step, and you never promote on your own.

**When to use it:** when the operator asks to distil confirmed lessons into a skill.

**The rules that still hold:**

- Group the approved [lessons](../data/lessons.md) by theme, and propose the groups. One strong
  lesson is a legal group. Stop: the operator picks. Then read the approved prompt rows with
  `skill-promote` in `plugin_skill`.
  (`skill-promote`, "Promote lessons into a reusable skill", step 1)
- Ask the operator for the name, the trigger, the limits, what stays in the lessons, and the level.
  The level is `project` by default, or `user`.
  (`skill-promote`, "Promote lessons into a reusable skill", step 2)
- Draft the file: its name, its trigger and the procedure, with the ids of the source lessons.
  Nothing in it goes past what the operator approved. Stop: the operator approves the content.
  (`skill-promote`, "Promote lessons into a reusable skill", step 3)
- Write the approved file. From then on, it belongs to the operator.
  (`skill-promote`, "Promote lessons into a reusable skill", step 4)
- Create the [skill](families/skills.md) record. Then set each lesson to `Promoted`, link the skill
  in `promoted_to`, and change no content cell. The approval of step 3 is the operator's word for it.
  (`skill-promote`, "Promote lessons into a reusable skill", step 5)
- Write a `note` journal entry with the skill, its level and the lessons. A new distillation is a new
  skill record that supersedes the old one.
  (`skill-promote`, "Promote lessons into a reusable skill", step 7)
- When the file contradicts its lesson, the operator edits the file by hand. When the file names a
  rule or a tool that changed, show it to the operator and edit on their word. In both cases, add a
  `correction` journal entry. The skill record stays as it is in the first case.
  (`skill-promote`, "After the ceremony: three cases the record must survive (v5.1)")
- When a plugin skill carries the same procedure, keep both while the project's one adds something.
  Otherwise set the record to `Obsolete` on the operator's word, and name the plugin skill in
  `upstreamed_to`.
  (`skill-promote`, "After the ceremony: three cases the record must survive (v5.1)")

**What does not carry over:** three parts. Step 6 writes the plugin's note again. A scan looks for stale
names in a skill file. The HTML page shows the promoted lessons. They are [not in this export](not-in-this-export.md). The journal
row that the engine writes for a promotion is yours to write: see [lessons](families/lessons.md).

## ste-rewrite

This skill rewrites the prose of existing records into plain English, in small batches. You propose
the text before and after, and the operator decides on each row.

**When to use it:** when the operator wants the texts rewritten that `prose-plain-english` names.

**The rules that still hold:**

- The rule `prose-plain-english` of [readiness.md](readiness.md) sets the scope. Never touch a text
  that it does not name. Read the approved prompt rows with `ste-rewrite` in `plugin_skill`.
  (`ste-rewrite`, "Plain-English rewrite - the record's prose, batch by batch, on the operator's word", step 1)
- Read each named record whole, from its own file and not from the family table.
  (`ste-rewrite`, "Plain-English rewrite - the record's prose, batch by batch, on the operator's word", step 2)
- Take ten texts at most. For each, show the id and column, the text before, the text after and the
  consequence of the write. The table below gives the path of each kind of row.
  (`ste-rewrite`, "Plain-English rewrite - the record's prose, batch by batch, on the operator's word", steps 3 and 6)
- Write one instruction in each sentence, and name the actor. Keep every hedge, and never add a fact.
  (`ste-rewrite`, "Plain-English rewrite - the record's prose, batch by batch, on the operator's word", step 4)
- **Stop for the operator's approval**, with one decision for each row. A word that they call the
  project's own becomes a [glossary term](families/glossary_terms.md), and the text keeps it.
  (`ste-rewrite`, "Plain-English rewrite - the record's prose, batch by batch, on the operator's word", step 5)
- For an immutable row, create the successor first, as `Proposed`, with every other column carried.
  Then point the old row at it and set the old row to `Superseded`. The operator approves the
  successor in their own words.
  (`ste-rewrite`, "Plain-English rewrite - the record's prose, batch by batch, on the operator's word", step 6)
- Write one `note` journal entry for each batch. Judge the rule again, and show the counts before and
  after.
  (`ste-rewrite`, "Plain-English rewrite - the record's prose, batch by batch, on the operator's word", steps 7 and 8)
- Never write a waiver for this rule, and never run a batch without the stop.
  (`ste-rewrite`, "Plain-English rewrite - the record's prose, batch by batch, on the operator's word")

| The row | The path |
|---|---|
| `Draft` or `Proposed` | Rewrite it in place. |
| An approved requirement, constraint, assumption, dependency or decision | Rewrite it in place, for punctuation or a sentence split only. A change of meaning is a new row. |
| An approved or implemented ADR, an approved criterion, an approved lesson | A superseding row, never an edit. |
| An approved criterion with a `Met` verdict, an approved lesson, a promoted lesson | Skip it by default. The operator can opt in for each row. |
| A prompt | Rewrite it in place, approved or not. |
| The latest handoff | Never edit it. It leaves the rule when the session writes its own handoff in plain English. |

**What does not carry over:** the checker that lists the texts and counts the findings, and the
refusal of a write that crosses another one. They are [not in this export](not-in-this-export.md).

## What is not on this page

Four skills of the plugin have no section here. Each needs an HTML page or a loop, and those are
[not in this export](not-in-this-export.md).

- `generate-report` refreshes the HTML review page and sums up what changed for the operator.
- `loop-guard` holds the stop conditions that an unattended loop reads before each pass.
- `loop-iteration` is the repeated prompt of such a loop: one automatic pass over one work item.
- `standup` drafts a report of what was done, the challenges and decisions, and what comes next.

The skill `tamheed` is the method itself. It has its own page, [method.md](method.md).
