"""Packages for the tamheed_md tests, each built through the engine's own tools (plan 264, T0).

    full(root)     every family of FULL_TABLES has one row at least; FR-002 is Draft; the store
                   also holds what the export leaves out (a standup report, an edge from it,
                   an edge to it, two references to it)
    sparse(root)   a store with rows in three families only
    behind(root)   a registry that lacks the three newest families (an older package)
    hostile(root)  ids and text that break a careless writer, all accepted by the engine
    trial(root)    one wrong edge to retire, one requirement that is one Met verdict short,
                   one slice ready to close

Each function takes a folder, builds `<root>/<name>` there, asserts its own promises through
the engine, closes the package and returns the package folder. The clock is frozen, so two
builds of one fixture give the same store. Nothing is written outside `root`.
"""
from __future__ import annotations

import contextlib
import json
import sys
from pathlib import Path
from typing import Callable, Iterator

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

import tamheed_md as md  # noqa: E402

md.use_engine()
import tamheed_server as srv  # noqa: E402

CLOCK = "2026-12-24T06:00:00Z"
# The three families that the engine learned last (migrations 010 and 011).
NEWEST = ("register", "register-entry", "standup-report")
# The tables that `full` fills: each family that the engine had when plan 264 was written.
# The list is typed here on purpose. A later release that adds a family must not fail this
# fixture (the operator's ruling: no tracking). The new family then has no row in `full`.
FULL_TABLES = (
    "acceptance_criteria", "adrs", "assumptions", "audit_verdicts", "constraints", "conventions",
    "decisions", "defects", "deferred_work", "dependencies", "diagrams", "document_sections",
    "execution_gates", "execution_plans", "experiments", "feedback", "glossary_terms", "hypotheses",
    "invariants", "kpis", "lessons", "milestones", "narrative_documents", "open_questions", "phases",
    "pocs", "progress_entries", "prompts", "register_entries", "registers", "requirements", "risks",
    "scope_changes", "skills", "slices", "stakeholders", "standup_reports", "tests", "waivers",
    "wbs_items",
)
# The engine's tools accept these ids. Each one breaks a writer that trusts an id.
HOSTILE_IDS = ("FR-9/x", "FR-10|x", "FR-11 a%", "FR-12.", "FR-13\nx", "FR-14[y](z)", "FR-15\\..\\x")


def _must(out: dict) -> dict:
    """Stop the build when a tool refuses, and say why."""
    if not out.get("ok"):
        failed = [(item.get("id"), item.get("error")) for item in out.get("items", [])
                  if not item.get("ok") and item.get("error")]
        raise AssertionError(ascii(failed[:3] or out.get("error") or out)[:900])
    return out


@contextlib.contextmanager
def _package(root: Path, name: str, title: str, profile: str = "rnd") -> Iterator[Path]:
    """Create and open `<root>/<name>` with the clock frozen. Close it and restore the engine."""
    saved = (srv.PACKAGE_ROOT, srv._now)
    assert srv._CURRENT is None, "another package is open"
    srv.PACKAGE_ROOT, srv._now = Path(root), (lambda: CLOCK)
    try:
        _must(srv.package_create(name, title, profile))
        yield Path(root) / name
    finally:
        if srv._CURRENT is not None:
            srv.package_close()
        srv.PACKAGE_ROOT, srv._now = saved


def _count(table: str, where: str = "1 = 1") -> int:
    return srv._CURRENT.conn.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}").fetchone()[0]


def _req(entity_id: str, **more: object) -> dict:
    kind = "non-functional" if entity_id.startswith("NFR-") else "functional"
    return {"type": "requirement", "id": entity_id, "kind": kind, "title": f"Requirement {entity_id}",
            "source_kind": "brief", "source_span": "brief L1", **more}


def _edge(from_id: str, to_id: str, relation: str) -> dict:
    return {"type": "trace-edge", "from_id": from_id, "to_id": to_id, "relation": relation}


# --------------------------------------------------------------------------- full

_FULL_ROWS = [
    _req("FR-001", title="Triage each email", mvp=1, lifecycle_status="Approved",
         statement="## Scope\n\nThe system triages **each** incoming email.\n\n"
                   "| part | state |\n| --- | --- |\n| intake | done |\n\nSee [the brief](https://example.org/brief).",
         custom_attributes='{"owner":"ops","weight":3}'),
    _req("FR-002", title="Draft a reply", statement="The system drafts one reply for each email."),
    _req("NFR-001", title="Answer in two seconds", lifecycle_status="Approved"),
    {"type": "constraint", "id": "CON-001", "title": "The mail stays on the premises"},
    {"type": "invariant", "id": "INV-001", "title": "No reply leaves with no approval"},
    {"type": "assumption", "id": "ASM-001", "title": "Fewer than 1000 emails each day"},
    {"type": "dependency", "id": "DEP-001", "title": "The mail server gives IMAP access"},
    {"type": "open-question", "id": "OQ-001", "title": "Which languages does the inbox hold?"},
    {"type": "decision", "id": "DEC-001", "title": "A person approves each reply",
     "decision": "Each reply waits for a person.", "lifecycle_status": "Approved"},
    {"type": "adr", "id": "ADR-0001", "title": "Run the model on the premises",
     "context": "The mail holds personal data.", "decision": "The model runs on our own hardware."},
    {"type": "risk", "id": "RISK-001", "title": "Personal data leaks", "probability": "low",
     "impact": "high", "custom_attributes": {"owner_team": "ops", "review": {"by": "sec", "round": 2}}},
    {"type": "hypothesis", "id": "HYP-001", "title": "A small model labels mail well enough"},
    {"type": "experiment", "id": "EXP-001", "title": "Label 500 emails with the small model"},
    {"type": "poc", "id": "POC-001", "title": "IMAP intake on the test server"},
    {"type": "test", "id": "TEST-001", "title": "Triage, end to end"},
    {"type": "kpi", "id": "KPI-001", "title": "Share of emails with the right label"},
    {"type": "stakeholder", "id": "STK-001", "title": "The support lead"},
    {"type": "phase", "id": "PH-1", "title": "MVP", "lifecycle_status": "Approved"},
    {"type": "milestone", "id": "MS-001", "title": "First labelled inbox", "phase_id": "PH-1"},
    {"type": "slice", "id": "SL-001", "title": "Intake", "phase_id": "PH-1", "lifecycle_status": "Approved"},
    {"type": "wbs-item", "id": "WBS-001", "title": "Read the inbox", "phase_id": "PH-1", "slice_id": "SL-001"},
    {"type": "acceptance-criterion", "id": "AC-001", "title": "A triaged email has a label",
     "requirement_id": "FR-001", "slice_id": "SL-001", "lifecycle_status": "Approved"},
    {"type": "defect", "id": "DEF-001", "title": "The label is empty for a long subject",
     "severity": "medium", "found_in": "SL-001"},
    {"type": "deferred-work", "id": "DW-001", "title": "Triage attachments", "severity": "low"},
    {"type": "execution-gate", "id": "GATE-001", "gate_kind": "done",
     "definition": "Each criterion of the slice has a Met verdict."},
    {"type": "execution-plan", "id": "EP-001", "slice_id": "SL-001",
     "plan": "1. Read the inbox.\n2. Label each email.\n3. Show the labels."},
    {"type": "convention", "id": "CONV-001", "statement": "Each commit names its work item."},
    {"type": "scope-change", "id": "SC-001", "decision_ref": "DEC-001",
     "description": "The reply draft moves to the second phase.", "iteration": 1},
    {"type": "narrative-document", "id": "DOC-001", "doc_kind": "charter", "title": "Charter"},
    {"type": "document-section", "id": "SEC-001", "document_id": "DOC-001", "heading": "Problem",
     "body": "The support inbox holds more mail than the team can read."},
    {"type": "diagram", "id": "DIA-001", "kind": "context", "title": "Context",
     "body": "```mermaid\nflowchart LR\n  inbox --> triage --> person\n```"},
    {"type": "prompt", "id": "PRT-001", "kind": "kickoff", "title": "Kickoff",
     "body": "Open the package and read the latest handoff.", "lifecycle_status": "Approved"},
    {"type": "glossary-term", "id": "GT-001", "term": "triage", "definition": "To give each email one label."},
    {"type": "lesson", "id": "LL-001", "title": "Read the id before the title",
     "statement": "An id is exact and a title is not.", "kind": "improve"},
    {"type": "feedback", "id": "FB-001", "kind": "question", "title": "Can a label have two words?"},
    {"type": "register", "id": "REG-001", "title": "Source authorizations",
     "purpose": "One entry records who can read one source.",
     "custom_attributes": {"fields": [{"name": "source", "required": True}, {"name": "granted_by"}]}},
    {"type": "register-entry", "id": "ENT-001", "register_id": "REG-001", "title": "The mail archive",
     "custom_attributes": {"source": "mail archive", "granted_by": "the data owner"}},
    _edge("FR-001", "DEC-001", "derives_from"),
    _edge("SL-001", "FR-001", "implements"),
    _edge("TEST-001", "FR-001", "tests"),
    _edge("LL-001", "DEF-001", "learned_from"),
    _edge("SC-001", "FR-002", "scope_modifies"),
    {"type": "omission", "entity_type": "standup-report", "reason": "The team holds no standup."},
    {"type": "package", "entry_point": "PRT-001", "mvp_definition": "One inbox.\nOne label for each email."},
]


def full(root: Path) -> Path:
    with _package(root, "full", "The full fixture") as package:
        _must(srv.entity_upsert([{"type": "entity-type", "type_id": "risk", "operator_confirm": True,
                                  "custom_attributes": {"fields": [{"name": "owner_team"}]}}]))
        _must(srv.entity_upsert(_FULL_ROWS))
        _must(srv.entity_upsert([
            {"type": "waiver", "id": "WVR-001", "rule": "defects-closed", "applies_to": "DEF-001",
             "justification": "The defect is cosmetic.", "approver": "human:operator",
             "operator_confirm": True},
            {"type": "skill", "id": "SKL-001", "name": "read-the-id", "title": "Read the id first",
             "operator_confirm": True}]))
        _must(srv.audit_record([{"ac_id": "AC-001", "verdict": "Pending", "evidence": "The run is planned."}]))
        _must(srv.progress_update([
            {"entry": "The intake slice started.", "event_type": "work-done", "subject_id": "SL-001",
             "phase_id": "PH-1", "slice_id": "SL-001"},
            {"entry": "Resume at SL-001.\n\n- In flight: FR-001.\n- For the operator: nothing.",
             "event_type": "handoff"}]))
        # What the export leaves out: a standup report, an edge of it, two references to it.
        _must(srv.standup_report(utc_offset="+03:00"))
        # One edge starts at the report and one ends at it: the export leaves both out.
        _must(srv.entity_upsert([_edge("RPT-001", "FR-001", "relates_to"),
                                 _edge("FR-002", "RPT-001", "relates_to"),
                                 {"type": "defect", "id": "DEF-002", "title": "The report shows no slice",
                                  "severity": "low", "found_in": "RPT-001"}]))
        _must(srv.progress_update([{"entry": "The standup draft is ready.", "subject_id": "RPT-001"}]))
        empty = [table for table in FULL_TABLES if _count(table) == 0]
        assert not empty, f"full(): a family with no row: {empty}"
        assert _count("requirements", "id = 'FR-002' AND lifecycle_status = 'Draft'") == 1
        assert _count("standup_reports") == 1 and _count("trace_edges", "from_id = 'RPT-001'") == 1
        assert _count("trace_edges", "to_id = 'RPT-001'") == 1
        assert _count("defects", "found_in = 'RPT-001'") == 1
        assert _count("progress_entries", "subject_id = 'RPT-001'") == 1
        assert _count("omissions") == 1 and _count("trace_edges") == 7
    return package


# --------------------------------------------------------------------------- sparse and behind

def sparse(root: Path) -> Path:
    with _package(root, "sparse", "The sparse fixture") as package:
        _must(srv.entity_upsert([
            _req("FR-001"),
            {"type": "decision", "id": "DEC-001", "title": "One decision", "lifecycle_status": "Proposed"},
            _edge("FR-001", "DEC-001", "derives_from")]))
        _must(srv.progress_update([{"entry": "The package is new."}]))
        used = [t for t in sorted(set(srv.ENTITY_TABLES.values())) if _count(t)]
        assert used == ["decisions", "progress_entries", "requirements", "trace_edges"], used
    return package


def behind(root: Path) -> Path:
    """Build a small package, then remove the newest families from its registry file.

    A package that an older release wrote looks like this. The engine opens it. The step
    that edits the file is the one step with no tool: no tool makes an old registry.
    """
    with _package(root, "behind", "The behind fixture") as package:
        _must(srv.entity_upsert([_req("FR-001"), {"type": "risk", "id": "RISK-001", "title": "One risk"}]))
    registry = package / "data" / "entity_types.jsonl"
    rows = [json.loads(line) for line in registry.read_text(encoding="utf-8").split("\n") if line]
    kept = [r for r in rows if r["type_id"] not in NEWEST]
    assert len(kept) == len(rows) - len(NEWEST)
    registry.write_bytes("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n"
                                 for r in kept).encode("utf-8"))
    saved = srv.PACKAGE_ROOT
    srv.PACKAGE_ROOT = Path(root)
    try:
        _must(srv.package_open("behind"))
        assert _count("entity_types", "type_id IN ('register', 'register-entry', 'standup-report')") == 0
        assert _count("requirements") == 1
    finally:
        if srv._CURRENT is not None:
            srv.package_close()
        srv.PACKAGE_ROOT = saved
    return package


# --------------------------------------------------------------------------- hostile

_HOSTILE_TEXT = {
    "FR-020": {"title": "a\rb"},
    "FR-021": {"title": "a\x00b"},
    "FR-022": {"title": "x <!-- tamheed:end column=title -->"},
    "FR-023": {"statement": "```\nno closing fence"},
    "FR-024": {"statement": "before\n<!-- tamheed:end column=statement -->\nafter"},
    "FR-025": {"introduced_in": "SL-033"},
    "FR-026": {"statement": ""},
    "FR-027": {"statement": "a\n", "rationale": "\n", "priority": " a ", "title": "a hard break  \nnext"},
    "FR-028": {"custom_attributes": '{"b":1,"a":true,"f":1.0,"n":null}'},
    "FR-029": {"custom_attributes": {"k": [1, 1.0, None], "\u0627\u0633\u0645": "\u0646\u0635", "two words": "a|b"}},
    "FR-030": {"custom_attributes": "[1, 2]"},
    "FR-031": {"custom_attributes": "not json"},
    "FR-032": {"custom_attributes": '{"a":1,"a":2}'},
    "FR-033": {"custom_attributes": {"a|b": 1}},
    "FR-034": {"custom_attributes": '{"ar":"\\u0646\\u0635","sur":"\\ud800"}'},
    "FR-035": {"title": "\u0646\u0635 " * 100},
    "FR-036": {"title": "(long)", "statement": '""', "rationale": "(fields)"},
    "FR-037": {"title": "a\u2028b", "statement": "a\u0085b", "rationale": "a\tb\x7f"},
    "FR-038": {"title": "a|b `c` <d> [e](f) \\g", "statement": "<!-- tamheed:built name=links -->"},
    "FR-039": {"custom_attributes": {"long": "x" * 300, "lines": "a\nb", "ctl": "a\rb", "deep": [[[[1]]]],
                                     "big": 10 ** 30, "mark": "a\n<!-- tamheed:x", "k" * 120: 1}},
    "FR-040": {"custom_attributes": '{"' + "k" * 121 + '":1}'},
    # 30 levels: the engine refuses a value that nests deeper than 32
    "FR-041": {"custom_attributes": '{"a":' + "[" * 30 + "]" * 30 + "}"},
    "FR-042": {"statement": "<script>alert(1)</script>\n\n![[embed]]\n\n%%hidden%%\n\n$$x^2$$"},
    # format 2: keys and texts that try the link of a cell and the heading of a block
    "FR-043": {"custom_attributes": {
        "statement": "A field with the name of a column.\nIt has two lines.",
        "Owner": "The first of two keys that differ only in letter case.\nIt has two lines.",
        "owner": "The second of two keys that differ only in letter case.\nIt has two lines.",
        "found_by": "A key with an underscore.\nIt has two lines.",
        "found-by": "A key with a hyphen.\nIt has two lines.",
        "**priority**": "A key that a viewer reads as bold text.\nIt has two lines.",
        "a#b ^1 50% %% $$": "A key with characters that a link cannot hold.\nIt has two lines."}},
    "FR-044": {"statement": "Cost is $$5 or more, and %%a note\n\n<pre>\nThis tag never closes.\n\n"
                            "### rationale of FR-044\n\nA heading that a later block has too.",
               "rationale": "## A heading at the start\n\n| a | b |\n| --- | --- |\n\n" + "A long line. " * 20},
}


def hostile(root: Path) -> Path:
    with _package(root, "hostile", "The hostile fixture") as package:
        _must(srv.entity_upsert([_req(entity_id) for entity_id in HOSTILE_IDS]))
        _must(srv.entity_upsert([_req(entity_id, **more) for entity_id, more in _HOSTILE_TEXT.items()]))
        _must(srv.entity_upsert([
            {"type": "acceptance-criterion", "id": "AC-001", "title": "A criterion of a hostile id",
             "requirement_id": "FR-9/x"},
            _edge("FR-10|x", "FR-9/x", "relates_to"),
            _edge("FR-13\nx", "FR-13\nx", "relates_to"),
            {"type": "omission", "entity_type": "risk", "reason": "a|b\n<!-- tamheed:x\r"}]))
        _must(srv.progress_update([{"entry": "a\r\nb", "subject_id": "FR-12."}]))
        conn = srv._CURRENT.conn
        stored = {row[0] for row in conn.execute("SELECT id FROM requirements")}
        assert stored == set(HOSTILE_IDS) | set(_HOSTILE_TEXT), stored ^ (set(HOSTILE_IDS) | set(_HOSTILE_TEXT))
        assert conn.execute("SELECT typeof(introduced_in) FROM requirements WHERE id = 'FR-025'").fetchone()[0] == "text"
        assert conn.execute("SELECT title FROM requirements WHERE id = 'FR-021'").fetchone()[0] == "a\x00b"
        assert conn.execute("SELECT custom_attributes FROM requirements WHERE id = 'FR-032'").fetchone()[0] == '{"a":1,"a":2}'
        odd = conn.execute("SELECT COUNT(*) FROM requirements WHERE typeof(introduced_in) = 'real'"
                           " OR typeof(retired_in) = 'real' OR typeof(mvp) = 'real'").fetchone()[0]
        assert odd == 0, "hostile() holds no float: the export refuses a store with one"
    return package


# --------------------------------------------------------------------------- trial

def trial(root: Path) -> Path:
    """The store of the trial jobs J4, J5 and J6 (plan 264, T15).

    J4: the edge TEST-002 `tests` FR-001 is wrong. TEST-002 tests FR-002.
    J5: FR-002 is Approved. AC-002 is Met and AC-003 has no verdict, so one Met verdict on
        AC-003 advances FR-002 to Implemented.
    J6: the slice SL-001 is ready to close. The engine's readiness check for it says ready.
    """
    with _package(root, "trial", "The trial fixture") as package:
        _must(srv.entity_upsert([
            _req("FR-001", title="Triage each email", mvp=1, lifecycle_status="Approved"),
            _req("FR-002", title="Draft a reply", lifecycle_status="Approved"),
            {"type": "decision", "id": "DEC-001", "title": "A person approves each reply",
             "lifecycle_status": "Approved"},
            {"type": "phase", "id": "PH-1", "title": "MVP", "lifecycle_status": "Approved"},
            {"type": "slice", "id": "SL-001", "title": "Intake", "phase_id": "PH-1", "lifecycle_status": "Approved"},
            {"type": "slice", "id": "SL-002", "title": "Reply", "phase_id": "PH-1", "lifecycle_status": "Approved"},
            {"type": "wbs-item", "id": "WBS-001", "title": "Read the inbox", "phase_id": "PH-1",
             "slice_id": "SL-001", "lifecycle_status": "Approved"},
            {"type": "test", "id": "TEST-001", "title": "Triage, end to end"},
            {"type": "test", "id": "TEST-002", "title": "Reply draft, end to end"},
            {"type": "acceptance-criterion", "id": "AC-001", "title": "A triaged email has a label",
             "requirement_id": "FR-001", "slice_id": "SL-001", "lifecycle_status": "Approved"},
            {"type": "acceptance-criterion", "id": "AC-002", "title": "A reply has a draft",
             "requirement_id": "FR-002", "slice_id": "SL-002", "lifecycle_status": "Approved"},
            {"type": "acceptance-criterion", "id": "AC-003", "title": "A draft names its email",
             "requirement_id": "FR-002", "slice_id": "SL-002", "lifecycle_status": "Approved"},
            _edge("FR-001", "DEC-001", "derives_from"),
            _edge("FR-002", "DEC-001", "derives_from"),
            _edge("SL-001", "FR-001", "implements"),
            _edge("SL-002", "FR-002", "implements"),
            _edge("TEST-001", "FR-001", "tests"),
            _edge("TEST-002", "FR-001", "tests"),
            # One closed defect. With no defect row, the engine's rule `defects-closed`
            # measures nothing, and then no slice is ready.
            {"type": "defect", "id": "DEF-001", "title": "The label was empty for a long subject",
             "severity": "high", "found_in": "SL-001", "fixed_by": "WBS-001", "lifecycle_status": "Fixed"},
        ]))
        _must(srv.audit_record([
            {"ac_id": "AC-001", "verdict": "Met", "evidence": "TEST-001 passed on the test inbox.",
             "verified_by": "ci", "verification_method": "auto-test"},
            {"ac_id": "AC-002", "verdict": "Met", "evidence": "TEST-002 passed on ten emails.",
             "verified_by": "ci", "verification_method": "auto-test"}]))
        _must(srv.entity_upsert([{"type": "wbs-item", "id": "WBS-001", "title": "Read the inbox",
                                  "phase_id": "PH-1", "slice_id": "SL-001", "lifecycle_status": "Review"}]))
        _must(srv.entity_upsert([{"type": "wbs-item", "id": "WBS-001", "title": "Read the inbox",
                                  "phase_id": "PH-1", "slice_id": "SL-001", "lifecycle_status": "Implemented"}]))
        conn = srv._CURRENT.conn
        assert _count("trace_edges", "from_id = 'TEST-002' AND to_id = 'FR-001' AND relation = 'tests'") == 1
        assert _count("trace_edges", "from_id = 'TEST-002' AND to_id = 'FR-002'") == 0
        assert conn.execute("SELECT lifecycle_status FROM requirements WHERE id = 'FR-002'").fetchone()[0] == "Approved"
        assert conn.execute("SELECT lifecycle_status FROM requirements WHERE id = 'FR-001'").fetchone()[0] == "Implemented"
        assert _count("audit_verdicts", "ac_id = 'AC-003'") == 0 and _count("audit_verdicts", "ac_id = 'AC-002'") == 1
        assert conn.execute("SELECT lifecycle_status FROM slices WHERE id = 'SL-001'").fetchone()[0] == "Approved"
        assert _count("audit_verdicts", "ac_id = 'AC-001' AND verdict = 'Met'") == 1
        assert _count("wbs_items", "slice_id = 'SL-001' AND lifecycle_status <> 'Implemented'") == 0
        assert _count("defects", "found_in = 'SL-001' AND lifecycle_status = 'Fixed'") == 1
    return package


def trial_ready(package: Path) -> list[str]:
    """Ask the engine if the trial store is ready for job J6. Give each fault, or no item.

    The trial (plan 264, T15) calls this one time before it runs. It is not part of `trial`:
    a later release can add a readiness rule, and the fixture must still build (no tracking).
    """
    saved = srv.PACKAGE_ROOT
    srv.PACKAGE_ROOT = Path(package).parent
    try:
        _must(srv.package_open(Path(package).name))
        faults = []
        first = srv.readiness_check("slice", "SL-001")
        if first.get("ready") is not True:
            blocking = [r["rule"] for r in first.get("rules", []) if r.get("severity") == "blocking"
                        and r.get("status") not in ("pass", "waived")]
            faults.append(f"SL-001 is not ready to close: {blocking}")
        if srv.readiness_check("slice", "SL-002").get("ready") is not False:
            faults.append("SL-002 is ready, and it must not be")
        return faults
    finally:
        if srv._CURRENT is not None:
            srv.package_close()
        srv.PACKAGE_ROOT = saved


ALL: dict[str, Callable[[Path], Path]] = {"full": full, "sparse": sparse, "behind": behind,
                                          "hostile": hostile, "trial": trial}


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        for name, build in ALL.items():
            folder = build(Path(tmp))
            files = sorted(p.name for p in (folder / "data").glob("*.jsonl"))
            sys.stdout.write(f"{name}: {len(files)} stored files\n")
