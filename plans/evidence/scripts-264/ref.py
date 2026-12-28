"""T0's private reference implementation of tamheed_md/FORMAT.md (plan 264).

It exists to cross-check the hand-written goldens and to build the golden export and the
Obsidian sample. It stays in the scratchpad: no sub-agent reads it.
"""
from __future__ import annotations

import json
import re

import tamheed_md as md

INT_SHAPE = re.compile(r"[+-]?[0-9]+")
INT_CANON = re.compile(r"-?(0|[1-9][0-9]*)")

# ----------------------------------------------------------------------------- ruling 15
# This writer's own code for the preview, the heading and the anchor (FORMAT.md, 5.2 and 5.3).
# It calls no helper of the tool for these three, so that the two writers stay two works.
_NAME = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-")
_ANCHOR = _NAME | set("~;/?:@&=+$,")
PREVIEW_RECORD, PREVIEW_TABLE = 120, 60


def _is_control(ch: str) -> bool:
    code = ord(ch)
    return code <= 8 or 0x0B <= code <= 0x1F or 0x80 <= code <= 0x9F or code in (0x2028, 0x2029) or 0xD800 <= code <= 0xDFFF


def preview15(text: str, limit: int) -> str:
    spaced = "".join(" " if ch in "\n\t|`<[]\\" or _is_control(ch) else ch for ch in text)
    spaced = re.sub(r"%{2,}|\${2,}", " ", spaced)
    return re.sub(" +", " ", spaced).strip(" ")[:limit].rstrip(" ")


def heading15(kind: str, name: str, record: str) -> str:
    return f"{name} of {record}" if kind == "column" else f"field {md.file_name(name)} of {record}"


def anchor15(heading: str) -> str:
    return "".join(ch if ch in _ANCHOR else "".join(f"%{byte:02X}" for byte in ch.encode("utf-8")) for ch in heading)


def link_cell(w: md.Written, kind: str, name: str, record: str, target: str, limit: int) -> str:
    """The cell of a value with a block: a link to the heading of the block."""
    shown = preview15(w.text, limit) + "\u2026" if w.form == "marked" else "(fenced)"
    return f"[{shown}]({target}#{anchor15(heading15(kind, name, record))})"


def record_name(world: "World", table: str, row: dict) -> str:
    return md.file_name(str(row[world.rules["columns"][table][0]["name"]]))


class Refused(ValueError):
    pass


def json_text(value: object, indent: int | None = None) -> str:
    try:
        text = json.dumps(value, ensure_ascii=False, indent=indent, allow_nan=False)
    except ValueError as exc:
        raise Refused(str(exc)) from None
    return json.dumps(value, indent=indent) if md.CONTROL.search(text) else text


def _no_constant(name: str):
    raise Refused(f"{name} is not a JSON value")


def loads(text: str) -> object:
    try:
        return json.loads(text, parse_constant=_no_constant)
    except ValueError as exc:
        raise Refused(str(exc)) from None


def fence(info: str, body: str) -> str:
    longest = max((len(run) for run in re.findall(r"`+", body)), default=0)
    ticks = "`" * max(3, longest + 1)
    return f"{ticks}{info}\n{body}\n{ticks}"


def unfence(text: str) -> tuple[str, str]:
    lines = text.split("\n")
    m = re.fullmatch(r"(`{3,})(text|json)", lines[0])
    if not m or len(lines) < 3 or lines[-1] != m.group(1):
        raise Refused("not a fence")
    return m.group(2), "\n".join(lines[1:-1])


def plain(text: str) -> bool:
    return md.is_plain(text)


def encode(value: None | str | int, sql_type: str) -> md.Written:
    if value is None:
        return md.Written("inline", "")
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise Refused("no form for this type")
    if isinstance(value, int):
        if sql_type != "INTEGER":
            raise Refused("an integer in a text column")
        return md.Written("inline", str(value))
    if value == "":
        return md.Written("inline", '""')
    if md.is_simple(value) and not (sql_type == "INTEGER" and INT_SHAPE.fullmatch(value)):
        return md.Written("inline", value)
    if plain(value):
        return md.Written("marked", value)
    if not md.CONTROL.search(value):
        return md.Written("fenced", fence("text", value))
    return md.Written("fenced", fence("json", json_text(value)))


def decode(w: md.Written, sql_type: str) -> None | str | int:
    if w.form == "inline":
        if w.text == "":
            value: None | str | int = None
        elif w.text == '""':
            value = ""
        elif sql_type == "INTEGER" and INT_CANON.fullmatch(w.text):
            value = int(w.text)
        else:
            value = w.text
    elif w.form == "marked":
        value = w.text
    elif w.form == "fenced":
        info, body = unfence(w.text)
        value = body if info == "text" else loads(body)
        if not isinstance(value, str):
            raise Refused("a json fence of a column holds a string")
    else:
        raise Refused("no such form")
    if encode(value, sql_type) != w:
        raise Refused("not the one written form")
    return value


def encode_attr(value: object) -> md.Written:
    cell = json_text(value).replace("|", "\\u007c")
    if len(cell) <= md.INLINE_MAX and not (isinstance(value, str) and "\n" in value):
        return md.Written("inline", cell)
    if isinstance(value, str) and plain(value):
        return md.Written("marked", value)
    return md.Written("fenced", fence("json", json_text(value, indent=2)))


def decode_attr(w: md.Written) -> object:
    if w.form == "inline":
        value = loads(w.text)
    elif w.form == "marked":
        value = w.text
    elif w.form == "fenced":
        info, body = unfence(w.text)
        if info != "json":
            raise Refused("a field has no text fence")
        value = loads(body)
    else:
        raise Refused("no such form")
    if encode_attr(value) != w:
        raise Refused("not the one written form")
    return value


# ----------------------------------------------------------------------------- render

class World:
    def __init__(self, snapshot: md.Snapshot, rules: dict):
        self.tables, self.rules, self.status = snapshot.tables, rules, snapshot.registry_status
        self.families = [f["table"] for f in rules["families"]]
        self.type_of = {f["table"]: f["type"] for f in rules["families"]}
        self.table_of = {row["id"]: t for t in self.families for row in self.tables[t]}
        self.left_out = {(item.table, item.key, item.column) for item in snapshot.left_out if item.column}
        self.refs: dict[str, dict[str, dict]] = {}
        for ref in rules["references"]:
            self.refs.setdefault(ref["table"], {})[ref["column"]] = ref

    def link(self, entity_id: str, prefix: str) -> str:
        name = md.file_name(entity_id)
        text = entity_id if md.is_simple(entity_id) else name
        return f"[{text}]({prefix}{self.table_of[entity_id]}/{md.link_target(name)}.md)"

    def source(self, entity_id: str) -> str:
        """An incoming entry of a links block: text, and the path of the file as code."""
        name = md.file_name(entity_id)
        text = entity_id if md.is_simple(entity_id) else name
        return f"{text} (`../{self.table_of[entity_id]}/{name}.md`)"


def block(kind: str, name: str, text: str, record: str, shared: bool) -> str:
    """One value block. In a file with several records the marker names its record."""
    marker = (name if kind == "column" else md.file_name(name)) + (f" record={record}" if shared else "")
    return (f"### {heading15(kind, name, record)}\n\n<!-- tamheed:value {kind}={marker} -->\n{text}\n"
            f"<!-- tamheed:end {kind}={marker} -->")


def cells(world: World, table: str, row: dict, prefix: str) -> tuple[list, dict | None]:
    """Give (name, cell, form, written) for each column, and the fields or None."""
    out, fields = [], None
    for col in world.rules["columns"][table]:
        name, value = col["name"], row[col["name"]]
        if value is not None and name in world.refs.get(table, {}):
            gone = (table, row.get("id"), name) in world.left_out
            out.append((name, f"{md.file_name(value)} (left out)" if gone else world.link(value, prefix), "inline", None))
        elif name == "custom_attributes" and md.fields_of(value) is not None:
            fields = md.fields_of(value)
            out.append((name, "(fields)", "fields", None))
        else:
            w = encode(value, col["type"])
            out.append((name, w.text, w.form, w))
    return out, fields


def field_cells(fields: dict) -> list:
    return [(key, w.text, w.form, w) for key, w in ((key, encode_attr(value)) for key, value in fields.items())]


def record(world: World, table: str, row: dict, prefix: str, own: str, shared: bool = False) -> tuple[list[str], list[str]]:
    """Give the parts before the value blocks (marker, tables), and the value blocks."""
    name = record_name(world, table, row)
    cols, fields = cells(world, table, row, prefix)
    blocks = []

    def shown(kind: str, items: list) -> list[str]:
        rows = []
        for key, cell, form, w in items:
            if form in ("marked", "fenced"):
                cell = link_cell(w, kind, key, name, own, PREVIEW_RECORD)
                blocks.append(block(kind, key, w.text, name, shared))
            rows.append(f"| {key} | {cell} |")
        return rows

    head = [f"<!-- tamheed:record table={table} -->",
            "\n".join(["| column | value |", "| --- | --- |"] + shown("column", cols))]
    if fields is not None:
        head.append("\n".join(["| custom field | value |", "| --- | --- |"] + shown("field", field_cells(fields))))
    return head, blocks


def built(name: str, content: str) -> str:
    return f"<!-- tamheed:built name={name} -->\n\n{content}\n\n<!-- tamheed:end-built name={name} -->"


def links_block(world: World, entity_id: str) -> str:
    lines = []
    edges = world.tables["trace_edges"]
    lines += [f"- `{e['relation']}` to {world.link(e['to_id'], '../')}" for e in edges if e["from_id"] == entity_id]
    lines += [f"- `{e['relation']}` from {world.source(e['from_id'])}" for e in edges if e["to_id"] == entity_id]
    for ref in world.rules["references"]:
        if not ref["in_links"]:
            continue
        for row in world.tables[ref["table"]]:
            if row[ref["column"]] == entity_id:
                lines.append(f"- `{ref['table']}.{ref['column']}` from {world.source(row['id'])}")
    return built("links", "## Links\n\n" + ("\n".join(lines) if lines else "No links."))


def declared(world: World, table: str) -> list[str]:
    sources = [r["custom_attributes"] for r in world.tables["entity_types"]
               if r["type_id"] == world.type_of[table]]
    if table == "register_entries":
        sources += [r["custom_attributes"] for r in world.tables.get("registers", [])]
    columns = {c["name"] for c in world.rules["columns"][table]}
    names: list[str] = []
    for text in sources:
        listed = (md.fields_of(text) or {}).get("fields")
        for item in listed if isinstance(listed, list) else []:
            name = item.get("name") if isinstance(item, dict) else None
            if isinstance(name, str) and md.is_simple(name) and name not in columns and name not in names:
                names.append(name)
    return names


def family_table(world: World, table: str) -> str:
    extra = declared(world, table)
    header = [c["name"] for c in world.rules["columns"][table]] + extra
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    for row in world.tables[table]:
        here = world.link(row["id"], "")
        target = here[here.index("](") + 2:-1]
        name = md.file_name(row["id"])

        def shown(kind: str, key: str, cell: str, form: str, w: md.Written | None) -> str:
            if form == "inline":
                return cell
            if form == "fields":
                return f"[(fields)]({target})"
            return link_cell(w, kind, key, name, target, PREVIEW_TABLE)

        cols, fields = cells(world, table, row, "")
        out = [here if key == "id" else shown("column", key, cell, form, w) for key, cell, form, w in cols]
        held = {key: (cell, form, w) for key, cell, form, w in field_cells(fields or {})}
        for key in extra:
            cell, form, w = held.get(key, ("", "inline", None))
            out.append(shown("field", key, cell, form, w))
        lines.append("| " + " | ".join(out) + " |")
    content = "\n".join(lines)
    if world.status[table] == "not-registered":
        content = "Not registered in this store.\n\n" + content
    return built("table", content)


def render(snapshot: md.Snapshot, rules: dict) -> dict[str, bytes]:
    world = World(snapshot, rules)
    files: dict[str, str] = {}
    for table in world.families:
        files[f"data/{table}.md"] = "\n\n".join([f"# {table}", family_table(world, table)])
        for row in world.tables[table]:
            name = md.file_name(row["id"])
            head, blocks = record(world, table, row, "../", f"{md.link_target(name)}.md")
            section = ["## Long texts"] if blocks else []
            parts = [f"# {name}"] + head + [links_block(world, row["id"])] + section + blocks
            files[f"data/{table}/{name}.md"] = "\n\n".join(parts)
    head, blocks = record(world, "packages", world.tables["packages"][0], "", "package.md")
    files["data/package.md"] = "\n\n".join(["# Package"] + head + (["## Long texts"] if blocks else []) + blocks)
    for path, title, table in (("data/registry.md", "# Registry", "entity_types"),
                               ("data/omissions.md", "# Omissions", "omissions")):
        heads, texts = [], []
        for row in world.tables[table]:  # the tables of each record first, then the texts of each record
            head, blocks = record(world, table, row, "", path.split("/")[-1], shared=True)
            heads += head
            texts += blocks
        files[path] = "\n\n".join([title] + heads + (["## Long texts"] if texts else []) + texts)
    lines = ["| from_id | to_id | relation |", "| --- | --- | --- |"]
    for e in world.tables["trace_edges"]:
        lines.append(f"| {world.link(e['from_id'], '')} | {world.link(e['to_id'], '')} | {encode(e['relation'], 'TEXT').text} |")
    files["data/trace-edges.md"] = "\n\n".join(["# Trace edges", "\n".join(lines)])
    return {path: (text + "\n").encode("utf-8") for path, text in sorted(files.items())}


def statistics(world: World) -> str:
    lines = ["| table | rows | registered |", "| --- | --- | --- |"]
    for table in world.families:
        yes = "yes" if world.status[table] == "registered" else "no"
        lines.append(f"| [{table}](data/{table}.md) | {len(world.tables[table])} | {yes} |")
    for label, path, table in (("registry", "registry", "entity_types"), ("omissions", "omissions", "omissions"),
                               ("trace-edges", "trace-edges", "trace_edges")):
        lines.append(f"| [{label}](data/{path}.md) | {len(world.tables[table])} |  |")
    return built("statistics", "\n".join(lines))


def start_here(world: World) -> str:
    lines = ["- The package: [package](data/package.md)"]
    entry = world.tables["packages"][0].get("entry_point")
    if entry and world.table_of.get(entry) == "prompts":
        lines.append(f"- The kickoff prompt: {world.link(entry, 'data/')}")
    handoffs = [r["id"] for r in world.tables.get("progress_entries", []) if r["event_type"] == "handoff"]
    if handoffs:
        lines.append(f"- The latest handoff: {world.link(md.in_id_order(handoffs)[-1], 'data/')}")
    return built("start-here", "\n".join(lines))
