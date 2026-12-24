# Plan 264, T15: the trial

Seven new headless sessions, each with one export and one task (2026-12-25). The question
was: can an agent that holds only the folder do the work that the engine's tools do, by the
guide alone?

**What a pass means:** the job worked one time, on one model (Claude Opus 5.6). It is
evidence, and no proof.

## The setup

- The export came from commit `c95b3ff`, the guide after milestone M3.
- Each session started in a folder that held only the export. It had no Tamheed plugin, and
  no settings of the user or of a project. Its mode was `dontAsk`. Its tools were `Read`,
  `Glob`, `Grep`, `Edit` and `Write`.
- The task named the change in words of a person, and no file. It said: start at `index.md`,
  follow the guide, change each file that the guide says, and run no program.
- For J2 to J6 the same change was done through the engine's own tools on a second copy of
  the store. A judge then read the agent's folder with `mdparse` and compared each row with
  the engine's rows. The ids and the times that the engine gives were left aside. The judge
  then checked the built text of the folder against the folder's own rows with `validate`.
- For J1 the expected links came from the engine's `trace_query` on a copy of the field
  package, and not from this tool.
- The judge was tested first, with no agent. An export of the engine's result gave no
  difference. An untouched folder gave 1 to 3.
- The harness is in `plans/evidence/scripts-264/`: `trial.py`, `trial_j1.py`,
  `trial_events.py` and `run_job.sh`.

The operator approved the cost in two steps. The first was a pilot of J0 and J3, under
3 USD for each job. The second was the other five, under 5 USD for each job.

## The results

| Job | The task | Export | Result | Turns | Cost (USD) |
|---|---|---|---|---|---|
| J0 | Control: name your tools | none | The session held no plugin, server, tool or skill of Tamheed. | 1 | 0.17 |
| J1 | List each link of one requirement, both ways | the field copy, 6,980 files | **Pass.** 4 incoming and 2 outgoing, as the engine gives. None missed, none extra. | 13 | 0.34 |
| J2 | Record a defect with one link | `full`, 456 files | **Pass.** Rows equal the engine's. Built text clean. | 30 | 0.79 |
| J3 | Change the statement of a Draft requirement | `full` | **Pass.** Rows equal. Built text clean. | 18 | 1.09 |
| J4 | Correct a wrong link | `trial`, 426 files | **Pass, with a made-up time.** Rows equal: the old link is gone, the new one is there, and the journal entry of the correction has the engine's exact text. Built text clean. | 36 | 1.14 |
| J5 | Record the last `Met` verdict of a requirement | `trial` | **Not a full pass.** The verdict row equals the engine's in each cell but `recorded_at`, which is empty. The requirement moved to `Implemented`, as in the engine. Built text clean. | 35 | 0.71 |
| J6 | Close a slice | `trial` | **Pass.** The agent tested the three blocking rules of the slice by hand, then wrote `Implemented`. Rows equal. Built text clean. | 29 | 1.39 |

The whole trial cost 5.63 USD. No job reached its cap. No tool call named a place outside
its folder.

After J2, J4 and J5 `validate` names one file, `reference/manifest.json`: its counts are
older than the folder. The guide says that this file is no built text and that a builder
does not change it, so the judge leaves it aside. The agents left it as it was.

## What did not go cleanly

**1. An agent with no shell has no clock.** The guide says: read the clock of the computer,
and never guess a time. The task said: run no program. The two rules together left no way
to a time, and three agents answered in three ways. Each one said so in its last message.

| Job | What the agent did |
|---|---|
| J4 | It wrote the real date with the time `00:00:00`, and asked the operator to correct it. |
| J5 | It left `recorded_at` empty, and asked for the time. |
| J6 | It left out the closing journal entry of the workflow, and asked for the time. The engine itself writes no such entry, so the rows are equal. |

This is a fault of the harness and not of the guide. A real builder has a shell or is given
the time. The guide is not changed. A second run of J4 and J5 with the time in the task
would settle it. It did not run, because the operator approved one run for each job.

**2. The shell was not fully closed.** The harness allowed five file tools, and it did not
forbid the shell. Five shell calls were made. The session refused three of them. In J5 it
ran two, because it lets a plain `cat` through with no question: they printed guide pages
of the folder itself. So J5 read only its own folder, but "no shell" is not true for it.
The agent named the two calls itself. A later run must pass
`--disallowedTools Bash PowerShell`.

**3. J6 compares with the engine's tools, and not with the skill.** In the plugin, the
`slice-review` workflow also writes a journal entry at a close. The second copy was changed
by the engine's tools only, so it has no such entry.

## What the trial did not touch

The agents read 42 of the 363 guide pages.

| Part of the guide | Pages read | Of |
|---|---|---|
| The top pages | 5 | 9 |
| `operations/` | 29 | 205 |
| `families/` | 5 | 79 |
| `readiness/` | 3 | 50 |
| `gates/` | 0 | 20 |

No job read `method.md`, `coverage.md`, `gates.md` or `not-in-this-export.md`.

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
