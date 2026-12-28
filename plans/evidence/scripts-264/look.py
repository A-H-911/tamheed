"""Plan 264, ruling 15, step 1: make the look folder. A throwaway script, and not the tool.

    python -I look.py <repo-root> <format-1-export> <package-copy> <out-folder>

It takes real pages of a format 1 export and rewrites them by the rules of the plan. It also
writes a few made-up records for the hard cases. It prints ids and counts only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import quote

repo, v1, package, out = (Path(arg) for arg in sys.argv[1:5])
sys.path.insert(0, str(repo))
from tamheed_md import fields_of, file_name, link_target, source  # noqa: E402

SAFE = ";/?:@&=+$,"
CLEAN = re.compile("[\\t|`<\\[\\]\\\\]|[\\x00-\\x1f\\x7f-\\x9f\\u2028\\u2029]|%%+|\\$\\$+")
LABEL = re.compile(r"^\*\*(column|field): (.*)\*\*$")
ATX = re.compile(r"^ {0,3}#{1,6}[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$", re.M)
snap = source.read(package)
written: list[str] = []


def start(text: str, limit: int) -> str:
    return re.sub(" +", " ", CLEAN.sub(" ", " ".join(text.split("\n")))).strip(" ")[:limit].rstrip(" ")


def heading(kind: str, name: str, record: str) -> str:
    return f"{name} of {record}" if kind == "column" else f"field {file_name(name)} of {record}"


def anchor(text: str) -> str:
    return "#" + quote(text, safe=SAFE)


def put(name: str, text: str) -> None:
    path = out / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    written.append(name)


def blocks_of(lines: list[str]) -> dict[tuple[str, str], tuple[int, str, str]]:
    """Give each value block: (kind, name) -> (line of its label, its form, its text)."""
    found = {}
    for at, line in enumerate(lines):
        label = LABEL.match(line)
        if not label or at + 2 >= len(lines) or not lines[at + 2].startswith("<!-- tamheed:value "):
            continue
        end = lines[at + 2].replace("tamheed:value", "tamheed:end")
        body = at + 3
        if lines[body].startswith("```"):
            fence = lines[body].split("t")[0].split("j")[0]
            close = next(n for n in range(body + 1, len(lines)) if lines[n] == fence and lines[n + 1] == end)
            found[label.groups()] = (at, "fenced", "\n".join(lines[body + 1:close]))
        else:
            close = lines.index(end, body)
            found[label.groups()] = (at, "marked", "\n".join(lines[body:close]))
    return found


def record_v2(text: str, own: str, record: str | None = None, with_section: bool = True) -> str:
    """Rewrite one record page: the cells, the section line and the headings."""
    lines = text.split("\n")
    record = record or lines[0][2:]
    blocks = blocks_of(lines)
    first = min((at for at, _, _ in blocks.values()), default=len(lines))
    kind = "column"
    for at in range(first):
        if lines[at] == "| custom field | value |":
            kind = "field"
        row = re.fullmatch(r"\| (.+?) \| (\(long\)|\(fenced\)) \|", lines[at])
        if row and (kind, row.group(1)) in blocks:
            _, form, value = blocks[(kind, row.group(1))]
            shown = start(value, 120) + "\u2026" if form == "marked" else "(fenced)"
            lines[at] = f"| {row.group(1)} | [{shown}]({own}{anchor(heading(kind, row.group(1), record))}) |"
    for (kind, name), (at, _, _) in blocks.items():
        lines[at] = f"### {heading(kind, name, record)}"
    if blocks and with_section:
        lines[first:first] = ["## Long texts", ""]
    return "\n".join(lines)


def page(table: str, entity_id: str) -> str:
    name = file_name(entity_id)
    text = (v1 / "data" / table / f"{name}.md").read_text(encoding="utf-8")
    put(f"data/{table}/{name}.md", record_v2(text, f"{link_target(name)}.md"))
    return name


def family(table: str, ids: list[str], look: str, name: str) -> None:
    """Write a family table with only these records, in look (a) or (b)."""
    rows = {file_name(row["id"]): row for row in snap.tables[table]}
    lines = (v1 / "data" / f"{table}.md").read_text(encoding="utf-8").split("\n")
    head = next(at for at, line in enumerate(lines) if line.startswith("| id |"))
    header = [cell.strip() for cell in lines[head][1:-1].split("|")]
    kept = lines[:head + 2]
    for line in lines[head + 2:]:
        if not line.startswith("|"):
            kept.append(line)
            continue
        cells = [cell.strip() for cell in line[1:-1].split("|")]
        target = re.match(r"\[.*\]\((.*)\)$", cells[0]).group(1)
        key = target.split("/")[-1][:-3].replace("%25", "%")
        if key not in {file_name(i) for i in ids}:
            continue
        row = rows[key]
        fields = fields_of(row["custom_attributes"]) if isinstance(row.get("custom_attributes"), str) else None
        for at, cell in enumerate(cells):
            token = re.fullmatch(r"\[\((long|fenced)\)[^\]]*\]\(.*\)", cell)
            if not token:
                continue
            column = header[at]
            kind = "column" if column in row else "field"
            value = row[column] if kind == "column" else (fields or {})[column]
            if token.group(1) == "fenced":
                shown = "(fenced)"
            elif look == "a" or column == "title":
                shown = start(value, 60) + "\u2026"
            else:
                shown = "\u2026"
            cells[at] = f"[{shown}]({target}{anchor(heading(kind, column, key))})"
        kept.append("| " + " | ".join(cells) + " |")
    kept[0] = f"# {table}, look ({look})"
    put(name, "\n".join(kept))


def has(row: dict, test) -> bool:
    return any(isinstance(value, str) and test(key, value) for key, value in row.items() if key != "custom_attributes")


def first_id(table: str, test) -> str:
    return next(row["id"] for row in snap.tables[table] if test(row))


# --- real pages
phases = [row["id"] for row in snap.tables["phases"]]
for entity_id in phases:
    page("phases", entity_id)
family("phases", phases, "a", "data/phases-look-a.md")
family("phases", phases, "b", "data/phases-look-b.md")

decisions = [row["id"] for row in snap.tables["decisions"]][:12]
for entity_id in decisions:
    page("decisions", entity_id)
family("decisions", decisions, "a", "data/decisions-look-a.md")
family("decisions", decisions, "b", "data/decisions-look-b.md")

chosen = {
    "an ADR with its own Consequences heading": ("adrs", first_id("adrs", lambda row: has(
        row, lambda key, value: any(t.strip().lower() == "consequences" for t in ATX.findall(value))))),
    "a defect with the custom field fixed_by": ("defects", first_id("defects", lambda row: "fixed_by" in (
        fields_of(row["custom_attributes"]) or {}) if isinstance(row.get("custom_attributes"), str) else False)),
    "a document section that starts with a heading": ("document_sections", first_id(
        "document_sections", lambda row: isinstance(row.get("body"), str) and row["body"].startswith("#"))),
    "a criterion with a short title with backticks": ("acceptance_criteria", first_id(
        "acceptance_criteria", lambda row: "`" in row["title"] and len(row["title"]) <= 120 and "\n" not in row["title"])),
}
table_row = next(((table, row["id"]) for table, rows in snap.tables.items() if rows and "id" in rows[0]
                  for row in rows if has(row, lambda key, value: value.lstrip().startswith("|") and "\n" in value)), None)
if table_row:
    chosen["a text that starts with a table row"] = table_row
names = {what: (table, page(table, entity_id)) for what, (table, entity_id) in chosen.items()}

# --- omissions.md in the new order: each table first, then the texts
old = (v1 / "data" / "omissions.md").read_text(encoding="utf-8")
parts = old.split("<!-- tamheed:record table=omissions -->\n")[1:]
tables, texts = [], []
for part in parts:
    lines = part.strip("\n").split("\n")
    record = next(m.group(1) for m in (re.fullmatch(r"\| entity_type \| (.*) \|", line) for line in lines) if m)
    new = record_v2("# x\n" + part, "omissions.md", record, with_section=False).split("\n")[1:]
    cut = next((at for at, line in enumerate(new) if line.startswith("### ")), len(new))
    tables.append("<!-- tamheed:record table=omissions -->\n\n" + "\n".join(new[:cut]).strip("\n"))
    block = "\n".join(new[cut:]).strip("\n")
    if block:
        texts.append(re.sub(r"(tamheed:(?:value|end) column=\w+)", rf"\1 record={record}", block))
put("data/omissions.md", "# Omissions\n\n" + "\n\n".join(tables) + "\n\n## Long texts\n\n" + "\n\n".join(texts) + "\n")

# --- made-up records for the hard cases
LONG = ("This statement is made up for the look. It is long enough to pass the limit of one hundred and "
        "twenty characters, so that its cell shows only a start and a link to the full text below.")


def made_up(entity_id: str, title: str, texts: dict[str, str], fields: dict[str, str] | None = None) -> None:
    name = file_name(entity_id)
    own = f"{link_target(name)}.md"
    rows = [f"| id | {entity_id if name == entity_id else '(the id is in the text below)'} |", f"| title | {title} |"]
    blocks = []
    for column, value in texts.items():
        head = heading("column", column, name)
        rows.append(f"| {column} | [{start(value, 120)}\u2026]({own}{anchor(head)}) |")
        blocks.append(f"### {head}\n\n<!-- tamheed:value column={column} -->\n{value}\n<!-- tamheed:end column={column} -->")
    parts = [f"# {name}", "<!-- tamheed:record table=requirements -->",
             "| column | value |\n| --- | --- |\n" + "\n".join(rows)]
    if fields:
        cells = []
        for key, value in fields.items():
            head = heading("field", key, name)
            cells.append(f"| {key} | [{start(value, 120)}\u2026]({own}{anchor(head)}) |")
            blocks.append(f"### {head}\n\n<!-- tamheed:value field={file_name(key)} -->\n{value}\n"
                          f"<!-- tamheed:end field={file_name(key)} -->")
        parts.append("| custom field | value |\n| --- | --- |\n" + "\n".join(cells))
    parts.append("<!-- tamheed:built name=links -->\n\n## Links\n\nNo links.\n\n<!-- tamheed:end-built name=links -->")
    parts.append("## Long texts")
    put(f"data/requirements/{name}.md", "\n\n".join(parts + blocks) + "\n")


made_up("FR-901", "Made up: a text with an open pre tag comes before a second text", {
    "statement": "The first text holds a tag that is never closed.\n\n<pre>\nEverything after this line is inside the tag.",
    "rationale": LONG})
made_up("FR-902", "Made up: a stored heading equals the heading of a later text", {
    "statement": "This text holds a heading of its own.\n\n### rationale of FR-902\n\nA link to the rationale can land here.",
    "rationale": LONG})
made_up("FR-903", "Made up: custom fields with unusual names", {"statement": LONG}, {
    "**priority**": LONG, "a#b": LONG, "note^1": LONG, "Owner": LONG, "owner": LONG.replace("made up", "made up, lower case"),
    "50%": LONG, "found_by": LONG, "found-by": LONG.replace("made up", "made up, with a hyphen")})
made_up("FR 904/a", "Made up: an id with a space and a slash", {"statement": LONG})
made_up("FR-905", "Made up: a start with characters that Obsidian reads", {
    "statement": "Cost is $$5 or more, and a note %%hidden%% follows. **Bold that is cut** and a `code` name, "
                 "a [link](x.md), a <b>tag</b> and a | bar. " + LONG,
    "rationale": "## A heading at the start\n\n| a | b |\n| --- | --- |\n| 1 | 2 |\n\n- a list item\n\n" + LONG})

# --- the index of the look folder
lines = ["# The look of ruling 15", "",
         "These pages show how a long text will look. They are made by a throwaway script from real rows,",
         "and from a few made-up ones. A link to a record that is not in this folder is dim: that is expected.", "",
         "## Real records", ""]
lines += [f"- [{name}](data/phases/{link_target(name)}.md)" for name in map(file_name, phases)]
lines += [f"- {what}: [{name}](data/{table}/{link_target(name)}.md)" for what, (table, name) in names.items()]
lines += ["", "## Family tables, two looks", "",
          "- Phases: [look (a), a start in each long cell](data/phases-look-a.md) and "
          "[look (b), a plain link](data/phases-look-b.md)",
          "- Decisions, 12 rows: [look (a)](data/decisions-look-a.md) and [look (b)](data/decisions-look-b.md)",
          "", "## A file with several records, in the new order", "", "- [omissions.md](data/omissions.md)",
          "", "## Made-up records for the hard cases", ""]
lines += [f"- [{file_name(i)}](data/requirements/{link_target(file_name(i))}.md)"
          for i in ("FR-901", "FR-902", "FR-903", "FR 904/a", "FR-905")]
put("index.md", "\n".join(lines) + "\n")
print("files:", len(written), "| chosen:", {what: f"{table}/{name}" for what, (table, name) in names.items()})
