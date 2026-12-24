# Plan 264, T14: the reviews of the code

Three reviewers who wrote none of the code read `tamheed_md/` and its tests at commit
`ede1892` (2026-12-25). Each one had to prove a finding by a run. Each owns one file beside
this one. This file is the summary, the fixes, the coverage figure and the limits.

| Review | File | Critical | High | Medium | Low |
|---|---|---|---|---|---|
| Python | `264-reviews-python.md` | 0 | 1 | 5 | 6 |
| Security | `264-reviews-security.md` | 0 | 1 | 6 | 10 |
| Silent failures | `264-reviews-silent.md` | 2 | 3 | 3 | 6 |

## What held

- 8,400 hostile rows went through the writer and the reader and came back equal. No value
  broke out of its block or forged a marker (security).
- 176 random hostile stores came back with no difference. 11,339 random edits of exported
  files gave no exception (Python).
- One changed byte in each file outside `data/`, an absent page and an extra file each gave
  the code 1. The guide drops no entry of the census (silent failures).
- The three fixes of milestone M2 hold: the table names of `rules.json`, a link that leads
  outside, a `rules.json` of another shape.
- The field copy has none of the faults below: no number with a point or an exponent in a
  custom field, no carriage return, no file of a failed write.

## The findings that mattered, and their fixes

Each fix has a test that was written first and that failed on the old code.

| Finding | By | Fix |
|---|---|---|
| The reader removed each carriage return, and not only the one of a Windows line end. A lone one that cut a row in two read as one line, and `validate` said clean. | Silent C1, security L1 | A reader reads `\r\n` as one newline and refuses each other carriage return (the word `line`). `validate` compares in the same way. |
| A number of a custom field went through a float. `1e-400` became zero, a long decimal lost digits, and one folder was clean against two stores. | Silent C2 | `fields_of` refuses a number that a float does not hold. The value then stays the text that the store holds. |
| A store whose `data` folder or file is a link made `export` write the records of another place. | Security H1 | No link is followed, in a store and in a folder. `is_link` asks the system what an entry is. |
| On Windows an exported folder kept the private access rights of the temporary folder in which it was built. | Python P1 | The folder beside the target is made with a plain `mkdir`. |
| After one malformed file, `validate` compared no row and no built block, and said nothing. | Silent H1 | One more finding says that they were not compared. |
| The store reader exported a store that a failed write had left half written. | Silent H2 | `source.read` refuses a store with a file `<table>.jsonl.unflushed`. |
| An error that nobody caught ended with the code 1, which means that the folder differs. | Silent H3 | A command gives the code 2 and one line for such an error. |
| The link pattern of `validate` took cubic time, and links inside a folder multiplied its paths (28 links, 191 s). The reader had work that grew with the square of a cell, of a count of blocks, and of a count of left-out cells. | Security M1, M2, M4; Python P10 | No pattern: one search from the end. No link is entered. Eight places of the reader are linear now, each with a test that compares one size with four times that size. |
| Three crafted folders made `validate` raise. A `rules.json` that named a primary key as a reference switched off a check of the reader. | Security M3, L2 | `validate` does not read the rows with rules that differ from its own. The reader refuses such a `rules.json`. |
| `export` wrote through a target that was a link. A page path `data./x` landed in `data/` on Windows. | Security M6, L6 | A target that is a link is refused. A part of a page path cannot end with a dot. |
| A stored line with `NaN`, `Infinity` or a key two times was read in a way that a second reader would not read it. A cut table file was read as a smaller table. | Security L7; silent M1, M2 | `source.read` refuses such a line, a table file with no newline at its end, and one with no line. |
| `validate` said clean for a folder with a planted `.claude` or `.vscode` folder, because it does not read a folder whose name starts with a dot. | Security L9 | `Report.notes`: one note for each such folder, with the count of its files. The command prints the notes before its last line. The code does not change. |
| The command line let control characters of ASCII through. The text of a reader's refusal held raw text of the folder. | Security L4, L5 | One function, `one_line`, writes each line that leaves the tool. |
| Five tests could not fail: the bound of 64 levels, a wrong heading of a fixed file, the text of a JSON object in a normal column, an edge that ends at a standup report, the readiness of the trial store. | Python P2 to P6 | A test at each exact bound. Three tests of the reader. A row of the made-up family. A second edge in the fixture `full`. The last one stays by design (see the limits). |

**Two faults of the main agent, found by the fixers in the same round.** The first version of
the check for an exact number raised the wrong error for an exponent that the decimal module
does not hold: the security reviewer found it an hour after it was written. The first version
of `is_link` compared names, and called a folder a link when it was named by its short form
on Windows (`ALONGF~1`): the owner of `export.py` found it. Both have a test now.

## Coverage

`python tests/test_tamheed_md.py` is the line gate: each line of `tamheed_md/*.py` runs.

Branches, measured one time at `ede1892` with `uvx coverage run --branch`: 1,513 statements
and none missed, 504 branches and 2 of them partly taken.

| Branch | What no test did | Now |
|---|---|---|
| `source.py`, the loop over the entries of `data` | No store had an entry that is no file. | A test with a plain folder in `data`. |
| `validate.py`, the loop over the rows of a first table | No file had a table that runs to its last line. | A test with such a file. |

The figure is not a gate, and it is not kept up to date: a number in a file goes stale.

## Recorded as limits, with no fix

| Limit | Why it stays |
|---|---|
| A hard link, and a file that another process changes during a run (security L3). | No reader can see a hard link, and the tool does not lock a folder. `FORMAT.md` section 12 says that such a folder is outside what the tool checks. |
| Stored text is live Markdown: a value can show a line that looks like a label, hold an HTML comment, or a character that turns the text direction (security L8). | The operator's ruling. `index.md` warns the reader. The reader of the tool is not misled: the cell decides the form. |
| Thousands of declared fields make a large family table (security M5). | Each declared field is a column, by the format. |
| An absent table file is a table with no row. A file that is cut exactly at the end of a line reads as a smaller table (silent M1). | The engine reads it so, and no reader can see that cut. |
| The engine's loader reads `true` in a stored line as `1`, and the export shows `1`. | The export shows what the engine holds. |
| `validate` reads each entity file three times (Python P11). | The growth is linear: 7 s for 7,000 files. |
| The test of the trial store asks only that the engine's verdict is a list of texts (Python P6). | No tracking: a readiness rule that a later release adds must not fail a test of this tool. The trial itself reads the verdict. |
| `encode` raises a plain `ValueError` for an integer of more than 4,300 digits (Python P8). | No store holds one: an `INTEGER` of SQLite has 64 bits. |
| Five rules stand in two places of the code (Python P12). | Each pair has a test that holds the two equal. |

## For the operator, outside plan 264

- The engine's own loader follows a link in a store, as this tool did. That is a ruling for
  the engine.
- A folder that an agent opens can carry settings of that agent. `validate` now names each
  folder that it did not read. What an agent does with such a folder is outside this tool.
