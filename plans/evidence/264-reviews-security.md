# Plan 264, T14 part 2: the security review of `tamheed_md/`

Reviewed on 2026-12-24 at `ede1892`, on Windows 11 with Python 3.13.7. The reviewer wrote none of the code. Every attack
below ran on a hostile folder or store that the reviewer built in a scratch folder. No repository file changed.

| Severity | Count |
|---|---|
| CRITICAL | 0 |
| HIGH | 1 |
| MEDIUM | 6 |
| LOW | 10 |

`fixtures.full` is the base of each attack: `<pkg>` is that store and `<out>` is its clean export. "Exit" is the exit code
of the real command line.

## HIGH

### H1. A linked data file or data folder of a package reads a place outside the package

- **Where:** `source.py` 48 (`data.is_dir()`), 68-70, 80 and 93. The engine's loader (`plugins/tamheed/db/store.py` 486) follows the
  link too. `inside()` guards the exported folder only, and nothing guards a store.
- **Attack:** a cloned package holds `data/requirements.jsonl` as a symbolic link to the store of another project on the
  machine, and the export then holds the other project's records.
- **Steps and result:**
  1. Replace `<pkg>/data/requirements.jsonl` with a symbolic link to `victim/data/requirements.jsonl` (30 rows), and empty the
     tables that referred to the old rows. `export` gives exit 0. The export has 30 entity files, all of the victim.
  2. Make a folder `evil` that holds only a junction `data` to `victim/data`. `export evil new` gives exit 0, with the
     same 30 files. A junction needs no special right on Windows.
  3. Link the data file to a JSON file outside that is no table. The export is refused (exit 2), and the message names
     the **keys** of that file: `unknown keys ['SECRET_KEY_NAME']`. The value is not in the message.
- **Limits:** the attacker must guess the path (a relative link gave the same 30 files), and the target must be a table of the same shape for its
  values to come out. The harm comes when the person shares the export.
- **Fix:** in `source.read`, before `_fingerprint`, refuse with `WrongShape` a `data` folder and each `data/*` entry that is not
  `inside(package, path)`. The engine has the same behaviour on `package_open`: that is a separate decision for the operator.

## MEDIUM

### M1. A link pattern of `validate` takes cubic time

- **Where:** `validate.py` 22 and 232: `_LINK.sub` on `\[.*\]\((.*)\)`. The docstring of `_has_file` says "The reader has accepted
  the link". That is false when the folder's own `rules.json` leaves the family out: `mdparse` then never reads the file.
- **Attack:** a folder drops one family from `reference/rules.json` and puts `[](` many times in a reference cell of that family,
  and `validate` does not end.
- **Steps:** remove `acceptance_criteria` from `families`. Set the cell of `requirement_id` in
  `data/acceptance_criteria/AC-001.md` to `"[](" * n`. Run `validate`.
- **Result:** the attack goes through the whole command: 2,400 characters add about 1 second. The pattern alone:

| Characters in the cell | Seconds |
|---|---|
| 1,200 | 0.12 |
| 2,400 | 0.96 |
| 4,800 | 7.6 |
| 9,600 | 60.5 |

  Each doubling costs 8 times more. By that rate a cell of 100,000 characters takes many hours (a calculation, not a run).
- **Fix:** two changes. Stop the check of the rows and references when `rules.json` differs from the fresh export (this also closes
  two forms of M3). Take the target with `cell[cell.rfind("](") + 2:-1]` and no pattern.

### M2. Links inside the folder multiply the paths without end

- **Where:** `validate.py` 113-139 (`_walk`). It refuses only a link that leads back to a folder on its own way.
- **Attack:** a chain of folders, each with two links to the next one, has 2 to the power n paths.
- **Steps:** make `z/d0` to `z/dN`. In each `z/d<i>` put the links `a` and `b` to `z/d<i+1>`. Call `validate._walk(out)`.
- **Result:** no refusal.

| Folders | Links | Seconds |
|---|---|---|
| 9 | 16 | 2.3 |
| 11 | 20 | 9.3 |
| 13 | 24 | 44 |
| 15 | 28 | 191 |

  By that rate a folder with 60 links does not end (a calculation, not a run), and the set of names grows in memory. Git carries symbolic links.
- **Fix:** an export has no link. Refuse each link in the folder with one finding, inside or not. If a link inside must stay legal,
  keep one set of the real folders already read and enter each one time.

### M3. A hostile folder makes `validate` end with a traceback

- **Where:** `validate.py` 110 (`text.decode`), 222 (`next` in a generator) and 149 (`file_name` of a key). The three calls sit
  outside the `try` of lines 96-104, and `validate_snapshot` catches only `Refused`, `_Stopped` and `OSError`.
- **Attack:** one crafted file gives no finding at all: the command prints a Python traceback in place of the report.
- **Steps and result:**

| Change to the folder | What `validate` raises |
|---|---|
| Drop `acceptance_criteria` from `families`. Write bytes that are not UTF-8 into `AC-001.md`. | `UnicodeDecodeError` |
| Drop the family. Write a file with no table. | `RuntimeError: generator raised StopIteration` |
| In `data/omissions.md`, give `entity_type` a fenced block with the JSON text `"\ud800"`. `rules.json` is unchanged. | `UnicodeEncodeError` |

  Each run gave exit 1 with an empty standard output. Exit 1 also means "differences", so a script cannot tell the two apart. The traceback
  shows source lines and paths of the tool, and no row text.
- **Fix:** do the first change of M1. In `_rows`, write a key that `file_name` cannot encode with `ascii()`, or have the reader refuse
  a primary key with half of a surrogate pair (word `key`).

### M4. `mdparse` has quadratic work on one cell, on many blocks and on repeated families

- **Where:** `mdparse.py` 36 (`_LINK`), 108 and the search for an end marker in `_block_text`, and 136-139 (one read for each item of `families`).
- **Attack:** a small file or a small `rules.json` keeps `parse` busy for a long time: the longest run below is 18 seconds, and the growth is quadratic. This reaches each tool that is built on `mdparse`.
- **Result:**

| Input | Size | Seconds |
|---|---|---|
| A reference cell `"[" + "](/" * n` | 24,000 characters | 1.0 (pattern alone) |
| The same | 99,999 characters | 18.3 (whole command) |
| Many lines `<!-- tamheed:value column=x -->` in one record | 256 KB, then 512 KB | 0.3, then 1.0 |
| `{"table": "requirements"}` 4,000 times in `families` | 276 KB, with 3 small entity files | 6.4 |

  The last cost is the count of repeats times the size of the family, so a large family makes it far worse.
- **Fix:** refuse a cell of a reference that is longer than a legal link can be, before the pattern (a path has 200 characters at
  most). Refuse a table that `families` names two times. Index the end markers of a file one time.

### M5. A store of 0.5 MB makes a family table of 20 MB

- **Where:** `mdrender.py` 210-223 (`_declared`) and 233-249. The table has rows times declared fields, and nothing bounds the fields. The test
  `name not in names` on a list is also quadratic.
- **Attack:** the registry row of a family declares thousands of fields, and each record then has thousands of empty cells.
- **Result:**

| Declared fields | Rows added | Size of the two data files | `data/requirements.md` |
|---|---|---|---|
| 2,000 | 200 | 130 KB | 1.3 MB |
| 4,000 | 400 | 255 KB | 5.0 MB |
| 8,000 | 800 | 504 KB | 19.6 MB |

  Twice the input gives four times the output, all of it in memory. The list alone: 40,000 names (0.95 MB) took 5.8 seconds, against 1.9 for 20,000.
- **Fix:** refuse a family with more than a fixed count of declared fields (for example 200), and use a `dict` for the names.

### M6. `export` writes through a target that is a link, and does not say where

- **Where:** `export.py` 103-107 (`_target` calls `resolve()`), and `_write`. `init` uses the same code.
- **Attack:** a cloned repository holds the link `out`, which leads to a new or an empty folder elsewhere on the machine. A person who runs `export <pkg> out` writes the export there.
- **Steps and result:** the link was `lk`, and its place was `other/real`.

| The target `lk` | Temporary folder | Removed | The export |
|---|---|---|---|
| A symbolic link to a place that does not exist yet | in `other/` | nothing | `other/real/` |
| A symbolic link to an empty folder | in `other/` | `other/real`, empty | `other/real/` |
| A junction to an empty folder | in `other/` | `other/real`, empty | `other/real/` |

  Each run gave exit 0 on the message "wrote" with the name of the link. The other file in `other/` stayed.
- **Severity:** the write is outside the path that the person sees, so the plan's scale could call it CRITICAL. The reviewer gives MEDIUM. The tool follows a path that the person named. It never
  overwrites or deletes a file: the place must be new or an empty folder. The parent must exist, and the names of the files are fixed. The coordinator can rule in another way.
- **Fix:** refuse a target that is itself a symbolic link or a junction, before `resolve()`. As a minimum, print the resolved path.

## LOW

### L1. A lone carriage return passes as clean

`validate.py` 92 and `mdparse.py` 83 remove every carriage return, and not only the one before a newline. CommonMark reads a lone one as a line end,
so a viewer can show other lines than the reader saw. Run: 8,458 carriage returns inside `guide/builders.md` and one inside a word of
`FR-001.md` gave `clean`, exit 0. **Fix:** change `\r\n` to `\n` only. A lone one is then a difference, or a refusal with the word `part`.
`FORMAT.md` section 2 needs the same change.

### L2. `rules.json` can switch off the name check and drop records without a word

`mdparse.py` 138, 255 and 294. The checks of the primary key run only when the key was read as a plain cell. Run 1: `rules.json` lists `requirements.id` as
a reference, and each of 3 files says `[FR-001](...)`. `parse` gives **1** row and no exception: two files vanished. Run 2: it lists
`packages.name` as a reference, and `parse` gives **0** package rows. `validate` still gives code 1, because it compares `rules.json` too. The owner of a
folder can write any record anyway, so this is a hardening point for tools built on `mdparse`. **Fix:** in `_read_rules`, refuse a reference whose
column is a primary key, and one whose table is not a family.

### L3. The file can change between the check and the read, and a hard link is not seen

**The severity:** this is a read outside the folder, which the plan's scale calls HIGH. It is LOW here because it needs a second process with the right to write
in the folder during the run, or an archive tool that makes hard links. A folder that is only handed over cannot do it. The run put the change in with a patched
`islink`, and not with two processes.

`mdparse.py` 74-76 (`islink`, then `read_bytes`), and `validate.py` between `_walk` and line 92. Run: a hook replaced `FR-001.md` with a link to a file
outside directly after `islink`, and `parse` gave the outside text. A hard link
to a file outside has no mark: `validate` read it and gave code 0. Git and zip carry no hard link, and tar does. **Fix:** open the
file one time, then compare `os.fstat` of the handle with `os.lstat` of the path. Or write in `FORMAT.md` that a folder which another process
changes is out of scope.

### L4. `_say` lets control characters of ASCII through

`__main__.py` 61-63 and `export.py` 32-33. `backslashreplace` changes only the characters outside ASCII, so ESC (U+001B), BEL and backspace
stay. Run: `_say` of a `Refused` with `ESC[2J` wrote the raw ESC. The same holds for the file name in a `Moved` message. No single hostile store
that reaches this was found: each other message writes its names with `repr` or `ascii`. A file name with ESC needs POSIX, and a change
during the read. **Fix:** use `validate._one_line` for each line that the command prints.

### L5. The text of `mdparse.Malformed` holds raw text of the folder

`mdparse.py` 44. A column name of `rules.json` with a line break and ESC came back in `str(error)` as it was. `validate` is safe, because it prints the word only.
A tool that prints the exception is not. **Fix:** write the reason with escapes in the constructor, and say in `FORMAT.md` that it can hold folder text.

### L6. A page path `data./package.md` lands in `data/` on Windows

`export.py` 25 and 85. The pattern accepts a dot at the end of a part, and Windows removes it. Run: `pages_for` gave `data./package.md` and `reference./rules.json`, and
the export held the forged `data\package.md` and `reference\rules.json`. The write stays in the target, and the project's own `pages_for` never gives such a name.
**Fix:** a part must not end with a dot.

### L7. The store reader accepts JSON that a second reader reads in another way

`store.py` 497 (the engine) and `source.py` 81. `json.loads` runs with its defaults. Run on one row: `NaN` became null and `Infinity` became the text `Inf`. `true` in a text column became `1`,
and a key written twice kept the second value. Each export gave no word about it. A reviewer who sees the first `title` in a diff does not see what is exported. **Fix:**
`source` already reads each file for its digest: refuse there a constant and a double key, with the two hooks that `fields_of` has.

### L8. A stored value can look like another part of the record, and the kickoff prompt is not screened

The operator ruled that long text is live Markdown, and `index.md` warns the reader. So these are facts for that ruling and not faults of the code. Run on one export:

- A `statement` with the line `**column: rationale**` shows a second column in a viewer. The record had no such marker, so the reader is not misled.
- An HTML comment in a value stays in the file. A viewer hides it from the person, and an agent reads it.
- U+202E (text direction) in a title is a simple character, so it goes into the cell and the family table as it is.
- A kickoff prompt that the engine's own `_INJECT_RE` matches is exported with no word, and `index.md` names that prompt under `Start here`. `handoff_emit` screens the
  same row (`SECURITY.md`, boundary 3).

**Fix:** let `export` print one warning when an Approved prompt matches `_INJECT_RE`. Add the direction characters (U+202A to U+202E, U+2066 to U+2069) to `CONTROL`, which moves such a value into a JSON fence.

### L9. `validate` says `clean` for a folder that holds `.claude/` or `.vscode/`

`validate.py` 128, by the rule in `FORMAT.md` section 12. Run: with `.claude/settings.json` (a `hooks` key) and `.vscode/tasks.json` added, the command printed one line, `clean`, exit 0.
An export is made to be opened by an agent, and settings in such a folder can hold commands. **Fix:** print one line for each folder that was not checked (`.claude: not checked`), or
ignore only `.git` and `.obsidian`.

### L10. `init` rests on the engine's name rule, which lets two names through

The engine's `_NAME_RE` (`tamheed_server.py` 62) uses `match` with `$`, so `abc` with a newline at its end passes, and `nul` passes too. Run: Windows then refused both paths (exit 2). On POSIX the first one would
make a folder with that name inside the temporary folder (not run). No name leaves the temporary folder. The refusal prints the whole path of the temporary folder, with the name of the user in it.
**Fix:** use `fullmatch` in the engine. In `init`, print the reason of an `OSError` with no path of the temporary folder.

## A new fault in the working tree (MEDIUM, not in the counts)

Another agent changed `tamheed_md/` at 19:18 during this review, with no commit yet. The line numbers and the counts above are for `ede1892`. The runs for M6, L10,
the link table and the names came after the change, which does not touch that code. Two results about the new text:

- **`_exact_float` in `__init__.py` raises for a hostile exponent.** `fields_of('{"a":1e-9999999999999999999}')` raises `decimal.InvalidOperation`, which is no `ValueError`, so
  `fields_of` does not catch it. One such row in a store stops `export` with `failed: InvalidOperation` (run, exit 2). At `ede1892` the reader of the number was `float`, which reads it as zero.
  **Fix:** catch `ArithmeticError` in `_exact_float` and raise `ValueError`, so the text stays plain text.
- **The new last handler of `__main__.py` changes M3 in part.** Two of the three attacks were run again: each gives one line `failed: ...` and exit 2, and no traceback. The findings are still lost, and a caller of
  `validate.validate` still gets the exception. The handler prints the text of any exception through `_say`, so L4 matters more.

## Not proven

- **The harm of L9.** The reviewer opened no agent and no editor on the folder.

- **A link to a network path on Windows.** `entry.is_dir()`, `is_file()` and `os.path.realpath` follow a link before `inside` refuses it. A link to `\\host\share` could make
  Windows contact that host and send the user's credentials. The task forbids a network call, so it did not run. To refuse each link without following it (M2) closes this too.
- **A named pipe on POSIX.** A pipe called `index.md` is "not a folder" for `_walk`, and `read_bytes` would wait without end. Git carries no pipe, and tar does.
- **Device names on older Windows.** A family called `nul` or `con` in `rules.json` is accepted. On this build it was harmless.
- **A very large file.** Each file is read whole, with no limit. A size limit was not looked for in practice.

## The fixes that I verified

| Fix | Run | Result |
|---|---|---|
| A table name is `[a-z_]+` | 9 names in `families` and `columns`: `../../outside`, `..`, `a/b`, `A`, `requirements` with a newline, with a space, the empty text, `c:`, two fullwidth dots | **Holds.** Each is `Malformed`, word `form`. |
| A path whose real place is outside is refused before it is read | 8 paths (`reference`, `data`, a family folder, `rules.json`, an entity file, `package.md`, a family table, `index.md`), each with a symbolic link, a chain through a link inside the folder, and a link to a place that does not exist. The 3 folders also with a junction. An audit hook resolved the real path of each open and each folder listing. | **Holds.** The function that reads the path refuses with `place`, `validate` gives code 1, and there were **0** opens outside in the 27 cases. A control read through the same link made the hook fire each time. Ways around: the race and the hard link of L3. |
| A `rules.json` of another shape or nested too deep is refused | 11 texts: a list, `null`, 200,000 levels, an object of 100,000 levels, an integer of 5,000 digits, wrong types, a byte order mark, `NaN`, no key | **Holds.** `Malformed` for ten, and the documented `KeyError` for `{}`. `validate` gave code 1 or 2 and never raised. Ways around by the content of a legal shape: M1, M3 and L2. |

## What held

- **The writer:** 8,400 hostile rows (fences, marker lines, labels, headers of a table, tokens, control characters, in six columns and in custom fields) went through `render` and `parse`. Each row
  came back equal, and `validate` was clean. No value broke out of its block, forged a marker or gave a second reading.
- **The patterns:** see the table below.
- **The names:** each of the 7 hostile ids of the fixture (`FR-9/x`, `FR-15\..\x`, `FR-12.` and more) has its file directly in `data/requirements/`. No id gave a name with a separator, a colon or a dot at its end.
- **The target:** `NUL`, `a:b`, `keep.`, `keep` with a space, another letter case, `..` and a target inside the package. A full folder was never changed, and no temporary folder stayed. For a target that is a link, see M6.
- **`init`:** `../../x`, `a/b`, `C:x` and `.` are refused by the engine's name rule. For two names that pass, see L10. `--title` and `--profile` reach no path. The import of the server starts nothing and writes no `CLAUDE.md` (`_WIRE_ROOT` is false).
- **Deep nesting and numbers:** custom fields of 60 to 20,000 levels, each read or refused as `Malformed`. In a store: deep nesting, a huge integer, a list and half of a surrogate pair, each refused in one line.
- **No** `eval`, `exec`, `pickle`, `subprocess`, shell or network call in `tamheed_md/*.py`. Each temporary folder comes from `tempfile`, with a random name.
- **The report:** no finding held a value outside a key. A file name with ESC, U+202E or many spaces stays one escaped line that ends with the finding.

### Each pattern and each call of `re`

22 compiled patterns, each with 24 inputs of 100,000 characters, and the 6 calls with no compiled name, each with 16. The time is the slowest input. A run stopped after 12 seconds.

| Pattern or call | Slowest |
|---|---|
| `mdparse._LINK` | **stopped** (M4) |
| `validate._LINK` | **stopped** (M1) |
| `facts._IN_SET`, `facts._GLOB` | stopped. They read only the engine's own schema, so no attacker reaches them. |
| `facts._COMMENT`, `facts._VALUE` | 0.03 s. The same source. |
| `mdparse`: `_TABLE_NAME`, `_RECORD`, `_VALUE`, `_BUILT`, `_LABEL`, `_FENCE`, `_DELIMITER` | 0.002 s |
| `codec`: `_INTEGER_SHAPE`, `_BACKTICKS`, `_FENCED` | 0.002 s |
| `__init__`: `CONTROL`, `_NOT_IN_A_PREVIEW`, `_FENCE_START` | 0.005 s |
| `export._PAGE`, `guide._SAFE_ID`, `guide._VERDICT` | 0.002 s |
| `validate.py` 66 (`_one_line`) | 0.023 s |
| `__init__.py` 103 and 161, `guide.py` 193, 251 and 338 | 0.009 s |

### Each call of `json.loads`

| Place | Hostile text? | Double key | `NaN` | Huge integer, deep nesting |
|---|---|---|---|---|
| `__init__.py` 250 (`fields_of`) | yes | refused, so plain text | the same | the same: 1,000 digits, 64 levels |
| `codec.py` 112 and 122 | yes | refused: the text is not the one written form | refused | refused, word `form` |
| `mdparse.py` 176 (`rules.json`) | yes | the last one counts | refused where the shape needs another type | refused, word `form` |
| `validate.py` 78 (`rules.json`) | yes | the last one counts, and the file then differs from the fresh export | the same | caught, and the reader refuses it |
| `source.py` 81 and the engine's `store.py` 497 | yes | **the last one counts** (L7) | **becomes null** (L7) | refused in one line |
| `guide.py` 143 | no: the census of the tool | | | |

The cells for a double key in `codec`, `mdparse` and `validate`, and for `NaN` in `codec`, come from the code and not from a run.

## What I did not test

- POSIX and macOS: links, pipes, access rights of the temporary folder, a file system that knows letter case.
- Python 3.10 to 3.12, where the limits of the JSON reader differ.
- The rendering in Obsidian or in another viewer, and an agent or an editor that opens a folder with planted settings.
- A real race between two processes: L3 used a hook at the exact point. The rename of the target was read and not raced.
- The engine beyond the calls that this tool makes, and the text of the census and of `guide_static/`.
