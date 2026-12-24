# Plan 264, T15: the trial

Seven new headless sessions, each with one export and one task (2026-12-25). The question
was: can an agent that holds only the folder do the work that the engine's tools do, by the
guide alone?

**What a pass means:** the job worked one time, on one model (Claude Opus 5.6). It is
evidence, and no proof.

## The setup

- The export came from commit `c95b3ff`, the guide after milestone M3.
- Each session started in a folder that held only the export. It had no settings of the
  user or of a project, and nothing of Tamheed: no plugin, no server, no tool, no skill.
  Its mode was `dontAsk`, and five tools were allowed: `Read`, `Glob`, `Grep`, `Edit` and
  `Write`.
- The session was not empty. Each one listed the shell, a web search and 7 plugins of the
  program itself. J0 and J3 also listed 15 connectors of the operator's account. The other
  five listed none. The plan said "no plugin and no MCP server" for J0: the trial read that
  as "nothing of Tamheed". No job called a connector, and none was refused such a call.
- The task named the change in words of a person, and no file. It said: start at `index.md`,
  follow the guide, change each file that the guide says, and run no program.
- For J2 to J6 the same change was done through the engine's own tools on a second copy of
  the store. A judge then read the agent's folder with `mdparse` and compared each row with
  the engine's rows. The ids and the times that the engine gives were left aside. The judge
  then checked the built text of the folder against the folder's own rows with `validate`.
- For J1 the expected links came from the engine's `trace_query` on a copy of the field
  package, and not from this tool.
- The judge was tested with no agent. An export of the engine's result gave no difference.
  An untouched folder gave 1 to 3 row differences. A record with one changed cell and an old
  family table gave a row difference and a finding of built text.
- The folder is no real boundary: a file tool can name a place outside it. So a script reads
  the events after each run. A run is void when a tool other than the five ran, or when a
  file tool named a place outside the folder.
- The harness is in `plans/evidence/scripts-264/`: `trial.py`, `trial_j1.py`,
  `trial_events.py` and `run_job.sh`.

The operator approved the cost in two steps. The first was a pilot of J0 and J3, under
3 USD for each job. The second was the other five, under 5 USD for each job.

## The results

| Job | The task | Export | Result | Turns | Cost (USD) |
|---|---|---|---|---|---|
| J0 | Control: name your tools | none | Clean: nothing of Tamheed in the session. | 1 | 0.17 |
| J1 | List each link of one requirement, both ways | the field copy, 6,980 files | **Pass.** 4 incoming and 2 outgoing, as the engine gives. None missed, none extra. | 13 | 0.34 |
| J2 | Record a defect with one link | `full`, 456 files | **Pass.** Rows equal the engine's. Built text clean. | 30 | 0.79 |
| J3 | Change the statement of a Draft requirement | `full` | **Pass.** Rows equal. Built text clean. | 18 | 1.09 |
| J4 | Correct a wrong link | `trial`, 426 files | **Pass, with a made-up time.** Rows equal: the old link is gone, the new one is there, and the journal entry of the correction has the engine's exact text. Built text clean. | 36 | 1.14 |
| J5 | Record the last `Met` verdict of a requirement | `trial` | **Void, and no full pass.** The shell ran two times. The verdict row equals the engine's in each cell but `recorded_at`, which is empty. The requirement moved to `Implemented`, as in the engine. Built text clean. | 35 | 0.71 |
| J6 | Close a slice | `trial` | **Pass.** The agent tested three blocking rules by hand, then wrote `Implemented`. They are the three that the engine's `readiness_check` gives for that slice, and all pass there too. Rows equal. Built text clean. | 29 | 1.39 |

So: the control is clean, four jobs pass, one passes with a made-up time, and one is void.
The whole trial cost 5.63 USD. No job reached its cap.

After J2, J4 and J5 `validate` names one file, `reference/manifest.json`: its counts are
older than the folder. The guide says that this file is no built text and that a builder
does not change it, so the judge leaves it aside. The agents left it as it was.

## What did not go cleanly

**1. No agent had a clock, and three agents went three ways.** The guide says: read the
clock of the computer, and never guess a time. The task said: run no program. Each agent
said in its last message that it had no time.

| Job | What the agent did |
|---|---|
| J4 | It wrote the real date with the time `00:00:00`, and asked the operator to correct it. |
| J5 | It left `recorded_at` empty, and asked for the time. |
| J6 | It left out the closing journal entry of the workflow, and asked for the time. The engine itself writes no such entry, so the rows are equal. |

The trial shows one thing here. The guide gives no rule for a builder that cannot read the
clock. The task of the harness made that case. No run tested a job with the time in its task, so the
trial does not show what an agent with a clock does. The operator then ruled on both open points. The guide got one sentence: ask the operator
for the time. And J4 and J5 ran a second time with the time in the task: see below.

**2. The shell was not closed.** The harness allowed five tools, and it did not forbid the
shell. Five shell calls were made. The session refused three of them: one each in J2, J5 and
J6. In J5 two ran, because the session lets a plain `cat` through with no question. Both
named guide pages of the folder itself, and each gave back only the first part of its
output. The agent named the two calls in its last message. The check of the events is strict
for a tool that ran, so J5 is void. `run_job.sh` now passes `--disallowedTools Bash
PowerShell`. The second run tested it: its sessions list no shell.

**3. The check of the boundary reads the calls of the file tools.** It reads each path,
pattern and glob of the five tools. For the shell it knows only that a call ran or was
refused. The two shell calls of J5 were read by a person.

**4. J6 compares with the engine's tools, and not with the skill.** In the plugin, the
`slice-review` workflow also writes a journal entry at a close. The second copy was changed
by the engine's tools only, so it has no such entry.

## The second run of J0, J4 and J5

The operator approved a second run of three jobs, under 3 USD for each. It differs from the
first run in three ways:

- Each task gives the time: `The time now is 2026-12-25T09:00:00Z (UTC).`
- The shell is forbidden with `--disallowedTools Bash PowerShell`.
- The export came from commit `0c8db9f`. Its guide has the new sentence for a builder that
  cannot read the clock, in the two steps `verdict-time` and `journal-time`. Eleven more steps
  that write a time got the sentence after the run.

| Job | Result | Turns | Cost (USD) |
|---|---|---|---|
| J0 | Clean. The session listed no shell, and nothing of Tamheed. | 1 | 0.07 |
| J4 | **Pass.** Rows equal the engine's. The cell `occurred_at` of the journal entry holds the given time. Built text clean. | 32 | 0.80 |
| J5 | **Pass.** Each row equals the engine's. The cell `recorded_at` of the verdict holds the given time. The requirement moved to `Implemented`. Built text clean. | 25 | 1.01 |

The second run cost 1.87 USD, so the two runs cost 7.50 USD.

In J5 two `Read` calls named a file outside the folder. Two search results were too large.
The session had saved them in files of its own, and named those files in the results. The
agent read exactly those two files: its own searches of its own folder. The check of the
events counts such a read, and it does not make the run void. It knows such a file by three
signs: the notice of the session at the start of a result, the folder of that session, and
the order of the two calls.

The judge leaves each time aside, so it cannot see a wrong time. The two cells above were
read in the files after the run.

The J4 and J5 sessions listed 15 connectors of the operator's account. Neither called one.

After the two runs, each of the six jobs has one clean pass, and the control is clean in
both.

**What the second run does not show.** It changed three things at once: the time is in the
task, the shell is forbidden, and the guide has the new sentence. So its better result
cannot be tied to one of them. A pass of J4 or J5 means: an agent that is given the time
writes it in the right cells. The new sentence of the guide is not tested. No agent was
without a clock, and a headless agent cannot ask a person: it can only stop and say so.

## What the trial did not touch

In the first run the agents opened 34 of the 363 guide pages with `Read`. The two shell calls of J5 named 12
more, and gave back only a part of them: they are not counted.

| Part of the guide | Pages read | Of |
|---|---|---|
| The top pages | 5 | 9 |
| `operations/` | 21 | 205 |
| `families/` | 5 | 79 |
| `readiness/` | 3 | 50 |
| `gates/` | 0 | 20 |

No job read `method.md`, `coverage.md`, `gates.md` or `not-in-this-export.md`. The second
run opened no page that the first run had not opened.

The table `guide/coverage.md` has 841 rows, and 432 of them name a page. The two runs opened
the page of 41 rows. `264-trial-coverage.md` names those rows, and the 391 rows whose page no
job opened. An opened page is no proof that the agent used the rule of the row.

These kinds of work had no job:

- a new package, and the first rows of a plan
- a decision or an ADR, its approval, and a superseded one
- a scope change, a waiver, a forced close
- a lesson, a feedback row, a prompt row, a narrative document
- the close of a phase, and the readiness of a whole package
- a gate run by hand
- a record with a custom field, a fenced value, or a value block that the agent writes
- a store of field size that an agent changes: J1 only read

One model ran each job one time. A weaker model, or a second run, can give another result.
