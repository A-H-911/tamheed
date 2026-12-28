# Plan 264: independent audit of the golden files

Date: 2026-12-24. The contract is `tamheed_md/FORMAT.md`. The auditor did not open, list or
read the folder of the private program.

`FORMAT.md` changed during the audit. I read the version of commit `fb93105`. I then read the
whole difference to the version in the working tree (sha256 `6473dd7e...55b32393`) and ran
each check again: the results are the same. The new text settles U17, U19 and U20. They stay
in the list with that note.

## Result

- The golden export agrees with `FORMAT.md`. 34 of 34 files under `export/data/` are equal
  byte for byte to files that I derived. The 21 files that the task names are among them.
- The 28 malformed cases are each refused by `FORMAT.md`, and each line agrees with the table
  of section 5.6 or is not decided by it. **One case file has a fault:**
  `simple-text-in-a-block.md` breaks two rules on one line, so its reason word can be `form`
  or `order`. In `block-out-of-order.md` `FORMAT.md` permits a second line. For
  `id-is-not-the-file-name.md` it names no line.
- The 162 codec cases agree with `FORMAT.md`: 76 values, 42 attributes, 44 refusals.
- I found no fault in an export file or in a codec file. I found gaps in `FORMAT.md`. Three of
  them (U1, U2, U3) can make a correct-looking reader fail, or accept a wrong file. Fix them
  before the reader task.

## 1. How I derived the bytes

1. I wrote `FR-001.md`, `FR-002.md` and `FR-003.md` by hand from `FORMAT.md`,
   `snapshot.json` and `rules.json`. I had not opened any file of `export/data/` then. All
   three were equal at the first comparison.
2. I wrote my own writer and my own codec from `FORMAT.md`. They import nothing from
   `tamheed_md`. The writer was equal on all 34 files at its first run. I opened golden files
   only after that run.
3. My codec had one fault at the first run, and my test loop had one. Both were mine and not
   of the golden files:
   - I wrote the JSON text of a column with `ensure_ascii=True`. The case "a carriage return
     beside Arabic text keeps the Arabic" showed it. See U8: the sentence is easy to misread.
   - My loop looked for the kind `attr`. The kind in `refused.json` is `field`.
4. I compared my own `is_simple`, `is_plain`, `ends_in_fence` and `file_name` with those of
   `tamheed_md/__init__.py` on 300,000 random hostile texts: 0 differences. The control
   characters are equal for each code point from U+0000 to U+FFFF. `fields_of` is equal on 12
   texts, with the limit of 64 levels among them.
5. I checked the inputs too. The columns (names, types, order) and the references of
   `rules.json` equal those of the DDL after its 12 migrations, for the 15 tables. The bytes
   of `rules.json` follow section 10. The rows of `snapshot.json` are in the order of section
   8, and each `custom_attributes` is in its normal form.
6. No golden Markdown file holds a carriage return. Each one ends with exactly one newline.

The limit of this proof: I read the same `FORMAT.md` as the private program. Where the text
has two readings and both of us took the same one, the comparison cannot show it. Section 5
lists the places that I found.

## 2. The export files

| File under `data/` | Derived by | Result |
|---|---|---|
| `requirements/FR-001.md` | hand and script | equal |
| `requirements/FR-002.md` | hand and script | equal |
| `requirements/FR-003.md` | hand and script | equal |
| `requirements/FR-9%2Fx.md` | script | equal |
| `requirements/FR-10%7Cx.md` | script | equal |
| `requirements/NFR-1.md` | script | equal |
| `decisions/DEC-001.md` | script | equal |
| `decisions/DEC-002.md` | script | equal |
| `risks/RISK-001.md` | script | equal |
| `register_entries/ENT-001.md` | script | equal |
| `registers/REG-001.md` | script | equal |
| `progress_entries/PE-002.md` | script | equal |
| `package.md` | script | equal |
| `registry.md` | script | equal |
| `omissions.md` | script | equal |
| `trace-edges.md` | script | equal |
| `requirements.md` | script | equal |
| `risks.md` | script | equal |
| `register_entries.md` | script | equal |
| `kpis.md` | script | equal |
| `lessons.md` | script | equal |

The other 13 files were not in the task. They are equal too: `acceptance_criteria.md`,
`acceptance_criteria/AC-001.md`, `acceptance_criteria/AC-002.md`, `decisions.md`,
`phases.md`, `phases/PH-1.md`, `progress_entries.md`, `progress_entries/PE-001.md`,
`progress_entries/PE-003.md`, `registers.md`, `risks/RISK-002.md`, `slices.md`,
`slices/SL-001.md`.

## 3. The malformed cases

I compared each file with the file that it replaces, and read the whole difference. Each
file holds the change that its name tells. I judged each line from the text of section
5.6. I ran no reader.

`FORMAT.md` gives no list of reason words. It says only that the reason holds the word
`reason` of the case. So I could judge only that each word fits its refusal. Each one does, but one
file has a second refusal on the same line.

| Case | Line | Word | Judgement |
|---|---|---|---|
| `long-with-no-block.md` | 9 | block | agrees (the row of `title`) |
| `block-with-no-cell.md` | 65 | block | agrees |
| `two-blocks-for-one-cell.md` | 65 | block | agrees (the second block) |
| `block-out-of-order.md` | 36 | order | **not decided by `FORMAT.md`**, see U2 |
| `links-block-after-a-value-block.md` | 52 | order | agrees |
| `simple-text-in-a-block.md` | 50 | form | **fault of the case file**, see below |
| `fence-too-long.md` | 43 | form | agrees |
| `block-with-no-end.md` | 50 | end | agrees |
| `block-with-no-label.md` | 48 | label | agrees |
| `label-of-another-column.md` | 50 | label | agrees |
| `label-with-the-encoded-key.md` | 65 | label | agrees |
| `integer-with-a-zero-first.md` | 14 | form | agrees |
| `unknown-column.md` | 13 | column | agrees |
| `missing-column.md` | 11 | column | agrees, when a missing column counts as "out of order" (U5) |
| `id-is-not-the-file-name.md` | 7 | name | the refusal is in section 6; **the line table has no row for it** (U5). Line 7 is the sensible line. |
| `record-of-another-table.md` | 3 | table | agrees |
| `heading-is-not-the-name.md` | 1 | heading | agrees |
| `line-in-no-part.md` | 48 | part | agrees |
| `reference-that-is-not-a-link.md` | 10 | link | agrees |
| `link-to-another-table.md` | 10 | link | agrees |
| `link-with-another-text.md` | 10 | link | agrees |
| `wikilink.md` | 10 | link | agrees |
| `field-key-two-times.md` | 29 | key | agrees (the second row) |
| `field-that-is-not-a-number.md` | 28 | form | agrees, by section 12: the line of the cell |
| `field-table-with-no-fields-cell.md` | 25 | field | agrees (the header row) |
| `fields-cell-with-no-field-table.md` | 22 | field | agrees, when the field table counts as the "block" of the token. The two field blocks then have no cell too (U3). |
| `byte-order-mark.md` | 1 | mark | agrees |
| `edge-end-that-is-not-a-link.md` | 5 | link | agrees |

**The fault in `simple-text-in-a-block.md`.** The block of `priority` stands before the block
of `statement`. In `rules.json` the column `priority` comes after `statement` and
`rationale`. So the block of line 50 holds simple text (`form`), and it is also out of order
(`order`), by the same reading that gives line 36 in `block-out-of-order.md`. A reader that
checks the order before it calls the codec gives the reason `order` and fails the case. The
line stays 50 in both readings. `FORMAT.md` does not rank the two. Correction: put the block
after the block of `statement` (after line 61 of the golden `FR-001.md`) and before the block
of `review notes`. The line of the case then becomes 65.

### Refusals of `FORMAT.md` that no malformed case covers

1. A file that is not UTF-8 (section 2). It has no line in `FORMAT.md` either.
2. A `(fenced)` cell with no block.
3. A fenced block whose closing fence has no end marker on the next line (5.4).
4. A marked block that holds marker text, a control character or an open fence.
   `refused.json` covers it for the codec only.
5. A field table whose fields `fields_of` does not give back: a key that is not simple text,
   more than 64 levels, more than 1000 digits (5.6).
6. A link target that `link_target` or `file_name` does not write, for example
   `FR-9%2Fx.md` in place of `FR-9%252Fx.md`, or `%2f` (section 4).
7. A reference to `entity_index`, or an edge end, whose folder is not a family table.
8. An edge whose relation is not simple text (section 6).
9. A column in the wrong order (only an unknown one and a missing one have a case).
10. Two value blocks of the field table in the wrong order.
11. An `INTEGER` cell with a `+`.

These have a codec case in `refused.json` and no case for `mdparse`: a fenced block that holds
plain text, a fence that is too short, an integer with a `+`, a JSON text with other spacing
or other escapes, a marked block with no line. That is enough, when `mdparse` gives each block
and cell to the codec.

Also, no file of the golden export holds a **marked** value whose first line is a code fence
(U1). Items 6 and U1 are the two that I would add first.

## 4. The codec cases

I ran all 162 cases through my own codec. `values.json` and `attrs.json` ran in both
directions, with the type of the value compared. `refused.json` ran through my own decoder.
Result: 0 differences.

I also read these cases against the text one by one:

- `values.json`: 120 and 121 characters; a no-break space at each end; U+007F; text `12`,
  `+5` and `007` in an `INTEGER` column; the empty text in an `INTEGER` column; only a
  newline; two newlines at the end; the four tokens as values; three backticks with a
  backtick later in the line; a closing line with four spaces; a line of tildes inside a
  backtick fence; marker text beside runs of three and five backticks; U+2028 and U+2029;
  U+0085 beside Arabic; a carriage return beside Arabic; a surrogate with no pair; three
  backticks and a carriage return.
- `attrs.json`: a pipe in a key; the six characters of the pipe escape as text; 118 and 119
  characters; twenty pipes (122 characters in the cell); a newline and marker text; a short
  string with marker text; an open and a closed fence; a pipe inside a `json` fence.
- `refused.json`: minus zero; a fence that is too short; a `json` fence with two lines;
  `\u000d` in place of `\r`; `1e999`; `1.00`; Arabic written with escapes; a `text` fence for
  a field.

Each one agrees with sections 3 and 5.2 to 5.6. For minus zero, two sentences of the first
version disagreed (U20). The case follows section 5.6 and the new text.

## 5. Sentences of `FORMAT.md` that are unclear

### The three that matter most

**U1. How a reader tells a marked block from a fenced block (5.3, 5.4).** No sentence says
it. The bytes do not tell. The text of these two values is one and the same block:

- the value `a`, carriage return, `b`: a fenced block with a `json` fence;
- the three-line value that holds the line of three backticks and `json`, the line `"a\rb"`,
  and the line of three backticks: it is plain text, so it is a marked block.

Only the cell, `(fenced)` or `(long)`, tells them apart. A reader that looks at the first
line of the block refuses a good file, or gives a wrong value. No golden file shows it. Add:
"The token of the cell gives the form of its block." Add a golden value whose first line
opens a fence that closes. Add a rule for a block whose form is not the form of its cell: it
is in neither list of 5.6.

**U2. Which block is "out of order" (5.6).** Two blocks changed places. The line can be the
block that comes too early (line 36 in the case) or the one that comes too late (line 43).
The golden file takes the first. The rule for the `links` block takes the late one (line
52). Say: "the first block that is not the next one that the cells ask for".

**U3. Which refusal comes first when a file has more than one (5.6).** "`mdparse` names one
line for each refusal", but it raises one time. In `fields-cell-with-no-field-table.md` the
cell of line 22 has no table, and the two field blocks have no cell. In
`long-with-no-block.md` the block of `rationale` is also not the next one. All golden cases
agree with the rule "the lowest line wins". Write that rule. It does not decide two refusals on
one line, as in `simple-text-in-a-block.md`. Add which check comes first there: label, cell,
order or codec.

### Gaps in the refusals

**U4. The reason words.** They are only in `cases.json`: `block`, `order`, `form`, `end`,
`label`, `column`, `name`, `table`, `heading`, `part`, `link`, `key`, `field`, `mark`. The
line table of 5.6 needs a third column with the word.

**U5. Refusals with no line.** The table of 5.6 has no row for: an `id` cell that gives
another name; a file that is not UTF-8; a missing last column (no later row can carry the
line); a fields object that `fields_of` refuses; a row with too few or too many cells; a
header row with other words; a missing record marker; a second record in an entity file or in
`package.md`, or none; the relation of an edge.

**U6. Built blocks that are missing or broken.** Section 5 makes `links` a part of an entity
file. No sentence says if a reader refuses a file with no `links` block, with two, with no
end marker, or with an unknown block name. No sentence says if `parse` reads the
`<table>.md` files at all.

**U7. Files and rows that are missing, extra, double or in another order.** "Every exported
table has its file". Must a reader refuse when `registry.md` is absent, or when an unknown
folder is there? Two edges can be equal, and two records of `registry.md` can have one key.
The rows of `trace-edges.md` or `registry.md` can be in another order. `parse` must give the
order of section 8. A reader can sort them, keep them or refuse them.

### Sentences with two readings for a writer or a codec

**U8. "When that text holds a control character" (5.5).** "That text" is the JSON text and
not the value. A carriage return in a value gives `\r` in the JSON text, so the other
characters stay. U+0085 stays raw in the JSON text, so each character is escaped. I read it
wrongly the first time. Section 5.4 uses "the JSON text" before 5.5 defines it, and names no
section. Add a pointer to 5.5 and the two examples.

**U9. Row 1 of the field values (5.5)** says "JSON text has 120 characters at most". The
paragraph below says that the count applies to the cell, after the pipe escape. The two
differ for text with pipes. Correct the row: "whose cell has 120 characters at most".

**U10. "Any count of empty lines" (5, 6).** It is not clear if zero is a count. It is also
not clear if the rule covers the one empty line between the label and the opening marker:
5.3 calls the label a part of a *block*, and section 5 speaks of the parts of a *record*. Can
an empty line come before the heading? "Line 1" for a heading suggests that it cannot.

**U11. The delimiter row (5.1).** A reader accepts any GFM delimiter row. No sentence says if
it also accepts GFM forms of the other rows: no pipe at the ends, or `\|` in a cell. No
sentence says what ends a table.

**U12. "The relative path from the file that holds the link" (4).** For a link inside one
folder, `FR-002.md` is also a relative path. The table below gives `../requirements/FR-001.md`
for each entity file, and the golden export follows it (`FR-002.md`, `PE-002.md`). Say that
the path always starts at `data/`: `../<table>/<name>`.

**U13. An empty text in a reference column (5.2).** Row 2 comes before row 4, so the cell is
`""` and not a link. Section 4 then says that a reader refuses it. The foreign key makes it
unlikely in a store. One sentence decides it.

**U14. A link to an id that no table holds (4).** For a reference to `entity_index` the
writer must search the family tables for the id. No sentence says what `render` does when it
finds none. The same is true for a source or an edge end.

**U15. `Not registered in this store.` (7.2).** "Before the table" can be inside the built
block or before its marker. The golden `kpis.md` has it inside. Section 6 supports that,
because the file has two parts only.

**U16. Declared fields (7.2).** No sentence says what happens when `fields` is not a list, or
when an item is not an object with a `name`. My writer ignores such an item.

**U17. The order of `Snapshot.left_out` (9, 10). Settled during the audit.** The first
version gave no order. Section 9 now does, and the golden snapshot agrees with it.

**U18. The rebuild table (7.4) is not complete.** It misses these writes, and the rule above
it says "each block that the write changes":

- a new entity with a reference: the `links` block of each target;
- a changed `custom_attributes.fields` in `registry.md` or in a register: the columns of a
  family table;
- a new row in `registry.md`: the `registered` cell in `statistics` and the line of U15;
- a new row in `registry.md` or `omissions.md`: its count in `statistics`.

**U19. The two bounds of `fields_of` and the codec (5.5). Settled during the audit.** The
text now says that the codec does not apply them and that `mdparse` does. One point stays for
the codec: Python raises a plain `ValueError`, and not `Malformed`, when it reads an integer
of more than 4300 digits.

**U20. Minus zero (5.2 against 5.6). Settled during the audit.** The first version
said that a reader reads a cell of the shape
`-?(0|[1-9][0-9]*)` as an integer. `-0` has that shape. The law of 5.6 refuses it, because
`encode(0)` gives `0`, and `refused.json` has the case. The new text has the shape
`0|-?[1-9][0-9]*` and names `-0`. It agrees with the case.

**U21. The line of a codec refusal (12 against 5.6).** Section 12 says "the first line of the
block". By 5.3 the first line of a value block is the label line. Section 5.6 says the opening
marker line. For `simple-text-in-a-block.md` that is 48 against 50, and for
`fence-too-long.md` it is 41 against 43. The golden cases follow 5.6. Correct section 12.

**U22. A long path and a clash of letter case (4).** The table says "is refused". The text
names only `render`. No sentence says if `mdparse` or `validate` refuses them too.

**U23. The words for the id order (8) are not what the SQL does.** The SQL key 1 includes the
`-`. The words exclude it. The SQL key 2 reads a number only at the start of the rest, and
gives 0 when there is none. "The first number after it" would give 9 for `FR-x9`. For an id
with no `-`, key 1 is empty in the SQL and the whole id in the words. The section says that
the SQL decides, so this can hurt only a reader that has its own sort.

## 6. Count

| Item | Count |
|---|---|
| Export files that the task names: checked / equal / different | 21 / 21 / 0 |
| All files under `export/data/`: checked / equal / different | 34 / 34 / 0 |
| Malformed cases: checked / refused by `FORMAT.md` / line against 5.6 | 28 / 28 / 0 |
| Malformed case files with a fault (two refusals on one line) | 1 |
| Malformed cases whose line `FORMAT.md` does not settle | 2 |
| Codec cases: checked / different | 162 / 0 |
| All files checked: export, malformed, codec | 65 |
| Byte differences found in the export and codec files | 0 |
| Unclear places in `FORMAT.md`: found / settled during the audit / open | 23 / 3 / 20 |
