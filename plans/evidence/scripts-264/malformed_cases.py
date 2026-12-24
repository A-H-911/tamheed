"""The malformed golden cases of plan 264 (T0), for the format after the operator's four rulings.

gen_golden.py imports `malformed` from this file. Each case is one changed copy of a golden
file, the line where `parse` refuses it, and a word that the reason holds.
"""
from __future__ import annotations

import tamheed_md as md


def line_of(text: str, needle: str, nth: int = 1) -> int:
    hits = [i for i, line in enumerate(text.split("\n"), 1) if line == needle]
    assert len(hits) >= nth, (needle, hits)
    return hits[nth - 1]


def swap(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


def whole(text: str, kind: str, name: str) -> str:
    """Give one value block of a file: its label line, its markers and its lines."""
    marker = name if kind == "column" else md.file_name(name)
    first = text.index(f"**{kind}: {name}**\n\n<!-- tamheed:value {kind}={marker} -->")
    last = f"<!-- tamheed:end {kind}={marker} -->"
    return text[first: text.index(last, first) + len(last)]


def malformed(files: dict[str, bytes]) -> list[tuple[str, str, str, int, str]]:
    fr1 = files["data/requirements/FR-001.md"].decode("utf-8")
    fr3 = files["data/requirements/FR-003.md"].decode("utf-8")
    ac2 = files["data/acceptance_criteria/AC-002.md"].decode("utf-8")
    fr2 = files["data/requirements/FR-002.md"].decode("utf-8")
    nfr = files["data/requirements/NFR-1.md"].decode("utf-8")
    ac1 = files["data/acceptance_criteria/AC-001.md"].decode("utf-8")
    edges = files["data/trace-edges.md"].decode("utf-8")
    p1, p2, pa = "data/requirements/FR-001.md", "data/requirements/FR-002.md", "data/acceptance_criteria/AC-001.md"
    st_open, st_close = "<!-- tamheed:value column=statement -->", "<!-- tamheed:end column=statement -->"
    statement = whole(fr1, "column", "statement")
    title, rationale = whole(fr2, "column", "title"), whole(fr2, "column", "rationale")
    built_open, built_close = "<!-- tamheed:built name=links -->", "<!-- tamheed:end-built name=links -->"
    links1 = fr1[fr1.index(built_open): fr1.index(built_close) + len(built_close)]
    cases: list[tuple[str, str, str, int, str]] = []

    def add(name: str, path: str, text: str, line: int, reason: str) -> None:
        cases.append((name + ".md", path, text, line, reason))

    t = swap(fr2, title + "\n\n", "")
    add("long-with-no-block", p2, t, line_of(t, "| title | (long) |"), "block")

    extra = ("**column: rationale**\n\n<!-- tamheed:value column=rationale -->\nA block with no cell.\n"
             "It has two lines.\n<!-- tamheed:end column=rationale -->")
    t = swap(fr1, statement, statement + "\n\n" + extra)
    add("block-with-no-cell", p1, t, line_of(t, "<!-- tamheed:value column=rationale -->"), "block")

    t = swap(fr1, statement, statement + "\n\n" + statement)
    add("two-blocks-for-one-cell", p1, t, line_of(t, st_open, 2), "block")

    t = swap(swap(fr2, title, "@@T@@"), rationale, title)
    t = swap(t, "@@T@@", rationale)
    add("block-out-of-order", p2, t, line_of(t, "<!-- tamheed:value column=rationale -->"), "order")

    t = swap(fr1, links1 + "\n\n" + statement, statement + "\n\n" + links1)
    add("links-block-after-a-value-block", p1, t, line_of(t, built_open), "order")

    t = swap(fr1, "| priority | must |", "| priority | (long) |")
    t = swap(t, statement, statement + "\n\n**column: priority**\n\n<!-- tamheed:value column=priority -->\nmust\n"
                           "<!-- tamheed:end column=priority -->")
    add("simple-text-in-a-block", p1, t, line_of(t, "<!-- tamheed:value column=priority -->"), "form")

    t = swap(swap(nfr, "```text\n", "````text\n"), "\n```\n" + st_close, "\n````\n" + st_close)
    add("fence-too-long", "data/requirements/NFR-1.md", t, line_of(t, st_open), "form")

    t = swap(fr1, st_close + "\n", "")
    add("block-with-no-end", p1, t, line_of(t, st_open), "end")

    t = swap(fr1, "**column: statement**\n\n", "")
    add("block-with-no-label", p1, t, line_of(t, st_open), "label")

    t = swap(fr1, "**column: statement**", "**column: rationale**")
    add("label-of-another-column", p1, t, line_of(t, st_open), "label")

    t = swap(fr1, "**field: review notes**", "**field: review%20notes**")
    add("label-with-the-encoded-key", p1, t, line_of(t, "<!-- tamheed:value field=review%20notes -->"), "label")

    t = swap(fr1, "| mvp | 1 |", "| mvp | 01 |")
    add("integer-with-a-zero-first", p1, t, line_of(t, "| mvp | 01 |"), "form")

    t = swap(fr1, "| priority | must |", "| priority | must |\n| colour | red |")
    add("unknown-column", p1, t, line_of(t, "| colour | red |"), "column")

    t = swap(fr1, "| rationale |  |\n", "")
    add("missing-column", p1, t, line_of(t, "| priority | must |"), "column")

    t = swap(fr1, "| id | FR-001 |", "| id | FR-003 |")
    add("id-is-not-the-file-name", p1, t, line_of(t, "| id | FR-003 |"), "name")

    t = swap(fr1, "<!-- tamheed:record table=requirements -->", "<!-- tamheed:record table=decisions -->")
    add("record-of-another-table", p1, t, line_of(t, "<!-- tamheed:record table=decisions -->"), "table")

    t = swap(fr1, "# FR-001\n", "# Triage each email\n")
    add("heading-is-not-the-name", p1, t, 1, "heading")

    t = swap(fr1, "**column: statement**", "A line that belongs to no part.\n\n**column: statement**")
    add("line-in-no-part", p1, t, line_of(t, "A line that belongs to no part."), "part")

    cell = "| requirement_id | [FR-001](../requirements/FR-001.md) |"
    t = swap(ac1, cell, "| requirement_id | FR-001 |")
    add("reference-that-is-not-a-link", pa, t, line_of(t, "| requirement_id | FR-001 |"), "link")

    t = swap(ac1, cell, "| requirement_id | [FR-001](../decisions/FR-001.md) |")
    add("link-to-another-table", pa, t, line_of(t, "| requirement_id | [FR-001](../decisions/FR-001.md) |"), "link")

    t = swap(ac1, cell, "| requirement_id | [the requirement](../requirements/FR-001.md) |")
    add("link-with-another-text", pa, t,
        line_of(t, "| requirement_id | [the requirement](../requirements/FR-001.md) |"), "link")

    t = swap(ac1, cell, "| requirement_id | [[FR-001]] |")
    add("wikilink", pa, t, line_of(t, "| requirement_id | [[FR-001]] |"), "link")

    t = swap(fr1, '| weight | 3 |', '| weight | 3 |\n| owner | "dev" |')
    add("field-key-two-times", p1, t, line_of(t, '| owner | "dev" |'), "key")

    t = swap(fr1, "| weight | 3 |", "| weight | NaN |")
    add("field-that-is-not-a-number", p1, t, line_of(t, "| weight | NaN |"), "form")

    t = swap(fr1, "| custom_attributes | (fields) |", "| custom_attributes |  |")
    add("field-table-with-no-fields-cell", p1, t, line_of(t, "| custom field | value |"), "field")

    start = fr1.index("| custom field | value |")
    t = fr1[:start] + fr1[fr1.index(built_open):]
    add("fields-cell-with-no-field-table", p1, t, line_of(t, "| custom_attributes | (fields) |"), "field")

    t = "\ufeff" + fr1
    add("byte-order-mark", p1, t, 1, "mark")

    # ---- cases that the golden audit asked for (plan 264, section 11.10)
    target = "| requirement_id | [FR-9/x](../requirements/FR-9%252Fx.md) |"
    t = swap(ac2, target, "| requirement_id | [FR-9/x](../requirements/FR-9%2Fx.md) |")
    add("link-target-with-the-file-name-as-it-is", "data/acceptance_criteria/AC-002.md", t,
        line_of(t, "| requirement_id | [FR-9/x](../requirements/FR-9%2Fx.md) |"), "link")

    t = swap(fr2, "| rationale | (long) |", "| rationale | (fenced) |")
    add("fenced-cell-with-a-block-that-is-no-fence", p2, t,
        line_of(t, "<!-- tamheed:value column=rationale -->"), "form")

    p3 = "data/requirements/FR-003.md"
    t = swap(fr3, whole(fr3, "column", "statement") + "\n\n", "")
    add("fenced-cell-with-no-block", p3, t, line_of(t, "| statement | (fenced) |"), "block")

    t = swap(fr3, "\n````\n" + st_close, "\n````\nA line after the closing fence.\n" + st_close)
    add("closing-fence-with-no-end-marker", p3, t, line_of(t, st_open), "end")

    t = swap(fr1, "| priority | must |\n| verification_method | Test |",
             "| verification_method | Test |\n| priority | must |")
    add("columns-in-another-order", p1, t, line_of(t, "| verification_method | Test |"), "column")

    notes, history = whole(fr1, "field", "review notes"), whole(fr1, "field", "history")
    t = swap(swap(fr1, notes, "@@N@@"), history, notes)
    t = swap(t, "@@N@@", history)
    add("field-blocks-in-another-order", p1, t, line_of(t, "<!-- tamheed:value field=history -->"), "order")

    t = swap(fr1, links1, links1 + "\n\n" + links1)
    add("two-links-blocks", p1, t, line_of(t, built_open, 2), "built")

    # ---- the operator's ruling of 13:44: a reference to a left-out row keeps its id, marked
    # `disposition_reason_ref` can name any family (its target is `entity_index`), so the
    # form itself is legal there, and each case has the one fault of its name.
    any_family = "| disposition_reason_ref |  |"
    for name, bad in (("left-out-reference-to-an-entity-of-the-folder", "FR-001 (left out)"),
                      ("left-out-reference-with-a-name-that-file-name-does-not-write", "RPT-1/x (left out)")):
        t = swap(ac1, any_family, f"| disposition_reason_ref | {bad} |")
        add(name, pa, t, line_of(t, f"| disposition_reason_ref | {bad} |"), "link")

    # `requirement_id` names a requirement only: the form is refused for the column alone.
    t = swap(ac1, cell, "| requirement_id | RPT-001 (left out) |")
    add("left-out-reference-in-a-column-with-one-family", pa, t,
        line_of(t, "| requirement_id | RPT-001 (left out) |"), "link")

    first_edge = [line for line in edges.split("\n") if line.startswith("| [AC-001]")][0]
    t = swap(edges, first_edge, first_edge + "\n" + first_edge)
    add("two-edges-with-one-key", "data/trace-edges.md", t, line_of(t, first_edge, 2), "key")

    t = swap(edges, "| [AC-001](acceptance_criteria/AC-001.md) |", "| AC-001 |")
    row_line = [i for i, line in enumerate(t.split("\n"), 1) if line.startswith("| AC-001 |")][0]
    add("edge-end-that-is-not-a-link", "data/trace-edges.md", t, row_line, "link")
    return cases
