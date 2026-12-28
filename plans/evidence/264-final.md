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
| M4 | `b5d7648`, `3ea8390`, `0c8db9f`, `2ba981c` and the commit after it | The trial in two runs, this record, rulings 12 to 14 | Plan sections 11.22 and 11.23, `264-trial.md`, `264-trial-coverage.md` |

## The last measurements

The code is the one of commit `c95b3ff`. The later commits add records, the harness of the
trial, and one sentence of the guide (`0c8db9f`).

| Check | Result |
|---|---|
| `python check.py` | All checks passed |
| The suites of the tool | 425 tests, and each of the 1,792 lines of `tamheed_md/*.py`, on Python 3.10, 3.11, 3.12 and 3.13 |
| CI on `c95b3ff` | Run 51637601967: 13 jobs green. Ten are the check legs (Python 3.10 to 3.13 on Ubuntu, Windows and macOS). Three are the MCP server smoke and the two pages in Chrome. |
| The field copy (8,593 rows) | Export in 4.7 s, 6,980 files. `validate` in 7.3 s: clean. |
| A second writer that shares no code | The same bytes for each of the 6,612 data files of the field copy |
| The guide in Obsidian 1.16.2 | 364 pages, 2,471 links and 405 heading anchors: each one leads to its place |
| The census | 779 entries of the engine's rules. 175 examples run on the real engine: none failed. |
| The trial | Two runs, 7.50 USD. First run: the control clean, four jobs pass, one passes with a made-up time, one is void. Second run of those two, with the time in the task and the shell forbidden: both pass. See `264-trial.md`. |

The CI run of the commit that adds this file is named in the pull request.

## After this record: ruling 15, format 2 (2026-12-28 and 29)

The operator exported a field store and rejected the look: the word `(long)` stood in the
table of a record for each long value. Plan section 11.24 has the whole story. In short:

- **Format 2.** The cell of a long text shows the start of the text as a link to the full
  text, which stands under `## Long texts` with a heading of its own. The family tables
  show the first 60 characters in the same way. `TOOL_VERSION` is `"2"`.
- **Two more commands.** `rebuild <out-dir>` writes the derived text of an edited folder
  again, and carries a folder across a release of the plugin. `validate <out-dir>`, with no
  store, checks a folder against its own records.
- **The measurements above are of format 1.** For format 2: 529 tests and each of the 2,101
  lines on Python 3.10 to 3.13. The field store gives 6,980 files, clean in each check. A
  second writer gives the same bytes for the 6,612 data files. In Obsidian the links between
  two files are the same in both formats (19,542), and each of the 11,160 links of a cell
  lands on its text.
- **The trial ran on format 1.** For format 2 a sub-agent with file tools only made three
  edits by the guide, and two scanned headless jobs made four more (1.50 USD). In each, the
  rows equal the engine's and the built text is right.
- **An independent review of the new code** found 1 HIGH, 2 MEDIUM and 2 LOW faults. Each is
  fixed. The worst one: with one id in two families, `rebuild` wrote links to the wrong
  family. `render` now refuses such a folder.
- **A clean `validate` of a folder alone** covers the format, the built text and the rules
  of `reference/rules.json`. It does not cover a rule that needs the state before a write.

## What stays open

**For the operator, in this plan:**

- The merge of the pull request.
- The trial opened 34 of the 363 guide pages, and the page of 41 of the 432 coverage rows
  that name one. `264-trial.md` lists the kinds of work that had no job.
- The sentence of ruling 13 is not tested: in the second run each agent was given the time.

**For the operator, outside this plan (the plugin):** the list is in plan sections 11.10,
11.11, 11.17, 11.19 and 11.20. It is also in `264-method-sources.md` and at the end of
`264-reviews.md`. The main items:

- The skills never name `retired_in`.
- `slice-review` has no step for the execution gates of a slice, and the engine does not stop
  that close.
- Two skills give two orders for a superseded lesson.
- A waiver needs no confirmation of the operator. The engine accepts an agent as its
  approver, and a rule that does not exist: one write on a test store showed all three
  (2026-12-25). A lesson and `go_no_go` need `operator_confirm`. A waived rule shows as
  `waived` in the report, so it is not silent.
- The engine accepts the ids `AV-3` and `PE-7`.
- The engine's loader follows a link in a store, and reads `true` of a stored line as `1`.
- 22 differences between the reference files of the plugin.

**Limits of the tool that stay:** `264-reviews.md` lists them. The main ones: a hard link, a
folder that changes during a run, and stored text that is live Markdown.
