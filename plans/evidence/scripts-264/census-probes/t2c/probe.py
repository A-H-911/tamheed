"""Probes: each case runs on a fresh copy of a fixture. Prints ids and statuses only."""
import contextlib
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path("C:/Users/ahammo/Repos/tamheed")
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO / "tests" / "tamheed_md"))
import fixtures  # noqa: E402

srv = fixtures.srv
ROOT = Path(tempfile.mkdtemp(prefix="t2c-"))
for n in ("trial", "sparse", "full"):
    fixtures.ALL[n](ROOT)
with fixtures._package(ROOT, "empty", "Empty"):
    pass
BAD = 0


@contextlib.contextmanager
def pkg(name):
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(ROOT / name, Path(tmp) / name)
        saved = srv.PACKAGE_ROOT, srv._now
        srv.PACKAGE_ROOT, srv._now = Path(tmp), (lambda: fixtures.CLOCK)
        try:
            fixtures._must(srv.package_open(name))
            yield srv._CURRENT.conn
        finally:
            # raw writes are thrown away with the folder
            srv._CURRENT.conn.execute("PRAGMA foreign_keys = OFF")
            try:
                srv.package_close()
            except Exception as exc:  # noqa: BLE001
                print("  close:", type(exc).__name__)
                srv._CURRENT = None
            srv.PACKAGE_ROOT, srv._now = saved


def up(*rows):
    return srv.entity_upsert(list(rows))


def must(*rows):
    fixtures._must(up(*rows))


def rule(name):
    return next(r for r in srv.readiness_check()["rules"] if r["rule"] == name)


def gate(name):
    return srv.gate_run()["gates"][name]


def eq(label, have, want):
    global BAD
    ok = have == want
    BAD += not ok
    print("ok  " if ok else "BAD ", label, "" if ok else ascii((have, want)))


def rs(name):
    r = rule(name)
    return r["status"], sorted(r["entities"])


def raw(conn, sql, *args):
    conn.execute("PRAGMA ignore_check_constraints = ON")
    conn.execute(sql, args)


def edge(a, b, r):
    return {"type": "trace-edge", "from_id": a, "to_id": b, "relation": r}


W = {"type": "waiver", "justification": "j", "approver": "human:op", "operator_confirm": True}
req = fixtures._req

# --- the status of a rule over an empty family, an omission
NAMES = {"decisions-approved": "decision", "adrs-approved": "adr", "acs-met": "acceptance-criterion",
         "defects-closed": "defect", "defects-minor": "defect", "risks-discharged": "risk",
         "deferred-work-reviewed": "deferred-work", "deferred-work-carried": "deferred-work",
         "open-questions-resolved": "open-question", "execution-plans-approved": "execution-plan",
         "requirements-wired": "requirement", "decisions-look-architectural": "decision",
         "scope-changes-merged": "scope-change", "open-questions-overdue": "open-question",
         "risk-liveness": "risk", "assumptions-current": "assumption", "hypotheses-measurable": "hypothesis"}
with pkg("empty"):
    for n in NAMES:
        r = rule(n)
        eq("empty " + n, (r["status"], r.get("discriminating"), r["population"]["rows"]), ("indeterminate", False, 0))
    must(*[{"type": "omission", "entity_type": t, "reason": "none"} for t in sorted(set(NAMES.values()))])
    for n, t in NAMES.items():
        r = rule(n)
        eq("omitted " + n, (r["status"], (r.get("omitted") or {}).get("entity_type")), ("pass", t))
    eq("ready with omissions", srv.readiness_check()["ready"], True)

# --- decisions, adrs
with pkg("trial") as c:
    for i, s in enumerate(["Proposed", "Approved", "Rejected", "Deferred", "Superseded", "Implemented"], 10):
        must({"type": "decision", "id": f"DEC-0{i}", "title": "t", "lifecycle_status": s})
    eq("dec", rs("decisions-approved"), ("fail", ["DEC-010"]))
    for i, s in enumerate(["Draft", "Proposed", "Approved", "Rejected", "Deferred", "Implemented", "Superseded", "Obsolete"], 1):
        raw(c, "INSERT INTO adrs (id,title,lifecycle_status) VALUES (?,?,?)", f"ADR-000{i}", "t", s)
    eq("adr", rs("adrs-approved"), ("fail", ["ADR-0001", "ADR-0002"]))
    must({**W, "id": "WVR-001", "rule": "adrs-approved", "applies_to": "ADR-0001"})
    r = rule("adrs-approved")
    eq("waive one", (r["status"], r["entities"], r["waived"]), ("fail", ["ADR-0002"], [{"entity": "ADR-0001", "waiver": "WVR-001"}]))
    must({**W, "id": "WVR-002", "rule": "adrs-approved", "expires": "2026-12-23"})
    eq("expired", rule("adrs-approved")["status"], "fail")
    must({**W, "id": "WVR-002", "rule": "adrs-approved", "expires": "2026-12-24"})
    r = rule("adrs-approved")
    eq("whole", (r["status"], r["entities"], [w["waiver"] for w in r["waived"]]), ("waived", [], ["WVR-001", "WVR-002"]))
    eq("not blocking", "adrs-approved" in srv.readiness_check()["indeterminate"], False)
    print("   expires free text:", up({**W, "id": "WVR-003", "rule": "decisions-approved", "expires": "soon"}).get("ok"), rs("decisions-approved"))

# --- acs-met
with pkg("trial") as c:
    eq("ac none", rs("acs-met"), ("fail", ["AC-003"]))
    for v in ("Pending", "Partial", "Not-met"):
        srv.audit_record([{"ac_id": "AC-002", "verdict": v, "evidence": "e"}])
        eq("ac " + v, rs("acs-met")[1], ["AC-002", "AC-003"])
    srv.audit_record([{"ac_id": "AC-002", "verdict": "Met", "evidence": "e"}])
    eq("ac met again", rs("acs-met")[1], ["AC-003"])
    raw(c, "UPDATE acceptance_criteria SET lifecycle_status='Superseded' WHERE id='AC-003'")
    eq("superseded still read", rs("acs-met")[1], ["AC-003"])
    raw(c, "INSERT INTO audit_verdicts (id,ac_id,verdict) VALUES ('AV-9','AC-001','Met')")
    raw(c, "INSERT INTO audit_verdicts (id,ac_id,verdict) VALUES ('AV-10','AC-001','Not-met')")
    eq("numeric order", rs("acs-met")[1], ["AC-001", "AC-003"])
    raw(c, "UPDATE acceptance_criteria SET retired_in=2")
    eq("all retired", rs("acs-met"), ("pass", []))

# --- defects
with pkg("trial") as c:
    n = 10
    for sev in ("critical", "high", "medium", "low"):
        for st in ("Open", "In-progress", "Fixed", "Won't-fix", "Duplicate"):
            raw(c, "INSERT INTO defects (id,title,severity,lifecycle_status) VALUES (?,?,?,?)", f"DEF-{n}", "t", sev, st)
            n += 1
    eq("def closed", rs("defects-closed"), ("fail", ["DEF-10", "DEF-11", "DEF-15", "DEF-16"]))
    eq("def minor", rs("defects-minor"), ("fail", ["DEF-20", "DEF-21", "DEF-25", "DEF-26"]))

# --- risks
with pkg("trial") as c:
    R = {"type": "risk", "title": "t"}
    must({**R, "id": "RISK-001", "risk_state": "mitigated"})
    r = rule("risks-discharged")
    eq("risk none discharged, none open", (r["status"], r["discriminating"]), ("indeterminate", False))
    eq("listed as blocking indeterminate", "risks-discharged" in srv.readiness_check()["indeterminate"], True)
    must({**R, "id": "RISK-002", "lifecycle_status": "Superseded"}, {**R, "id": "RISK-003", "risk_state": "materialized"})
    r = rule("risks-discharged")
    eq("risk open superseded", (r["status"], r["entities"], r["discriminating"]), ("fail", ["RISK-002", "RISK-003"], False))
    must({**W, "id": "WVR-001", "rule": "risks-discharged"})
    r = rule("risks-discharged")
    eq("waived + na", (r["status"], r["discriminating"]), ("waived", False))
    must(edge("AC-001", "RISK-002", "discharges"))
    eq("candidate", "RISK-002 (AC-001, latest Met)" in rule("risks-discharged")["note"], True)
    raw(c, "DELETE FROM waivers")
    raw(c, "UPDATE risks SET discharged_by='DEC-001' WHERE id='RISK-002'")
    r = rule("risks-discharged")
    eq("any id discharges", (r["status"], r["entities"], r.get("discriminating")), ("fail", ["RISK-003"], None))
    raw(c, "UPDATE risks SET discharged_by='AC-001' WHERE id='RISK-003'")
    eq("risk pass", rs("risks-discharged"), ("pass", []))

# --- risk-liveness
with pkg("trial") as c:
    must({**R, "id": "RISK-001"})
    r = rule("risk-liveness")
    eq("no scale", (r["status"], r["discriminating"], "0 of 1 open/materialized" in r["note"]), ("indeterminate", False, True))
    must({**R, "id": "RISK-001", "probability": "low"})
    r = rule("risk-liveness")
    eq("scale, no owner anywhere", (r["status"], r["discriminating"], "owner set" in r["note"]), ("indeterminate", False, True))
    must({**R, "id": "RISK-002", "probability": "high"})
    r = rule("risk-liveness")
    eq("high, no owner anywhere", (r["status"], r["entities"], r["discriminating"]), ("fail", ["RISK-002"], False))
    must({**R, "id": "RISK-003", "impact": "high", "owner": "o"}, {**R, "id": "RISK-004", "impact": "high", "owner": "", "response_strategy": "accept"},
         {**R, "id": "RISK-005", "impact": "high", "response_strategy": "accept"}, {**R, "id": "RISK-006", "impact": "high", "risk_state": "accepted"},
         {**R, "id": "RISK-007", "impact": "high", "owner": "o", "response_strategy": "accept"})
    r = rule("risk-liveness")
    eq("liveness", (r["status"], sorted(r["entities"]), r.get("discriminating")), ("fail", ["RISK-002", "RISK-003", "RISK-005"], None))
with pkg("trial") as c:
    must({**R, "id": "RISK-001", "impact": "high", "risk_state": "mitigated", "owner": "o"})
    eq("no candidate, owner set", rs("risk-liveness"), ("pass", []))

# --- deferred work
with pkg("trial") as c:
    for i, s in enumerate(["Open", "Scheduled", "Activated", "Done", "Won't-do"], 1):
        must({"type": "deferred-work", "id": f"DW-00{i}", "title": "t", "severity": "low", "lifecycle_status": s})
    eq("dw reviewed", rs("deferred-work-reviewed"), ("fail", ["DW-001", "DW-002"]))
    eq("dw carried none", rs("deferred-work-carried"), ("fail", ["DW-003"]))
    must(edge("WBS-001", "DW-003", "carries"))
    eq("dw carried closed", rs("deferred-work-carried"), ("fail", ["DW-003"]))
    for s in ("Draft", "Proposed", "Approved", "Deferred", "Review", "Rejected", "Superseded", "Obsolete", "Implemented"):
        raw(c, "UPDATE wbs_items SET lifecycle_status=? WHERE id='WBS-001'", s)
        eq("dw carrier " + s, rs("deferred-work-carried")[0], "pass" if s in ("Draft", "Proposed", "Approved", "Deferred", "Review") else "fail")

# --- open questions
with pkg("trial") as c:
    OQ = {"type": "open-question", "title": "t"}
    must({**OQ, "id": "OQ-001", "lifecycle_status": "Deferred"})
    r = rule("open-questions-resolved")
    eq("oq all deferred", (r["status"], r["discriminating"]), ("indeterminate", False))
    r = rule("open-questions-overdue")
    eq("oq no due", (r["status"], r["discriminating"]), ("indeterminate", False))
    for i, s in enumerate(["Draft", "Proposed", "Approved", "Implemented", "Rejected", "Superseded", "Obsolete"], 2):
        must({**OQ, "id": f"OQ-00{i}", "lifecycle_status": s})
    r = rule("open-questions-resolved")
    eq("oq statuses", (r["status"], sorted(r["entities"]), r["discriminating"]), ("fail", ["OQ-002", "OQ-003", "OQ-004", "OQ-005"], False))
    must({**OQ, "id": "OQ-010", "resolution": "  "}, {**OQ, "id": "OQ-011", "resolution": "\t"}, {**OQ, "id": "OQ-012", "resolution": "x"},
         {**OQ, "id": "OQ-013", "resolved_by": "DEC-001"})
    r = rule("open-questions-resolved")
    eq("oq blank/tab/x/by", (sorted(e for e in r["entities"] if e > "OQ-009"), r.get("discriminating")), (["OQ-010"], None))
    must({**OQ, "id": "OQ-020", "due_by": "2026-12-23"}, {**OQ, "id": "OQ-021", "due_by": "2026-12-24"},
         {**OQ, "id": "OQ-022", "due_by": "2026-12-01", "lifecycle_status": "Superseded"},
         {**OQ, "id": "OQ-023", "due_by": "2026-12-01", "resolution": ""},
         {**OQ, "id": "OQ-024", "due_by": "2026-12-01", "resolved_by": "DEC-001"},
         {**OQ, "id": "OQ-025", "due_by": "2026-12-24T00:00:00Z"}, {**OQ, "id": "OQ-026", "due_by": ""}, {**OQ, "id": "OQ-027", "due_by": "next week"})
    eq("overdue", rs("open-questions-overdue"), ("fail", ["OQ-020", "OQ-022", "OQ-026"]))
    eq("empty resolution unresolved", "OQ-023" in rule("open-questions-resolved")["entities"], True)

# --- execution plans
with pkg("trial") as c:
    for i, s in enumerate(["Draft", "Proposed", "Approved", "Rejected", "Deferred", "Implemented", "Superseded", "Obsolete"], 1):
        must({"type": "execution-plan", "id": f"EP-00{i}", "slice_id": "SL-001", "plan": "p", "lifecycle_status": s})
    eq("ep", rs("execution-plans-approved"), ("fail", ["EP-001", "EP-002", "EP-004", "EP-005"]))

# --- requirements-wired
with pkg("trial") as c:
    must(req("FR-010"), req("FR-011"), req("FR-012"), req("FR-013", lifecycle_status="Rejected"),
         edge("TEST-001", "FR-011", "relates_to"), edge("PH-1", "FR-012", "implements"), edge("FR-010", "FR-001", "relates_to"),
         {"type": "decision", "id": "DEC-009", "title": "t", "lifecycle_status": "Rejected"}, req("FR-014"), edge("FR-014", "DEC-009", "derives_from"),
         {"type": "acceptance-criterion", "id": "AC-010", "title": "t", "requirement_id": "FR-010", "slice_id": "SL-001"})
    raw(c, "UPDATE requirements SET lifecycle_status='Implemented' WHERE id='FR-011'")
    r = rule("requirements-wired")
    eq("wired", (r["entities"], r["missing"]), (["FR-010", "FR-011", "FR-012", "FR-013"], {
        "FR-010": ["decision", "work", "test"], "FR-011": ["decision", "work"], "FR-012": ["decision", "work", "test"], "FR-013": ["decision", "work", "test"]}))
    raw(c, "UPDATE requirements SET retired_in=1 WHERE id='FR-013'")
    must({**W, "id": "WVR-001", "rule": "requirements-wired", "applies_to": "FR-010"})
    r = rule("requirements-wired")
    eq("wired waived", (r["entities"], sorted(r["missing"])), (["FR-011", "FR-012"], ["FR-011", "FR-012"]))
    # G-TRACE
    raw(c, "UPDATE requirements SET mvp=1 WHERE id IN ('FR-010','FR-014','FR-013')")
    eq("g-trace waiver no effect", gate("G-TRACE"), {"status": "fail", "failures": ["FR-010", "FR-014"]})
    raw(c, "UPDATE requirements SET mvp=0")
    g = gate("G-TRACE")
    eq("g-trace vacuous", (g["status"], "warning" in g), ("pass", True))
    raw(c, "UPDATE requirements SET mvp=1 WHERE id='FR-013'")
    g = gate("G-TRACE")
    eq("g-trace only retired mvp", (g["status"], "warning" in g), ("pass", False))

# --- decisions-look-architectural
with pkg("trial") as c:
    for i in range(2, 9):
        must({"type": "decision", "id": f"DEC-00{i}", "title": "t", "lifecycle_status": "Approved"})
    must({"type": "constraint", "id": "CON-001", "title": "t", "lifecycle_status": "Superseded"}, {"type": "invariant", "id": "INV-001", "title": "t"},
         edge("SL-001", "DEC-002", "implements"), edge("DEC-003", "CON-001", "relates_to"), edge("INV-001", "DEC-004", "derives_from"),
         edge("DEC-005", "FR-001", "relates_to"), edge("SL-001", "DEC-006", "implements"), edge("SL-001", "DEC-007", "implements"),
         {"type": "adr", "id": "ADR-0001", "title": "t"})
    raw(c, "UPDATE decisions SET promoted_to='ADR-0001' WHERE id='DEC-006'")
    raw(c, "UPDATE decisions SET lifecycle_status='Superseded' WHERE id='DEC-007'")
    raw(c, "UPDATE decisions SET lifecycle_status='Implemented' WHERE id='DEC-002'")
    eq("arch", rs("decisions-look-architectural"), ("fail", ["DEC-002", "DEC-003", "DEC-004"]))

# --- scope changes
with pkg("trial") as c:
    for i, s in enumerate(["Proposed", "Approved", "Merged"], 1):
        raw(c, "INSERT INTO scope_changes (id,decision_ref,description,iteration,lifecycle_status) VALUES (?,?,?,1,?)", f"SC-00{i}", "DEC-001", "d", s)
    eq("sc", rs("scope-changes-merged"), ("fail", ["SC-002"]))

# --- assumptions, hypotheses
with pkg("trial") as c:
    A = {"type": "assumption", "title": "t"}
    must({**A, "id": "ASM-001"})
    r = rule("assumptions-current")
    eq("asm no date", (r["status"], r["discriminating"]), ("indeterminate", False))
    must({**A, "id": "ASM-002", "validation_date": "2026-12-23"}, {**A, "id": "ASM-003", "validation_date": "2026-12-24"},
         *[{**A, "id": f"ASM-01{i}", "validation_date": "2026-01-01", "lifecycle_status": s} for i, s in
           enumerate(["Draft", "Proposed", "Approved", "Deferred", "Implemented", "Rejected", "Superseded", "Obsolete"])])
    eq("asm", rs("assumptions-current"), ("fail", ["ASM-002", "ASM-010", "ASM-011", "ASM-012", "ASM-013", "ASM-014"]))
    H = {"type": "hypothesis", "title": "t"}
    must(*[{**H, "id": f"HYP-00{i}", "metric": "m", "lifecycle_status": s} for i, s in
           enumerate(["Draft", "Proposed", "Approved", "Deferred", "Implemented", "Rejected", "Superseded", "Obsolete"])],
         {**H, "id": "HYP-010", "metric": "", "threshold": "", "lifecycle_status": "Approved"},
         {**H, "id": "HYP-011", "metric": "m", "threshold": "3", "lifecycle_status": "Approved"},
         {**H, "id": "HYP-012", "threshold": "3", "lifecycle_status": "Approved"})
    eq("hyp", rs("hypotheses-measurable"), ("fail", ["HYP-001", "HYP-002", "HYP-003", "HYP-004", "HYP-012"]))

# --- gates
with pkg("full"):
    g = srv.gate_run()
    print("   full gates:", {k: v["status"] for k, v in g["gates"].items() if k.startswith("G-")})
with pkg("trial") as c:
    print("   set failures:", gate("G-SET")["failures"])
    must({"type": "omission", "entity_type": "risk", "reason": "none"})
    eq("omission", "risk" in gate("G-SET")["failures"], False)
    raw(c, "UPDATE phases SET retired_in=1, lifecycle_status='Obsolete'")
    eq("retired row is present", "phase" in gate("G-SET")["failures"], False)
    raw(c, "UPDATE entity_types SET generation_class='Always' WHERE type_id='kpi'")
    eq("registry decides", "kpi" in gate("G-SET")["failures"], True)
    # G-DEC-STATUS
    raw(c, "INSERT INTO decisions (id,title,lifecycle_status) VALUES ('DEC-050','t','Draft')")
    eq("dec status", gate("G-DEC-STATUS")["failures"], ["DEC-050: 'Draft'"])
    # G-REQ-SRC
    for i, s in enumerate([" ", "\t", "\n", "x"], 1):
        print("   span upsert", i, up(req(f"FR-02{i}", source_span=s)).get("ok"))
    eq("req src", gate("G-REQ-SRC")["failures"], ["FR-021"])
    raw(c, "INSERT INTO requirements (id,kind,title,source_kind,source_span,retired_in,lifecycle_status) VALUES ('FR-030','functional','t','brief','',1,'Obsolete')")
    eq("req src retired read", gate("G-REQ-SRC")["failures"], ["FR-021", "FR-030"])
    # G-REL
    raw(c, "INSERT INTO trace_edges VALUES ('TEST-001','FR-001','implements')")
    raw(c, "INSERT INTO trace_edges VALUES ('FR-001','DEC-001','supersedes')")
    raw(c, "INSERT INTO trace_edges VALUES ('FR-001','DEC-001','relates_to')")
    eq("g-rel", (gate("G-REL")["status"], len(gate("G-REL")["mistyped"])), ("fail", 2))
    print("   ", ascii(gate("G-REL")["mistyped"]))
    # G-IDS
    eq("g-ids clean", gate("G-IDS")["status"], "pass")
    c.commit() if c.in_transaction else None
    c.execute("PRAGMA foreign_keys = OFF")
    raw(c, "UPDATE defects SET found_in='SL-404' WHERE id='DEF-001'")
    raw(c, "INSERT INTO trace_edges VALUES ('FR-404','FR-001','derives_from')")
    raw(c, "DELETE FROM entity_index WHERE id='TEST-002'")
    raw(c, "INSERT INTO entity_index VALUES ('KPI-9','kpi')")
    print("   g-ids:", ascii(gate("G-IDS")["failures"]))
    eq("g-rel ignores missing end", len(gate("G-REL")["mistyped"]), 2)
with pkg("empty") as c:
    g = gate("G-PROGRESS")
    eq("progress nothing", (g["status"], "warning" in g), ("pass", False))
    must(req("FR-001"), {"type": "acceptance-criterion", "id": "AC-001", "title": "t", "requirement_id": "FR-001"},
         {"type": "acceptance-criterion", "id": "AC-002", "title": "t"})
    g = gate("G-PROGRESS")
    eq("progress vacuous", (g["status"], "warning" in g), ("pass", True))
    srv.audit_record([{"ac_id": "AC-001", "verdict": "Pending", "evidence": "TODO"}])
    eq("progress pending counts", gate("G-PROGRESS"), {"status": "fail", "failures": ["AC-002"]})
    raw(c, "UPDATE acceptance_criteria SET retired_in=1 WHERE id='AC-002'")
    eq("progress retired", gate("G-PROGRESS")["status"], "pass")

with pkg("trial") as c:
    def comp(**k):
        raw(c, "DELETE FROM requirements WHERE id='FR-090'")
        must(req("FR-090", **k))
        return [(f["column"], f.get("matched") or f.get("marker")) for f in gate("G-COMPLETE")["failures"] if f["id"] == "FR-090"]
    must({**OQ, "id": "OQ-001"}, {**OQ, "id": "OQ-002", "resolution": ""}, {**OQ, "id": "OQ-003", "resolved_by": "DEC-001"},
         *[{**OQ, "id": f"OQ-01{i}", "lifecycle_status": s} for i, s in enumerate(["Rejected", "Superseded", "Obsolete", "Deferred", "Implemented"])])
    for label, text, want in [
        ("todo", "a todo and TBD", ["todo"]), ("TODOs", "TODOs TODO_x xTBD", []), ("fixme", "FIXME.", ["FIXME"]),
        ("ph", "<Placeholder>", ["<Placeholder>"]), ("curly", "{{a\nb}}", ["{{a\nb}}"]), ("curly2", "{{a}b}}", []), ("lorem", "Lorem Ipsum", ["Lorem Ipsum"]),
        ("code", "`TODO` and\n```\nTODO\n```", []), ("tilde", "~~~\nTODO\n~~~", ["TODO"]), ("wrap", "`a\nTODO`", ["TODO"]), ("open fence", "```\nTODO", ["TODO"]),
        ("ok marker", "[NEEDS-CLARIFICATION: OQ-001] [needs-clarification:oq-001 why]", []),
        ("deferred ok", "[NEEDS-CLARIFICATION: OQ-013] [NEEDS-CLARIFICATION: OQ-014]", []),
    ]:
        eq("complete " + label, [m for _, m in comp(statement=text)], want)
    for label, text, n in [("no id", "[NEEDS-CLARIFICATION]", 1), ("no colon", "[NEEDS-CLARIFICATION OQ-001]", 1), ("words first", "[NEEDS-CLARIFICATION: see OQ-001]", 1),
                           ("other family", "[NEEDS-CLARIFICATION: DEC-001]", 1), ("absent", "[NEEDS-CLARIFICATION: OQ-404] [NEEDS-CLARIFICATION: OQ-404]", 2),
                           ("empty resolution", "[NEEDS-CLARIFICATION: OQ-002]", 1), ("resolver", "[NEEDS-CLARIFICATION: OQ-003]", 1),
                           ("rejected..", "[NEEDS-CLARIFICATION: OQ-010] [NEEDS-CLARIFICATION: OQ-011] [NEEDS-CLARIFICATION: OQ-012]", 3)]:
        eq("marker " + label, len(comp(statement=text)), n)
    eq("custom skipped", comp(custom_attributes={"a": "TODO"}), [])
    eq("superseded skipped", comp(statement="TODO", lifecycle_status="Superseded"), [])
    eq("rejected read", len(comp(statement="TODO", lifecycle_status="Rejected")), 1)
    raw(c, "UPDATE requirements SET retired_in=1 WHERE id='FR-090'")
    eq("retired_in read", len([f for f in gate("G-COMPLETE")["failures"] if f["id"] == "FR-090"]), 1)
    raw(c, "DELETE FROM requirements WHERE id='FR-090'")
    srv.progress_update([{"entry": "TODO"}])
    srv.audit_record([{"ac_id": "AC-003", "verdict": "Pending", "evidence": "TODO"}])
    must({"type": "omission", "entity_type": "kpi", "reason": "TBD"}, {"type": "package", "mvp_definition": "TODO"})
    eq("journal/evidence/package no, omission yes", [(f["id"], f["column"]) for f in gate("G-COMPLETE")["failures"]], [("kpi", "reason")])

# --- the export-null hazard: a reference to a standup report
with pkg("full"):
    print("   waiver on RPT:", up({**W, "id": "WVR-009", "rule": "adrs-approved", "applies_to": "RPT-001"}).get("ok"),
          "| risk by RPT:", up({"type": "risk", "id": "RISK-009", "title": "t", "discharged_by": "RPT-001", "operator_confirm": True}).get("ok"),
          "| oq by RPT:", up({**OQ, "id": "OQ-009", "resolved_by": "RPT-001"}).get("ok"))


with pkg("trial") as c:
    must({"type": "decision", "id": "DEC-010", "title": "t", "lifecycle_status": "Proposed"}, {"type": "decision", "id": "DEC-011", "title": "t", "lifecycle_status": "Proposed"},
         {**W, "id": "WVR-001", "rule": "decisions-approved"}, {**W, "id": "WVR-002", "rule": "decisions-approved"},
         {**W, "id": "WVR-10", "rule": "decisions-approved", "applies_to": "DEC-010"}, {**W, "id": "WVR-9", "rule": "decisions-approved", "applies_to": "DEC-010"},
         {**W, "id": "WVR-99", "rule": "decisions-approved", "applies_to": "DEC-011", "expires": ""})
    eq("waiver ties", {w["entity"]: w["waiver"] for w in rule("decisions-approved")["waived"]}, {"DEC-010": "WVR-9", "DEC-011": "WVR-001"})
    eq("expired list", [w["waiver"] for w in srv.readiness_check()["expired_waivers"]], ["WVR-99"])
    g = gate_ready = srv.gate_run()
    must(req("FR-010"), {**W, "id": "WVR-50", "rule": "requirements-wired"})
    u = srv.gate_run()["gates"]["requirements_unwired"]
    eq("gate list waived", (u["requirements"], u["waived"]), ([], [{"entity": "FR-010", "waiver": "WVR-50"}]))


with pkg("trial") as c:
    must(req("FR-50 TBD", title="t"), edge("FR-50 TBD", "FR-001", "relates_to"), req("FR-051", introduced_in="TODO"))
    eq("complete: edge read, integer column not read",
       sorted((f["id"], f["column"]) for f in gate("G-COMPLETE")["failures"]), [("FR-50 TBD", "from_id"), ("FR-50 TBD", "id")])

shutil.rmtree(ROOT, ignore_errors=True)
print("BAD:", BAD)
