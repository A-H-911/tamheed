# Plan 264, T16: the final record

The branch `feat/md-export`, cut from `main` at `24e3ed1`. Draft pull request 2. Not merged:
the merge is the operator's.

## What the branch adds

`tamheed_md/`, a tool that writes a Tamheed store as a folder of Markdown files and checks
such a folder against its store.

```
python tamheed_md export <package-dir> <out-dir>
python tamheed_md validate <out-dir> <package-dir>
python tamheed_md init <out-dir> --name <name> --title <title> --profile <profile>
```

No file under `plugins/tamheed/` changes. No release, no version bump, no tag. Outside
`tamheed_md/`, `tests/tamheed_md/` and `plans/`, eight files change. `check.py` and
`tests/test_tamheed_md.py` put the suite into the gate. The others are `CLAUDE.md`,
`README.md`, `docs/install.md`, `tests/README.md`, `docs/guide/content.py` and the rebuilt
`index.html`.

## The milestones

| Milestone | Commits | What it holds | Record |
|---|---|---|---|
| T0 | `470021d`, `2d0ea26`, `fb93105` | The contract `FORMAT.md`, the goldens, the fixtures, the line tracer, the census tool, the operator's first four rulings | Plan sections 11 to 11.9 |
| M1 | `a5379ff`, `7d940b6`, `c8690c7`, `974dbd4` | The store reader, the Markdown reader and writer, `export`, `validate`, rulings 5 to 10 | Plan sections 11.10 to 11.16 |
| M2 | `8fad32c`, `ede1892` | The guide of an export, the census of the engine's rules, the three commands, the factual review | Plan sections 11.17 to 11.20, `264-review.md` |
| M3 | `72e0884`, `c95b3ff` | Three reviews of the code and their fixes | Plan section 11.21, `264-reviews.md` |
| M4 | the commit of this file | The trial and this record | Plan section 11.22, `264-trial.md` |

## The last measurements

The code is the one of commit `c95b3ff`. The commit of this file adds records only.

| Check | Result |
|---|---|
| `python check.py` | All checks passed |
| The suites of the tool | 425 tests, and each of the 1,792 lines of `tamheed_md/*.py`, on Python 3.10, 3.11, 3.12 and 3.13 |
| CI on `c95b3ff` | Run 51637601967: 13 jobs green. Ten are the check legs (Python 3.10 to 3.13 on Ubuntu, Windows and macOS). Three are the MCP server smoke and the two pages in Chrome. |
| The field copy (8,593 rows) | Export in 4.7 s, 6,980 files. `validate` in 7.3 s: clean. |
| A second writer that shares no code | The same bytes for each of the 6,612 data files of the field copy |
| The guide in Obsidian 1.16.2 | 364 pages, 2,471 links and 405 heading anchors: each one leads to its place |
| The census | 779 entries of the engine's rules. 175 examples run on the real engine: none failed. |
| The trial | Seven headless jobs, 5.63 USD. The control is clean, four jobs pass, one passes with a made-up time, and one is void. See `264-trial.md`. |

The CI run of the commit that adds this file is named in the pull request.

## What stays open

**For the operator, in this plan:**

- The merge of the pull request.
- A second run of the trial jobs J4 and J5 with the time in the task, and with the shell
  forbidden. By the first run it costs about 2 USD.
- One sentence in the guide for a builder that cannot read the clock. The trial showed that
  the guide has none.
- A ruling on a folder whose name starts with a dot. `validate` names it in a note, and its
  code stays. The other way is a finding for each such folder but `.obsidian`.
- The trial opened 34 of the 363 guide pages. `264-trial.md` lists the kinds of work that
  had no job.

**For the operator, outside this plan (the plugin):** the list is in plan sections 11.10,
11.11, 11.17, 11.19 and 11.20. It is also in `264-method-sources.md` and at the end of
`264-reviews.md`. The main items:

- The skills never name `retired_in`.
- `slice-review` has no step for the execution gates of a slice, and the engine does not stop
  that close.
- Two skills give two orders for a superseded lesson.
- A waiver needs no confirmation of the operator. The engine accepts an agent as its
  approver, and a rule that does not exist. A lesson and `go_no_go` need `operator_confirm`.
- The engine accepts the ids `AV-3` and `PE-7`.
- The engine's loader follows a link in a store, and reads `true` of a stored line as `1`.
- 22 differences between the reference files of the plugin.

**Limits of the tool that stay:** `264-reviews.md` lists them. The main ones: a hard link, a
folder that changes during a run, and stored text that is live Markdown.
