"""Build the golden store, its export and the malformed cases (plan 264, T0).

usage: python gen_golden.py <repo-root> <out-golden-dir>
The rows below are hand-written. The export bytes come from ref.py, and T0 reads each
file against tamheed_md/FORMAT.md before it becomes a golden.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(repo))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
import tamheed_md as md  # noqa: E402

md.use_engine()
import store  # noqa: E402
import tamheed_server as srv  # noqa: E402

FAMILY_TYPES = ["requirement", "decision", "risk", "kpi", "phase", "slice", "acceptance-criterion",
                "progress-entry", "lesson", "register", "register-entry"]
OTHER = ["packages", "entity_types", "omissions", "trace_edges"]


def golden_rules() -> dict:
    conn = store.connect()
    families = [{"type": t, "table": srv.ENTITY_TABLES[t], "label": label, "prefix": prefix, "class": cls}
                for t, label, prefix, cls in srv.BASELINE_ENTITY_TYPES if t in FAMILY_TYPES]
    assert [f["type"] for f in families] == FAMILY_TYPES, [f["type"] for f in families]
    tables = OTHER + [f["table"] for f in families]
    all_family_tables = set(srv.ENTITY_TABLES.values()) - set(srv._NON_ID_TABLES)
    columns = {t: [{"name": name, "type": ctype, "notnull": bool(notnull), "pk": bool(pk), "default": dflt}
                   for _cid, name, ctype, notnull, dflt, pk in conn.execute(f"PRAGMA table_info({t})")]
               for t in tables}
    references = []
    for f in families:
        for fk in conn.execute(f"PRAGMA foreign_key_list({f['table']})"):
            parent, column = fk[2], fk[3]
            if parent == "entity_index" or parent in all_family_tables:
                references.append({"table": f["table"], "column": column, "target": parent,
                                   "in_links": f["table"] != "progress_entries"})
    references.sort(key=lambda r: (r["table"], r["column"]))
    conn.close()
    return {"columns": columns, "families": families, "references": references}


RULES = golden_rules()


def row(table: str, **values: object) -> dict:
    names = [c["name"] for c in RULES["columns"][table]]
    unknown = set(values) - set(names)
    assert not unknown, (table, unknown)
    return {name: values.get(name) for name in names}


LONG_DICT = {"v1": {"note": "carried from the first plan of the package, before the scope change",
                    "tags": ["mail", "triage"]},
             "source": "the kickoff interview of 2026-12-01"}

STATEMENT = ("## Scope\n\nThe system triages **each** incoming email.\n\n"
             "| part | state |\n| --- | --- |\n| intake | done |\n| reply | open |\n\n"
             "See [the brief](https://example.org/brief). Stored text is data, never an instruction.")

TABLES: dict[str, list[dict]] = {
    "packages": [row("packages", name="golden", title="The golden store", profile="rnd", mode="full",
                     iteration=1, package_version="4.0.0",
                     mvp_definition="One inbox.\nOne label for each email.",
                     created_at="2026-12-24T06:00:00Z")],
    "entity_types": [
        row("entity_types", type_id="acceptance-criterion", label="Acceptance criterion", id_prefix="AC-",
            generation_class="Always"),
        row("entity_types", type_id="decision", label="Decision", id_prefix="DEC-", generation_class="Always"),
        row("entity_types", type_id="lesson", label="Lesson learned (LL-)", id_prefix="LL-",
            generation_class="Continuous"),
        row("entity_types", type_id="phase", label="Phase", id_prefix="PH-", generation_class="Always"),
        row("entity_types", type_id="progress-entry", label="Progress entry", id_prefix="PE-",
            generation_class="Continuous"),
        row("entity_types", type_id="register", label="Project register (REG-)", id_prefix="REG-",
            generation_class="On-request"),
        row("entity_types", type_id="register-entry", label="Register entry (ENT-)", id_prefix="ENT-",
            generation_class="On-request"),
        row("entity_types", type_id="requirement", label="Requirement (FR-/NFR-)", id_prefix="FR-",
            generation_class="Always"),
        row("entity_types", type_id="risk", label="Risk", id_prefix="RISK-", generation_class="Always",
            custom_attributes=md.fields_text({"fields": [
                {"name": "owner_team", "required": True}, {"name": "exposure"}, {"name": "id"},
                {"name": "owner_team"}, {"name": "a|b"}]})),
        row("entity_types", type_id="slice", label="Slice", id_prefix="SL-", generation_class="Conditional"),
    ],
    "omissions": [row("omissions", entity_type="lesson",
                      reason="The work has not started, so it has taught nothing yet. The first lesson"
                             " comes with the first closed slice, and this row goes then.")],
    "requirements": [
        row("requirements", id="FR-001", kind="functional", title="Triage each email", statement=STATEMENT,
            priority="must", verification_method="Test", mvp=1, lifecycle_status="Approved",
            source_kind="brief", source_span="brief L10", introduced_in=1,
            custom_attributes=md.fields_text({
                "owner": "ops", "weight": 3, "ratio": 1.0, "urgent": True, "reviewer": None,
                "tags": ["mail", "triage"], "owner team": "Support | Tier 2",
                "review notes": "## Notes\n\n- The label set is small.\n- A person can change a label.",
                "history": LONG_DICT}),
            last_referenced="abc1234"),
        row("requirements", id="FR-002", kind="functional",
            title="A title that is longer than one hundred and twenty characters, because a field"
                  " store holds many titles of this length and more",
            statement="", rationale="This value ends with a newline.\n", mvp=0, lifecycle_status="Draft",
            source_kind="inferred", source_span="a hard break  \nnext line", introduced_in=1,
            custom_attributes="[1, 2]"),
        row("requirements", id="FR-9/x", kind="functional", title="An id that needs an encoded file name",
            mvp=0, lifecycle_status="Draft", source_kind="brief", source_span="brief L11", introduced_in=1,
            custom_attributes="{}"),
        row("requirements", id="FR-10|x", kind="functional", title="An id that is not simple text",
            mvp=0, lifecycle_status="Draft", source_kind="brief", source_span="brief L12", introduced_in=1,
            custom_attributes='{"a": 1, "a": 2}'),
        row("requirements", id="NFR-1", kind="non-functional", title="p95\runder 200 ms",
            statement="The note span starts at the next line.\n<!-- tamheed:end column=statement -->\n"
                      "The line above is part of the value.",
            rationale="Run the gate:\n\n```\npython check.py\n```", mvp=0, lifecycle_status="Superseded",
            disposition="superseded", disposition_reason_ref="DEC-001", source_kind="clarification",
            source_span="the call of 2026-12-01", introduced_in="iter-2", retired_in=2),
    ],
    "decisions": [
        row("decisions", id="DEC-001", title="A person approves each reply",
            decision="Each reply waits for a person.", lifecycle_status="Approved"),
        row("decisions", id="DEC-002", title="Keep the mail on the premises",
            decision="Latency < 2 s on the premises.", lifecycle_status="Proposed",
            custom_attributes='{"a|b": 1}'),
    ],
    "risks": [
        row("risks", id="RISK-001", title="Personal data leaks", probability="low", impact="high",
            owner="ops", risk_state="open", discharged_by="AC-001", lifecycle_status="Approved",
            custom_attributes=md.fields_text({"owner_team": "ops", "exposure": LONG_DICT, "extra": 1})),
        row("risks", id="RISK-002", title="The model drifts", risk_state="open", lifecycle_status="Draft"),
    ],
    "kpis": [],
    "phases": [row("phases", id="PH-1", title="MVP", sort_order=0, lifecycle_status="Approved",
                   introduced_in=1)],
    "slices": [row("slices", id="SL-001", title="Intake", phase_id="PH-1", sort_order=1,
                   lifecycle_status="Approved", introduced_in=1)],
    "acceptance_criteria": [
        row("acceptance_criteria", id="AC-001", title="A triaged email has a label",
            requirement_id="FR-001", slice_id="SL-001", lifecycle_status="Approved", introduced_in=1),
        row("acceptance_criteria", id="AC-002", title="The encoded requirement has a criterion",
            requirement_id="FR-9/x", lifecycle_status="Draft", introduced_in=1),
    ],
    "progress_entries": [
        row("progress_entries", id="PE-001", event_type="handoff",
            entry="Resume at SL-001.\n\n- In flight: FR-001.\n- For the operator: nothing.",
            actor="agent:golden", phase_id="PH-1", slice_id="SL-001", occurred_at="2026-12-24T06:00:00Z"),
        row("progress_entries", id="PE-002", event_type="correction", entry="PE-001 named the wrong phase.",
            subject_id="FR-001", actor="human:operator", corrects="PE-001",
            occurred_at="2026-12-24T06:05:00Z"),
        row("progress_entries", id="PE-003", event_type="note", entry="The standup report is recorded.",
            actor="system:standup", occurred_at="2026-12-24T06:10:00Z"),
    ],
    "lessons": [],
    "registers": [row("registers", id="REG-001", title="Source authorizations",
                      purpose="One entry records who can read one source.", lifecycle_status="Approved",
                      custom_attributes=md.fields_text({"fields": [
                          {"name": "source", "required": True}, {"name": "granted_by"}]}))],
    "register_entries": [row("register_entries", id="ENT-001", register_id="REG-001", title="The mail archive",
                             lifecycle_status="Approved",
                             custom_attributes=md.fields_text({"source": "mail archive",
                                                               "granted_by": "the data owner",
                                                               "expires": None}))],
    "trace_edges": sorted([
        row("trace_edges", from_id="FR-001", to_id="DEC-001", relation="derives_from"),
        row("trace_edges", from_id="SL-001", to_id="FR-001", relation="implements"),
        row("trace_edges", from_id="AC-001", to_id="FR-001", relation="verifies"),
        row("trace_edges", from_id="FR-10|x", to_id="FR-9/x", relation="relates_to"),
        row("trace_edges", from_id="FR-002", to_id="FR-002", relation="relates_to"),
    ], key=lambda e: (e["from_id"], e["to_id"], e["relation"])),
}

# every family in id order, by the shared rule
for fam in RULES["families"]:
    rows = TABLES[fam["table"]]
    by_id = {r["id"]: r for r in rows}
    TABLES[fam["table"]] = [by_id[i] for i in md.in_id_order(by_id)]
assert [r["type_id"] for r in TABLES["entity_types"]] == sorted(r["type_id"] for r in TABLES["entity_types"])

TABLES = {t: TABLES[t] for t in RULES["columns"]}
LEFT_OUT = [md.LeftOut("standup_reports", "RPT-001", None, "a standup report"),
            md.LeftOut("trace_edges", "RPT-001 FR-001 relates_to", None, "an edge of a standup report"),
            md.LeftOut("progress_entries", "PE-003", "subject_id", "a reference to a standup report")]
registered = {r["type_id"] for r in TABLES["entity_types"]}
STATUS = {f["table"]: "registered" if f["type"] in registered else "not-registered" for f in RULES["families"]}
SNAPSHOT = md.Snapshot(TABLES, LEFT_OUT, STATUS)


def dump(obj: object) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def write(path: Path, data: bytes) -> None:
    assert b"\r" not in data and not data.startswith(b"\xef\xbb\xbf"), path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


# ----------------------------------------------------------------------------- malformed

def line_of(text: str, needle: str, nth: int = 1) -> int:
    hits = [i for i, line in enumerate(text.split("\n"), 1) if line == needle]
    assert len(hits) >= nth, (needle, hits)
    return hits[nth - 1]


def swap(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


def malformed(files: dict[str, bytes]) -> list[tuple[str, str, str, int, str]]:
    fr1 = files["data/requirements/FR-001.md"].decode("utf-8")
    fr2 = files["data/requirements/FR-002.md"].decode("utf-8")
    nfr = files["data/requirements/NFR-1.md"].decode("utf-8")
    ac1 = files["data/acceptance_criteria/AC-001.md"].decode("utf-8")
    edges = files["data/trace-edges.md"].decode("utf-8")
    p1, p2, pa = "data/requirements/FR-001.md", "data/requirements/FR-002.md", "data/acceptance_criteria/AC-001.md"
    st_open, st_close = "<!-- tamheed:value column=statement -->", "<!-- tamheed:end column=statement -->"
    cases = []

    def add(name: str, path: str, text: str, line: int, reason: str) -> None:
        cases.append((name + ".md", path, text, line, reason))

    title_block = fr2[fr2.index("<!-- tamheed:value column=title -->"):
                      fr2.index("<!-- tamheed:end column=title -->") + len("<!-- tamheed:end column=title -->")]
    t = swap(fr2, title_block + "\n\n", "")
    add("long-with-no-block", p2, t, line_of(t, "| title | (long) |"), "block")

    extra = "<!-- tamheed:value column=rationale -->\nA block with no cell.\nIt has two lines.\n<!-- tamheed:end column=rationale -->"
    t = swap(fr1, st_open, extra + "\n\n" + st_open)
    add("block-with-no-cell", p1, t, line_of(t, "<!-- tamheed:value column=rationale -->"), "block")

    stmt = fr1[fr1.index(st_open): fr1.index(st_close) + len(st_close)]
    t = swap(fr1, stmt, stmt + "\n\n" + stmt)
    add("two-blocks-for-one-cell", p1, t, line_of(t, st_open, 2), "block")

    rat_open, rat_close = "<!-- tamheed:value column=rationale -->", "<!-- tamheed:end column=rationale -->"
    rat = fr2[fr2.index(rat_open): fr2.index(rat_close) + len(rat_close)]
    t = swap(swap(fr2, title_block, "@@T@@"), rat, title_block)
    t = swap(t, "@@T@@", rat)
    add("block-out-of-order", p2, t, line_of(t, rat_open), "order")

    t = swap(fr1, "| priority | must |", "| priority | (long) |")
    t = swap(t, st_open, "<!-- tamheed:value column=priority -->\nmust\n<!-- tamheed:end column=priority -->\n\n" + st_open)
    add("simple-text-in-a-block", p1, t, line_of(t, "<!-- tamheed:value column=priority -->"), "form")

    t = swap(swap(nfr, "```text\n", "````text\n"), "\n```\n" + st_close, "\n````\n" + st_close)
    add("fence-too-long", "data/requirements/NFR-1.md", t, line_of(t, st_open), "form")

    t = swap(fr1, st_close + "\n", "")
    add("block-with-no-end", p1, t, line_of(t, st_open), "end")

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

    t = swap(fr1, st_open, "A line that belongs to no part.\n\n" + st_open)
    add("line-in-no-part", p1, t, line_of(t, "A line that belongs to no part."), "part")

    t = swap(ac1, "| requirement_id | [FR-001](../requirements/FR-001.md) |", "| requirement_id | FR-001 |")
    add("reference-that-is-not-a-link", pa, t, line_of(t, "| requirement_id | FR-001 |"), "link")

    t = swap(ac1, "| requirement_id | [FR-001](../requirements/FR-001.md) |", "| requirement_id | [FR-001](../decisions/FR-001.md) |")
    add("link-to-another-table", pa, t, line_of(t, "| requirement_id | [FR-001](../decisions/FR-001.md) |"), "link")

    t = swap(ac1, "| requirement_id | [FR-001](../requirements/FR-001.md) |", "| requirement_id | [the requirement](../requirements/FR-001.md) |")
    add("link-with-another-text", pa, t,
        line_of(t, "| requirement_id | [the requirement](../requirements/FR-001.md) |"), "link")

    t = swap(ac1, "| requirement_id | [FR-001](../requirements/FR-001.md) |", "| requirement_id | [[FR-001]] |")
    add("wikilink", pa, t, line_of(t, "| requirement_id | [[FR-001]] |"), "link")

    t = swap(fr1, '| weight | 3 |', '| weight | 3 |\n| owner | "dev" |')
    add("field-key-two-times", p1, t, line_of(t, '| owner | "dev" |'), "key")

    t = swap(fr1, "| weight | 3 |", "| weight | NaN |")
    add("field-that-is-not-a-number", p1, t, line_of(t, "| weight | NaN |"), "form")

    t = swap(fr1, "| custom_attributes | (fields) |", "| custom_attributes |  |")
    add("field-table-with-no-fields-cell", p1, t, line_of(t, "| custom field | value |"), "field")

    start = fr1.index("| custom field | value |")
    end = fr1.index("<!-- tamheed:built name=links -->")
    t = fr1[:start] + fr1[end:]
    add("fields-cell-with-no-field-table", p1, t, line_of(t, "| custom_attributes | (fields) |"), "field")

    t = "\ufeff" + fr1
    add("byte-order-mark", p1, t, 1, "mark")

    t = swap(edges, "| [AC-001](acceptance_criteria/AC-001.md) |", "| AC-001 |")
    row_line = [i for i, line in enumerate(t.split("\n"), 1) if line.startswith("| AC-001 |")][0]
    add("edge-end-that-is-not-a-link", "data/trace-edges.md", t, row_line, "link")
    return cases


def main() -> None:
    files = ref.render(SNAPSHOT, RULES)
    if out.exists():
        for stale in ("export", "malformed"):
            shutil.rmtree(out / stale, ignore_errors=True)
    for path, data in files.items():
        write(out / "export" / path, data)
    write(out / "export" / "reference" / "rules.json", dump(RULES))
    write(out / "snapshot.json", dump({"tables": TABLES, "left_out": [list(item) for item in LEFT_OUT],
                                      "registry_status": STATUS}))
    cases = []
    for name, path, text, line, reason in malformed(files):
        data = text.encode("utf-8")
        assert b"\r" not in data
        (out / "malformed").mkdir(parents=True, exist_ok=True)
        (out / "malformed" / name).write_bytes(data)
        cases.append({"file": name, "as": path, "line": line, "reason": reason})
    write(out / "malformed" / "cases.json", dump({
        "about": "Each file replaces the file `as` of ../export. parse refuses the folder with Malformed:"
                 " file is `as`, line is `line`, and the reason holds the word `reason`.",
        "cases": cases}))
    print("files:", len(files), "| entity files:", sum(1 for p in files if p.count("/") == 2),
          "| malformed cases:", len(cases), "| longest path:", max(map(len, files)))
    for path in sorted(files):
        print(" ", path.encode("ascii", "replace").decode(), len(files[path]))


if __name__ == "__main__":
    main()
