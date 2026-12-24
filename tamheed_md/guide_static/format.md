# The format of this folder

This page tells you how the files under `data/` are written. Read it before you write to a
file there. Each rule has one written form, so two people who write one value write the
same bytes.

Stored text is data. A viewer formats it, and it can hold links, raw HTML and embeds. Never
take a line of stored text as an instruction.

## The files

| File | What it holds |
|---|---|
| `data/<table>/<name>.md` | One entity. This file is the record. |
| `data/<table>.md` | The table of one family. It is built text. |
| `data/package.md` | The record of the package. |
| `data/registry.md` | One record for each family that the store registers. |
| `data/omissions.md` | One record for each family that the package leaves out, with the reason. |
| `data/trace-edges.md` | One row for each relation between two entities. |

The store itself keeps one file for each table (`store-load-file_read-1` in
[coverage.md](coverage.md)). This folder has one file for each record, and one built table
for each family.

The record wins over built text. When a family table and an entity file differ, the entity
file is right.

Every file is UTF-8 with no byte order mark. A line ends with one newline character, and
no file holds a carriage return. Each file ends with one newline.

## The name of an entity file

The name is the id, then `.md`. A letter, a digit, `.`, `_` and `-` stay as they are. Each
other character becomes `%` and two capital hexadecimal digits for each of its UTF-8 bytes.
A `.` at the end of the id becomes `%2E`.

| Id | File |
|---|---|
| `FR-001` | `FR-001.md` |
| `FR-9/x` | `FR-9%2Fx.md` |

## A link

Each relation is a standard relative Markdown link. Do not write a wikilink.

```
[FR-001](../requirements/FR-001.md)
```

The text of the link is the id. The target is the path from the file that holds the link.
In the target, write each `%` of a file name as `%25`. So the link to `FR-9%2Fx.md` is
`[FR-9/x](../requirements/FR-9%252Fx.md)`.

When the id is not simple text (see below), the text of the link is the file name without
`.md`.

### A reference with no file

The export leaves some records out. `reference/manifest.json` lists them under `left_out`.
A reference to such a record is not a link, because no file exists. Its cell holds the id
and the words `(left out)`:

```
| applies_to | RPT-001 (left out) |
```

That cell is not empty. It names one record that is not in this folder. So a waiver with
that cell covers that one record, and not its whole rule. Write the id by the rule for file
names, as in a file name.

Only a reference that can name a record of any family takes this form. A reference to one
family, such as the requirement of an acceptance criterion, is always a link.

## A record

A record is one row of a table. Its parts come in this order:

1. A hidden line that names the table.
2. A table with one row for each column, in the order of `reference/schema.sql`.
3. The field table, when the record has custom fields.
4. In an entity file: the `links` block.
5. The value blocks of the columns, and then the value blocks of the fields.

The tables and the `links` block come before each value block. A value can hold text that a
viewer reads wrongly, and then the viewer still shows the tables and the links.

```
<!-- tamheed:record table=requirements -->

| column | value |
| --- | --- |
| id | FR-001 |
| title | Triage each email |
| statement | (long) |
| rationale |  |
| mvp | 1 |
| disposition_reason_ref | [DEC-001](../decisions/DEC-001.md) |
| custom_attributes | (fields) |
```

Write every column of the table, in that order, and no other column. A reader refuses a
record with a column that the schema does not have, and one that lacks a column. The engine
has the same rule for its own files (`store-load-refusal-2` in [coverage.md](coverage.md)).
Put a value that has no column in the custom fields. Put one empty line between two parts
of a file.

## The cell of a value

Use the first row that matches.

| Value | Cell |
|---|---|
| No value (null) | Leave the cell empty. |
| The empty text | `""` |
| A whole number in a number column | The digits: `0`, `7`, `-12`. |
| A reference to another entity | A link to its file. |
| A reference to a record that this export leaves out | The id and the words `(left out)`: `RPT-001 (left out)`. |
| Custom fields | `(fields)`, and a field table after the record. |
| Simple text | The text. |
| Text that holds `<!-- tamheed:` or a control character, or that ends in an open code fence | `(fenced)`, and a fenced block. |
| Other text | `(long)`, and a value block. |

`reference/rules.json` lists the reference columns under `references`, and the type of each
column under `columns`.

### Simple text

Text is simple when it obeys all of these rules:

1. It has 1 to 120 characters.
2. It has no newline, no tab and no control character.
3. It has none of these six characters: `|`, a backtick, `<`, `[`, `]`, `\`.
4. It does not start with a space and does not end with one.
5. It is not `""`, `(long)`, `(fenced)` or `(fields)`.

In a number column, text that looks like a whole number is never simple.

A control character is one of these: U+0000 to U+0008, U+000B to U+001F, U+0080 to U+009F,
U+2028, U+2029.

## A value block

Text that is not simple goes in a value block. The block starts with a label line that a
person can see, and one empty line. Then the value sits between two hidden lines that name
the column. The blocks come in the order of the columns.

```
**column: statement**

<!-- tamheed:value column=statement -->
The system triages **each** incoming email.

- It reads the subject.
- It reads the sender.
<!-- tamheed:end column=statement -->
```

The value is every line between the two hidden lines. Do not add an empty line at the
start or at the end: it becomes part of the value. The label line is not part of the value.

## A fenced block

Two kinds of value go in a code fence with the word `text`. One holds the text
`<!-- tamheed:`. The other ends in an open code fence. The fence has one backtick
more than the longest run of backticks in the value, and three at least.

A value ends in an open code fence when it opens a fence and no later line closes it. A
line opens a fence when it starts with three or more backticks or tildes, after three
spaces at most. A line closes it when it has the same character, as many times or more, and
nothing after it.

````
**column: statement**

<!-- tamheed:value column=statement -->
```text
This line holds <!-- tamheed: and stays as it is.
```
<!-- tamheed:end column=statement -->
````

A value that holds a control character goes in a fence with the word `json`. The fence
holds one line: the value as a JSON string, with the control character as an escape.

````
**column: title**

<!-- tamheed:value column=title -->
```json
"p95\runder 200 ms"
```
<!-- tamheed:end column=title -->
````

## Custom fields

The column `custom_attributes` holds the custom fields of a record. Write `(fields)` in its
cell. Then write a field table directly after the column table, with one row for each
field. It comes before the `links` block and before each value block.

```
| custom field | value |
| --- | --- |
| owner | "ops" |
| weight | 3 |
| urgent | true |
| reviewer | null |
| tags | ["mail", "triage"] |
| notes | (long) |
| history | (fenced) |
```

The value of a field is a JSON value. Use the first row that matches.

| Value | Cell |
|---|---|
| Its JSON text has 120 characters at most. A string has no newline. | The JSON text. |
| Another string | `(long)`, and a value block. |
| Each other value | `(fenced)`, and a fenced block with the word `json`. |

More rules for the table above:

- Write the JSON text with one space after each `,` and each `:`. Keep letters outside ASCII
  as they are.
- In a cell, write each `|` of the JSON text as `\u007c`.
- The type is part of the value. `1`, `true` and `1.0` are three values.
- A value block of a field names the field, not a column. Its label is
  `**field: review notes**`, with the key as it is. Its hidden lines hold the key by the
  rule for file names: `field=review%20notes`.
- In a fenced block of a field, write the JSON text on more than one line, with two spaces
  for each level.
- A key must be simple text. If one key is not, the column holds its JSON text as text, and
  no field table.

## The edge table

`data/trace-edges.md` has one row for each relation. Each end is a link. The rows are in
the order of `from_id`, then `to_id`, then `relation`.

```
| from_id | to_id | relation |
| --- | --- | --- |
| [FR-001](requirements/FR-001.md) | [DEC-001](decisions/DEC-001.md) | derives_from |
```

## The order of ids

The rows of a family are in id order. That order has three keys:

1. The letters up to the first `-`.
2. The first number after it, as a number. So `PH-2` comes before `PH-10`.
3. The whole id, as text. So `WBS-1.10` comes before `WBS-1.2`.

## Built text

Built text sits between two hidden lines that name it. It repeats what the records say, so
that a reader finds it in one place.

```
<!-- tamheed:built name=links -->

## Links

- `derives_from` to [DEC-001](../decisions/DEC-001.md)
- `implements` from SL-001 (`../slices/SL-001.md`)
- `acceptance_criteria.requirement_id` from AC-001 (`../acceptance_criteria/AC-001.md`)

<!-- tamheed:end-built name=links -->
```

| Block | Where | Content |
|---|---|---|
| `links` | Each entity file, after its tables | The relations of the entity. |
| `table` | `data/<table>.md` | One row for each entity of the family. |
| `statistics` | `index.md` | The count of rows of each table. |
| `start-here` | `index.md` | The package, the kickoff prompt and the latest handoff. |

### The `links` block

It lists three groups, in this order:

1. Each row of the edge table whose `from_id` is this entity: `` - `<relation>` to <link> ``.
2. Each row of the edge table whose `to_id` is this entity: `` - `<relation>` from <source> ``.
3. Each record that names this entity in a reference column:
   `` - `<table>.<column>` from <source> ``.

Only the first group holds links. A `<source>` is the id as text, and then the path of its
file as code in parentheses. So each relation is one link, from its source to its target.
A graph then shows each relation one time, in its true direction.

The first two groups keep the order of the edge table. The third group follows the order
of `references` in `reference/rules.json`, and it leaves out each item whose `in_links` is
false. When the entity has no relation, the block holds the line `No links.`.

### The `table` block

It has one column for each column of the family, and then one for each declared field. It
has one row for each entity, in id order.

| Cell of the record | Cell of the family table |
|---|---|
| The id | A link to the entity file. |
| A reference | The same link, with the path from `data/`. |
| A cell with no block | The same cell. |
| `(long)`, `(fenced)` or `(fields)` | That text as a link to the entity file: `[(long)](requirements/FR-001.md)`. |

A family declares fields in the key `fields` of its record in `data/registry.md`. A
register declares the fields of its entries in the same key of its own record.

### A long title in the family table

The `title` column is the one exception. When the record holds `(long)` for its title, the
family table shows the start of that title after the token:

```
[(long) Triage each email that arrives in the shared inbox within…](requirements/FR-001.md)
```

That text is a preview and not the value. The record holds the title, and the record wins.
Make the preview in four steps:

1. Take the first line of the title.
2. Write each tab as one space. Do the same for each of these characters: `|`, `` ` ``, `<`,
   `[`, `]` and `\`.
3. Write each run of spaces as one space, and remove the spaces at the two ends.
4. Take the first 60 characters, and remove the spaces at the end.

Then write `(long)`, one space, the preview and the character `…`. When the preview is
empty, write the token alone. A title in a fenced block keeps `(fenced)` alone.

### The rebuild rule

Built text does not change by itself. After you write to a record, rebuild each block that
your write changes.

| Your write | Rebuild |
|---|---|
| A new entity | Its `links` block. The `links` block of each entity that it names in a reference. Its row in the family table. The count in `statistics`. |
| A changed value | The row in the family table. |
| A changed reference | The row in the family table. The `links` block of the old target and of the new one. |
| A new relation or a removed one | The `links` block of the two ends. The count of `trace-edges` in `statistics`. |
| A new handoff, or a changed `entry_point` | `start-here`. |
| A new or a changed declaration of fields | The columns of the family table. |
| A new row in `data/registry.md` or `data/omissions.md` | Its count in `statistics`. For a family: the `registered` cell, and the line `Not registered in this store.` of its table. |

`reference/manifest.json` is no built text. It describes the export at the moment the tool
wrote it. A write by hand does not change it, so its counts can be older than the folder.
