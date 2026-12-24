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
  commit. The [journal entry](families/progress_entries.md) has the event type `work-done`, the work
  item or the criterion in `subject_id`, and `agent:<session>` in `actor`. The verdict names who
  verified it, the method and the commit. [operations.md](operations.md) says how to write all three.
  (`slice-kickoff`, "Slice kickoff: start the next slice, plan-first", step 5)
- Fill `phase_id` and `slice_id` in that entry too. The test "has this slice started" reads
  `slice_id`. (`progress-sync`, "Progress sync: record what actually happened", step 2)
- Record what you discover. A defect or a deviation needs its row first. Work out of scope becomes
  a [deferred-work](families/deferred_work.md) row with a trigger. For a real ambiguity, write an
  [open question](families/open_questions.md) and the marker `[NEEDS-CLARIFICATION: OQ-NNN]` at
  the spot. Never assume. The whole list of duties is in
  [What to record, and when](builders.md#What%20to%20record,%20and%20when).
  (`slice-kickoff`, "Slice kickoff: start the next slice, plan-first", step 6)
- Set a finished work item to `Review`, not to `Implemented`. `Review` claims that the work is
  done, and readiness counts it as open. Then comes the slice review.
  (`slice-kickoff`, "Slice kickoff: start the next slice, plan-first", step 7)
- A work item that you claim done names the criteria that it satisfies. If it has none, record why
  and cite the ruling. Without that, nobody can review it.
  (`package-writes`, "12. Coupled rows move in one batch")

**What does not carry over:** the tool calls. By hand, you open the family table and then the record
files ([how to read](operations/tool-entity_query.md)), and you check each gate with
[gates.md](gates.md).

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
  [entry](families/progress_entries.md) of type `transition`. Put the slice in `subject_id`, fill
  `phase_id` and `slice_id`, and write `agent:<session>` in `actor`.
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

Another fact is about the engine, and it is not a rule of this skill. The report of a slice lists each
[execution gate](families/execution_gates.md) whose `applies_to` names that slice. A person answers
these gates, but the list never changes `ready` and never stops the close
([the rule](readiness/slice-human-required.md)).

**What does not carry over:** the HTML review page is [not in this export](not-in-this-export.md).
Three other parts have a step by hand:

- For the export file with its digest, [name the commit that you read](operations/tool-entity_export.md).
- For the guard on the transition, [test the blocking rules yourself](operations/close-needs-readiness.md).
- No tool moves a requirement when its criteria are met: [do it yourself](operations/requirement-auto-advance.md).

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
- Read each [execution gate](families/execution_gates.md) of the phase to the operator: the ones that
  name the phase in `applies_to`. Take their explicit decision. Write it in `outcome`, and add a
  `gate-decision` journal entry with the gate in `subject_id`. Write `Hold` for a no-go that will be
  put again.
  (`phase-close`, "Phase close: the guarded exit, done deliberately", step 5)
- Only then set the phase to `Implemented`. When a rule fails, the blocker is real. A waiver for
  one item, or a force for the whole transition, needs the operator's explicit words.
  (`phase-close`, "Phase close: the guarded exit, done deliberately", step 6)
- Check [the gates](gates.md), then write a closing [entry](families/progress_entries.md) of type
  `transition` that sums up the phase. Put the phase in `subject_id`, and `agent:<session>` in
  `actor`.
  (`phase-close`, "Phase close: the guarded exit, done deliberately", step 7)

The same recorded fact holds here: an `indeterminate` blocking rule makes `ready` false, but only a
`fail` stops the close.

**What does not carry over:** the HTML page is [not in this export](not-in-this-export.md). No guard
refuses the transition here, so [test the blocking rules yourself](operations/close-needs-readiness.md).
No server writes the audit row of a force, so [write that row yourself](operations/forced-close-journal.md).

## progress-sync

This skill records what happened after some work, so that the records match the project.

**When to use it:** after implementation work.

**The rules that still hold:**

- Read the approved prompt rows with `progress-sync` in `plugin_skill`.
  (`progress-sync`, "Progress sync: record what actually happened", step 1)
- Write one [journal entry](families/progress_entries.md) for each meaningful unit of work. Make it
  concrete, not a summary. Its event type is `work-done`. Put the work item or the criterion in
  `subject_id`. Fill `phase_id` and `slice_id`, and write `agent:<session>` in `actor`. Set a work
  item that you believe finished to `Review`. Read the record again first, and leave its other cells
  as they are.
  (`progress-sync`, "Progress sync: record what actually happened", step 2)
- Bind each commit to the entities that it satisfies, as [operations.md](operations.md) says.
  (`progress-sync`, "Progress sync: record what actually happened", step 3)
- Write a verdict for each criterion that you can now verify. Never record `Met` without pointing
  at the proof.
  (`progress-sync`, "Progress sync: record what actually happened", step 4)
- When scope changed, write the proposed scope change first, with its edges to the affected rows.
  Use `amends` for an exception to a decision or an ADR. After the operator approves it, change the
  rows and read them again. Set it to `Merged` last. The steps are in
  [builders.md](builders.md#The%20steps%20of%20a%20scope%20change).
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

One fact about the engine: an entry with no event type becomes a `note`. The rule
[`handoff-current`](readiness/package-handoff-current.md) counts `work-done` and `transition` only,
so it does not see work that you record as a `note`.

**What does not carry over:** the HTML page is [not in this export](not-in-this-export.md). No store
checks that a write changed no other column, so [compare the file yourself](operations/unchanged-cells-proved.md).
After each write, rebuild the built text by the rule in [format.md](format.md).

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
- Close the loop. Write a verdict for each affected criterion, with the test as evidence, who verified
  it, the method and the fix commit. Bind that commit to the defect and to the criterion. Change the
  status of the defect. Read its prose again in the same write, so that no sentence still reads as
  open work.
  (`defect-triage`, "Defect triage: register FIRST, then fix", step 6)
- Write a [journal entry](families/progress_entries.md) for the whole event. It has the event type
  `work-done`, the defect in `subject_id` and `agent:<session>` in `actor`.
  (`defect-triage`, "Defect triage: register FIRST, then fix", step 6)
- Fill `phase_id` and `slice_id` in that entry too.
  (`progress-sync`, "Progress sync: record what actually happened", step 2)
- A ruling of the operator about the defect is a [decision](families/decisions.md) record with a
  `relates_to` edge. It is never prose inside the closed defect.
  (`defect-triage`, "Defect triage: register FIRST, then fix", step 6)
- When the defect taught a class of mistake, record a proposed lesson with a `learned_from` edge.
  Then check [the gates](gates.md), and report what changed.
  (`defect-triage`, "Defect triage: register FIRST, then fix", steps 7 and 8)

**What does not carry over:** the engine refuses a new row whose id exists already, and this folder
does not. A new file over an old one destroys the old record. So look in
[the defects](../data/defects.md) first, and choose the id by [this step](operations/new-id-is-free.md).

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
| Work that nobody recorded | A [journal entry](families/progress_entries.md) for each unit, with the event type `work-done` and `agent:<session>` in `actor`. Name the work in `subject_id`, and its `phase_id` and `slice_id`, as `progress-sync` says above. Then a binding for each orphan commit, and a verdict for each criterion that was really verified. |
| A wrong older journal entry | A new entry that names it in `corrects`. Never edit the journal. |
| A new requirement | Its trace edges, now. |
| A durable lesson | A proposed lesson with a `learned_from` edge. The operator confirms it later. |
| A real ambiguity | An open question with an owner and a date, and its marker at the exact spot. Never a guessed record. |

- Then check [the gates](gates.md) and the package rules of [readiness.md](readiness.md). Report
  what you recorded and what now blocks. Remind the operator to commit `data/`. On this folder,
  [commit `index.md` with it](operations/tool-package_close.md): its counts and its handoff link are
  built text.
  (`drift-register`, "Drift register: everything the package does not know yet", steps 4 and 5)

**What does not carry over:** two lists that the tools make. You make them by hand:

- **The bound commits.** Search the record files under `../data/progress_entries/`, one
  `<name>.md` for each entry. A binding keeps its commit in the custom field `ref`
  ([the cells](operations/bind-journal.md)). Do not search the family table: it shows that cell as
  `[(fields)]` only, and a bound commit then looks like drift. Search for the short sha and for the
  full sha of each commit, because the field holds the form that its writer gave.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover", step 5)
- **The unwired requirements.** Read [the edges](../data/trace-edges.md), and test
  [`requirements-wired`](readiness/rule-requirements-wired.md).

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
- After approval, keep this order. Set the row to `Activated`. Create its work items or slices, each
  with its `phase_id` and `slice_id`. Write their trace edges. Add a `carries` edge from each new work
  item to the deferred row. Set the scope change to `Merged` last.
  (`replan-deferred`, "Replan deferred work: activate what fired", step 4)
- When every work item that carries the row is `Implemented`, the row is `Done`. Nothing writes that
  status for you.
  (`replan-deferred`, "Replan deferred work: activate what fired", step 4)
- Check that the new scope breaks no [gate](gates.md). Report what was activated before you execute
  any of it.
  (`replan-deferred`, "Replan deferred work: activate what fired", step 5)

One fact about the engine: a work item with an empty `slice_id` is in no slice. The slice rule
[`wbs-done`](readiness/slice-wbs-done.md) then does not see it.

**What does not carry over:** the tool calls. [builders.md](builders.md#The%20recipes) gives each write
by hand, and [gates.md](gates.md) gives each gate.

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
| `open-questions-overdue`, `open-questions-resolved` | Take the overdue ones first. Answer, set a new date, or record the cost of the silence as a risk. A question with no owner or date receives both. Never move a date only to clear the finding: see below the table. | 3 |
| `assumptions-current` | Check that it still holds, then set a new date. If not, record the risk or the scope change, and set the assumption to `Rejected`. | 4 |
| `risk-liveness` | Give each risk that the rule lists an owner and a response strategy. Fill `probability` and `impact` first when every open risk lacks them. | 5 |
| `hypotheses-measurable` | Set the metric and the threshold before the experiment runs, or go back to `Draft`. | 6 |
| `decisions-look-architectural` | Is it hard to reverse, broad or debated again? Then draft an ADR, and link it in `promoted_to` of the decision: the rule reads that cell. Stop for the operator's approval before the ADR leaves `Proposed`. If not, say why in `rationale`. | 7 |
| `scope-changes-merged` | Change the rows that the edges name, then read them again. Correct each sentence that the change makes untrue. Set `Merged` last. | 8 |
| `acs-slice-bound` | Give the criterion its slice. An approved criterion is superseded instead, and its status alone does not clear the finding: see below the table. Or record the choice to verify it at package scope only. | 9 |
| `defects-minor` | Search all of `data/` for the defect id before you ask the operator: a ruling is often in another record. Fix the quick ones. Defer the others, or propose a waiver. | 10 |
| `waivers-open-ended` | Show the operator what the waiver absorbs today. Ask for an end date or a narrower `applies_to`. It is their decision. | 10 |
| `deferred-work-reviewed` | When a trigger fired, say so. Activation is the operator's decision. When it did not, write nothing. | 11 |
| `deferred-work-carried` | Put each row to the operator: close it as `Done`, or bind the item that carries it. | 11 |
| `execution-plans-approved` | Finish the plans of the active slices, and stop for the operator's approval. | 12 |
| `requirements-wired` | Write the real edges. Use `relates_to` only when no typed relation fits. Retire a wrong edge in the same change. | 13 |
| `lessons-confirmed` | Walk through each proposed lesson with the operator. They approve, reject or refine it. Never approve one yourself. For an approval, read the record again and change no content. Write `confirmed_by` in the same write, never later. [The lessons page](families/lessons.md) has the steps. | 14 |
| `lessons-superseded-binding` | A link in `superseded_by` retires nothing by itself. The old lesson binds until its status is `Superseded`. The engine sets that status when the operator approves the successor. Here you set it, on the operator's word. | 14 |
| `lessons-note-budget` | The plugin's own note is not in this folder. Use [the rule](readiness/package-lessons-note-budget.md) as a limit for the lessons that your own agent file always loads. Put the lessons past the limit to the operator: promote them into a skill, or unpin them. | 15 |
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

A due date that turns a rule red is the control at work. Check the row again, and write the new date
from that act. (`package-writes`, "11. Never manufacture a status, and never trust a global rename")

One fact about the engine: the rules about criteria do not read the status. They read `retired_in`. A
`Superseded` criterion with an empty `retired_in` still counts in
[`acs-slice-bound`](readiness/package-acs-slice-bound.md) and in
[`acs-met`](readiness/rule-acs-met.md). The second one blocks when the latest verdict is not `Met`. Fill
`retired_in` through a scope change: stage 21 of [method.md](method.md) gives the steps.

**What does not carry over:** the engine that lists the findings. You test each rule by hand with
[readiness.md](readiness.md).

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
    purpose. The engine reads `retired_in` and not the status. So a superseded criterion with an empty
    `retired_in` still blocks in [`acs-met`](readiness/rule-acs-met.md). Stage 21 of
    [method.md](method.md) gives the steps of the scope change that fills it.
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
- Read each [execution gate](families/execution_gates.md) of the package to the operator: the ones
  whose `applies_to` is empty ([the rule](readiness/rule-human-required.md)). Take their explicit
  decision. Write it in `outcome` and in a `gate-decision` journal entry.
  (`release-close-out`, "Release close-out: package scope, blocking-clean", step 5)
- [The gates](gates.md) must pass.
  (`release-close-out`, "Release close-out: package scope, blocking-clean", step 6)
- Write the release notes from [the journal](../data/progress_entries.md) since the last release.
  Bind the release commit to the phase and to the main entities. Commit `data/` with the release.
  On this folder, [commit `index.md` with it](operations/tool-package_close.md).
  (`release-close-out`, "Release close-out: package scope, blocking-clean", steps 7 and 8)

One recorded fact about the engine: `ready` is false while a blocking rule is `indeterminate`.

**What does not carry over:** the HTML review page that ships with the release is
[not in this export](not-in-this-export.md). So the check that the page is current falls away too.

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

**What does not carry over:** the HTML page is [not in this export](not-in-this-export.md). Three other
parts have a step by hand:

- For the plugin's note of step 6, [change your own agent file](operations/tool-handoff_emit.md).
- For the scan for old names, [read each skill file](operations/tamheed_server-handoff_emit-file_read-4.md)
  and tell the operator what is out of date.
- The journal row that the engine writes for a promotion is yours to write: see
  [lessons](families/lessons.md).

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
- For a lesson, `register-liveness` and the engine have another order. The old lesson stays `Approved`
  until the operator approves its successor, and only then becomes `Superseded`. Keep that order for a
  lesson, so that one of the two always binds.
  (`register-liveness`, "Register liveness: work the amber list", step 14)
- A criterion with a `Met` verdict starts its successor unverified. `acs-met` reads the successor as
  open until a new verdict. Show that to the operator as the consequence of the write.
  (`ste-rewrite`, "Plain-English rewrite - the record's prose, batch by batch, on the operator's word", step 3)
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

The engine still counts an old criterion while its `retired_in` is empty: see
[`acs-met`](readiness/rule-acs-met.md), and stage 21 of [method.md](method.md) for the steps.

**What does not carry over:** two parts, each with a step by hand. No checker lists the texts, so
[test the rule yourself](readiness/package-prose-plain-english.md). No store refuses a write that
crosses another one, so [read each file again before you change it](operations/files-moved-under-writer.md).

## What is not on this page

Four skills of the plugin have no section here. Two of them write an HTML page, which is
[not in this export](not-in-this-export.md):

- `generate-report` refreshes the HTML review page and sums up what changed for the operator.
- `standup` drafts a report of what was done, the challenges and decisions, and what comes next.

The other two serve an unattended loop, and this folder has no loop:

- `loop-iteration` is the repeated prompt of such a loop: one automatic pass over one work item.
- `loop-guard` holds the stop conditions of the loop. Most of them need no engine, so they stand below.

The skill `tamheed` is the method itself. It has its own page, [method.md](method.md).

### When to stop a repeated task

These rules hold when you repeat a task with nobody beside you. Test them at the start of each pass,
and before you close a slice. Stop when one of them is true:

- A [gate](gates.md) that passed before now fails.
  (`loop-guard`, "Loop guard: the brake for fully-auto execution", step 1)
- The same criterion is `Not-met` two times in a row.
  (`loop-guard`, "Loop guard: the brake for fully-auto execution", step 2)
- A scope change is necessary. Scope is a human decision, so record nothing for it and stop.
  (`loop-guard`, "Loop guard: the brake for fully-auto execution", step 3)
- A blocking rule of [readiness.md](readiness.md) fails at the close of a slice or a phase. Show the
  failed rules word for word. A waiver and a force are the operator's alone.
  (`loop-guard`, "Loop guard: the brake for fully-auto execution", step 4)
- The count of open defects grew by more than two in one pass.
  (`loop-guard`, "Loop guard: the brake for fully-auto execution", step 5)
- Two passes in a row gave nothing worth a journal entry.
  (`loop-guard`, "Loop guard: the brake for fully-auto execution", step 6)

When you stop, write a last [journal entry](families/progress_entries.md) of the type `escalation` with
the reason, and report what caused it. The operator starts the task again after they resolve it. Never
start again on your own. You can record a lesson as `Proposed`, but never approve or promote one.
(`loop-guard`, "Loop guard: the brake for fully-auto execution")

Step 7 of that skill is about an error of the store, and this folder has no store. The nearest case
here is [a file that changed under you](operations/files-moved-under-writer.md): stop and read it again.
