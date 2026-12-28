"""The setups of the examples and of the extra probes."""


def up(*rows):
    return {"tool": "entity_upsert", "args": {"entities": list(rows)}}


def pe(*rows):
    return {"tool": "progress_update", "args": {"entries": list(rows)}}


def av(*rows):
    return {"tool": "audit_record", "args": {"verdicts": list(rows)}}


def check(scope="package", rid=None):
    return {"tool": "readiness_check", "args": {"scope": scope, **({"id": rid} if rid else {})}}


def req(rid, **more):
    return {"type": "requirement", "id": rid, "kind": "functional", "title": f"Requirement {rid}",
            "source_kind": "brief", "source_span": "brief L1", **more}


def ac(rid, sl=None, **more):
    return {"type": "acceptance-criterion", "id": rid, "title": f"Criterion {rid}",
            "requirement_id": "FR-001", "lifecycle_status": "Approved",
            **({"slice_id": sl} if sl else {}), **more}


def lesson(rid, status="Proposed", **more):
    row = {"type": "lesson", "id": rid, "title": f"Lesson {rid}", "statement": f"The rule of {rid}.",
           "kind": "improve", "lifecycle_status": status, **more}
    if status in ("Approved", "Promoted"):
        row = {**row, "confirmed_by": "human:operator", "operator_confirm": True}
    return row


def waiver(rid, rule, **more):
    return {"type": "waiver", "id": rid, "rule": rule, "justification": "The operator accepts it.",
            "approver": "human:operator", "operator_confirm": True, **more}


def wbs(rid, **more):
    return {"type": "wbs-item", "id": rid, "title": f"Work {rid}", **more}


def defect(rid, sev, **more):
    return {"type": "defect", "id": rid, "title": f"Defect {rid}", "severity": sev, **more}


def edge(a, b, rel):
    return {"type": "trace-edge", "from_id": a, "to_id": b, "relation": rel}


def ex(fixture, steps, rule, before=None, ready=None, scope="package", rid=None, **want):
    result = {"scope": scope, "rules": [{"rule": rule, **want}]}
    if ready is not None:
        result["ready"] = ready
    return {"fixture": fixture, "steps": [*steps, check(scope, rid)], "before": before or [],
            "expect": {"ok": True, "result": result}, "after": []}


def has(table, where, **cols):
    return {"table": table, "where": where, "has": cols}


def count(table, n, **where):
    return {"table": table, "where": where, "count": n}


REG = {"type": "register", "id": "REG-001", "title": "Source authorizations"}


def reg(*fields):
    return {**REG, "custom_attributes": {"fields": list(fields)}}


def entry(rid, attrs, **more):
    return {"type": "register-entry", "id": rid, "register_id": "REG-001", "title": f"Entry {rid}",
            "custom_attributes": attrs, **more}


def declare(family, *fields):
    return {"type": "entity-type", "type_id": family, "operator_confirm": True,
            "custom_attributes": {"fields": list(fields)}}


HAND = "In flight: FR-001 waits for the review."


def handoffs(n, line=HAND):
    return [pe({"event_type": "handoff", "entry": f"Resume at step {i}.\n\n- {line}"}) for i in range(1, n + 1)]


SKILL = {"type": "skill", "id": "SKL-001", "name": "read-first", "title": "Read first", "operator_confirm": True}
PROMOTED = [up(lesson("LL-001")), up(lesson("LL-001", "Approved")), up(SKILL),
            up(lesson("LL-001", "Promoted", promoted_to="SKL-001"))]
NEW_SLICE = {"type": "slice", "id": "SL-003", "title": "Labels", "phase_id": "PH-1", "lifecycle_status": "Approved"}
NEW_PHASE = {"type": "phase", "id": "PH-2", "title": "Next", "lifecycle_status": "Approved"}
OPEN_RISK = {"type": "risk", "id": "RISK-001", "title": "A risk"}

EXAMPLES = {
    "readiness:package:acs-slice-bound": ex(
        "trial", [up(ac("AC-004"))], "acs-slice-bound",
        before=[has("acceptance_criteria", {"id": "AC-004"}, slice_id=None, retired_in=None)],
        severity="advisory", status="fail", entities=["AC-004"],
        population={"table": "acceptance_criteria", "rows": 4, "scoped": False}),
    "readiness:package:clarifications-open": ex(
        "sparse", [up({"type": "open-question", "id": "OQ-001", "title": "Which languages?"}),
                   up(req("FR-002", statement="The system reads [NEEDS-CLARIFICATION: OQ-001] languages."))],
        "clarifications-open", before=[has("open_questions", {"id": "OQ-001"}, resolution=None, resolved_by=None)],
        severity="advisory", status="fail", entities=["FR-002.statement -> OQ-001"]),
    "readiness:package:prose-ids-resolve": ex(
        "trial", [up(req("FR-003", statement="It follows DEC-888, `DEC-777` and DEC-9."))],
        "prose-ids-resolve", before=[count("decisions", 1)],
        severity="advisory", status="fail", entities=["FR-003.statement -> DEC-888"],
        in_code_spans=["FR-003.statement -> DEC-777"], not_well_formed=["FR-003.statement -> DEC-9"]),
    "readiness:package:prompt-ids-resolve": ex(
        "trial", [up({"type": "prompt", "id": "PRT-001", "kind": "kickoff", "title": "Kickoff",
                      "body": "Open the package.\nStart at SL-001, then read DEC-888."})],
        "prompt-ids-resolve", before=[count("prompts", 1)],
        severity="advisory", status="fail", entities=["PRT-001.body:2 -> DEC-888"],
        population={"table": "prompts", "rows": 1, "scoped": False, "unit": "rows"}),
    "readiness:package:prose-plain-english": ex(
        "empty", [up(req("FR-001", statement="The system reads the mail; it labels each email."))],
        "prose-plain-english", before=[count("requirements", 1)],
        severity="advisory", status="fail", entities=["FR-001.statement: semicolon x1"],
        counts={"semicolon": 1},
        population={"table": "register text + prompts + the latest handoff", "rows": 1, "scoped": False,
                    "unit": "texts"}),
    "readiness:package:lessons-confirmed": ex(
        "empty", [up(lesson("LL-001"), lesson("LL-002")), up(lesson("LL-002", "Approved"))], "lessons-confirmed",
        before=[has("lessons", {"id": "LL-001"}, lifecycle_status="Proposed"),
                has("lessons", {"id": "LL-002"}, lifecycle_status="Approved")],
        severity="advisory", status="fail", entities=["LL-001"],
        population={"table": "lessons", "rows": 2, "scoped": False}),
    "readiness:package:lessons-superseded-binding": ex(
        "empty", [up(lesson("LL-001"), lesson("LL-002")), up(lesson("LL-001", "Approved")),
                  up(lesson("LL-002", "Approved")),
                  up(lesson("LL-001", "Approved", superseded_by="LL-002"))], "lessons-superseded-binding",
        before=[has("lessons", {"id": "LL-001"}, lifecycle_status="Approved", superseded_by="LL-002"),
                has("lessons", {"id": "LL-002"}, lifecycle_status="Approved")],
        severity="advisory", status="fail", entities=["LL-001"]),
    "readiness:package:waivers-open-ended": ex(
        "trial", [up(waiver("WVR-001", "defects-minor"),
                     waiver("WVR-002", "defects-minor", expires="2027-01-31"),
                     waiver("WVR-003", "defects-minor", applies_to="DEF-001"))], "waivers-open-ended",
        before=[has("waivers", {"id": "WVR-001"}, applies_to=None, expires=None)],
        severity="advisory", status="fail", entities=["WVR-001"],
        population={"table": "waivers", "rows": 3, "scoped": False}),
    "readiness:package:feedback-unanswered": ex(
        "empty", [up({"type": "feedback", "id": "FB-001", "kind": "question", "title": "Can a label have two words?"}),
                  up({"type": "feedback", "id": "FB-001", "kind": "question", "title": "Can a label have two words?",
                      "lifecycle_status": "Confirmed", "confirmed_by": "human:operator", "operator_confirm": True}),
                  up({"type": "feedback", "id": "FB-001", "kind": "question", "title": "Can a label have two words?",
                      "lifecycle_status": "Reported"})], "feedback-unanswered",
        before=[has("feedback", {"id": "FB-001"}, lifecycle_status="Reported", resolved_in=None)],
        severity="advisory", status="fail", entities=["FB-001"]),
    "readiness:package:register-entries-conform": ex(
        "empty", [up(reg({"name": "source"})), up(entry("ENT-001", {"source": "mail"}), entry("ENT-002", {})),
                  up(reg({"name": "source", "required": True}))], "register-entries-conform",
        before=[count("register_entries", 2)], severity="advisory", status="fail", entities=["ENT-002"],
        problems={"ENT-002": ["`source` is required"]},
        population={"table": "register_entries", "rows": 2, "scoped": False}),
    "readiness:package:declared-attributes": ex(
        "empty", [up({**OPEN_RISK, "custom_attributes": {"team": "ops"}},
                     {**OPEN_RISK, "id": "RISK-002"}),
                  up(declare("risk", {"name": "team", "required": True}))], "declared-attributes",
        before=[count("risks", 2)], severity="advisory", status="fail", entities=["RISK-002"],
        problems={"RISK-002": ["`team` is required"]}, counts={"risk": 1},
        population={"table": "risks", "rows": 2, "scoped": False}),
    "readiness:package:blocks-lifted": ex(
        "trial", [up(wbs("WBS-002", slice_id="SL-002"), wbs("WBS-003", slice_id="SL-002"),
                     edge("WBS-002", "WBS-001", "blocked_by"), edge("WBS-003", "WBS-002", "blocked_by"))],
        "blocks-lifted",
        before=[has("wbs_items", {"id": "WBS-001"}, lifecycle_status="Implemented"),
                count("trace_edges", 2, relation="blocked_by")],
        severity="advisory", status="fail", entities=["WBS-002"], lifted={"WBS-002": ["WBS-001"]},
        population={"table": "trace_edges", "rows": 2, "scoped": True}),
    "readiness:package:lessons-note-budget": ex(
        "empty", [up(*[lesson(f"LL-{n:03d}") for n in range(1, 22)]),
                  up(*[lesson(f"LL-{n:03d}", "Approved", pinned=1) for n in range(1, 22)])], "lessons-note-budget",
        before=[count("lessons", 21, lifecycle_status="Approved", pinned=1)],
        severity="advisory", status="fail", entities=["LL-001"]),
    "readiness:package:handoff-current": ex(
        "empty", [pe({"entry": "The first step is done.", "event_type": "work-done"},
                     {"entry": "Resume at the second step.", "event_type": "handoff"},
                     {"entry": "The second step is done.", "event_type": "work-done"})], "handoff-current",
        before=[count("progress_entries", 2, event_type="work-done")],
        severity="advisory", status="fail", entities=["PE-<n>"],
        population={"table": "progress_entries", "rows": 2, "scoped": False, "unit": "work entries"}),
    "readiness:package:handoff-repeated": ex(
        "empty", handoffs(3), "handoff-repeated", before=[count("progress_entries", 3, event_type="handoff")],
        severity="advisory", status="fail", entities=["PE-<n>"],
        population={"table": "progress_entries", "rows": 3, "scoped": False, "unit": "handoffs"}),
    "readiness:package:lessons-stranded": ex(
        "empty", [*PROMOTED, up({**SKILL, "lifecycle_status": "Obsolete"})], "lessons-stranded",
        before=[has("lessons", {"id": "LL-001"}, lifecycle_status="Promoted", promoted_to="SKL-001"),
                has("skills", {"id": "SKL-001"}, lifecycle_status="Obsolete", superseded_by=None, upstreamed_to=None)],
        severity="advisory", status="fail", entities=["LL-001"],
        population={"table": "lessons", "rows": 1, "scoped": False, "unit": "promoted lessons"}),
    "readiness:phase:acs-met": ex(
        "trial", [av({"ac_id": "AC-001", "verdict": "Not-met", "evidence": "It failed on a long subject."})],
        "acs-met", scope="phase", rid="PH-1", ready=False,
        before=[count("audit_verdicts", 0, ac_id="AC-003"), count("audit_verdicts", 2, ac_id="AC-001")],
        severity="blocking", status="fail", entities=["AC-001", "AC-003"],
        population={"table": "acceptance_criteria", "rows": 3, "scoped": True}),
    "readiness:phase:slices-closed": ex(
        "trial", [up(NEW_SLICE), up({**NEW_SLICE, "lifecycle_status": "Implemented"})], "slices-closed", scope="phase",
        rid="PH-1", ready=False,
        before=[has("slices", {"id": "SL-001"}, lifecycle_status="Approved")],
        severity="blocking", status="fail", entities=["SL-001", "SL-002"],
        population={"table": "slices", "rows": 3, "scoped": True}),
    "readiness:phase:wbs-done": ex(
        "trial", [up(wbs("WBS-002", phase_id="PH-1"), wbs("WBS-003", slice_id="SL-002"))], "wbs-done",
        scope="phase", rid="PH-1", ready=False,
        before=[has("wbs_items", {"id": "WBS-003"}, phase_id=None, slice_id="SL-002")],
        severity="blocking", status="fail", entities=["WBS-002", "WBS-003"],
        population={"table": "wbs_items", "rows": 3, "scoped": True}),
    "readiness:phase:defects-closed": ex(
        "trial", [up(defect("DEF-002", "critical", found_in="SL-002"), defect("DEF-003", "high", found_in="PH-1"))],
        "defects-closed", scope="phase", rid="PH-1", ready=False, before=[count("defects", 3)],
        severity="blocking", status="fail", entities=["DEF-002", "DEF-003"],
        population={"table": "defects", "rows": 3, "scoped": False}),
    "readiness:phase:defects-minor": ex(
        "trial", [up(defect("DEF-002", "low", found_in="SL-002"), defect("DEF-003", "medium", found_in="PH-1"))],
        "defects-minor", scope="phase", rid="PH-1", before=[count("defects", 3)],
        severity="advisory", status="fail", entities=["DEF-002", "DEF-003"],
        population={"table": "defects", "rows": 3, "scoped": False}),
    "readiness:slice:acs-met": ex(
        "trial", [av({"ac_id": "AC-003", "verdict": "Met", "evidence": "It ran."}),
                  av({"ac_id": "AC-003", "verdict": "Not-met", "evidence": "It failed."})],
        "acs-met", scope="slice", rid="SL-002", ready=False, before=[count("audit_verdicts", 2, ac_id="AC-003")],
        severity="blocking", status="fail", entities=["AC-003"],
        population={"table": "acceptance_criteria", "rows": 2, "scoped": True}),
    "readiness:slice:wbs-done": ex(
        "trial", [up(wbs("WBS-002", slice_id="SL-001", lifecycle_status="Approved")),
                  up(wbs("WBS-002", slice_id="SL-001", lifecycle_status="Review"))],
        "wbs-done", scope="slice", rid="SL-001", ready=False,
        before=[has("wbs_items", {"id": "WBS-002"}, lifecycle_status="Review")],
        severity="blocking", status="fail", entities=["WBS-002"],
        population={"table": "wbs_items", "rows": 2, "scoped": True}),
    "readiness:slice:defects-closed": ex(
        "trial", [up(defect("DEF-002", "high", found_in="SL-001"))], "defects-closed", scope="slice", rid="SL-001",
        ready=False, before=[has("defects", {"id": "DEF-002"}, lifecycle_status="Open")],
        severity="blocking", status="fail", entities=["DEF-002"],
        population={"table": "defects", "rows": 2, "scoped": False}),
    "readiness:slice:defects-minor": ex(
        "trial", [up(defect("DEF-002", "medium", found_in="SL-001"))], "defects-minor", scope="slice", rid="SL-001",
        ready=True, before=[has("defects", {"id": "DEF-002"}, lifecycle_status="Open")],
        severity="advisory", status="fail", entities=["DEF-002"],
        population={"table": "defects", "rows": 2, "scoped": False}),
    "readiness:slice:execution-plan-approved": ex(
        "trial", [up({"type": "execution-plan", "id": "EP-001", "slice_id": "SL-001", "plan": "1. Read the inbox."})],
        "execution-plan-approved", scope="slice", rid="SL-001", ready=True,
        before=[has("execution_plans", {"id": "EP-001"}, lifecycle_status="Draft")],
        severity="advisory", status="fail", entities=["EP-001"],
        population={"table": "execution_plans", "rows": 1, "scoped": False}),
}
