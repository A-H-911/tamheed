# Plan 264, T14: the Python review of `tamheed_md/`

The reviewed state is the commit `ede1892`. Each line number is a line of that commit. During
the review, the working tree got changes in `FORMAT.md`, `__init__.py`, `__main__.py` and two
tests. This review does not cover them, except where a sentence says so.

| Severity | Count |
|---|---|
| CRITICAL | 0 |
| HIGH | 1 |
| MEDIUM | 5 |
| LOW | 6 |
| Not proven | 3 |

All five MEDIUM findings are about tests. In each one, the code of today gives the right
result, and no test would see a change that breaks it.

## HIGH

### P1. On Windows, an exported folder loses the access rights that its parent gives

- **Place:** `tamheed_md/export.py:122-131` (`_write`).
- **What is wrong:** the files are made inside a folder of `tempfile.TemporaryDirectory`, and
  the rename keeps the private rights of that folder.
- **Input:** each `export` or `init` on Windows. The test: a parent folder that gives the group
  `Users` the right to read, then `mkdir` of a plain folder and `export_data` of `sparse` in it.
- **What happens** (`icacls`, the same on 3.10.19, 3.11.14, 3.12.12 and 3.13.7):

  | Path | Rights |
  |---|---|
  | The plain folder | `Users` (read), `SYSTEM`, `Administrators`, the user: all inherited |
  | The exported folder | `SYSTEM`, `Administrators`, `OWNER RIGHTS`: none inherited from the parent |
  | `data/package.md` in it | the same three |

- **Why:** these versions of Python give a folder of the mode `0o700` a private access list, and
  its children inherit that list. A rename does not compute the rights again.
- **What the code says:** the comment at line 123: "The folder inside has the usual access
  rights". This is false on Windows.
- **Who meets it:** a person or a service with another account that must read the folder, for
  example on a shared folder. The account that ran the export still reads it.
- **Fix:** do not use `TemporaryDirectory` here. Make the folder beside the target with a plain
  `mkdir` and a random name (`secrets.token_hex`), and remove it in a `finally`. A test can
  compare the output of `icacls` with that of a plain folder. It runs on Windows only.

## MEDIUM: a test that does not test

The method: 654 small changes of seven modules, one at a time, in a scratch copy. After each
change the tests ran. 50 of the 572 changes outside `__init__.py` passed all the tests, and 8 of the
90 changes of `__init__.py`. Most of them change nothing that a caller
can see. The changes below break a rule of the contract.

### P2. No test holds the limit of 64 levels

- **Place:** `tests/tamheed_md/test_shared.py`, `test_the_bounds_hold_on_every_python`.
- **What is wrong:** the name `deep_ok` stands for 62 lists in an object, so 63 levels. `deep_no`
  has 65 levels. No test uses 64.
- **Proof:** with `_MAX_DEPTH = 63` in `__init__.py`, all 333 tests of the nine suites pass.
  The code of today is right: 64 levels give the fields, and 65 give `None`.
- **Fix:** use 63 lists for `deep_ok` and 64 for `deep_no`.

### P3. No test holds the heading of `package.md`, `registry.md` and `omissions.md`

- **Place:** `tamheed_md/mdparse.py:282`; `tests/tamheed_md/test_mdparse.py`.
- **What is wrong:** FORMAT.md 5.6 refuses a wrong first line with the word `heading`. The tests
  do this for an entity file, a family table and the edge table only.
- **Proof:** all tests pass with the line `file.heading(heading)` removed. The code of today
  refuses each of the three files on line 1.
- **Fix:** one test that loops over the three files.

### P4. No test holds that a JSON object is normal text in a normal column

- **Place:** `tamheed_md/mdparse.py:444` (`_store`).
- **What is wrong:** the condition `cell.key == "custom_attributes"` can go, and all tests pass.
  Then the reader refuses a valid export: a `statement` with the text `{"a": 1}`, or a title `{}`.
- **Proof:** the change survived. The code of today reads such a store, and validate is clean.
- **Fix:** give one requirement of `fixtures.hostile` the title `{}` and the statement `{"a": 1}`.

### P5. No test has an edge that ends at a standup report

- **Place:** `tamheed_md/source.py:134-135` (`_touches`).
- **What is wrong:** section 9 leaves out an edge with a report at one end. The one such edge of
  the fixtures has the report as its `from_id`.
- **Proof:** all tests pass with `or edge["to_id"] in reports` removed. The writer then refuses
  such a store, because the id has no file. The engine accepts the edge `FR-001 relates_to
  RPT-001`, and the code of today leaves it out.
- **Fix:** add that edge in `test_source.py`.

### P6. A test whose assertion cannot fail

- **Place:** `tests/tamheed_md/test_fixtures.py`,
  `test_the_trial_store_is_ready_for_its_jobs_today`.
- **What is wrong:** the name says that the trial store is ready. The body checks that
  `trial_ready` gives a `list`, and it always gives a list. A store that is not ready passes.
  A comment there says that a fault must not break the suite, so the choice is on purpose. The
  name still promises a check that nobody makes.
- **Fix:** rename it to say what it checks (`trial_ready` runs and gives a list). Make the start
  of the trial (T15) stop on a fault. Or skip the test with the faults as the reason.

## LOW

### P7. Two more refusals of the reader have a weak test

- `mdparse.py:530`: all tests pass with `name != "links"` removed. The test changes the name in
  the first marker only, so the refusal comes from the end marker that does not match. A whole
  `table` block in an entity file is not tested. Today it is refused with `built`.
- `mdparse.py:312`: all tests pass with the fault removed. The one test puts the wrong text on the
  last line of the file, where another fault gives the same line. Fix: put more lines after it.

### P8. `encode` raises a plain `ValueError` for a very long integer

- **Place:** `codec.py:35` (`str(value)`).
- **Input:** `encode(10**5000, "INTEGER")`, on all four versions. Python refuses to write more
  than 4,300 digits. `decode` of 5,000 digits gives `Malformed`.
- **The contract:** section 5.2 says "The format sets no limit on the size of an integer".
- No store can hold such an integer, because SQLite stops at 64 bits.
- **Fix:** change the contract: an integer has 64 bits. Refuse each other one with `Malformed`.

### P9. A fault in the rename also removes the user's empty target folder

- **Place:** `export.py:129-131`.
- **Input:** the target is an existing empty folder, and `made.rename(out)` raises. The test
  replaced `Path.rename` with a function that raises `PermissionError`.
- **What happens:** `OSError` as the contract says, but the folder of the user is gone. No content
  is lost. Its own access rights are.
- **Fix:** on a fault, make the folder again before the error goes on. Or accept it and say so.

### P10. The check of a left-out cell reads a list of all names

- **Place:** `mdparse.py:467` (`_left_out_id`). `rules.names` holds lists, so each left-out cell
  reads the names of all entities one by one.
- **Measured**, for one `parse`, with one left-out reference in five journal rows:

  | Journal rows | Left-out cells | Time in the function |
  |---|---|---|
  | 5,000 | 1,000 | 0.03 s |
  | 10,000 | 2,000 | 0.12 s |
  | 20,000 | 4,000 | 0.47 s |

  Two times the size gives four times the time. `validate` does it two times.
- **Fix:** hold one `frozenset` of all names in `_Rules`.

### P11. `validate` reads each entity file three times

- **Place:** `validate.py:91` and `:97`. `_compare` reads the file, then `parse` reads and parses
  it, then `built` reads and parses it again. `rules.json` is read four times.
- **Measured:** 20,000 journal rows take 16 s to validate, 9 s to write and 0.6 s to render.
  The growth is linear. The second parse gives nothing new, because each record has its `links`.
- **Fix:** one function of `mdparse` that gives the rows and the blocks of one pass.

### P12. One rule in two or more places

| Rule | Places |
|---|---|
| Which declared fields have a column | `mdrender._declared`, `guide._declared` (a test holds the two equal) |
| The text and the target of a link | `mdrender._link_text` and `_link`, `mdparse._linked_id`, `guide._entity_link` |
| The way back from a target to a name | `target_name` in `__init__.py`; `validate._has_file` has its own `replace` |
| The words ` (left out)` | `mdrender.py:161`, `mdparse.py:27`, `validate.py:23` |
| How a row of a table is split, and where the first table ends | `mdparse._cells` and `_columns`, `validate._first_table` |

The writer and the reader stay two separate works on purpose. That is no reason for `guide` and
`validate` to have a third form. **Fix:** put the link text, the words and the declared fields in
`__init__.py`, and let `validate` call `target_name` and `mdparse._cells`.

## Not proven

1. **An export from an elevated console.** Windows can give the new files the owner
   `Administrators`. With P1, the same person in a normal console can then have no access.
2. **A virus scanner or an indexer that holds a new file.** `made.rename(out)` can then fail, and
   there is no second try. The engine has a wait and a second try for its own replace.
3. **The removal of the temporary folder fails after a good rename.** The command would then say
   `refused`, although the export is complete.

## What I read and how

- `FORMAT.md` (all), each `tamheed_md/*.py` (all), and each file of `tests/tamheed_md/*.py`.
- Of the engine: `store.load`, `_columns_behind` and `_by_id` only.
- The whole suite on 3.10.19, 3.11.14, 3.12.12 and 3.13.7: 379 tests pass on each.
- **Random stores:** the rows of `full` with hostile values in each free column, then export,
  validate and compare with type. 176 stores over the four versions, and no difference.
- **Random edits:** 11,339 edits of one file of an export of `full` or `hostile`, then
  `validate`. No exception, no code 2. 613 edits gave "clean". A filter took out those that
  change only empty lines or the spaces around a cell. I read the 22 that it left. Each one is
  layout that the contract admits (18), or an exchange of two rows of the edge table (2), or a
  carriage return that the reader removed (2). The working tree now refuses such a carriage return.
- **Limits, by a run:** 64 levels and 1,000 digits with a minus sign. The tests hold 120, 60, 200
  and 1,000: a change of each constant by one makes a test fail.
- **Also tried, with no fault:** a target path of 216 characters; the working folder as the target
  (`PermissionError`, and nothing stays behind); a store file with a byte order mark (refused);
  a link cell with 12,000 hostile characters (0.3 s).
- No function of the tool has 50 lines. `fixtures.trial` has 58.
- The working tree changed when the mutation test started. I ran the changes of `__init__.py`
  again on the new state, and P2 also on its own. The tests of P3 to P6 did not change.

## What I did not read

- `guide_static/*.md`, the content of the five census files, `README.md`, the golden files.
- The engine, but for the three functions above.
- `plans/evidence/scripts-264/`, as ordered. Of the other reviews of T14, I only searched two for
  the words of my findings, after my own work.
- No run on macOS or Linux, on Python 3.14, or on a file system that knows letter case.
- No mutation test of `guide.py`, `facts.py`, `product.py` and `__main__.py`.
- No run on a field store. The scale figures come from a made-up journal of 20,000 rows.
