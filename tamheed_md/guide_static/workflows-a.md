# Workflows

Tamheed is a plugin that keeps a project record. Its skills tell an agent how to work with
that record. A workflow on this page is one such skill, in words. This folder holds the record
and not the plugin.

No tool checks your work here. You keep each rule by hand. Most skills of the plugin have a
section on this page. The end of the page names the skills that have none. For the planning
skill, read [method.md](method.md).

Each section has the same four parts:

1. What the skill is for.
2. When to use it.
3. The rules that still hold on this folder. Each one ends with its source: the skill, and the
   heading of the section that holds the rule. Some sources also give a step number.
4. What does not carry over: the parts that need the engine, and the page that holds the step by
   hand where one exists.

The lists of rules are a selection. Each skill holds more rules than its section here.

What you must record, and at which moment, is a table of its own:
[What to record, and when](builders.md#What%20to%20record,%20and%20when). Each row of it binds you.

Three pages say how to do what the rules ask:

- [format.md](format.md) says how to write a file, and which built text to rebuild after it.
- [operations.md](operations.md) says what each write must change.
- [builders.md](builders.md) says how to start a session, read the folder with a program, change
  it by hand, record your work, and check the folder.

An approval, a waiver, a forced transition and a ruling need the words of the operator. The
operator is the person who owns the decisions of the project. No file gives you those words.

## package-writes

**What it is for.** This skill keeps a write from losing something on its way into the record.
It also guards the places where the record and git meet. No gate finds these faults.

**When to use it.** Use it before each write to `data/`. Use it before a git operation that
touches the folder. Use it before you write a commit sha, or a claim that you wrote a record.

**The rules that still hold**

- Give a value to each column that must have one. `reference/rules.json` marks it with
  `notnull`. (`package-writes`, "1. Send rows the store can verify")
- Before you write a new record, look for a file with that id. A write under a used id replaces
  the old record in silence. (`package-writes`, "1. Send rows the store can verify")
- After each write, read what changed in the file. A length that you did not intend is a lost
  paragraph. (`package-writes`, "1. Send rows the store can verify")
- Never edit an approved ADR, acceptance criterion or lesson. Write a new record that
  supersedes it. (`package-writes`, "1. Send rows the store can verify")
- Remove a wrong relation in the same change that adds the correct one, and record it in the
  journal. A new relation never replaces an old one by itself.
  (`package-writes`, "1. Send rows the store can verify")
- Copy long text from its source. Never type it again. Then compare the two texts with a
  program, not by eye. (`package-writes`, "2. Move payloads by paste, never by hand, and verify every field the same way")
- When you correct more than one record, save the old files first. Then read each record again
  and work out its expected value from the source.
  (`package-writes`, "2. Move payloads by paste, never by hand, and verify every field the same way")
- Some columns take only the values of a set. `allowed_values` in `reference/rules.json` lists
  them. Put any other word in the evidence or in the prose.
  (`package-writes`, "3. Read the store through the tools, at any size")
- Run `git status --porcelain -uall` immediately before you change branch, stash or reset. Any
  output is a stop: commit it first on the branch that you are on.
  (`package-writes`, "4. Check the tree AT the branch operation, not from memory of having committed")
- After the journal entry that binds a commit, commit again. That last commit stays unbound by
  rule. (`package-writes`, "4. Check the tree AT the branch operation, not from memory of having committed")
- Before a new branch, make sure that your branch and its remote hold the same commits. Ask the
  operator about a branch or a pull request that the handoff does not explain.
  (`package-writes`, "5. Branch from what the remote has")
- Write a sha into a record only when the commit is on the remote. After a change of history,
  check each sha again. (`package-writes`, "6. Write a sha into a row only once the commit is on the remote")
- Before a commit message says that you wrote a record, read that record again.
  (`package-writes`, "7. A commit message may claim only writes you have re-read")
- Retire a document section with the status `Superseded` or `Obsolete`. Never empty it.
  (`package-writes`, "7b. Retire a section, never blank it")
- Give a new type of project record its own [register](families/registers.md). Change its
  declared fields only on the operator's word.
  (`package-writes`, "7c. A project record type takes a register, never a borrowed family")
- Apply a [scope change](families/scope_changes.md) to every record that its relations name.
  Read those records again. Only then set it to `Merged`.
  (`package-writes`, "8. Set a scope change to `Merged` last")
- To find work with no record, sort the unnamed commits by their paths. Only a commit that
  touches source or tests counts. Name it and let the operator decide. Never invent a verdict.
  (`package-writes`, "9. Cross-check git against the package by classifying, never by counting")
- Each approval, waiver, forced transition and `go_no_go` value is the operator's explicit
  words from this session. (`package-writes`, "10. The lock and the operator's word")
- Write a status from evidence, never to make a rule pass. Never lower the severity of a defect
  to clear a blocking rule. (`package-writes`, "11. Never manufacture a status, and never trust a global rename")
- When a due date passes, check the record again and write the new date from that check. Never
  move or clear a date only to clear a finding.
  (`package-writes`, "11. Never manufacture a status, and never trust a global rename")
- After you rename something, search every family for the old text and read each hit.
  (`package-writes`, "11. Never manufacture a status, and never trust a global rename")
- When you change the status of a requirement, check its
  [deferred work](families/deferred_work.md) at the same time. No rule compares the two.
  (`package-writes`, "12. Coupled rows move in one batch")
- When a work item is done, close its deferred work in the same change. It never closes itself.
  (`package-writes`, "12. Coupled rows move in one batch")
- A [work item](families/wbs_items.md) that you claim as done "names the acceptance criteria it
  satisfies". If it has none, record why and cite the ruling. The skill names no field for this.
  Without it, nobody can review the item. (`package-writes`, "12. Coupled rows move in one batch")
- A [test](families/tests.md) record that exists only to satisfy a trace gate says so in its own
  text: the test is planned and not written. (`package-writes`, "12. Coupled rows move in one batch")
- The last finished work item does not close its [slice](families/slices.md). `Review` claims
  that the work ended. `Implemented` is the operator's verdict.
  (`package-writes`, "12. Coupled rows move in one batch")

**What does not carry over.** The flags of the write tools, the hash of a written row, the lock
and the review page need the engine. They are [not in this export](not-in-this-export.md). The
queries need it too, and [tool-entity_query](operations/tool-entity_query.md) gives the step by
hand. For the entry that binds a commit, follow [bind-journal](operations/bind-journal.md).

## reading-the-record

**What it is for.** This skill makes you read a record before you say what it holds. A memory
or a summary of a record is often nearly right, and no check finds the difference.

**When to use it.** Use it before you write or act on a claim about a record that you have not
just read. Use it before you call a status or a number stale. Use it before you say that no
record exists.

**The rules that still hold**

- Name the record that must exist for your claim to be true. If you cannot name one, say that
  the claim has no source. Step 1. (`reading-the-record`, "The procedure")
- Open the file of the record and read the column that you talk about. A search over the file
  can match old words that a custom field keeps. Step 2. (`reading-the-record`, "The procedure")
- Search two times: one time for the id, and one time for the words. A record can discuss a
  thing and never name its id. Step 3. (`reading-the-record`, "The procedure")
- Search the closed [defects](families/defects.md), the closed
  [deferred work](families/deferred_work.md) and the [journal](families/progress_entries.md)
  too. Rulings are often there and in no decision. Step 4. (`reading-the-record`, "The procedure")
- To claim that nothing does a thing, search for the shape of a denial, such as `none`,
  `nothing` or `not scheduled`. Step 5. (`reading-the-record`, "The procedure")
- Read the hits and do not count them. "Needed a decision" with "DECIDED" after it is history.
  Step 6. (`reading-the-record`, "The procedure")
- Check a premise that you inherited against the thing itself. Step 7.
  (`reading-the-record`, "The procedure")
- A [lesson](families/lessons.md) binds you by its `Approved` status. It binds also when no
  note or agent file lists it. (`reading-the-record`, "The procedure")
- Before you call a value stale, ask what it would be if everyone had obeyed the ruling. When
  that equals what you see, the record is right.
  (`reading-the-record`, "Before you call something stale")
- A status can be deliberate and not late. When a whole group has one status, that is the sign of
  a decision. Before you correct it, check if a constraint of the store reads that status.
  (`reading-the-record`, "Before you call something stale")
- Never make a change that you cannot undo on a cause that you did not verify.
  (`reading-the-record`, "Before you call something stale")
- A decision that closes a record does not change that record. A person must move it.
  (`reading-the-record`, "Before you call something stale")
- Before you measure, read the conditions in the text of the requirement. Check that the
  mechanism it names exists in the code. If it does not, stop: you found a defect.
  (`reading-the-record`, "Before you measure")

**What does not carry over.** The query tool, its search and the emitted note need the engine.
Search the files under `data/` instead, as [tool-entity_query](operations/tool-entity_query.md)
says. Write your own note by [tool-handoff_emit](operations/tool-handoff_emit.md). The page
[not-in-this-export.md](not-in-this-export.md) lists what else this folder lacks.

## operator-interview

**What it is for.** This skill tells you how to put a decision in front of the operator. It
prevents three faults: a stop that nobody sees, a question that nobody can answer, and a
decision that rests on a false sentence.

**When to use it.** Use it when something needs the operator: a decision, an action, a
confirmation, an approval or a ruling. Use it before you rely on an earlier answer.

**The rules that still hold**

- These acts are the operator's alone:
  - The approval or the promotion of a [lesson](families/lessons.md), and its move off
    `Approved`. Also a change of its `superseded_by` while it binds.
  - The confirmation of a [feedback](families/feedback.md) record. Also its withdrawal or its
    edit while it binds, and a new record of the kind `local-tool`.
  - Each step of the promotion of a skill.
  - The `go_no_go` value of the package.
  - A forced move to `Implemented`.
  - A [waiver](families/waivers.md).
  - The approval of a [scope change](families/scope_changes.md) before you apply it.

  Never supply the word because a step expects it. (`operator-interview`, "What is theirs alone")
- Ask in the same turn in which you find the decision. Put all open decisions in one interview.
  Step 1. (`operator-interview`, "The procedure")
- Do the homework first. Never ask what the project or the record already answers. Step 2.
  (`operator-interview`, "The procedure")
- Put one decision in each question, in plain words, with an example of each option. State the
  risk of an option inside that option. Step 3. (`operator-interview`, "The procedure")
- Mark one option as your recommendation and give its reason, unless the operator turned that
  off. It is never an approval. Step 3. (`operator-interview`, "The procedure")
- Quote the text of each record beside its id. Copy that text and do not write it in your own
  words. Step 4. (`operator-interview`, "The procedure")
- Check your own sentences. Label what is your reading and what you did not measure. Prove the
  premise of an option before you offer it. Step 5. (`operator-interview`, "The procedure")
- Never use an earlier answer as consent for a new action. But do not ask again about a settled
  ruling, unless its premise moved. Name that premise. Step 6.
  (`operator-interview`, "The procedure")
- Record a standing instruction on how to ask as a [decision](families/decisions.md), in the
  operator's own words. Step 6. (`operator-interview`, "The procedure")
- Before an act that destroys something or leaves your machine, ask in words. Give the exact
  command and say what it destroys. (`operator-interview`, "What you cannot see")
- For an act that does NOT destroy anything, one refusal is not a limit on what you can do. Never
  record such a limit without a test. For an act that destroys something, the rule above holds: ask
  in words first.
  (`operator-interview`, "What you cannot see")

**What does not carry over.** The interview page, its two tools and its answer files need the
plugin. So do the confirm flags of the tools. They are
[not in this export](not-in-this-export.md). Ask in the session itself.

## session-handoff

**What it is for.** A handoff is one journal entry that says where a session stopped. The next
agent reads it first. It keeps what a summary of the session loses.

**When to use it.** Write it before your context is compacted, at the end of a session, and
when another agent takes over. Write one also when the journal moved past the last handoff.

**The rules that still hold**

- Write one record in `data/progress_entries/` with the event type `handoff`. Keep it under 25
  lines and 4,000 characters. (`session-handoff`, "The shape: five short sections, ids not rows")
- Use five short sections, in this order:
  1. Resume at: the next action.
  2. In flight: the ids whose state is not settled.
  3. Awaiting the operator: each open question, word for word, with its options.
  4. Verified facts: each fact with the command or the read that measured it.
  5. Do not carry: finished work, and the rulings of this session by decision id.

  (`session-handoff`, "The shape: five short sections, ids not rows")
- Write it last, after the final change to the other records. (`session-handoff`, "The rules")
- Take each number from a read that you made after the last change. (`session-handoff`, "The rules")
- State only what is true at that moment. Name a later commit as a step that follows, never as
  done. (`session-handoff`, "The rules")
- Measure again each line that you carry from the last handoff. If you cannot, mark it
  `carried, not re-measured`, with its source and the date of the last read.
  (`session-handoff`, "The rules")
- That mark lasts one handoff. When a line arrives with the mark, measure it before you write it
  again. If you cannot, move it to an [open question](families/open_questions.md) with an owner
  and a date. (`session-handoff`, "The rules")
- Write ids, and never copy the text of a record. (`session-handoff`, "The rules")
- Never edit a handoff. Write a `correction` entry whose `corrects` names it, or write a newer
  handoff. (`session-handoff`, "The rules")
- Write state, and no command to the reader. (`session-handoff`, "The rules")
- Keep this order at the end: the status changes, the handoff, the commit, and the entry that
  binds that commit. Then commit that entry too. A checkout can destroy what you did not commit.
  (`session-handoff`, "The rules")

After the write, rebuild the built text that [format.md](format.md) lists for a new entity. For a
handoff, rebuild `start-here` too. That block is in `index.md`, so commit `index.md` together with
`data/`. Two readiness rules read the handoffs:
[handoff-current](readiness/package-handoff-current.md) and
[handoff-repeated](readiness/package-handoff-repeated.md).

**What does not carry over.** The export of the review page is
[not in this export](not-in-this-export.md). Three more parts need the plugin, and each has a step
by hand:

- The resume block: [tool-server_info](operations/tool-server_info.md).
- The session hook:
  [Start each session the same way](builders.md#Start%20each%20session%20the%20same%20way).
- The screen for injected text: [g-inject](gates/g-inject.md).

## written-claims

**What it is for.** This skill keeps your prose true, on the day that you write it and later.
A wrong sentence can hold correct ids and still mislead the next reader.

**When to use it.** Use it before you write a cause, a count, a sequence, a scope, a status or
a claim that work is done. Use it when you take back a claim, and when a ruling changes what
older prose assumed.

**The rules that still hold**

- When you use a sentence again, check every claim in it and not only its number. Step 1.
  (`written-claims`, "The procedure")
- Trust the examples of a document more than the cause it states. Test that cause before you
  apply it to a new case. Step 2. (`written-claims`, "The procedure")
- Keep the limits of the source when you write that work is done. Read the source record to its
  end first. Step 3. (`written-claims`, "The procedure")
- Write a list as the search that made it: "every call site that matches this pattern". Step 4.
  (`written-claims`, "The procedure")
- When you build what the record said did not exist, search the source for that old claim. Fix
  it in the same change. Step 4. (`written-claims`, "The procedure")
- When you take back a claim, search the open change, the files it touches and the records for its
  exact words. Fix every hit in the same change. If a hit is already merged, write a
  [defect](families/defects.md) that names the file and the lines. Step 5.
  (`written-claims`, "The procedure")
- Never rewrite a pushed commit message. Say in a `correction` entry that it is wrong. Step 5.
  (`written-claims`, "The procedure")
- When a ruling changes what a word means, search for each form of that word. Change the live
  files. A dated record keeps its text, and one decision says how to read the old word now. Step 5.
  (`written-claims`, "The procedure")
- After a ruling, search for the id and for the names built on it. Read what each hit concludes.
  Step 5. (`written-claims`, "The procedure")
- Clear an obligation in the family that made it. A journal entry does not clear a clause of an
  approved decision. Step 5. (`written-claims`, "The procedure")
- Correct a [journal entry](families/progress_entries.md) with a new `correction` entry, never
  with an edit. Step 6. (`written-claims`, "The procedure")
- Fix the file that is wrong, not the link that points to it. Step 7.
  (`written-claims`, "The procedure")
- In a file that agents read before they act, write how to measure a status or a count. Do not
  write the answer. Step 8. (`written-claims`, "The procedure")
- Before you state the scope of a fix, read the condition in the code that decides it. Fix every
  member, or name those that you did not fix. Step 9. (`written-claims`, "The procedure")

**What does not carry over.** Almost all of this skill holds. Only its calls to the journal tool
need the engine. [operations.md](operations.md) gives the steps by hand. The page
[not-in-this-export.md](not-in-this-export.md) lists what else this folder lacks.

## test-evidence

**What it is for.** A test can pass and prove nothing about your code. This skill asks what the
test exercised, and from where it looked.

**When to use it.** Use it before you write a test for a refusal, a limit, an absence or an
error path. Use it before you record a `Met` verdict that rests on a test.

**The rules that still hold**

- Remove the guard and run the test. If it still passes, it does not test the guard.
  (`test-evidence`, "1. Would it fail against the defect it claims to prevent?")
- When the test fails, ask whose code made it fail. A framework can satisfy the assertion alone.
  (`test-evidence`, "1. Would it fail against the defect it claims to prevent?")
- Assert on what the reader receives: the response, the page or the log line.
  (`test-evidence`, "2. Are you asserting on the artefact the recipient reads?")
- Pair a negative assertion with proof that the code ran.
  (`test-evidence`, "3. Is the assertion NEGATIVE?")
- Make the subject inside the test. Do not pick it from shared data that can change.
  (`test-evidence`, "4. Did the test CONSTRUCT its subject, or SELECT it?")
- Prove a limit or a transaction against the system that enforces it. Prove a migration by
  running it, not by a build. (`test-evidence`, "5. Does the test's environment ENFORCE the thing under test?")
- Run a new test alone, to see which failures are its own. A test that times out never reaches
  its cleanup. (`test-evidence`, "6. Can this test damage the ones after it?")
- Coverage proves that a line ran under test. It does not prove that the product calls it.
  (`test-evidence`, "7. Reading the numbers around the test")
- In the [verdict](families/audit_verdicts.md), name the test and the run in `evidence`. Write
  `auto-test` only when the first three checks hold. The commit is on the remote.
  (`test-evidence`, "Recording the verdict")

**What does not carry over.** The tool that writes the verdict and fills its id and its time needs
the engine. [operations.md](operations.md) gives the steps by hand. The page
[not-in-this-export.md](not-in-this-export.md) lists what else this folder lacks.

## ci-evidence

**What it is for.** A claim about CI is true for one run, one event and one tree. This skill
makes you name them.

**When to use it.** Use it before you write that CI or a deploy is green, red or done. Use it
before you say why a job did not run, and before you list the gates that you ran.

**The rules that still hold**

- Write the run id and the event, never a color. After a merge, wait for the run of the target
  branch. Step 1. (`ci-evidence`, "The procedure")
- "Green" covers every workflow on that sha. A `cancelled` run did not pass. Step 1.
  (`ci-evidence`, "The procedure")
- An unfinished run is not a pass. When a network error stops your read of a run, the result is
  unknown, so read it again. Step 1. (`ci-evidence`, "The procedure")
- Know the event before you say what will run. A path filter reads one push, or the whole pull
  request. Step 2. (`ci-evidence`, "The procedure")
- Do not explain a `skipped` job from its condition alone. Check the jobs that it needs. Step 3.
  (`ci-evidence`, "The procedure")
- Make the list of gates from the workflow file. Name each step that you did not run. Step 4.
  (`ci-evidence`, "The procedure")
- A job that stopped at an early step proves nothing about its later steps. List those as not run.
  Step 4. (`ci-evidence`, "The procedure")
- Run the test of a poll loop one time by hand, and give the loop a limit. Step 5.
  (`ci-evidence`, "The procedure")
- Match a red run to a known defect by its error, its frames and its suite. Step 6.
  (`ci-evidence`, "The procedure")
- When a closed [defect](families/defects.md) comes back, write a new record. When an open
  one comes back, add the occurrence to its list. The skill names no column for that list, and the
  family has none, so keep it in a custom field. Step 7. (`ci-evidence`, "The procedure")
- Two runs of the same code that disagree are a defect, not "flaky". One more green run does not
  change that. Step 7. (`ci-evidence`, "The procedure")
- In a verdict, name the run id and the event, and give the sha that the run tested. In a
  `gate-decision` entry, name the run, the event and the tree. List the gates, with "not run"
  beside each one that you skipped. (`ci-evidence`, "Recording it in the package")

**What does not carry over.** The tools that write the verdict and the journal entry need the
engine. [operations.md](operations.md) gives the steps by hand. The page
[not-in-this-export.md](not-in-this-export.md) lists what else this folder lacks.

## measurement-evidence

**What it is for.** A measurement can run, give a true number, and still not mean what you want
to claim. This skill finds that difference before you report the number.

**When to use it.** Use it before you trust or report a scan, a zero, a green run, a coverage
number, a reproduction or a cause. Use it when two sources agree. Use it when a premise looks
impossible to test.

**The rules that still hold**

- Decide what a negative result would mean before you run the measurement.
  (`measurement-evidence`, "1. Before running it: what would a NEGATIVE mean?")
- When no observation can prove your fix wrong, it is a mitigation and not a fix. Remove the
  condition of the fault. If you can only make it less probable, say so in a
  [deferred work](families/deferred_work.md) record.
  (`measurement-evidence`, "1. Before running it: what would a NEGATIVE mean?")
- Put a fault in on purpose, see the check fail, and then remove the fault. A check over an
  empty set also passes. (`measurement-evidence`, "2. Did the instrument have a SUBJECT?")
- State what the measured set leaves out, and report that with the number.
  (`measurement-evidence`, "3. Is it the RIGHT subject?")
- When a scan gives zero for a thing that a record claims, suspect the scan first. Test it with a
  known hit from outside the set. (`measurement-evidence`, "3. Is it the RIGHT subject?")
- A hit on the wrong spelling is worse than a zero. A search for a short name also finds a longer
  one, so read the hit. (`measurement-evidence`, "3. Is it the RIGHT subject?")
- When two sources agree, ask what they share. Two scans with one blind spot are one scan.
  (`measurement-evidence`, "4. Two sources agree?")
- An equal value proves what somebody wrote, and never who wrote it. Take the identity from a
  source that carries one. (`measurement-evidence`, "4. Two sources agree?")
- Make an action depend on its measurement. A number that you read after the action is only a
  report. (`measurement-evidence`, "5. After the number is in your hand")
- When you correct a number, find each conclusion that came from the old one.
  (`measurement-evidence`, "5. After the number is in your hand")
- A reproduction confirms a fault and does not explain it. Change one thing, and say first what
  you expect. (`measurement-evidence`, "6. Cause, control and classification")
- Classify a thing from its source, never from its name or from a record about it.
  (`measurement-evidence`, "6. Cause, control and classification")
- Before you record that a premise is impossible to test, read the code that made the output.
  (`measurement-evidence`, "When a premise looks untestable")

**What does not carry over.** Nothing in this skill needs the engine. So its other rules hold here
too, and the list above is only a selection. The page
[not-in-this-export.md](not-in-this-export.md) lists what this folder lacks.

## plain-english

**What it is for.** The reader of a record cannot ask you a question. This skill gives each
sentence one meaning and one way to read it.

**When to use it.** Use it before you write a requirement, an acceptance criterion, a lesson, a
handoff, a prompt or another text that an agent acts on. Use it before you rewrite one.

**The rules that still hold**

- Text that an agent acts on obeys every rule and the word list. For text that a person reads,
  the word list is a strong default. (`plain-english`, "Two modes")
- Give one instruction in a sentence. A step has 20 words at most, and a description has 25.
  Step 1. (`plain-english`, "The procedure")
- Use the active voice and name the actor. The passive is allowed only when the actor is unknown
  or does not matter. Step 2. (`plain-english`, "The procedure")
- Do not use a semicolon. Write two sentences. Step 3. (`plain-english`, "The procedure")
- Use one word for one meaning. `plain_words` in `reference/rules.json` holds the word list. Add
  a word of the project as a [glossary term](families/glossary_terms.md). Step 4.
  (`plain-english`, "The procedure")
- Keep each hedge. "May have failed" and "failed" are two claims. Step 5.
  (`plain-english`, "The procedure")
- Keep the article, the subject and the verb. Step 6. (`plain-english`, "The procedure")
- Use a plain verb, and no marketing word. Step 7. (`plain-english`, "The procedure")
- Keep a paragraph to one topic and six sentences. Write three or more steps as a list. Step 8.
  (`plain-english`, "The procedure")
- Rewrite only the sentence that breaks a rule. Never add a fact that the source did not state.
  Step 9. (`plain-english`, "The procedure")
- Do not rewrite an existing record on your own. That is the operator's call. Step 11.
  (`plain-english`, "The procedure")

**What does not carry over.** The program that checks a file for these rules is
[not in this export](not-in-this-export.md). So read your text against the list above. The rule
[prose-plain-english](readiness/package-prose-plain-english.md) says what that program looks for.

## orient-resume

**What it is for.** This skill gives you your place in the project before any new work. You only
read until the operator confirms.

**When to use it.** Use it after a session clear, a compaction or a handover. If you never saw
this record before, use `package-onboarding`.

**The rules that still hold**

- Read the latest handoff first: the last `handoff` entry, in id order, under
  `data/progress_entries/`. [index.md](../index.md) links it, but that link is built text and can
  be old. Read its corrections too: they are the entries whose `corrects` names it. With no
  handoff, the journal is your start, and you write a handoff before you stop. Step 0.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")
- Then read each `work-done` and `transition` entry with a higher number than that handoff. They
  are the work that the handoff does not hold. Steps 0 and 4.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")
- Measure a line marked `carried, not re-measured` at its source before you act on it. Step 0.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")
- Read each Approved [prompt](families/prompts.md) whose `plugin_skill` is `orient-resume`. It
  says what is true of this project. Step 1.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")
- Apply the gates of [gates.md](gates.md), and note each one that fails. Step 3.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")
- Read each Approved [lesson](families/lessons.md). It binds this session too. Step 4.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")
- Ask the operator about each [feedback](families/feedback.md) record that is still `Proposed`.
  Never decide it. Step 4.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")
- Put each feedback record that is `Confirmed` and not yet `Reported` in your findings. The project
  still owes it to the maintainer of Tamheed. Step 4.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")
- Search the files in `data/progress_entries/` for the short sha and for the full sha of each
  recent commit. The family table does not show the `ref` field that holds it. Flag only a commit
  that touches source or tests. Say how you sorted them, also when you find none. Step 5.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")
- Name the [slice](families/slices.md) that you think is in progress, and say why. Step 6.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")
- Look for two signals that the slice started. A journal entry has its id in `slice_id`. The
  latest handoff names it. With both, resume at the handoff. With none, offer to start the slice
  with `slice-kickoff`. With one, state both facts and ask the operator. Step 7.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")
- Report in five lines: the state, the gates, the last activity, the work with no record, and
  the slice you propose. Then stop until the operator confirms. Step 7.
  (`orient-resume`, "Orient / resume: after a session clear, compaction, or handover")

**What does not carry over.** The lock is [not in this export](not-in-this-export.md). The resume
block and the server information need the plugin, and
[tool-server_info](operations/tool-server_info.md) names the files to read in their place. The
session hook needs it too. For your own start, read
[Start each session the same way](builders.md#Start%20each%20session%20the%20same%20way).

## package-onboarding

**What it is for.** This skill takes an agent that never saw this record from zero to its first
proposal. It goes deeper than `orient-resume`. You only read until the operator confirms.

**When to use it.** Use it one time, when you or a new teammate meet this record.

**The rules that still hold**

- Read each Approved [prompt](families/prompts.md) whose `plugin_skill` is `package-onboarding`.
  Step 1. (`package-onboarding`, "Package onboarding: a new agent meets the package cold")
- Read why the project exists: the charter and the executive summary, in the
  [documents](families/narrative_documents.md) and their
  [sections](families/document_sections.md). Step 2.
  (`package-onboarding`, "Package onboarding: a new agent meets the package cold")
- Read the [invariants](families/invariants.md), the [constraints](families/constraints.md), the
  approved [decisions](families/decisions.md) and the approved [ADRs](families/adrs.md). They
  are final. Never violate an invariant: that needs a new ADR. Step 3.
  (`package-onboarding`, "Package onboarding: a new agent meets the package cold")
- Read the [phases](families/phases.md), the [slices](families/slices.md) and the open
  [work items](families/wbs_items.md). Follow the links of the MVP requirements to their
  decisions, work and tests. Step 4.
  (`package-onboarding`, "Package onboarding: a new agent meets the package cold")
- Read every Approved [lesson](families/lessons.md) before you write code. Each one binds you.
  Step 5. (`package-onboarding`, "Package onboarding: a new agent meets the package cold")
- See where the project stands. Apply [gates.md](gates.md) and [readiness.md](readiness.md). Read
  the open [defects](families/defects.md) and [deferred work](families/deferred_work.md). Step 5.
  (`package-onboarding`, "Package onboarding: a new agent meets the package cold")
- Read the last 10 [journal entries](families/progress_entries.md) and the last 10
  [verdicts](families/audit_verdicts.md): those with the highest numbers. Step 5.
  (`package-onboarding`, "Package onboarding: a new agent meets the package cold")
- Read the kickoff [prompt](families/prompts.md) that `entry_point` in `data/package.md` names.
  Then read the other Approved prompts that name a skill. Step 6.
  (`package-onboarding`, "Package onboarding: a new agent meets the package cold")
- Read the table of obligations in
  [What to record, and when](builders.md#What%20to%20record,%20and%20when). Each one binds you from
  the first minute. Step 7.
  (`package-onboarding`, "Package onboarding: a new agent meets the package cold")
- Never assume when a point is unclear. Write an [open question](families/open_questions.md) with
  an owner and a date. Put `[NEEDS-CLARIFICATION: OQ-NNN]`, with its id, at the unclear place.
  Step 7. (`package-onboarding`, "Package onboarding: a new agent meets the package cold")
- Report in five lines: the project, its main invariants, the active phase and slice, the gates
  and the readiness, and your first task. Then stop until the operator confirms. Step 8.
  (`package-onboarding`, "Package onboarding: a new agent meets the package cold")

**What does not carry over.** The review page is [not in this export](not-in-this-export.md). The
queries need the engine, and [tool-entity_query](operations/tool-entity_query.md) gives the step by
hand. The plugin also writes a note for the agent of a project. Its table of obligations is in this
export, and [tool-handoff_emit](operations/tool-handoff_emit.md) says how to write your own note.

## integrity-check

**What it is for.** This skill asks if you can trust the record as it is now. The result is a
report, and the run changes nothing.

**When to use it.** Use it when you want an audit of the record that only reads.

**The rules that still hold**

- Check the files first: each file is readable, and no strange file stands in `data/`. On this
  folder, do the audit of
  [Check a folder by hand](builders.md#Check%20a%20folder%20by%20hand). Report each fault, and
  correct none in this run. Step 1.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Read each Approved [prompt](families/prompts.md) whose `plugin_skill` is `integrity-check`. It
  says what is true of this project. Step 1.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Apply each gate of [gates.md](gates.md). Report a gate that passed over no rows as a finding.
  Step 1. (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Report each pair of records that has both a typed relation and `relates_to`. Step 1.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Count the files of each family under `data/`. Compare each count with what the roadmap and the
  charter lead you to expect. Step 2.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Follow the links of each MVP [requirement](families/requirements.md) to a decision, a work item
  and a test. Read the relations in `data/trace-edges.md` and the links that a column holds, such
  as `requirement_id`. Say which you read, and report each gap. Step 3.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Read the latest [verdict](families/audit_verdicts.md) of each active criterion. Report a graded
  verdict with no evidence. Report a `Pending` one as a lesser finding. Step 4.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Search the closed defects and the closed deferred work for rulings. Report each one as a
  missing decision. Step 4.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Compare the last commit with the last activity in the journal. If git is ahead, report the
  record as stale. Step 5.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Search the files in `data/progress_entries/`, and not the family table, for the short sha and for
  the full sha of each recent commit. Of those that you do not find, list only the ones that touch
  source or tests. Say how you sorted them. Step 6.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Apply [readiness.md](readiness.md) to the package, and report the findings as data. Step 7.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Read each recently corrected record in full. Work out its expected value from the source, not
  from the correction. Step 8.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Report a lesson that stays `Proposed` for many sessions as an interview that nobody held.
  Step 9. (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Change nothing in this run. Fix nothing, and invent no record for a commit. Step 10.
  (`integrity-check`, "Integrity check: is the package trustworthy right now?")
- Remember what a pass leaves open. A gate sees that a row exists. It does not see an empty
  column, a cut text or a value in the wrong column.
  (`integrity-check`, "What a green run does not prove")

**What does not carry over.** The review page is [not in this export](not-in-this-export.md), so
its age is no question here. The check of the stored bytes and the digest need the engine, and
[tool-package_verify](operations/tool-package_verify.md) gives the step by hand. The emitted note
needs the engine too. For your own note, read
[tool-handoff_emit](operations/tool-handoff_emit.md).
