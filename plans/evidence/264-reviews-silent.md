# Plan 264, T14 part 3: silent failures of `tamheed_md`

Reviewed: the working tree at `ede1892`, Python 3.13.7, Windows 11. The reviewer wrote none of the code.
Each finding has a run behind it. The runs used the store `full` of `tests/tamheed_md/fixtures.py`, or a small
store built with the engine's own tools, and `product.pages_for`, as the command line does.

## Summary

| Severity | Count |
|---|---|
| CRITICAL | 2 |
| HIGH | 3 |
| MEDIUM | 3 |
| LOW | 6 |

There are 24 `try` blocks. Four are unsafe. Two of those four have a handler that hides or mislabels something, and
two let a fault out in a form that the caller reads wrongly.

## CRITICAL

### C1. A carriage return anywhere in a file is invisible to `validate`

- **Place:** `validate.py` 91-92 (`replace(b"\r", b"")`), `mdparse.py` 83 (`text.replace("\r", "")`).
- **What goes wrong:** the tool removes each carriage return, not only the one of a CRLF line end. CommonMark, and
  Python in text mode, read a lone carriage return as a line end. So they read another text than the one that
  `validate` compared.

| Change in the export of `full` | `validate` | The truth |
|---|---|---|
| `Triage each email` to `Triage\r each email`, in the title cell of `data/requirements/FR-001.md` | 0, no finding | markdown-it 4.2.0 cuts the title row in two (24 rows, and the control has 23). Python in text mode does not find the row. |
| `## Scope` to `#\r# Scope`, in a marked block | 0, no finding | The page has one more heading, and `Scope` is level 1 and not level 2. |
| `"versions"` to `"ver\rsions"`, in `reference/rules.json` and `reference/manifest.json` | 0, no finding | `json.loads` refuses the two files. |
| A carriage return after each letter `e` of all 452 `.md` files | 0, no finding | No line with an `e` is whole for another reader. |
| One in `reference/schema.sql`, one in `guide/format.md` | 0, no finding | The bytes differ from the export. |

**The code does what the contract says.** FORMAT.md sections 2 and 12 tell the reader and `validate` to remove each
carriage return. So the fix is a change of the contract, and it needs a ruling.

**The known case** (a value that holds a carriage return, written by hand in a marked block). For the store it is
a contract matter only. When the store holds `\r\n` in the value, and the folder holds the same characters in a
marked block, `validate` gives the code 1: `column statement: the value differs from the store`. The compared rows do
differ. The harm there is for `parse` alone: it gives the value without the carriage return and no fault. The table
above is the relative that gives a false "clean": the store has no carriage return, and the folder has one.

**Fix:** remove a carriage return only when a newline follows it directly (`replace(b"\r\n", b"\n")`), in the two
places. Then let the reader refuse each one that stays, as it refuses a byte order mark. A CRLF checkout stays legal.
FORMAT.md sections 2 and 5.6 need the new rule. It also closes the known case for a lone carriage return, but not for
`\r\n` inside a value: no reader can tell that from a CRLF checkout, so the warning in `format.md` must stay.

### C2. A number in `custom_attributes` changes on the way, and the check changes the store's number too

- **Place:** `__init__.py` 239-240 (`json.loads` reads a float as binary) and 250, called by `source.py` 153.
- **What goes wrong:** `source.read` puts each number through a Python float before the export and before the check
  see it. The two sides then agree on the changed number.

The engine's `entity_upsert` accepted each text below and stored it as it is.

| In the store | In the folder | `left_out` | `validate` |
|---|---|---|---|
| `{"rate": 1e-400}` | `0.0` | empty | 0 |
| `{"price": 12345678901234567.89}` | `1.2345678901234568e+16` | empty | 0 |
| `{"x": 0.1234567890123456789}` | `0.12345678901234568` | empty | 0 |

Also run: one folder is clean against two different stores. The folder of the store `{"rate": 0.0}` gives the code 0
against the store `{"rate": 1e-400}`. The same holds for `0.12345678901234568` and `0.1234567890123456789`.

FORMAT.md 5.5 says that the stored spacing and escapes are not part of the record. It does not say that digits can
go. `1.10` becomes `1.1` and `-0` becomes `0` in the same way. Those keep the value, so they are not part of this
finding. The code follows the normal form that 5.5 defines
(`json.dumps(fields)`), so the fix is a change of the contract here too. The case is rare: it needs JSON text with more than about 17 digits, or a very small exponent. A
`custom_attributes` value that a caller gives as an object is already a Python float before the store gets it.

**Fix:** give `fields_of` a `parse_float` that raises `ValueError` when `Decimal(text) != Decimal(repr(float(text)))`.
The text then stays plain text of the column and goes into the folder as it is, as `1e400` does today.

## HIGH

### H1. One fault in the format, or one link, stops the comparison of all rows, and no line says so

- **Place:** `validate.py` 94-95 (`if refused: return`) and 98-102 (`except Malformed ... return`).
- **What goes wrong:** the report ends after the first malformed file or refused path. A reader takes the list as
  complete, but no row and no built block was compared.

| Folder | The report | The truth |
|---|---|---|
| A wrong heading in `DEC-001.md`, a changed title in `FR-002.md`, a changed value in `RISK-001.md` | Code 1, **one** finding: `DEC-001.md, line 1 ... (heading)` | Three files differ. |
| A junction `notes` that leads outside, a changed title in `FR-002.md` | Code 1, **one** finding: `notes: the real place ...` | A value differs too. |

The code is never 0 on these paths, so "clean" stays true. The loss is in the list. The tool already knows the names
of the changed files (`changed`, line 91) and drops those under `data/`.

**Fix:** before each of the two `return` statements, yield one line for each changed file under `data/` ("the bytes
differ, not compared"), and one last line: "the rows were not compared: correct the findings above and run again".

### H2. The export reads a store that the engine knows to be half written, and says nothing

- **Place:** `source.py` 98-104 (`_check_files` looks at names that end in `.jsonl` only).
- **What goes wrong:** when a flush of the engine fails, `package_close` leaves the rows in
  `data/<table>.jsonl.unflushed`. `package_open` warns about that file. The export ignores it.
- **Steps:** one `entity_upsert` with `FR-002` and `DEC-002`, with the write of `decisions.jsonl` made to fail
  (`store._write_atomic` patched to raise `OSError` for that one name). Then `package_close`, then the export.
- **What the tool says:** `export` succeeds, `validate` gives 0, and `left_out` is empty. In a second run, with the
  failure at `requirements.jsonl`, the command line gave the exit code 0 and an empty stderr.
- **What is true:** the folder has `FR-002` and not `DEC-002`. It is half of one batch. The other half is in
  `decisions.jsonl.unflushed`, and the engine's `package_open` on the same store names it.

An export during that same open session, before the close, also succeeds. Then no sidecar exists yet, and only the
`.lock` file tells that a session is open.

It is HIGH and not MEDIUM because the engine tells the operator about this state, and the export hides it.

**Fix:** refuse a data folder that holds a `*.jsonl.unflushed` file, with the advice that `package_open` gives.
For an open session, print one line on stderr when `data/.lock` exists.

### H3. A crash of the tool has the exit code of "the folder differs"

- **Place:** `__main__.py` 27-40 (only `Refused` and `OSError` are caught); `validate.py` 55.
- **What goes wrong:** Python ends with the code 1 for an exception that nobody catches. The code 1 of `validate`
  means "the check ran and found differences". A script that reads the code cannot tell the two apart.
- **Steps:** a copy of the tool and the engine in a scratch folder, with `census/use_cases.json` cut 20 bytes short.
- **What the tool says:** `validate <out> <package>`, on a folder that is clean, gives the exit code **1**, an empty
  stdout and a traceback. The control, with the whole file, gives 0. `export` gives the code 1, which the contract
  of the command line does not have for `export`.
- **What is true:** the check did not run. The code must be 2.

A `RuntimeError` inside the reader (made with a patch) also leaves `validate()` with no report.

**Fix:** in `main`, catch `Exception` last, print the traceback to stderr, and give the code 2. This is one place
where the wide catch is right: it makes the result harder and not milder.

## MEDIUM

### M1. A store with an absent, an empty or a cut table file is read as a smaller store

- **Place:** `source.py` 91-95 and 98-108; the engine's `store.load` skips a file that is absent.

| Damage to a copy of the store `full` | Export | `validate` of that export with the damaged store |
|---|---|---|
| `glossary_terms.jsonl` absent | Written, 0 rows and not 1 | 0 |
| `glossary_terms.jsonl` with 0 bytes | Written, 0 rows and not 1 | 0 |
| `feedback.jsonl` with one empty line only | Written, 0 rows and not 1 | 0 |
| `trace_edges.jsonl` absent | Written, 0 edges and not 5 | 0 |
| `progress_entries.jsonl` absent | Written, 0 entries and not 4 | 0 |
| `requirements.jsonl` cut at a line end | Written, 2 rows and not 3 | 0 |
| `requirements.jsonl` with no last newline | Written, no row lost | 0 |

Refused, each with a reason that names the cause: a cut in the middle of a line, a line that is not JSON, a byte
order mark (also on `packages.jsonl`), UTF-16, a second row with one id, and an absent `entity_types.jsonl` (by the
foreign keys). An absent file is refused only when a row of another table names a row of it.

An absent file is legal for the engine: an empty table has no file. An **empty** file, and a file with **no last
newline**, are never the work of the engine (`store._table_bytes` gives `None` for no row, and ends with a newline).

**Fix:** after the load, compare each file with `store._table_bytes(conn, table)`, with CRLF read as a newline, and
refuse a file that is not equal. That one check finds the empty file, the lost newline, the empty lines and M2. It
cannot find an absent file or a clean cut at a line end. For those, let `export` print the row count of each table
in place of the bare `wrote <out>`, so that a person can see a zero.

### M2. A key that a stored line holds twice loses its first value

- **Place:** `source.py` 93, through `json.loads(line)` in the engine's `store.load`.
- **What goes wrong:** the last value wins, and the first one goes with no word.
- **Steps:** the line of `FR-002` gets `"title":"Draft a reply","title":"Send it"`. The export succeeds and
  `validate` gives 0. The line holds two titles, and the folder shows `Send it` only.
- **Fix:** the check of M1. The bytes of such a line are not the bytes that the engine writes.

`"mvp":true` in place of `"mvp":1` is also accepted, and becomes `1`. The same check finds it.

### M3. The code 2 throws away the differences that the check already found

- **Place:** `validate.py` 54-56: the list is built inside the `try`, so an exception drops the whole list.
- **Steps:** a folder with a changed `guide/format.md` and an extra file, and a `PermissionError` in the reader (made
  with a patch). The report is `2, the check could not run: [Errno 13] denied`.
  The same happens with no patch when `reference/rules.json` lacks the key `families`: the change of
  `guide/format.md`, the change of `rules.json` and the changed title of `FR-002` are not in the report.
- **What is true:** the comparison of the files outside `data/` was complete, and it found differences.
- **Fix:** collect the findings in a list outside the `try`, and give them before the line of the stop. Keep the code 2.

## LOW

| # | Place | What goes wrong | The run | Fix |
|---|---|---|---|---|
| L1 | `validate.py` 103-104 | Each `KeyError`, `TypeError`, `ValueError` or `StopIteration` of the reader becomes "`rules.json` does not have the shape of the format". A fault of the reader itself gets that text too. | `mdparse._links` patched to raise `KeyError("bug")`, on a clean folder: code 2 with that sentence. `rules.json` is right. | FORMAT.md allows `KeyError` only, for an absent key. Catch only that one, and give the key in the message. Let H3 take the others. |
| L2 | `validate.py` 77-80 | When `rules.json` is not JSON, the check of the versions is skipped. The contract gives 2 for other versions, and the result is 1. | `versions.engine` set to `1.0.0`, and a comma added at the end: code 1. The two findings are about `rules.json`, and no line says that the versions were not compared. | The line of H1 is enough. |
| L3 | `mdparse.py` 353 and 376-380 | With no empty line between the column table and the field table, `validate` gives 0. A GFM viewer reads one table: the fields look like columns. FORMAT.md 5.7 allows it. | `FR-001.md`, one empty line removed: code 0. markdown-it gives 2 tables, and the control gives 3. | Accept it as the contract says, or refuse it. No value changes. |
| L4 | `product.py` 27-29, `facts.py` 138 | A source of the tool that is empty is exported as it is. The check uses the same source, so it cannot see it. | In a copy of the tool: `guide_static/builders.md` with 0 bytes gives the exit code 0 and an empty page. An empty `skills` folder of the engine gives `plugin_skills: []` in place of 17 names, and the exit code 0. The tests of the repository read the real files, so only a broken checkout is open to this. | Raise `Refused` for an empty static page and for an empty list of skills. |
| L5 | `guide.py` 213-218 | `pages` accepts an entry whose `page` is no page of the guide. The entry gets a page, and no index has a row for it. Only the coverage page has a link to it. An entry that names a hand-written page also gets no other text from `pages`. | `page` set to `guide/operation.md`, then to `guide/families/requirement.md`: no error, and the only link is in `coverage.md`. The census of today has no such entry. `test_product.py` (`test_each_census_entry_is_on_the_page_that_it_names`) finds one. | One check in `pages`: `page` is one of the generated or the hand-written pages, or `ValueError`. |
| L6 | Tests | The checks below are too wide. | Read. | See the next section. |

## What gives the code 0

Each row was run on a copy of the export of `full`.

| Difference | Judgment |
|---|---|
| A CRLF line end in each `.md` file | Right |
| A lone carriage return anywhere | Wrong: C1 |
| The records of `registry.md` in reverse order | Harmless. FORMAT.md allows it. |
| No empty line before the `links` block, or before a label line | No value changes |
| No empty line before the field table | L3 |
| A folder with a dot at the start of its name, also under `data/` | FORMAT.md allows it. Its files are not read and not named. |

Two entity files with exchanged contents give the code 1 (the heading). A JSON fence with a nesting of 100 to 200,000
levels gives the code 1 with the word `form`, and no crash.

`validate` compares each page of `pages_for`, the three files of `reference/`, `.gitattributes` and the set of the
files. Run: one changed byte in `manifest.json`, `schema.sql`, `.gitattributes`, `index.md`, `guide/format.md` and one
rule page, one absent page, and the extra files `guide/x.md`, `.x` and `data/.x`. Each gives the code 1 with the right
file name. `.obsidian/app.json` gives 0, as the contract says. The one tolerance that I found outside `data/` is the
carriage return.

The other tolerances of FORMAT.md 5.7 cannot hide a changed value, as far as I can see:

- **Spaces around a cell:** simple text cannot start or end with a space, so a value with one has a block. Only
  U+0020 is removed. A tab or a no-break space stays in the value.
- **The delimiter row:** it holds no value.
- **Empty lines:** they are free between parts only. Inside a value block each line counts.
- **The last newline:** the last line is a marker or a table row, so no value sits there.

## The guide of today

779 entries, 62 exclusions and 360 pages. For the census as it is, no entry is dropped:

- Each entry has exactly one of `page` and `no_place_here`, and each page name is right. An entry with neither gives a
  `KeyError`, so it is not silent.
- Each `summary`, `statement`, `builder_step`, `population`, `test`, `no_place_here` and `no_example` is on a page,
  except those of the 17 entries of the hand-written pages (15 of `builders.md` and 2 of `format.md`).
- Each of the 175 run examples is printed. No index row has an empty last cell. The coverage table has 841 rows.
- The key `helpers` (66 entries) is the only key that no code prints. 130 entries with a page of their own have
  neither `example` nor `no_example`, and their pages do not say so.

## The writer

I found no value that reads back as another one, apart from C2. Each table of the build has a file: the tables that
are no family are the four with a file of their own. The counts of the manifest are the lengths of the exported
tables, and each left-out group of section 9 is in `left_out`. `facts` reads each `IN` and each `GLOB` of the DDL: the
counts of the two are equal for each table. Other `CHECK` rules (`source_span <> ''`, the `disposition` rule and
others) are in `schema.sql` and not in `rules.json`, and FORMAT.md section 10 does not promise them.

## Each `try`

`mdrender.py`, `facts.py`, `product.py` and `guide.py` have none. No module has a bare `except` or `except Exception`.

| Place | It catches | What it does | Verdict |
|---|---|---|---|
| `__init__.py` 115 | `ValueError` of `commonpath` | The path is not inside, so it is refused | Safe |
| `__init__.py` 186 | nothing (`finally`) | Closes the connection | Safe |
| `__init__.py` 238 | `ValueError`, `RecursionError` | The text stays plain text and is written whole | The handler is safe. The call before it changes a number: C2 |
| `__main__.py` 27 | `Refused`, `OSError` | One line, code 2 | **Unsafe by what it leaves out: H3** |
| `codec.py` 107 | `TypeError`, `ValueError`, `RecursionError` | Raises `Malformed` | Safe |
| `codec.py` 121 | `ValueError`, `RecursionError` | Raises `Malformed` | Safe |
| `export.py` 64 | `WrongShape`, `Moved` | Raises `Refused` with the reason | Safe |
| `export.py` 76 | `ValueError` of `render` | Raises `Refused` | Safe: a fault of the writer is also a refusal, and its text stays |
| `export.py` 141 | nothing (`finally`) | Closes the package, restores the root | Safe. It ignores the answer of the second close, but only after a failure that is already reported |
| `mdparse.py` 77 | `UnicodeDecodeError` | Raises `Malformed` | Safe |
| `mdparse.py` 175 | `JSONDecodeError`, then `RecursionError`, `ValueError` | Raises `Malformed` | Safe |
| `mdparse.py` 262 | `UnicodeEncodeError` | "Not the name of the file", which is a fault | Safe |
| `mdparse.py` 436 | `codec.Malformed` | Keeps a fault | Safe |
| `mdparse.py` 456 | `ValueError` | `None`, and each caller makes it a fault | Safe |
| `mdparse.py` 469 | `ValueError` | `None`, and the caller makes it a fault | Safe |
| `mdparse.py` 595 | `ValueError` | A label for a block that the caller refuses | Safe |
| `source.py` 51 | nothing (`finally`) | `Moved` replaces the first error | Safe: the first error stays as its context |
| `source.py` 69 | `FileNotFoundError` | Raises `Moved` | Safe |
| `source.py` 79 | six kinds | Raises `WrongShape` with the text | Safe: always a refusal |
| `source.py` 92 | six kinds | Raises `WrongShape` with the text | Safe: always a refusal. A fault of the engine also reads as a fault of the store |
| `validate.py` 39 | `Refused`, `OSError` | Code 2 with the reason | Safe |
| `validate.py` 50 | `Refused`, `_Stopped`, `OSError` | Code 2, and the findings are lost | **Unsafe: M3** |
| `validate.py` 77 | `ValueError`, `RecursionError` | Skips the check of the versions | **Unsafe, small: L2** |
| `validate.py` 96 | `Malformed`, then four kinds | One finding and a stop, or code 2 | **Unsafe: H1 and L1** |

## Tests that can hide a failure

- `test_mdparse.py` 393 (`gives_rows_or_malformed`): it accepts the rows and the refusal, and does not say which one
  must come.
- `test_export_validate.py` 645 and 652: `assertRaises(export.Refused)` with no check of the reason, so a refusal for
  another cause passes. The other refusal tests of that file check a word.
- `test_guide.py` 614 and 625, and `test_shared.py` 80 and 92: `assertRaises(ValueError)`. `JSONDecodeError` and the
  Unicode errors are of that kind too.
- `test_mdparse.py` 712 and `test_export_validate.py` 328: the tests of a link to a **file** are skipped on a system
  that gives no right to make one. The folder case uses a junction there and still runs. On this machine no test was
  skipped. The CI also has Linux, where the links can be made.
- **No test exists for:** a lone carriage return (the tests use `\r\n` only), a number that a float cannot hold, a
  `.unflushed` file, and an exit code after a crash.

## Not proven

1. **A flush between two exports.** `Moved` finds a change during one read. A session that writes one batch in two
   steps, with the whole read between them, gives half of the batch. I saw no engine path that does this without a
   failed flush.
2. **A table file that the system does not let the tool look at.** `Path.exists` gives false for some faults of the
   system, and then the engine's loader reads an empty table. I did not build such a right on Windows. A link that
   leads nowhere is refused (`FileNotFoundError`), and that was run.
3. **A stdout that closes early** (`validate ... | head`). A failed write of a finding is an `OSError` inside the
   `try` of `main`, so it can read as "refused", code 2.
4. **The 17 entries of the hand-written pages.** A test holds that their ids are on the page. Nothing holds that the
   text still says what the census says.
5. **The left-out rows of `export`.** The command prints no word about them. The manifest and `index.md` do.

## What I did not test

- A field store. All runs used the test stores, so I do not know if a real store holds a number of C2.
- Obsidian. The rendering claims come from markdown-it with its table rule.
- macOS, Linux, a case-sensitive disk, and other versions of Python.
- A full disk, a kill of the process during `export`, and two exports to one target at one time.
- `init` beyond a read of its code and its tests.
- The one-line damage that the earlier test covers. I did not repeat it.
- `census_tool.py` and `cover.py`, except for a read of the parts that the guide needs.
