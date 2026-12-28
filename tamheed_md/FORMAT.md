# The Markdown export format

This file is the contract of the `tamheed_md` tool (plan 264). Every module and every test
follows it. Where a golden file under `tests/tamheed_md/golden/` and this file differ, this
file is right and the golden file has a fault.

The builder's page, `guide_static/format.md`, tells the same grammar to a person who works
in an exported folder. This file adds the types, the function signatures and the refusals.

## 1. The exported folder

```
<out>/index.md
<out>/guide/      format.md  families/<table>.md  operations.md  gates.md  readiness.md
                  builders.md  workflows.md  method.md  not-in-this-export.md  coverage.md
                  operations/<id>.md  gates/<id>.md  readiness/<id>.md  families/<table>/<id>.md
                                        one page for each rule of the census
<out>/data/       package.md  registry.md  omissions.md  trace-edges.md
                  <table>/<name>.md     the record of one entity
                  <table>.md            the family table, built text
<out>/reference/  schema.sql  rules.json  manifest.json
<out>/.gitattributes
```

A path in this file is relative to `<out>` and uses `/`.

**One page for each rule** (the operator's ruling of 2026-12-24). A census entry names a
page: `guide/operations.md`, `guide/gates.md`, `guide/readiness.md` or the page of a family.
The entry has a page of its own in the folder of that name: `guide/readiness/<id>.md` for an
entry of `guide/readiness.md`. The file name is the id of the entry. The named page is then
an index with one row for each entry. A row has a link to the page of the entry, and one
sentence that says what the rule is. A reader opens the index, and then only the rules that its work needs. An
entry that names a page that a person wrote (`guide/format.md`, `guide/builders.md`) has no
page of its own: that page carries it. An entry with no place in the export is a row of
`guide/not-in-this-export.md`.

## 2. Bytes and lines

| Rule | Text |
|---|---|
| Encoding | UTF-8 with no byte order mark. |
| Line end | One newline character (U+000A). Each file ends with one newline. |
| Line | A line ends at a newline only. A reader splits text on the newline character and never calls `str.splitlines`. |
| Carriage return | A writer never writes one. A reader reads a carriage return and a newline together as one newline: a checkout can give such line ends. It refuses each other carriage return (5.6), because a reader that removes one changes what the file says. |
| Refused bytes | A reader refuses a file that is not UTF-8, and a file that starts with a byte order mark. |
| Clock | No file holds the time of the export. Two exports of one store are equal byte for byte. |
| `.gitattributes` | The file holds one line: `* text eol=lf`. |

## 3. Characters

| Name | Definition |
|---|---|
| Control character | A character that the pattern `CONTROL` of `tamheed_md/__init__.py` matches: U+0000 to U+0008, U+000B to U+001F, U+0080 to U+009F, U+2028, U+2029, and U+D800 to U+DFFF. Tab, newline and U+007F are not control characters. |
| Marker text | The text `<!-- tamheed:`. Every hidden line of the format starts with it. |
| Plain text | Text for which `is_plain` of `tamheed_md/__init__.py` is true. It holds no control character and no marker text. It does not end in an open code fence. Only plain text is written as raw lines. |
| Open code fence | `ends_in_fence` of `tamheed_md/__init__.py` decides, by the rules below this table. |
| Simple text | Text for which `is_simple` of `tamheed_md/__init__.py` is true. A cell holds simple text as it is. |

A text ends in an open code fence when a fence that it opens has no closing line. The rule
reads the text line by line:

1. A line opens a fence when it has 3 spaces at most, then 3 or more backticks or 3 or more
   tildes. After backticks, the rest of the line must hold no backtick.
2. A line closes the fence when it has 3 spaces at most and then a run of the same
   character. The run is as long as the opening run, or longer. Only spaces and tabs
   follow it.
3. Inside a fence, each other line is code. A line of the other character opens nothing.

Measured on Obsidian 1.16.2: such a value shows the rest of its page as code. `<pre>`,
`<script>`, a `$$` block and `%%` alone on a line do the same, and no rule looks for them.
The order of the parts (section 5) keeps the tables and the `links` block safe from each of
them.

Simple text obeys all of these rules:

1. It has 1 to 120 characters.
2. It holds no newline, no tab and no control character.
3. It holds none of these six characters: `|`, a backtick, `<`, `[`, `]`, `\`.
4. It does not start with a space (U+0020) and does not end with one.
5. It is not one of the four tokens: `""`, `(long)`, `(fenced)`, `(fields)`.

## 4. Names and links

`file_name(text)` gives the one name of a text. A character of `A-Z`, `a-z`, `0-9`, `.`,
`_` or `-` stays. Each other character becomes `%XX` for each byte of its UTF-8 form, with
capital hexadecimal digits. Then a `.` at the end of the name becomes `%2E`.
`name_text(name)` gives the text back and refuses a name that `file_name` does not write.

| Item | Rule |
|---|---|
| Entity file | `data/<table>/<file_name(id)>.md` |
| Path length | A path of more than 200 characters is refused. |
| Letter case | Two entity files of one table whose names are equal when letter case is ignored are refused. |
| Link | `[<text>](<target>)`. It is a standard relative Markdown link. The format has no wikilink. |
| Link text | The id when the id is simple text. If not, the file name of the id. |
| Link target | The path from the file that holds the link, in the one form of the table below. `link_target` writes each `%` of a file name as `%25`. |

The target of a link to the entity `FR-001` of the table `requirements`:

| The link is in | Target |
|---|---|
| An entity file | `../requirements/FR-001.md` |
| A file directly under `data/` | `requirements/FR-001.md` |
| `index.md` | `data/requirements/FR-001.md` |

A reader takes the id of a link from its target. It takes the last part of the path and
removes `.md`. Then `target_name` and `name_text` give the id. The folder of the target
must be the `target` table of the reference. For a reference to `entity_index` and for the
end of an edge, the folder must be a family table. The text of the link must be the text
that this section gives. The reader refuses a link that breaks one of these rules. It does
not look for the file: `validate` does that.

The target has the folder of the table each time, for a link inside one folder too. A
reference column holds null or the id of a row of the store. It never holds the empty text:
the foreign keys of the store refuse that.

**A reference to a row that the export leaves out** (section 9) is not a link, because no
file exists. Its cell is the file name of the id, one space, and the words `(left out)`:
`RPT-001 (left out)`. A family table holds the same cell. A reader takes the id with
`name_text`. It refuses such a cell when the id is an entity of the folder, and when the
name is not one that `file_name` writes. It also refuses the form in a reference column
whose `target` is one family. Only a column with the target `entity_index` can name a row
of a family that the export leaves out. An empty cell in its place would change what the
row means: a waiver with an empty `applies_to` covers its whole rule.

`render` writes that form for each reference that `Snapshot.left_out` lists. It raises
`ValueError` for each other id that no family of the snapshot holds. It also raises
`ValueError` when `left_out` lists a column whose `target` is one family, or a column
that is no reference column. A reader refuses that cell.

`render` refuses a path that is too long and a clash of letter case with `ValueError`. The
message names the ids.

## 5. The record

A record is one row of a table. It has these parts, in this order:

1. The marker line `<!-- tamheed:record table=<table> -->`.
2. The column table.
3. When a cell is `(fields)`: the field table.
4. In an entity file only: the built block `links` (section 7.1).
5. When the record has a value block: the line `## Long texts`.
6. The value blocks of the column table, in column order.
7. The value blocks of the field table, in row order.

The tables and the `links` block come before each value block. So a value that a viewer
reads wrongly cannot hide them: a viewer shows them, and it counts the links.

`registry.md` and `omissions.md` hold more than one record. There the parts 1 to 3 of each
record come first, in record order. Then the line `## Long texts` comes one time, when a
record of the file has a value block. Then the value blocks of each record come, in record
order. So a value of one record cannot hide the tables of the next record.

One empty line separates two parts. A reader accepts any count of empty lines between two
parts. A line that is not empty and belongs to no part is refused.

### 5.1 The column table

```
| column | value |
| --- | --- |
| id | FR-001 |
| title | Triage email |
| statement | [The system triages **each** incoming email. - It reads the subject. - It reads the sender.…](FR-001.md#statement%20of%20FR-001) |
| rationale |  |
```

It has one row for each column of the table, in the order of `rules["columns"][<table>]`.
A writer writes a row as `| <name> | <cell> |`, so an empty cell gives `| <name> |  |`.
A reader removes the spaces (U+0020) around a cell, and accepts any delimiter row that
GFM accepts.

### 5.2 The cell of a column

The first row that matches gives the one written form of a value.

| # | Value | Cell | Block |
|---|---|---|---|
| 1 | null | empty | none |
| 2 | The empty text | `""` | none |
| 3 | An integer in an `INTEGER` column | Its digits, with `-` before a negative one | none |
| 4 | A value that is not null, in a reference column | A link, or the left-out form (section 4) | none |
| 5 | The text of `custom_attributes`, when `fields_of` gives its fields | `(fields)` | The field table (5.5) |
| 6 | Simple text | The text | none |
| 7 | Other plain text | A link with the preview of the text (see below) | A marked block (5.3) |
| 8 | Text with no control character that is not plain: it holds marker text, or it ends in an open code fence | A link with the text `(fenced)` (see below) | A fenced block with a `text` fence (5.4) |
| 9 | Text with a control character | A link with the text `(fenced)` (see below) | A fenced block with a `json` fence (5.4) |

More rules for the table above:

- Row 3 writes an integer as Python's `str` writes it: `0`, `7`, `-12`.
- Text in an `INTEGER` column follows rows 6 to 9. Text of the shape `[+-]?[0-9]+` is never
  simple there, so rows 7 to 9 write it. SQLite keeps text in such a column, and one row of
  a field store holds some.
- A reference column is a column that `rules["references"]` lists. `mdrender` writes its
  cell and `mdparse` reads it. The codec has no part in rows 4 and 5.
- A reader of an `INTEGER` column reads a cell of the shape `0|-?[1-9][0-9]*` as an
  integer. It refuses each other cell of the shape `[+-]?[0-9]+`, and `-0` is one of them.
  The format sets no limit on the size of an integer.
- A value that is not null, text or an integer has no form. `source.read` refuses the store.
  The engine's `entity_upsert` accepts a float in an `INTEGER` column, so such a store can
  exist.

**The cell of a value with a block** is a link to the heading of that block. The heading
is in the same file. This is the operator's ruling of 2026-12-28.

```
[<preview>…](<file>#<anchor>)      for a marked block
[(fenced)](<file>#<anchor>)        for a fenced block
```

| Part | Rule |
|---|---|
| `<file>` | The name of the file that holds the record, as `link_target` writes it: `FR-001.md`, `package.md`. |
| `<anchor>` | `anchor(heading)` of `tamheed_md/__init__.py`, for the heading of the block (5.3). It is the heading with each character percent-encoded but the letters, the digits, `_.-~` and `;/?:@&=+$,`. |
| `<preview>` | `preview(text, PREVIEW_RECORD)`: the start of the text, 120 characters at most. The character `…` (U+2026) always follows it. |

**The preview of a text** is `preview(text, limit)` of `tamheed_md/__init__.py`:

1. Write each newline as one space.
2. Write one space for each tab, for each of the six characters that simple text forbids,
   and for each control character.
3. Write one space for each run of two or more `%`, and for each run of two or more `$`.
4. Write each run of spaces as one space, and remove the spaces at the two ends.
5. Take the first `limit` characters, and remove the spaces at the end. A character is a
   code point.

The preview is built text: the block holds the value, and the block wins. A preview can be
empty, and the cell is then `[…](<file>#<anchor>)`. The `…` stands also when the whole text
fits.

`(long)` is no cell of this format. It stays one of `TOKENS`, so it is never simple text,
and a reader refuses a cell `(long)`.

A reader takes a cell as a link form when it starts with `[` and ends with `)`. Simple text
holds no `[`, and the JSON text of a field never ends with `)`. The reader finds the last
`](` of the cell. The text after it must be exactly `<file>#<anchor>)` for the block of
that cell. The text before it is `(fenced)`, or it ends with `…`. A reader does not compare
a preview with its value. `validate` does (section 12).

### 5.3 The marked block

```
### statement of FR-001

<!-- tamheed:value column=statement -->
The system triages **each** incoming email.

- It reads the subject.
- It reads the sender.
<!-- tamheed:end column=statement -->
```

A value block has four parts: the heading line, one empty line, the opening marker with the
lines of the value, and the end marker. The heading line is `### <heading>`. The heading is
`block_heading(kind, name, record)` of `tamheed_md/__init__.py`:

| Block | Heading |
|---|---|
| Of a column | `<column> of <record>` |
| Of a field | `field <file_name(key)> of <record>` |

`<record>` is `file_name` of the value of the first column of the record. That column is
`id` for an entity and `name` in `package.md`. It is `type_id` in `registry.md` and
`entity_type` in `omissions.md`. A viewer hides the marker lines, so the heading is the name that a person
sees. The cell of the value is a link to it. The heading is not part of the value. A
reader refuses a block with no heading line, and a block with the heading of another block.

The value is the lines between the two marker lines, joined by a newline. No line is added
and no line is removed. A value that ends with a newline shows one empty line before the
end marker. A viewer shows the value as formatted Markdown, and the marker lines are HTML
comments that a viewer hides.

The marker of a field names the field in place of the column: `field=<file_name(key)>`.

In `registry.md` and `omissions.md` a marker also names its record, because the blocks of
all records stand together there. The words ` record=<record>` come after the name:
`<!-- tamheed:value column=reason record=experiment -->`. The end marker has the same words.

### 5.4 The fenced block

````
### statement of FR-001

<!-- tamheed:value column=statement -->
```text
A line of the value.
<!-- tamheed:end column=statement -->
```
<!-- tamheed:end column=statement -->
````

| Part | Rule |
|---|---|
| Opening fence | `n` backticks, then `text` or `json`. |
| `n` | One more than the longest run of backticks in the body, and 3 at least. |
| Body of a `text` fence | The lines of the value, as in a marked block. |
| Body of a `json` fence, for the text of a column | One line: the JSON text of the value, which is a JSON string. |
| Body of a `json` fence, for the value of a field | The JSON text of the value with `indent=2`. |
| Closing fence | A line of `n` backticks and nothing more. |

A reader of a fenced block finds the closing fence first. The line after the closing fence
must be the end marker. So a line of the body that looks like an end marker is part of the
value.

### 5.5 Custom fields

`fields_of(text)` of `tamheed_md/__init__.py` decides. It gives the fields when the text
obeys all of these rules:

1. It is a JSON object by the engine's rule: each key one time, each number finite. The
   rule for a key holds at each level: an object inside a value cannot repeat a key.
2. It nests 64 levels at most. The object itself is level 1.
3. It holds no integer of more than 1000 digits, at any level.
4. Each key of the object itself is simple text. A key of an object inside a value can be
   any text.
5. Each number with a point or an exponent is one that a float holds. A float changes
   `1e-400` to zero and cuts `12345678901234567.89`. The test is that the decimal value of
   the stored text equals the decimal value of the float. So `1.50` passes, and the field
   table writes it as `1.5`.

For each other text it gives `None`. Then the text is plain text of the column, and rows 6
to 9 of section 5.2 apply.

A `Row` holds the fields in their normal form, `fields_text(fields)`: the text that
`json.dumps(fields, ensure_ascii=False)` gives. So the stored spacing and the stored
escapes are not part of the record. The type and the order of the keys are. `1`, `true` and
`1.0` are three values.

```
| custom field | value |
| --- | --- |
| owner | "ops" |
| weight | 3 |
| notes | [Call the vendor before each release. Then record the answer.…](FR-001.md#field%20notes%20of%20FR-001) |
| history | [(fenced)](FR-001.md#field%20history%20of%20FR-001) |
```

The field table has one row for each key, in stored order. The key cell is the key. An
object with no key gives a table with no row.

The first row that matches gives the one written form of a value of a field.

| # | Value | Cell | Block |
|---|---|---|---|
| 1 | A value whose cell has 120 characters at most. For a string: the string holds no newline. | The JSON text, with each `|` as `\u007c` | none |
| 2 | Another string that is plain text | A link with the preview of the text (5.2) | A marked block (5.3) |
| 3 | Each other value | A link with the text `(fenced)` (5.2) | A fenced block with a `json` fence (5.4) |

The JSON text of a value is the text that `json.dumps(value, ensure_ascii=False)` gives.
When that text, and not the value, still holds a control character, the JSON text is the
text that `json.dumps(value)` gives. So `a`, a carriage return and `b` give `"a\rb"` by the
first call, and no control character is left. U+0085 stays in the first text, so the second
call writes `"\u0085"`. Section 5.4 uses the same rule for the text of a column. In a cell, each `|` of the JSON text is written as `\u007c`. The
count of 120 characters applies to the cell. A value that JSON does not give back has no JSON text, and `encode_attr` refuses it. Two
kinds come from text. One is a number that is not finite. The other is a text that holds
the two halves of a surrogate pair as two characters. `decode_attr` refuses `NaN` and `Infinity`. The codec
does not apply the two bounds of `fields_of`: `mdparse` applies them to the whole object.

### 5.6 One written form

`decode` gives a value only when `encode` of that value gives the same `Written` back.
`decode_attr` and `encode_attr` obey the same law. So a reader refuses each of these:

- A marked block that holds simple text, or no line.
- A fenced block that holds plain text.
- A marked block that holds text that is not plain.
- A fence that is too short or too long.
- An integer with a `+` or with a zero before its first digit.
- A JSON text with other spacing or other escapes than section 5.5 gives.

`mdparse` also refuses each of these:

- A cell `(long)`, and a link cell whose text is not `(fenced)` and does not end with `…`.
- A link cell whose target is not the heading of its own block in its own file.
- A link cell with no block.
- A block with no such cell.
- Two blocks for one cell.
- A block that is out of order.
- A block with no heading line, or with the heading of another block.
- A first value block with no line `## Long texts` before it, and such a line with no block
  after it.
- In `registry.md` and `omissions.md`: a marker that names no record of the file.
- The `links` block after a value block.
- A field table with one key in two rows.
- A field table whose fields `fields_of` does not give back from their normal form.

`mdparse` names one line and one word for each refusal. The reason holds the word.

| Refusal | Line | Word |
|---|---|---|
| A file that is not UTF-8 | Line 1 | `UTF-8` |
| A byte order mark | Line 1 | `mark` |
| A first line that is not the heading of the file | Line 1 | `heading` |
| No record where one must be, or two where one must be | The line where the reader stops | `record` |
| A record of another table | The marker line of the record | `table` |
| A column that is unknown, absent or not the next one of the schema | The first row that is not the next column. For an absent last column, the last row | `column` |
| A row that does not have two cells, or a header row with other words | That row | `column` |
| An `id` cell that does not give the name of the file | The row of the cell | `name` |
| A reference or an edge end that is not the link of section 4 | The row of the cell | `link` |
| A left-out reference whose id is an entity of the folder, or whose name `file_name` does not write | The row of the cell | `link` |
| A left-out reference in a column that has one family as its `target` | The row of the cell | `link` |
| A table name in `reference/rules.json` with a character outside `a` to `z` and `_` | Line 1 of that file | `form` |
| `reference/rules.json` with another shape than section 10 gives, or nested too deep | Line 1 of that file | `form` |
| A file or a folder of the export that is a symbolic link or a junction | Line 1 of that path | `place` |
| A carriage return that no newline follows | The line of the character | `line` |
| A cell that the codec refuses | The row of the cell | `form` |
| A link cell with no block | The row of the cell | `block` |
| A cell `(long)`, or a link cell whose text is not `(fenced)` and does not end with `…` | The row of the cell | `form` |
| A link cell whose target is not `<file>#<anchor>` of its own block | The row of the cell | `link` |
| A `(fields)` cell with no field table | The row of the cell | `field` |
| A `custom_attributes` cell or block with text that `fields_of` reads as fields | The row of the cell, or the opening marker of the block | `form` |
| An empty cell of a primary key, in a file that is not an entity file | The row of the cell | `key` |
| `reference/rules.json` that is not JSON | The line of the fault in that file | `form` |
| A field table with no `(fields)` cell | The header row of the field table | `field` |
| A key in two rows of a field table | The second row | `key` |
| Fields that `fields_of` does not give back | The header row of the field table | `field` |
| A block with no heading line, or with another heading | The opening marker of the block | `label` |
| A first value block with no line `## Long texts` before it | The opening marker of that block | `heading` |
| A line `## Long texts` with no value block after it, or a second such line where one must be | That line | `heading` |
| In `registry.md` or `omissions.md`: a marker with no `record=`, or with one that names no record of the file | The opening marker of the block | `record` |
| In `registry.md` or `omissions.md`: a record after the line `## Long texts`, or after a value block | The marker line of that record | `record` |
| A marker with `record=` in `package.md` or in an entity file | The opening marker of the block | `block` |
| A block with no cell, or a second block for one cell | The opening marker of the block | `block` |
| A block that is not the next one that the cells ask for | The opening marker of that block | `order` |
| A block with no end marker | The opening marker of the block | `end` |
| A block that the codec refuses | The opening marker of the block | `form` |
| The `links` block after a value block, or after the line `## Long texts` | The first marker of the `links` block | `order` |
| A second `links` block, one with no end marker, or a built block of another name | The first marker of that block | `built` |
| Two rows of a table, or two records of a file, with one primary key | The second one | `key` |
| A line that is not empty and belongs to no part | That line | `part` |

When a file has more than one fault, the fault on the lowest line wins. Three faults come before each other fault of the file, on whatever line they are. They are bytes that are not UTF-8, a link, and a carriage return that no newline follows. The reader finds them before it reads the lines. When two faults fall
on one line, the first of this list wins. The list is: `label`, `heading`, `record`,
`block`, `order`, `end`, `form`.

Two more rules for the reader:

- A marker in `registry.md` or `omissions.md` that names no record of the file is the fault
  of that file: `record`, at the marker. The reader does not also report the cell of that
  name as a cell with no block, though the cell is on a lower line.
- A line can stand directly before an opening marker and not be the right heading. It is
  a wrong heading when it starts with 1 to 6 `#`. A bold label of format 1 is one too. The
  word is `label`, at the marker. Each other line there belongs to no part: `part`, at that
  line.

### 5.7 More rules for a reader

- **The cell decides the form of a block.** After a cell with a preview the lines between
  the two markers are the value, as they are. After a cell with the text `(fenced)` they
  are a fence. The bytes
  can be the same in the two cases: a value can be text that looks like a fence. A reader
  never looks at the first line of a block to choose.
- **Empty lines.** Between two parts a reader accepts any count of empty lines, and none.
  That includes the place between a heading line and its opening marker. Line 1 is the
  heading: no line comes before it.
- **A table.** Each row starts with `|` and ends with `|`. A reader splits a row at each
  `|` between them. The table ends at the first line that does not start with `|`. The field
  table starts at the row whose two cells are `custom field` and `value`. No column has that
  name, so the column table ends there when no empty line stands between the two tables.
- **An empty line** holds no character. A line of spaces is not empty.
- **A fence in a file.** A fence that is too short has a line of the value that closes it.
  The reader then finds no end marker after that line, and the word is `end`. The codec
  alone gives `form` for such a `Written`. A fence with no closing line gives `form` when
  the end marker of the block exists, and `end` when it does not.
- **The order of rows.** A reader accepts the rows of the edge table, the records of a file
  and the files of a folder in any order. It gives them in the order of section 8.
- **Built text.** `parse` reads no family table and no block of `index.md`. An entity file
  holds no `links` block or one. `built` reads the built blocks.
- **Files.** `parse` reads the files that section 6 names. It does not refuse a file that
  is absent or one that it does not know: `validate` compares the set of files. Only
  `render` refuses a path that is too long and a clash of letter case.
- **The last newline.** A reader accepts a file under `data/` that does not end with a
  newline. The writer always ends a file with one.

## 6. The files under `data/`

One empty line separates two parts of a file. A reader accepts any count of empty lines
there.

| File | Parts |
|---|---|
| `<table>/<name>.md` | The line `# <name>`. One record, with the built block `links` inside it (section 5). |
| `package.md` | The line `# Package`. The record of the one row of `packages`. |
| `registry.md` | The line `# Registry`. One record for each row of `entity_types`. |
| `omissions.md` | The line `# Omissions`. One record for each row of `omissions`. |
| `trace-edges.md` | The line `# Trace edges`. The edge table. |
| `<table>.md` | The line `# <table>`. The built block `table`. |

More rules for the table above:

- `<name>` is `file_name(id)`. A reader refuses an entity file whose `id` cell gives
  another name, and a record whose table is not the folder of the file.
- Every exported table has its file, with no row too. Then `registry.md` and `omissions.md`
  hold the heading line only, and a family has an empty family table and no entity file.
- The column `entity_type` of `omissions` is not a reference column.
- `registry.md` and `omissions.md` hold the tables of each record first, and the value
  blocks of all records after them (section 5). `package.md` holds one record, with no
  `links` block.
- `trace-edges.md` with no edge holds the heading, the header row and the delimiter row.

The edge table has one row for each edge. Each end is a link, and the reader takes the id
from the target of the link. The relation is simple text.

```
| from_id | to_id | relation |
| --- | --- | --- |
| [FR-001](requirements/FR-001.md) | [DEC-001](decisions/DEC-001.md) | derives_from |
```

## 7. Built text

A built block is text that a rule builds from the records. The record wins over built text.
The blocks have four names: `links`, `table`, `statistics` and `start-here`.

```
<!-- tamheed:built name=links -->

(the content)

<!-- tamheed:end-built name=links -->
```

A writer puts one empty line after the first marker and one before the last. A built block
never sits in a value block.

### 7.1 `links`, in an entity file

```
## Links

- `derives_from` to [DEC-001](../decisions/DEC-001.md)
- `implements` from SL-001 (`../slices/SL-001.md`)
- `acceptance_criteria.requirement_id` from AC-001 (`../acceptance_criteria/AC-001.md`)
```

The list has three groups, in this order:

1. Each edge whose `from_id` is this entity, in the order of `trace-edges.md`. The line is
   `` - `<relation>` to <link to to_id> ``.
2. Each edge whose `to_id` is this entity, in the same order. The line is
   `` - `<relation>` from <source> ``.
3. Each row that names this entity in a reference column. The references come in the order
   of `rules["references"]`, and only those with `in_links` true. The rows of one reference
   come in id order. The line is `` - `<table>.<column>` from <source> ``.

Only the first group holds links. A `<source>` is text, in three parts. The first part is
the text that a link to the entity has (section 4). Then one space follows. The last part
is the path of the file, as code in parentheses. The path is the path from this file, with
the file name as it is: `(`../requirements/FR-9%2Fx.md`)`. So each
relation is one link, from its source to its target. A viewer then draws each relation one
time, in its true direction, and its list of backlinks holds the sources only.

When the three groups are empty, the line `No links.` replaces the list. The columns of the
journal have `in_links` false, as in the engine's `trace_query`: one phase can have
hundreds of journal rows.

### 7.2 `table`, in a family table

```
| id | title | statement | lifecycle_status | custom_attributes | owner |
| --- | --- | --- | --- | --- | --- |
| [FR-001](requirements/FR-001.md) | Triage email | [The system triages **each** incoming email. - It reads the s…](requirements/FR-001.md#statement%20of%20FR-001) | Approved | [(fields)](requirements/FR-001.md) | "ops" |
```

The table has one column for each column of the family, in schema order, and then one for
each declared field. It has one row for each record, in id order.

| Cell | Rule |
|---|---|
| The `id` column | A link to the entity file. |
| A reference column | The link of section 4, or empty for null. |
| A cell of the record that has no block | The same cell. |
| A cell of the record that has a marked block | `[<preview>…](<target>#<anchor>)`, with `preview(text, PREVIEW_TABLE)`: 60 characters at most. |
| A cell of the record that has a fenced block | `[(fenced)](<target>#<anchor>)`. |
| The `custom_attributes` cell of a record that has a field table | `[(fields)](<target>)`. |
| A declared field that the record holds | The cell of the field, by the two rules above. |
| A declared field that the record does not hold | empty |

`<target>` is the link to the entity file (section 4), and `<anchor>` is the anchor of the
block (5.2). So a click opens the record at the text. The rule is the same for each column
and for each declared field: a title has no rule of its own.

The preview is built text: the record holds the value, and the record wins. In a family
table the preview is exact, because `validate` compares the table as a whole.

A family declares fields in `custom_attributes.fields` of its row in `registry.md`. A
register declares the fields of its entries in the same key of its own record. For the
table `register_entries`, the names of the family come first. Then the names of each
register come, in id order. A name has a column when it obeys all of these rules:

1. It is a string, and it is simple text.
2. It is not the name of a column of the table.
3. It has no column yet.

When `registry_status` of the family is `not-registered`, the line
`Not registered in this store.` comes before the table, inside the built block. One empty
line follows it. A `fields` value that is not a list gives no column. An item of the list
that is not an object with a `name` gives none.

### 7.3 `statistics` and `start-here`, in `index.md`

```
| table | rows | registered |
| --- | --- | --- |
| [requirements](data/requirements.md) | 12 | yes |
| [registry](data/registry.md) | 39 |  |
| [omissions](data/omissions.md) | 1 |  |
| [trace-edges](data/trace-edges.md) | 30 |  |
```

`statistics` has one row for each family of `rules["families"]`, in that order. The last
cell is `yes` or `no`. Then it has the three last rows of the example, each with an empty
last cell.

```
- The package: [package](data/package.md)
- The kickoff prompt: [PRT-001](data/prompts/PRT-001.md)
- The latest handoff: [PE-042](data/progress_entries/PE-042.md)
```

`start-here` has the first line each time. It has the second line when `entry_point` of the
package names a row of `prompts`. It has the third line when a row of `progress_entries`
has the event type `handoff`: the last such row in id order.

### 7.4 The rebuild rule

The command `rebuild` does each rebuild of this section (section 15). A builder who cannot
run a program does them by hand.

Built text does not change by itself. After a write to a record, the writer rebuilds each
block that the write changes:

| Write | Blocks to rebuild |
|---|---|
| A new entity | Its `links` block. The `links` block of each entity that it names in a reference column. Its row in the family table. The row count in `statistics`. |
| A changed value | The row in the family table, with its exact preview for a value with a block. In the record: the preview in the cell, when the text no longer starts with it. |
| A value that now has a block, or that has none now | Its cell, its heading and its block. The line `## Long texts`. The row in the family table. |
| A changed reference | The row in the family table. The `links` block of the old target and of the new one. |
| A new edge or a removed edge | The `links` block of the two ends. The row count of `trace-edges`. |
| A new handoff, or a changed `entry_point` | `start-here`. |
| A new or a changed declaration of fields | The columns of the family table. |
| A new row in `registry.md` or `omissions.md` | Its row count in `statistics`. For a family: the `registered` cell, and the line `Not registered in this store.`. |

## 8. Order

| Rows | Order |
|---|---|
| The rows of a family | The engine's id order: `in_id_order` of `tamheed_md/__init__.py`. |
| The rows of `entity_types` and `omissions` | The primary key, as text. |
| The edges | `from_id`, then `to_id`, then `relation`, each as text. |

Text order is the order of the code points, which is the order of Python's `sorted`.

The id order sorts by three keys:

1. The text up to the first `-`, with that `-`. An id with no `-` has the empty text here.
2. The digits that follow that `-` directly, as a number. No digit there gives 0. So `FR-x9`
   has the number 0. The number is what SQLite's `CAST(... AS INTEGER)` reads from the text
   after that `-`. It skips spaces there, and it reads one sign: `FR--9` has the number -9.
   A number past 9223372036854775807 is read as that number. An id with no `-` gives its
   own digits from the start. The id patterns of the schema admit none of these but a long
   number.
3. The whole id, as text.

SQLite does the sort, with the expression `ID_ORDER_SQL`. A test holds that expression
equal to the engine's own. A reader never sorts ids with `int`. Python reads `1_0` and
digits outside ASCII as numbers, and SQLite does not.

## 9. What the export leaves out

The export holds 43 of the 44 stored tables. `Snapshot.tables` has one key for each of the
43, with an empty list for a table with no row.

| Left out | In `Snapshot.tables` | `LeftOut` |
|---|---|---|
| Each row of `standup_reports` | The table has no key. | `("standup_reports", <id>, None, "a standup report")` |
| An edge with a standup report at one end | The edge is absent. | `("trace_edges", "<from_id> <to_id> <relation>", None, "an edge of a standup report")` |
| A reference column that names a standup report | The value stays: the id of the report. The cell has the left-out form of section 4. | `(<table>, <id of the row>, <column>, "a reference to a standup report")` |

A standup report is a row of `standup_reports`, found by its id in that table and never by
the letters of the id. The row of the family in `registry.md` stays. The name of the table
is `LEFT_OUT_TABLE` of `tamheed_md/__init__.py`, and no other module types it.

More rules for the table above:

- `Snapshot.left_out` has three groups, in this order. The standup reports come first, in
  id order. Their edges follow, in the order of section 8. The references come last, in
  the order of table, column and id.
- `source.read` refuses a store with a row whose primary key holds null, in each stored
  table. Such a row has no file name. The schema admits it.
- `source.read` refuses a store with a `.jsonl` file that is not a table of this build. The
  name must be exactly `<table>.jsonl` for a stored table, in that letter case. The engine's
  loader ignores each other such file, and an export must not drop rows without a word.

## 10. The files under `reference/`

| File | Bytes |
|---|---|
| `schema.sql` | `facts.schema_sql()`, with one newline at the end. |
| `rules.json` | `json.dumps(facts.rules(), ensure_ascii=False, indent=2, sort_keys=True)`, with one newline at the end. |
| `manifest.json` | The same call on the manifest. `export` writes it last. |

`rules()` has exactly these twelve keys. `mdrender` and `mdparse` read the first three, and
no other fact about the engine. A table with no item under a key has no entry there.

| Key | Shape |
|---|---|
| `columns` | `{<table>: [{"name", "type", "notnull", "pk", "default"}]}` for each exported table, in schema order. `type` is `TEXT` or `INTEGER`. |
| `families` | `[{"type", "table", "label", "prefix", "class"}]`: the exported families, in the order of the engine's `BASELINE_ENTITY_TYPES`. |
| `references` | `[{"table", "column", "target", "in_links"}]`, sorted by table and then column. One item for each foreign key of a family table whose parent is `entity_index` or a family table. `target` is that parent. `in_links` is false for the columns of `progress_entries`. The two ends of an edge and `omissions.entity_type` have no item: sections 6 and 7 give their rules. |
| `id_patterns` | `{<table>: [<GLOB pattern>]}` |
| `allowed_values` | `{<table>: {<column>: [<value>]}}`, from the `CHECK ... IN` sets. A value is text or an integer. |
| `allowed_patterns` | `{<table>: {<column>: [<GLOB pattern>]}}`: a column that also accepts each value of a pattern, as `packages.mode` accepts `stage:*`. Its list in `allowed_values` is then not closed. The patterns of a primary key are in `id_patterns` only. |
| `relations` | `{<relation>: {"from": [<type>], "to": [<type>]}}`, with one key for each relation that the schema admits. The value is `"SAME_TYPE"` when the two ends must have one type. It is `"ANY"` for a relation with no rule in the engine. One side with no limit is `"ANY"` in place of its list. |
| `event_types` | The sorted event types of the journal. |
| `server_only_events` | `{<event type>: <the engine's own words about what writes it>}`. The value is a phrase and can name two tools. |
| `plugin_skills` | The sorted names that the column `plugin_skill` accepts. |
| `plain_words` | The word list of the plain-English rule, as `ste_lint.load_vocabulary` gives it. A set in it becomes a sorted list. |
| `versions` | `{"tool": TOOL_VERSION, "engine": <plugin version>, "schema": <migration head>}`. `export` refuses to write when the engine gives no plugin version. `TOOL_VERSION` is `"2"`: it is the number of this format, and no version of the plugin. Format 1 had the cell `(long)` and a bold label line. |

The manifest has exactly these keys:

| Key | Shape |
|---|---|
| `versions` | The same object as in `rules.json`. |
| `package` | The name of the package. |
| `counts` | `{<table>: <count of exported rows>}` for the 43 tables. |
| `left_out` | `[{"table", "key", "column", "reason"}]`, in the order of `Snapshot.left_out`. |

The manifest is no built text. It describes the export at the moment the tool wrote it. A
write by hand to the folder does not change it. `rebuild` writes it again (section 15).

## 11. The shared types

`tamheed_md/__init__.py` defines them. No other module defines a type of the same name.

| Name | Definition |
|---|---|
| `Row` | `dict[str, None \| str \| int]`: column name to value, in schema order. `custom_attributes` holds the normal form of section 5.5. |
| `Tables` | `dict[str, list[Row]]`: table name to rows, in the order of section 8. The order of the table names has no meaning. |
| `LeftOut` | A named tuple: `table`, `key`, `column` (or `None`), `reason`. |
| `Snapshot` | A named tuple: `tables: Tables`, `left_out: list[LeftOut]`, `registry_status: dict[str, str]`. The last one maps each family table to `registered` or `not-registered`. |
| `Written` | A named tuple: `form` (`inline`, `marked` or `fenced`) and `text`. |
| `Files` | `dict[str, bytes]`: a path to the bytes of the file. |
| `Census` | `dict[str, dict]`: the stem of a census file to its content, `{"entries": [...], "exclusions": [...]}`. |
| `Block` | A named tuple for one value block of a record file. It has six parts. `file` and `line` name the cell. `heading` is the heading of the block. `form` is `marked` or `fenced`. `shown` is the text of the link in the cell, with no `…`. `text` is the value of a marked block, or the lines of a fenced one. |

The `text` of a `Written`:

| `form` | `text` |
|---|---|
| `inline` | The cell. |
| `marked` | The lines between the two marker lines, joined by a newline. |
| `fenced` | The opening fence, the body and the closing fence, joined by a newline. |

The shared code of the previews, in `tamheed_md/__init__.py`:

| Name | Definition |
|---|---|
| `PREVIEW_RECORD`, `PREVIEW_TABLE`, `PREVIEW_MIN` | 120, 60 and 40. |
| `preview(text: str, limit: int) -> str` | Section 5.2. |
| `block_heading(kind: str, name: str, record: str) -> str` | Section 5.3. `kind` is `column` or `field`, and `record` is the value of the first column as it is. |
| `anchor(heading: str) -> str` | Section 5.2. |
| `preview_fits(shown: str, text: str) -> bool` | True when three things hold. The preview of the whole text starts with `shown`. `shown` has `PREVIEW_MIN` characters at least, or it is that whole preview. `shown` has `PREVIEW_RECORD` characters at most. |

Two rows are equal when Python's `==` says so and each pair of values has one type. A row
never holds `True`, `False` or a float, so `==` on two rows from this tool is enough.

## 12. The modules

Each module imports the shared code with `from tamheed_md import ...`. A test puts the
repository root on `sys.path` first. A module that needs the engine calls `use_engine()`
and then imports `store` or `tamheed_server`. The modules `codec`, `mdparse` and `mdrender`
never import the engine: they read `rules` only.

| Module | Signatures |
|---|---|
| `codec` | `encode(value: None \| str \| int, sql_type: str) -> Written` |
| | `decode(w: Written, sql_type: str) -> None \| str \| int` |
| | `encode_attr(value: object) -> Written` |
| | `decode_attr(w: Written) -> object` |
| | `class Malformed(ValueError)`, made as `Malformed(reason)`, with the attribute `reason` |
| `facts` | `schema_sql() -> str` |
| | `rules() -> dict` |
| `source` | `read(package_dir) -> Snapshot` |
| | `class WrongShape(Exception)`, made as `WrongShape(reason)` |
| | `class Moved(Exception)`, made as `Moved(file)` |
| `mdparse` | `parse(out_dir) -> Tables` |
| | `built(out_dir) -> Files` |
| | `blocks(out_dir) -> list[Block]` |
| | `class Malformed(ValueError)`, made as `Malformed(file, line, reason)`, with those three attributes |
| `mdrender` | `render(snapshot: Snapshot, rules: dict) -> Files` |
| `export` | `PagesFor = Callable[[Snapshot], Files]` |
| | `export_data(package_dir, out_dir, pages_for: PagesFor \| None = None) -> None` |
| | `init(out_dir, name, title, profile, pages_for: PagesFor \| None = None) -> Snapshot` |
| | `read_store(package_dir) -> Snapshot` |
| | `expected_files(snapshot: Snapshot, rules: dict, pages_for: PagesFor \| None) -> Files` |
| | `class Refused(Exception)`, made as `Refused(reason)`. The text is one line. |
| `validate` | `validate(out_dir, package_dir=None, pages_for: PagesFor \| None = None) -> Report` |
| | `validate_snapshot(out_dir, snapshot: Snapshot, pages_for: PagesFor \| None = None) -> Report` |
| | `Report`, a named tuple: `code` (0 clean, 1 differences, 2 the check did not run), `findings` and `notes`, each a list of lines |
| | `walk(root: Path)`: the files of a folder, its links and its notes, as `validate` reads them |
| `rebuild` | `rebuild(out_dir, pages_for: PagesFor \| None = None) -> Rebuilt` |
| | `folder_snapshot(out_dir) -> tuple[Snapshot, list[str]]`: the snapshot of the records of a folder, and the notes |
| | `Rebuilt`, a named tuple with four parts. `code` is 0 or 2. `written` holds the paths that it wrote, in name order. `notes` is a list of lines. `reason` is the line of a refusal, or the empty text. |
| `guide` | `load_census() -> Census` |
| | `pages(snapshot: Snapshot, rules: dict, census: Census) -> Files` |
| `product` | `pages_for(snapshot: Snapshot) -> Files` |

More rules for the table above:

- `encode` covers rows 1 to 3 and 6 to 9 of section 5.2. It raises `Malformed` for a value
  with no form: a `bool`, a float, bytes, or an integer in a `TEXT` column. It also refuses
  a text that holds the two halves of a surrogate pair as two characters. No store holds
  such a text: SQLite refuses it.
- `source.read` gives the rows of section 9 in the order of section 8, with
  `custom_attributes` in its normal form. It takes no lock.
- `mdparse.parse` reads `reference/rules.json` of the folder for the columns and the
  references. It gives one key for each table of `rules["columns"]`. It ignores a folder
  whose name starts with a dot.
- `mdparse.Malformed` names the file by its path and the line by its number, from 1. When
  the codec raises its own `Malformed`, `mdparse` raises its own. The line is then the row
  of the cell, or the opening marker of the block (section 5.6).
- `mdparse` builds a path from a table name of `reference/rules.json`, and that file is
  part of the folder. So it refuses a table name that is not made of the letters `a` to `z`
  and `_` only. The refusal is `Malformed` for `reference/rules.json`, line 1, with the word
  `form`. So a name cannot lead outside the folder.
- **No link is followed.** An export holds no symbolic link and no junction, and a store
  holds none. `is_link(path)` of `tamheed_md/__init__.py` tells if a path is itself one,
  wherever it leads. `mdparse` raises `Malformed` for a link below the folder, line 1, with
  the word `place`, before it reads it or lists it. With a store, `validate` gives the code
  1 and one finding for each link, and reads none. With a folder alone it gives the code 2,
  as `rebuild` does. `source.read` refuses a store whose `data` folder
  or one of whose files is a link: `WrongShape`. `export` refuses a target that is a link.
  The folder that the caller names can itself be reached through a link.
- A module asks `is_link` for each folder that it enters, and for each file. For a file,
  the system says with the listing of its folder if it is a symbolic link, so the check
  costs little.
- Not covered: a hard link, and a file that another process changes while the tool reads.
  A folder that someone else can write to during a run is outside what this tool checks.
- `mdparse.parse` raises `FileNotFoundError` when `reference/rules.json` is absent, and
  `KeyError` when it lacks one of the three keys. `validate` gives the code 2 for each.
- A `reference/rules.json` that is JSON and has another shape than section 10 gives is not
  in the format. The same holds for one that is nested too deep for the JSON reader. Each
  is `Malformed` for that file, line 1, with the word `form`. `mdparse` raises no other
  exception for the content of that file.
- `mdparse.built` reads an entity file through the record reader, because a fenced value can
  hold a line that looks like a marker. So it raises `Malformed` for a broken record. It
  gives the text with each carriage return and newline read as one newline.
- `mdparse.built` gives the content of each built block as it is in the folder. The key is
  `<path>#<name>`, for example `data/requirements/FR-001.md#links`. The value is the lines
  between the two marker lines, each with its newline. It reads `index.md` too.
- `mdrender.render` writes the rows in the order that the snapshot gives. It does not sort.
- `export_data` and `init` write into a temporary folder beside the target and rename it at
  the end. The target must be absent or an empty folder, and its parent must exist. The
  target and the package folder must not hold each other. After a refusal or a fault, no
  part of the export stays on the disk.
- `export.Refused` is the one refusal of `export`. It wraps each refusal of `source`, of
  `mdrender` and of the engine. Only an `OSError` of the system also reaches the caller.
- The path of a page that `pages_for` gives has plain parts, each one matching
  `[A-Za-z0-9_-][A-Za-z0-9._-]*`. No part ends with a dot: Windows removes such a dot, and
  the page would land in another folder. The first part is not `data` or `reference`.
- `validate` compares the rows and the built blocks of `data/`, and not the bytes. So a
  folder with other padding or more empty lines is clean. A folder with the rows of the edge
  table in another order is clean too. `rebuild` writes each of them in the one written form. It compares each other file with a
  fresh export, after it reads each carriage return and newline as one newline.
- A finding of `validate` is one line of printable ASCII. It names the file, the table, the
  key of the row and the column. It holds no value of a column outside the key. The key of
  an edge is its two ids and its relation, as the folder gives them.
- `validate` compares built text exactly, with each carriage return and newline read as one newline. Other
  padding or one more empty line inside a built block makes the block stale.
- **A folder alone** (the operator's ruling of 2026-12-28). With no `package_dir`,
  `validate` compares the folder with its own records, and it needs no store. So a builder
  who holds only the folder can check it after each write. `rebuild.folder_snapshot` gives
  the snapshot, by the rules of section 15. The check then runs as `validate_snapshot`
  runs. A file that is not in the format is a finding, as it is with a store. A refusal of
  `folder_snapshot` gives the code 2. The notes of `folder_snapshot` are notes of the
  report. A text of the folder with no UTF-8 form gives the code 2 too.
- With a folder alone, a reference that names no record of the folder is a finding. It
  has its file and its column:
  `<file>: table <table>, id <id>, column <column>: the link has no file`. The same holds for the end of an edge. A reference with the words `(left out)`
  that `left_out` of the manifest does not list is such a finding too. The check then says
  that the rows and the built blocks were not compared: the writer cannot build a fresh
  export of such records.
- A folder alone can hold a file that is not in the format. The report then holds the
  finding of that file, and the line that nothing was compared. No file outside `data/` is compared
  then, because the check has no snapshot.
- With a folder of other versions and a file that is not in the format, the code is 2, as
  it is with a store.
- **The fixed rules** (the operator's ruling of 2026-12-29). With a folder alone, no store
  refuses a wrong value. So `validate` also tests the rules that `reference/rules.json`
  holds, on each record. Each fault is a finding with its file, table, id and column:
  - A value that is not in `allowed_values` of its column, and that fits no pattern of
    `allowed_patterns` of it: `... column <column>: the value is not one that the schema allows`.
  - An empty cell in a column with `notnull` or `pk`: `... column <column>: the column must have a value`.
  - An id that fits no pattern of `id_patterns` of its table: `... column id: the id does not fit a pattern of its family`.
  - An edge whose relation is no key of `relations`, or whose two ends are not of the
    families that the relation allows:
    `data/trace-edges.md, line <n>: table trace_edges, column relation: the relation does not fit its two ends`.
  A pattern is a GLOB pattern of SQLite: `*`, `?` and a set in `[ ]`, with `^` for "not".
  The match looks at the letter case. These findings come with the other findings, and the
  folder is still compared.
- **The limits of a clean result.** One kind of rule needs the state before the write. It
  is no part of this check. Two such rules: a record must not change after its approval,
  and a status takes only a legal step. The gates and the readiness are no part of it too. A
  builder tests those by the guide. Some rules of the schema are no part of it too,
  because `reference/rules.json` does not hold them. One is a rule over two columns. One
  is an empty text where the schema asks for a text. One is a name that must be a type of
  the registry. The pattern of an id is the pattern of the schema, so `FR-1x` fits `FR-[0-9]*`.
- With a folder alone and the code 0, the command line says what the check covers. Its last
  line is then:
  `clean: the format, the built text and the rules of reference/rules.json. The guide has the other rules`
- The fixed rules come from `facts.rules()` of this build. The check of the versions has
  shown before that the folder is of this build. An edge is tested by its relation and its
  two ends only, so one wrong relation gives one finding.
- With a folder alone, `reference/manifest.json` is not compared. A builder does not
  change that file, so its counts are old after each new record. When it differs from a
  fresh export, `validate` gives a note and no finding:
  `reference/manifest.json: older than the folder, and rebuild writes it again`. `validate` imports `rebuild` inside that call, because `rebuild` imports
  `validate`.
- `render` refuses a snapshot in which two families hold one id: a link to that id would
  have two targets. It raises `ValueError`, and the text names the id and the two tables. So
  `rebuild` refuses such a folder, and `validate` with a folder alone gives the code 2.
- `rebuild.folder_snapshot` raises `export.Refused` for each refusal of section 15 that is
  no fault of a record file. It lets a `mdparse.Malformed` pass, so that the caller chooses
  its line.
- `validate` reads `mdparse.blocks(out_dir)`. A marked block whose cell does not fit its
  text is a finding: `<file>, line <n>: the preview of <heading> does not fit its text`.
  `preview_fits` decides. So a builder who edits by hand counts no characters. A true
  start of 40 characters is right. An edit that leaves the start alone changes no cell.
- A link of a cell can fail to reach its own heading. That gives a note:
  `<file>: a link to "<heading>" lands on another heading`. Obsidian takes the first
  heading of a page with that text, letter case aside (section 14). So the note is for a
  block that has an equal heading line before its own heading line in the file. That
  earlier line is the heading of an earlier block, or a heading line inside the value of an
  earlier marked block. A heading line inside the value of the block itself comes after its
  heading, and gives no note. A block has one note at most. A note does not change the code.
- A heading line of a value starts with 3 spaces at most. Then 1 to 6 `#` come, then a
  space or a tab, then the text. Spaces and tabs at the two ends of the text do not count. A run of `#` at
  the end does not count when a space or a tab stands before it. `validate` does not look
  for a code fence in a value, so a `#` line inside one counts too.
- The heading in a finding or in a note holds the `file_name` form of a field key. It is a
  name, and no value of a column.
- `mdparse.blocks` reads the same files as `parse`, with the same refusals. Each family
  comes first, in the order of `families`, with its files in name order. Then `package.md`,
  `registry.md` and `omissions.md` come. In a file the blocks come in their own order.
  `shown` of a fenced block is `(fenced)`.
- `validate` does not read a folder whose name starts with a dot, as the reader does not.
  A viewer can keep its settings there. It gives one note for each such folder, with the
  count of its files. An example of a note is
  `.obsidian: not checked (a folder whose name starts with a dot), 3 files`. A note never
  changes the code. So the word "clean" does not cover such a folder,
  and a person who is handed a folder sees a planted `.claude` or `.vscode` there. A link
  whose name starts with a dot is a finding and no note. A file whose name starts with a
  dot is an extra file, and `.gitattributes` is the one such file of the export. An empty
  folder is no finding.
- When one file is not in the format, `validate` cannot compare the rows and the built
  blocks of the folder. It then says so in a finding of its own, beside the finding of the
  file. It still compares each file outside `data/`. The same holds after a link. It also holds
  when the folder's `reference/rules.json` differs from the one of this build. The check
  does not read the rows with rules that the folder gives.
- Other `versions` in `reference/rules.json` give the code 2 before another comparison, so
  that report has one line. The check can also stop with the code 2 at a later point. The
  findings that it has then stay, and the line with the reason is the last one.
- `source.read` refuses a store that a second reader would read in another way. It refuses
  a line with a key two times. It refuses a line with `NaN`, `Infinity` or a number past
  the range of a float. It refuses a table file with no newline at its end, and one with
  no line. The reason gives the file and the line, and no text of the line. The engine opens such a
  store. An absent table file is a table with no row, as in the engine. A file that is cut
  exactly at the end of a line reads as a smaller table: no reader can see that cut.
- `source.read` refuses a store that holds a file `<table>.jsonl.unflushed`: `WrongShape`.
  The engine leaves that file when a write to the store failed, and the store is then half
  written. The engine's own `package_open` deals with it.
- A command gives the code 2 for an error that the tool did not expect, with the name of
  the error in one line. The code 1 only ever means that the folder differs.
- The code is 1 for a file that is not in the format. The finding then gives the file, the
  line and the reason word. The code is 2 when the check cannot run. The causes are a store
  that `source` refuses, a folder with no `reference/rules.json`, other versions in that
  file, and a fault of the system.
- `init` gives a `data/package.md` with the creation time of the engine. Two runs of `init`
  can differ in that file. Two exports of one store are equal byte for byte.
- `mdrender.render` gives the files under `data/` only. It gives the bytes of each built
  block of those files by the rules of section 7.

## 13. The golden files

`tests/tamheed_md/golden/` holds the pairs that the codec, the reader and the writer meet.
T0 wrote the three codec files by hand. T0 built `export/` with a private second
implementation and then read each file against this text. No later task reads that
implementation, so the reader and the writer stay two separate works.

| File | Content | Met by |
|---|---|---|
| `values.json` | `{"name", "sql_type", "value", "form", "text"}`: a value of a column and its `Written`. | `codec`, both ways |
| `attrs.json` | `{"name", "value", "form", "text"}`: a value of a field and its `Written`. | `codec`, both ways |
| `refused.json` | `{"name", "kind", "sql_type", "form", "text"}`: a `Written` that `decode` or `decode_attr` refuses. | `codec` |
| `id_order.json` | Lists of ids in id order. | `tests/tamheed_md/test_shared.py` |
| `snapshot.json` | `{"tables", "left_out", "registry_status"}`: one small store. | `mdrender`, `mdparse` |
| `export/` | The export of `snapshot.json`: `data/` and `reference/rules.json`. That `rules.json` holds the three keys that the reader and the writer use, for 15 tables. | `mdrender` gives these bytes. `mdparse` reads them back. |
| `malformed/cases.json` | `{"file", "as", "line", "reason"}`: a file that replaces the file `as` of `export/`. `parse` refuses it at `line`, and the reason holds the word `reason`. | `mdparse` |

## 14. What Obsidian does with this format

Measured on Obsidian 1.16.2, on the export of the golden store (plan 264, sections 11.5 to
11.9). The operator ruled on each point on 2026-12-24.

| Point | Result | Ruling |
|---|---|---|
| Links | Obsidian resolves each link of the format. It counts each one for the backlinks and for the graph. | none |
| The target of a link to a file name that holds `%` | The `%25` form opens the file for each character. The file name as it is opens the file for `%2F` and not for `%7C`. | `link_target` stays. |
| Marker lines | Reading view hides each one. Live Preview shows each one as a grey comment line. | Each value block has a visible heading line (5.3). |
| Direction in the graph | With a link in each direction, 10 of 14 relations had two arrows. | An incoming entry of `links` is text (7.1). The arrows then equal the relations of the store. |
| The files that are not entities | `index.md`, the family tables and `trace-edges.md` gave 62 of the 87 lines of the graph. | The export writes no viewer file. `index.md` prints the filter of the graph, and the Excluded files setting as an option. |
| A value that a viewer reads wrongly | Five things show the rest of the page as code, or hide it. They are an open code fence, `<pre>`, `<script>`, a `$$` block, and a line of `%%`. | The tables and `links` come first (5). A value that ends in an open code fence is fenced (5.2, row 8). |
| The limit of 120 characters | In one field store, 59 of 100 titles are longer. A family table of 17 columns is narrow at the default width. | The limit stays. A longer text shows its preview as a link to the text (5.2, 7.2), by the ruling of 2026-12-28. |
| A link to a heading of another page | The anchor in the form of a web slug (`format.md#the-rebuild-rule`) opens the file at its top. The text of the heading, with `%20` for each space, lands on the heading (`format.md#The%20rebuild%20rule`). | Each anchor of a guide page is the text of its heading, percent-encoded. A comma and each other reserved character of a URL stay as they are: the viewer does not decode `%2C`. |
| The journal in the graph | In one field store the journal is 2,856 of 6,693 nodes and near half of the lines. | `index.md` gives the filter with the journal left out first. |
| A link of stored prose to a file that the folder does not hold | 124 such targets are nodes of the graph of that store. The switch "Existing files only" removes them and nothing else. | `index.md` names the switch: on to read, off to check the links after an edit. |

Measured on Obsidian 1.16.2 on 2026-12-28, for the ruling on the cell of a long text. Each
result is the same in Reading view and in Live Preview.

| Point | Result | Ruling |
|---|---|---|
| A link to a heading of the same page, in a table cell | `[x](FR-001.md#statement%20of%20FR-001)` lands on the heading. The form with no file name, `[x](#…)`, lands too. A click on the link inside a table works in Live Preview. | The cell has the form with the file name: Obsidian's help page gives that form. |
| How Obsidian finds the heading | By its exact text, with the letter case ignored. It removes no punctuation: `found_by` and `found-by` are two targets. | Two keys that differ only in letter case share one target. `validate` gives a note (section 12). |
| A heading with `%` in its text | A link with `%25` for that `%` lands on it. | `file_name` writes an odd key or an odd id into a heading. |
| Two equal headings in one page | The first one wins. A stored text with the same heading line takes the link of a later block. | Accepted as a limit of a reading aid. `validate` gives a note. |
| A stored text with an open `<pre>` before a later block | Obsidian does not index the heading of the later block. Its link opens the page at the top. | Accepted as a limit. |
| A link to a heading that the page does not have | The page stays where it is. Obsidian counts no unresolved link. | none |
| `$$` or `%%` in a table cell | An unclosed one hides nothing after the cell. A closed pair shows as math, or hides its words. | `preview` writes a space for each run of `%%` and of `$$`. |
| A link of a page to itself | It is in the link cache and in the data of the graph. The graph draws no line and no arrow for it, and the backlinks do not list the page. The weight of the dot of that page is 2 more, so the dot is larger. In one field store 3,620 of 3,837 dots have such a link, and the links between two files are the same 4,472 as before. | Accepted with the link. The cell is a link by the operator's ruling. |
| A stored heading of level 1 or 2 inside a text | It ends the section `Long texts` in the outline and when the section is folded. | Accepted as a limit. |
| The anchor in another viewer | A viewer that wants a web slug does not find the heading. | The format follows Obsidian. |

The text that `index.md` prints for the graph, in this order. It calls each one a reading
aid: a filter and the switch hide things, and they prove nothing about the folder.

| Text | Use |
|---|---|
| `path:/^data\/[a-z_]+\// -path:data/progress_entries/` | The first filter of the graph view, when the export is the vault. It keeps the entity files and leaves the journal out. One phase can have hundreds of journal entries, and each one is a dot with a line to its phase, its slice and its subject. A reader whose export sits below the vault root puts that folder before `data`. |
| `path:/^data\/[a-z_]+\//` | The second filter. It keeps each entity file, the journal too. |
| `Existing files only` | A switch of the graph view. It removes each target that is no file: stored prose can link to a file that the folder does not hold. Switch it on to read. Switch it off to check the links after an edit. |
| `"userIgnoreFilters": ["index.md", "data/trace-edges.md", "/^data\\/[^\\/]+\\.md$/"]` | A line for `.obsidian/app.json`. It also cleans the local graph. Obsidian's search then leaves those files out. |

## 15. The command `rebuild`

`python tamheed_md rebuild <out-dir>` reads the records of an exported folder and writes
each file as a fresh export of those records writes it. No store has a part in it. The
export stays one way: no command writes a folder into a store.

| Point | Rule |
|---|---|
| What it reads | The records, with `mdparse.parse`. The left-out items, from `left_out` of `reference/manifest.json`. The registry status of each family: `registered` when `registry.md` has a row with the `type` of the family as its `type_id`. |
| When it refuses | The target is absent or is no folder. The folder is not in the format. The folder holds a symbolic link or a junction. The folder has another format number: `versions.tool` of `reference/rules.json` is not `TOOL_VERSION`. The shape of the data differs (see below). `reference/manifest.json` is absent, is no JSON, or has another shape than section 10 gives. One of these four files is absent: `data/package.md`, `data/registry.md`, `data/omissions.md`, `data/trace-edges.md`. The reader takes an absent one as a table with no row, and `rebuild` must not hide that loss. A folder stands where the export has a file, or a file where it has a folder. A text of the folder has no UTF-8 form. |
| A refusal | It builds each file in memory before it writes one. So a refusal writes nothing. The code is 2, and `reason` holds one line. |
| What it writes | Each file of `expected_files(snapshot, rules, pages_for)` whose bytes differ from the file of the folder, and each such file that the folder lacks. It writes a temporary file beside the file and replaces the file with it in one step. |
| What it does not write | A file that the export does not have stays, and a note names it. It writes into no folder whose name starts with a dot. A name of the folder can differ from a name of the export only in letter case. That is a refusal, because on Windows the two are one file. The reason names it. |
| `reference/manifest.json` | Its counts are written again from the records. Its `left_out` stays, with one exception. An item with a column names a cell, and it applies only while that cell has the words `(left out)`. A person can replace the left-out reference by hand. The cell is then a link, or it is empty, or its row is gone. `rebuild` then removes the item and gives a note: `reference/manifest.json: the left-out item <table> <key> <column> no longer applies, and rebuild removes it`. An item with no column must be of the table of the standup reports or of `trace_edges`. Each other one is another shape of the manifest. |
| The promise | After `rebuild`, each file of the export equals a fresh export of the records of the folder, byte for byte. A second `rebuild` writes no file. The spacing that a person gave a record is replaced by the one written form. |
| The codes | 0 when it wrote, and when it had no file to write. 2 for a refusal and for a fault of the tool. |

**A folder that another plugin version wrote.** This is the operator's ruling of
2026-12-28. A folder with edits by hand must stay of use after a release of the plugin. So `rebuild` does
not ask for the `reference/rules.json` of this build. It compares three keys of that file
with `facts.rules()`: `columns`, `families` and `references`. They are the keys that the
reader uses. When they are equal, the shape of the data is the same. Then `rebuild` writes
the folder for this build, with the new `reference/` files and the new guide pages. When
they differ, it refuses, and the reason names the first table or key that differs. A
release that changes the shape of a table needs a step that this tool does not have.
`validate` keeps its rule: it gives the code 2 for a folder of other versions. After
`rebuild` the folder has the versions of this build.

More rules for `rebuild`:

- It reads the manifest before the records. So with a fault in each, the reason names the
  manifest.
- For other `columns`, the reason names the first table in name order. For other `families`
  or `references`, it names the key.
- It writes each file with the line ends of the format. A file with carriage returns is
  written again.
- `walk` does not enter a folder whose name starts with a dot. So `rebuild` sees no link in
  such a folder, and writes no file there.
- After an `OSError` in the middle of the writes, no temporary file stays. Some files are
  then new and some are old. A second run writes the rest.
- With no `pages_for`, each guide page of the folder is a file that the export does not
  have: it stays, with its note. The command line passes `product.pages_for`.
- The work on `left_out` grows with the count of its items, and not with the square of it.
- A note or a reason shows 80 characters of a name from the folder at most.

The command line prints each note, and then one line: `rebuilt: <n> files`, or
`rebuilt: no file differs`. For a refusal it prints `refused: <reason>`.
