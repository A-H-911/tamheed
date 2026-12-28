"""Build tamheed_md/census/readiness_a.json and the scratch prose file for the lint."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path("C:/Users/ahammo/Repos/tamheed")
sys.path.insert(0, str(REPO))
import tamheed_md  # noqa: E402

tamheed_md.use_engine()
import tamheed_server as srv  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = REPO / "tamheed_md" / "census" / "readiness_a.json"
DONE = ["Implemented", "Superseded", "Obsolete", "Rejected"]
TODAY = {"name": "today", "value": "the date in UTC as `YYYY-MM-DD`, which you supply"}
DATE_PART = {"name": "characters of `expires` that the comparison reads", "value": 10}

NULLS = ("An empty cell means no value. The cell `\"\"` holds the empty text, and here that counts as a value.")


def upsert(*rows):
    return {"tool": "entity_upsert", "args": {"entities": list(rows)}}


def audit(*rows):
    return {"tool": "audit_record", "args": {"verdicts": [dict(zip(("ac_id", "verdict", "evidence"), r)) for r in rows]}}


def edge(a, b, r):
    return {"type": "trace-edge", "from_id": a, "to_id": b, "relation": r}


def req(i, **more):
    return {"type": "requirement", "id": i, "kind": "functional", "title": f"Requirement {i}",
            "source_kind": "brief", "source_span": "brief L1", **more}


def waiver_text(rule: str) -> list[dict]:
    return [
        {"status": "waived", "condition":
            f"A record in `data/waivers/` counts for this rule when its `rule` is exactly `{rule}` and it has not expired."
            " With an id in `applies_to`, it takes that id out of the failed list."
            " With an empty `applies_to`, it takes every id out of the failed list."
            " Report each such id with the id of its waiver under `waived`."
            " The result is `waived` when no failed id remains. A waived rule does not block."
            " The result stays `fail` while one failed id remains."
            " A waiver changes nothing when the rule has no failed id."},
        {"status": "an expired waiver", "condition":
            "A waiver has expired when `expires` holds a value whose first 10 characters sort before today's date."
            " Compare the two as text. Today's date is the date in UTC as `YYYY-MM-DD`, and you supply it."
            " A waiver still counts on the day that it names. An empty `expires` cell means that it never expires. The cell `\"\"` means that it has expired."
            " An expired waiver changes no result. Report it apart from the rules."},
        {"status": "a waiver with a reference that the export left out", "condition":
            "Before you read an empty `applies_to` as the whole rule, look at `left_out` in `reference/manifest.json`."
            " An item there with the table `waivers`, the id of the waiver and the column `applies_to` changes its meaning."
            " That waiver names one standup report. It covers no id of this rule."},
        {"status": "two waivers for one id", "condition":
            "Name the waiver that has the id in `applies_to` before a waiver of the whole rule."
            " Of two waivers with the same `applies_to`, name the last one in the text order of the waiver ids."
            " Of two waivers of the whole rule, name the first one."},
    ]


def empty_text(table: str, etype: str, severity: str) -> list[dict]:
    tail = (" The rule is blocking, so the package is not ready." if severity == "blocking"
            else " The rule is advisory, so this does not change `ready`.")
    return [
        {"status": "indeterminate", "condition":
            f"The folder `data/{table}/` holds no record at all, and `data/omissions.md` has no record for `{etype}`."
            f" The rule then measured nothing.{tail}"
            " A record counts here with any status, so a family of closed records is not empty."},
        {"status": "pass, with the omission", "condition":
            f"The folder `data/{table}/` holds no record, and `data/omissions.md` has a record for `{etype}`."
            " The result is `pass`. Report the family and its `reason` under `omitted`."},
    ]


ENTRIES = []


def rule(name, table, etype, severity, population, test, example_steps, entities, *, helpers=(), constants=(),
         special=(), extra=None, before=(), after=()):
    verdict = ("One failed row makes the package not ready." if severity == "blocking"
               else "A failure never changes `ready`.")
    ENTRIES.append({
        "id": f"rule-{name}", "engine_source": f"readiness:package:{name}", "page": "guide/readiness.md",
        "helpers": ["_readiness_report", *helpers], "scope": "package", "severity": severity,
        "population": population,
        "test": f"{test} {verdict} Beside the result, give the number of all records in the family.",
        "special_statuses": [*special, *empty_text(table, etype, severity), *waiver_text(name)],
        "constants": [*constants, TODAY, DATE_PART],
        "example": {"fixture": "trial", "steps": [*example_steps, {"tool": "readiness_check", "args": {"scope": "package"}}],
                    "before": list(before),
                    "expect": {"ok": True, "result": {**({"ready": False} if severity == "blocking" else {}), "rules": [
                        {"rule": name, "severity": severity, "status": "fail", "entities": entities, **(extra or {})}]}},
                    "after": list(after)}})


def na(column_text: str, severity: str) -> dict:
    return {"status": "indeterminate, with records in the family", "condition":
            f"{column_text} The rule then cannot tell a good record from a bad one. Report `discriminating: false`."
            " With no failed id, the result is `indeterminate` and not `pass`."
            " With a failed id, the result stays `fail`."
            + (" An `indeterminate` result of this blocking rule also makes the package not ready." if severity == "blocking" else "")}


# ------------------------------------------------------------------ the 17 rules

rule("decisions-approved", "decisions", "decision", "blocking",
     "Every record in `data/decisions/`. The rule reads the column `lifecycle_status` only."
     " A disposition or a promotion to an ADR changes nothing.",
     "A decision fails when its `lifecycle_status` is `Proposed`."
     " It passes with `Approved`, `Rejected`, `Superseded`, `Deferred` or `Implemented`."
     " The rule reports the id of each failed decision.",
     [upsert({"type": "decision", "id": "DEC-002", "title": "Keep the mail for one year", "lifecycle_status": "Proposed"})],
     ["DEC-002"], constants=[{"name": "failed statuses", "value": ["Proposed"]}])

rule("adrs-approved", "adrs", "adr", "blocking",
     "Every record in `data/adrs/`. The rule reads the column `lifecycle_status` only.",
     "An ADR fails when its `lifecycle_status` is `Draft` or `Proposed`. It passes with each other status, `Deferred` included."
     " The rule reports the id of each failed ADR.",
     [upsert({"type": "adr", "id": "ADR-0001", "title": "Run the model on the premises", "lifecycle_status": "Draft"},
             {"type": "adr", "id": "ADR-0002", "title": "Store the mail in one table", "lifecycle_status": "Proposed"})],
     ["ADR-0001", "ADR-0002"], constants=[{"name": "failed statuses", "value": ["Draft", "Proposed"]}])

LATEST = ("The latest verdict of a criterion is the record in `data/audit_verdicts/` with the highest number in its id."
          " Look only at the records whose `ac_id` is the criterion. The number is the digits directly after `AV-`."
          " Compare numbers, so `AV-10` is later than `AV-9`. The date in `recorded_at` has no effect."
          " No rule decides between two ids with one number, such as `AV-7` and `AV-07`. Never write such a pair.")

rule("acs-met", "acceptance_criteria", "acceptance-criterion", "blocking",
     "Every record in `data/acceptance_criteria/` with an empty `retired_in` cell."
     " The `lifecycle_status` has no effect. A `Superseded` criterion with an empty `retired_in` cell still counts."
     " A criterion with a value in `retired_in` does not count.",
     f"A criterion passes only when its latest verdict is `Met`. {LATEST}"
     " It fails when it has no verdict, or when the latest verdict is `Partial`, `Not-met` or `Pending`."
     " An old `Met` does not help after a later verdict. The rule reports the id of each failed criterion.",
     [audit(("AC-002", "Not-met", "The draft was empty for two emails."))],
     ["AC-002", "AC-003"], helpers=["v_latest_verdicts"],
     constants=[{"name": "passing verdict", "value": "Met"}, {"name": "verdict order", "value": "the number after `AV-`, the highest is the latest"}],
     special=[{"status": "pass, with every criterion retired", "condition":
               "The family has records, and each of them has a value in `retired_in`. The result is `pass` and not `indeterminate`."}],
     before=[{"table": "audit_verdicts", "where": {"ac_id": "AC-002", "verdict": "Met"}, "count": 1}],
     after=[{"table": "audit_verdicts", "where": {"ac_id": "AC-002"}, "count": 2},
            {"table": "audit_verdicts", "where": {"ac_id": "AC-003"}, "count": 0}])

OPEN_DEF = {"name": "open statuses", "value": ["Open", "In-progress"]}
rule("defects-closed", "defects", "defect", "blocking",
     "Every record in `data/defects/`. The rule reads `lifecycle_status` and `severity`. The cell `found_in` has no effect at package scope.",
     "A defect fails when its `lifecycle_status` is `Open` or `In-progress` and its `severity` is `critical` or `high`."
     " It passes with `Fixed`, `Won't-fix` or `Duplicate`. The rule `defects-minor` reads the other severities."
     " The rule reports the id of each failed defect.",
     [upsert({"type": "defect", "id": "DEF-002", "title": "Two labels on one email", "severity": "high"},
             {"type": "defect", "id": "DEF-003", "title": "The intake stops at night", "severity": "critical", "lifecycle_status": "In-progress"},
             {"type": "waiver", "id": "WVR-001", "rule": "defects-closed", "applies_to": "DEF-002",
              "justification": "The second label is harmless.", "approver": "human:operator", "operator_confirm": True})],
     ["DEF-003"], constants=[OPEN_DEF, {"name": "blocking severities", "value": ["critical", "high"]}],
     extra={"waived": [{"entity": "DEF-002", "waiver": "WVR-001"}], "population": {"table": "defects", "rows": 3, "scoped": False}})

rule("defects-minor", "defects", "defect", "advisory",
     "Every record in `data/defects/`. The rule reads `lifecycle_status` and `severity`.",
     "A defect fails when its `lifecycle_status` is `Open` or `In-progress` and its `severity` is `medium` or `low`."
     " It passes with `Fixed`, `Won't-fix` or `Duplicate`. The rule `defects-closed` reads the other severities."
     " The rule reports the id of each failed defect.",
     [upsert({"type": "defect", "id": "DEF-002", "title": "The label has a wrong colour", "severity": "low"},
             {"type": "defect", "id": "DEF-003", "title": "The list is slow", "severity": "medium", "lifecycle_status": "In-progress"})],
     ["DEF-002", "DEF-003"], constants=[OPEN_DEF, {"name": "minor severities", "value": ["medium", "low"]}])

LEFT_OUT_REF = ("The export leaves out a reference to a standup report, and the cell is then empty."
                " Look at `left_out` in `reference/manifest.json` for the table `{0}`, the id and the column `{1}`."
                " With such an item, read the cell as filled.")

rule("risks-discharged", "risks", "risk", "blocking",
     "Every record in `data/risks/` whose `risk_state` is `open` or `materialized`."
     " A risk with `mitigated`, `retired` or `accepted` does not count. The `lifecycle_status` has no effect."
     " A `Superseded` risk whose `risk_state` is still `open` counts.",
     "A risk fails when its `discharged_by` cell is empty. It passes when the cell holds a link to an entity of any family."
     " The rule does not look at the state or the verdict of that entity."
     " An edge `discharges` in `data/trace-edges.md` is a plan. It does not discharge the risk."
     " The rule reports the id of each failed risk.",
     [upsert({"type": "risk", "id": "RISK-001", "title": "Personal data leaks", "risk_state": "open"},
             {"type": "risk", "id": "RISK-002", "title": "The server is full", "risk_state": "mitigated"},
             edge("AC-001", "RISK-001", "discharges"))],
     ["RISK-001"], helpers=["na_note", "_discharge_candidates", "standup_facts.RISK_UNDISCHARGED", "v_latest_verdicts"],
     constants=[{"name": "live risk states", "value": ["open", "materialized"]}],
     special=[na("The family has records, and no risk of any state has a value in `discharged_by`.", "blocking"),
              {"status": "candidates, a remark beside the result", "condition":
               "For each failed risk, find the edges `discharges` whose `to_id` is the risk."
               " Name the source when it is a criterion with the latest verdict `Met`, or a test with the `verdict` `Pass`."
               " The latest verdict is the one with the highest number after `AV-`."
               " Such a source is a candidate for `discharged_by`. Write it there only on the word of the operator."
               " A candidate does not change the result."},
              {"status": "a reference that the export left out", "condition": LEFT_OUT_REF.format("risks", "discharged_by")}],
     extra={"discriminating": False})

rule("deferred-work-reviewed", "deferred_work", "deferred-work", "advisory",
     "Every record in `data/deferred_work/`. The rule reads the column `lifecycle_status` only.",
     "A row fails when its `lifecycle_status` is `Open` or `Scheduled`. It passes with `Activated`, `Done` or `Won't-do`."
     " The rule cannot judge the text in `activation_trigger`. A person reads it for each listed row."
     " The rule reports the id of each failed row.",
     [upsert({"type": "deferred-work", "id": "DW-001", "title": "Triage attachments", "severity": "low"},
             {"type": "deferred-work", "id": "DW-002", "title": "Triage calendar mail", "severity": "low", "lifecycle_status": "Scheduled"},
             {"type": "deferred-work", "id": "DW-003", "title": "Triage voice mail", "severity": "low", "lifecycle_status": "Done"})],
     ["DW-001", "DW-002"], constants=[{"name": "statuses to judge", "value": ["Open", "Scheduled"]}])

rule("deferred-work-carried", "deferred_work", "deferred-work", "advisory",
     "Every record in `data/deferred_work/` whose `lifecycle_status` is `Activated`. A row with another status does not count.",
     "A row passes when one open work item or more carries it."
     " A work item carries it when `data/trace-edges.md` has a row with the relation `carries`."
     " In that row, `from_id` is a record of `data/wbs_items/` and `to_id` is the deferred row."
     " The work item is open unless its `lifecycle_status` is `Implemented`, `Superseded`, `Obsolete` or `Rejected`."
     " So `Review` and `Deferred` are open. The row fails when it has no such edge, or when every carrier is closed."
     " The rule reports the id of each failed row.",
     [upsert({"type": "deferred-work", "id": "DW-001", "title": "Triage attachments", "severity": "low", "lifecycle_status": "Activated"},
             {"type": "deferred-work", "id": "DW-002", "title": "Triage calendar mail", "severity": "low", "lifecycle_status": "Activated"},
             edge("WBS-001", "DW-001", "carries"))],
     ["DW-001", "DW-002"], constants=[{"name": "closed statuses of a work item", "value": DONE}, {"name": "relation", "value": "carries"}],
     before=[{"table": "wbs_items", "where": {"id": "WBS-001"}, "has": {"lifecycle_status": "Implemented"}}])

rule("open-questions-resolved", "open_questions", "open-question", "advisory",
     "Every record in `data/open_questions/`, except one whose `lifecycle_status` is"
     " `Deferred`, `Rejected`, `Superseded` or `Obsolete`. An `Approved` or `Implemented` question still counts.",
     "A question passes when `resolved_by` holds a link, or when `resolution` holds text."
     " It fails when `resolved_by` is empty and `resolution` is empty, is the empty text or holds spaces only."
     " The engine removes spaces and no other character. A text of tabs or newlines counts as a resolution."
     " The rule reports the id of each failed question.",
     [upsert({"type": "open-question", "id": "OQ-001", "title": "Which languages does the inbox hold?"},
             {"type": "open-question", "id": "OQ-002", "title": "Who reads the drafts?", "resolution": "  "},
             {"type": "open-question", "id": "OQ-003", "title": "Who owns the inbox?", "resolution": "The support lead."})],
     ["OQ-001", "OQ-002"], helpers=["standup_facts.OQ_UNRESOLVED"],
     constants=[{"name": "statuses that do not count", "value": ["Deferred", "Rejected", "Superseded", "Obsolete"]}],
     special=[na("The family has records. No question of any status has a `resolved_by` or a `resolution` that is more than spaces.", "advisory"),
              {"status": "a reference that the export left out", "condition": LEFT_OUT_REF.format("open_questions", "resolved_by")}])

rule("execution-plans-approved", "execution_plans", "execution-plan", "advisory",
     "Every record in `data/execution_plans/`. The rule reads the column `lifecycle_status` only.",
     "A plan passes with `Approved`, `Implemented`, `Superseded` or `Obsolete`."
     " It fails with `Draft`, `Proposed`, `Rejected` or `Deferred`. So a rejected plan stays on the list until it is `Obsolete` or `Superseded`."
     " The rule reports the id of each failed plan.",
     [upsert({"type": "execution-plan", "id": "EP-001", "slice_id": "SL-001", "plan": "1. Read the inbox."},
             {"type": "execution-plan", "id": "EP-002", "slice_id": "SL-002", "plan": "1. Draft the reply.", "lifecycle_status": "Rejected"})],
     ["EP-001", "EP-002"],
     constants=[{"name": "passing statuses", "value": ["Approved", "Implemented", "Superseded", "Obsolete"]}])

LEG = ("Read every row of `data/trace-edges.md` that has the requirement at one end, in either direction and with any relation."
       " The folder of the link at the other end decides the leg.")
LEG_CONST = [{"name": "leg `decision`", "value": ["decisions", "adrs"]}, {"name": "leg `work`", "value": ["wbs_items", "slices"]},
             {"name": "leg `test`", "value": ["tests"]}]
NO_LEG = ("An edge to a phase, a criterion, a scope change or a lesson is not a leg."
          " A reference column, for example `requirement_id` of a criterion, is not a leg."
          " The status of the entity at the other end has no effect.")

rule("requirements-wired", "requirements", "requirement", "advisory",
     "Every record in `data/requirements/` with an empty `retired_in` cell. The value of `mvp` has no effect."
     " The `lifecycle_status` takes no requirement out, so a `Rejected` or `Superseded` one still counts.",
     f"A requirement has three possible legs: `decision`, `work` and `test`. {LEG}"
     " An edge to a decision or an ADR gives the leg `decision`. An edge to a work item or a slice gives `work`. An edge to a test gives `test`."
     f" {NO_LEG} A requirement fails when it has no leg at all."
     " A requirement with the status `Implemented` fails when it lacks one leg or more."
     " The rule reports the id of each failed requirement. Under `missing` it gives the legs that each id lacks.",
     [upsert(req("FR-003"), req("FR-004", lifecycle_status="Approved"), edge("FR-004", "DEC-001", "derives_from"),
             {"type": "acceptance-criterion", "id": "AC-004", "title": "A forwarded email keeps its label", "requirement_id": "FR-004",
              "slice_id": "SL-002", "lifecycle_status": "Approved"}),
      audit(("AC-004", "Met", "It ran on ten emails."))],
     ["FR-003", "FR-004"], helpers=["_requirement_legs", "v_req_links"],
     constants=[*LEG_CONST, {"name": "status that needs the three legs", "value": "Implemented"}],
     special=[{"status": "the same list in the gate report", "condition":
               "The gate report repeats this list under `requirements_unwired`, with the same legs and the same waivers."
               " It is advisory there too. It never fails a gate."}],
     before=[{"table": "requirements", "where": {"id": "FR-004"}, "has": {"lifecycle_status": "Implemented"}}],
     extra={"missing": {"FR-003": ["decision", "work", "test"], "FR-004": ["work", "test"]}})

rule("decisions-look-architectural", "decisions", "decision", "advisory",
     "Every record in `data/decisions/` with an empty `promoted_to` cell and the `lifecycle_status` `Approved` or `Implemented`."
     " A decision that names an ADR in `promoted_to` does not count.",
     "Read the rows of `data/trace-edges.md` that have the decision at one end. A decision fails in two cases."
     " First, a row has the decision in `to_id` and the relation `implements` or `satisfies`. The family of its source has no effect."
     " Second, a row of any relation joins it, in either direction, to an invariant or a constraint. The status of that invariant or constraint has no effect."
     " It passes in each other case. The rule reports the id of each failed decision."
     " A person then decides if the decision needs an ADR. A choice that is hard to reverse and has a wide effect needs one.",
     [upsert({"type": "constraint", "id": "CON-001", "title": "The mail stays on the premises"},
             {"type": "decision", "id": "DEC-002", "title": "Use one local model", "lifecycle_status": "Approved"},
             edge("SL-001", "DEC-001", "implements"), edge("CON-001", "DEC-002", "derives_from"))],
     ["DEC-001", "DEC-002"],
     constants=[{"name": "statuses that count", "value": ["Approved", "Implemented"]},
                {"name": "relations into the decision", "value": ["implements", "satisfies"]},
                {"name": "families at the other end", "value": ["invariants", "constraints"]}])

rule("scope-changes-merged", "scope_changes", "scope-change", "advisory",
     "Every record in `data/scope_changes/`. The rule reads the column `lifecycle_status` only.",
     "A scope change fails when its `lifecycle_status` is `Approved`. It passes with `Proposed` or `Merged`."
     " The rule does not compare the plan with the edges of the scope change. A person sets `Merged` after each target row has its change."
     " The rule reports the id of each failed scope change.",
     [upsert({"type": "scope-change", "id": "SC-001", "decision_ref": "DEC-001", "iteration": 1,
              "description": "The reply draft moves to the second phase.", "lifecycle_status": "Approved"})],
     ["SC-001"], constants=[{"name": "failed statuses", "value": ["Approved"]}])

rule("open-questions-overdue", "open_questions", "open-question", "advisory",
     "Every record in `data/open_questions/` with an empty `resolved_by` cell, an empty `resolution` cell and a value in `due_by`."
     f" {NULLS} So a question with the empty text in `resolution` does not count. The `lifecycle_status` has no effect."
     " A `Deferred` or `Superseded` question still counts.",
     "A question fails when its `due_by` sorts before today's date. Compare the two as text."
     " Today's date is the date in UTC as `YYYY-MM-DD`, and you supply it."
     " A question that is due today passes. A `due_by` that is not a date gives a result with no meaning, so write a date as `YYYY-MM-DD`."
     " The rule reports the id of each failed question.",
     [upsert({"type": "open-question", "id": "OQ-001", "title": "Which languages does the inbox hold?", "due_by": "2026-12-23"},
             {"type": "open-question", "id": "OQ-002", "title": "Who reads the drafts?", "due_by": "2026-12-24"})],
     ["OQ-001"], helpers=["na_note", "_now"],
     special=[na("The family has records, and no question of any status has a value in `due_by`.", "advisory"),
              {"status": "a reference that the export left out", "condition": LEFT_OUT_REF.format("open_questions", "resolved_by")}])

rule("risk-liveness", "risks", "risk", "advisory",
     "Every record in `data/risks/` whose `risk_state` is `open` or `materialized`, and whose `probability` or `impact` is `high`."
     " The `lifecycle_status` has no effect. A risk with `mitigated`, `retired` or `accepted` does not count.",
     f"A risk fails when its `owner` cell is empty or its `response_strategy` cell is empty. It passes when each of the two has a value. {NULLS}"
     " The rule reports the id of each failed risk.",
     [upsert({"type": "risk", "id": "RISK-001", "title": "Personal data leaks", "impact": "high", "owner": "the security lead"},
             {"type": "risk", "id": "RISK-002", "title": "The server is full", "probability": "high", "impact": "low"},
             {"type": "risk", "id": "RISK-003", "title": "The model is slow", "probability": "low", "impact": "low"})],
     ["RISK-001", "RISK-002"], helpers=["na_note"],
     constants=[{"name": "live risk states", "value": ["open", "materialized"]}, {"name": "level that counts", "value": "high"}],
     special=[na("One risk or more is `open` or `materialized`, and none of those has a `probability` or an `impact`.", "advisory"),
              {"status": "indeterminate, with no owner in the family", "condition":
               "The family has records, and no risk of any state has a value in `owner`. Report `discriminating: false`."
               " With no failed id, the result is `indeterminate`. With a failed id, the result stays `fail`."}])

rule("assumptions-current", "assumptions", "assumption", "advisory",
     "Every record in `data/assumptions/` with a value in `validation_date`, except one whose `lifecycle_status` is"
     " `Rejected`, `Superseded` or `Obsolete`. An `Implemented` or `Deferred` assumption counts.",
     "An assumption fails when its `validation_date` sorts before today's date. Compare the two as text."
     " Today's date is the date in UTC as `YYYY-MM-DD`, and you supply it. An assumption whose date is today passes."
     " Write the date as `YYYY-MM-DD`, because the rule cannot read another form. The rule reports the id of each failed assumption.",
     [upsert({"type": "assumption", "id": "ASM-001", "title": "Fewer than 1000 emails each day", "validation_date": "2026-12-23"},
             {"type": "assumption", "id": "ASM-002", "title": "The inbox is in one language", "validation_date": "2026-12-24"})],
     ["ASM-001"], helpers=["na_note", "_now"],
     constants=[{"name": "statuses that do not count", "value": ["Rejected", "Superseded", "Obsolete"]}],
     special=[na("The family has records, and no assumption of any status has a value in `validation_date`.", "advisory")])

rule("hypotheses-measurable", "hypotheses", "hypothesis", "advisory",
     "Every record in `data/hypotheses/`, except one whose `lifecycle_status` is `Draft`, `Rejected`, `Superseded` or `Obsolete`."
     " So a `Proposed`, `Approved`, `Deferred` or `Implemented` hypothesis counts.",
     f"A hypothesis fails when its `metric` cell is empty or its `threshold` cell is empty. It passes when each of the two has a value. {NULLS}"
     " The rule does not judge the text of the two cells. The rule reports the id of each failed hypothesis.",
     [upsert({"type": "hypothesis", "id": "HYP-001", "title": "A small model labels mail well enough", "metric": "share of right labels",
              "lifecycle_status": "Proposed"},
             {"type": "hypothesis", "id": "HYP-002", "title": "People accept the drafts"})],
     ["HYP-001"], constants=[{"name": "statuses that do not count", "value": ["Draft", "Rejected", "Superseded", "Obsolete"]}])


# ------------------------------------------------------------------ the 8 gates

GATE_WAIVER = {"status": "waived", "condition": "Never. A gate has two results, `pass` and `fail`, and a waiver changes neither."}


def gate(name, population, test, steps, result, *, helpers=(), constants=(), special=(), fixture="trial", ready=False, note=None, before=(), after=()):
    if note:
        special = [*special, {"status": "the example shows a pass", "condition": note}]
    entry = {
        "id": f"gate-{name.lower()}", "engine_source": f"gate:{name}", "page": "guide/gates.md",
        "helpers": ["gate_run", *helpers], "scope": "package", "severity": "blocking", "population": population,
        "test": test + " One failure fails the gate. The gate report is ready only when each of the 8 gates passes.",
        "special_statuses": [*special, GATE_WAIVER], "constants": list(constants),
        "example": {"fixture": fixture, "steps": [*steps, {"tool": "gate_run", "args": {}}], "before": list(before),
                    "expect": {"ok": True, "result": {**({} if ready is None else {"ready": ready}), "gates": {name: result}}}, "after": list(after)}}
    ENTRIES.append(entry)


gate("G-IDS",
     "Every reference that the folder holds, and every id."
     " The references are the columns under `references` in `reference/rules.json` and the two ends of each row of `data/trace-edges.md`."
     " The `entity_type` of each record in `data/omissions.md` is one too. A record counts with any status. A retired one counts too."
     " An empty reference cell is not a reference.",
     "Do these checks, because nothing in the folder does them for you:\n\n"
     "1. Each reference cell links to a file that exists.\n"
     "2. When `target` in `reference/rules.json` is a table, the file is in the folder of that table. When it is `entity_index`, any family is right.\n"
     "3. Each end of each edge links to a file that exists.\n"
     "4. Each `entity_type` in `data/omissions.md` has a record in `data/registry.md`.\n"
     "5. Each family with a record has a record of its own in `data/registry.md`.\n"
     "6. No id occurs two times, in one family or in two families.\n"
     "7. The `id` cell of each record agrees with its file name.\n\n"
     "The gate of the engine does checks 1 to 5 with a foreign key check. It also compares an index of all ids with each table, in both directions."
     " The engine refuses a repeated id at the write, so check 6 replaces that refusal. Check 7 is for this folder only."
     " For a broken reference it reports the table, a row number and the target table. It does not report the id, so report the id yourself."
     " For the index it reports the id and the table.",
     [upsert(edge("FR-001", "FR-002", "relates_to"))], {"status": "pass", "failures": []},
     helpers=["ENTITY_TABLES", "entity_index"], fixture="full", ready=True,
     special=[{"status": "the index of ids", "condition":
               "The folder holds no `entity_index`. Make the same list from the `id` cell of each record, with its family."},
              {"status": "a reference that the export left out", "condition":
               "The export empties a reference to a standup report and leaves out its edges."
               " `left_out` in `reference/manifest.json` names them. They are not failures."}],
     note="The tool `entity_upsert` refuses a broken reference, so no write makes a failure to show."
          " A broken reference in a stored row reads `defects row 1 -> entity_index` in the report."
          " A row that the index lacks reads `TEST-002 in tests but not in entity_index`.")

DEC_SET = ["Proposed", "Approved", "Rejected", "Superseded", "Deferred", "Implemented"]
gate("G-DEC-STATUS",
     "Every record in `data/decisions/`. The gate reads the column `lifecycle_status` only.",
     "A decision passes when its `lifecycle_status` is exactly one of the six allowed values. It fails with each other value."
     " `Draft`, `Obsolete` and `Review` fail, although other families allow them. The match is exact, with the same capital letters."
     " The engine does not list an empty status here, because the schema admits none. Count an empty cell as a failure in your own check. The gate reports the id and the wrong value of each failed decision.",
     [upsert({"type": "decision", "id": "DEC-002", "title": "Keep the mail for one year", "lifecycle_status": "Deferred"})],
     {"status": "pass", "failures": []}, constants=[{"name": "allowed statuses", "value": DEC_SET}],
     special=[{"status": "pass, with no decision", "condition": "With no record in the family, the gate passes and gives no warning. The gate `G-SET` finds the empty family."}],
     ready=None,
     note="The schema refuses a wrong status at the write, so no write makes a failure to show."
          " A decision with the status `Draft` reads `DEC-050: 'Draft'` in the report.")

gate("G-REQ-SRC",
     "Every record in `data/requirements/`. A record counts with any status and with any value in `retired_in`.",
     "A requirement passes when `source_kind` has a value and `source_span` has a character that is not a space."
     " It fails when one of the two cells is empty, or when `source_span` is the empty text or holds spaces only."
     " The engine removes spaces and no other character, so it passes a span of tabs or newlines. Treat such a span as a failure in your own check."
     " The gate reports the id of each failed requirement.",
     [upsert(req("FR-003", source_span="   "))], {"status": "fail", "failures": ["FR-003"]},
     constants=[{"name": "allowed values of `source_kind`, by the schema", "value": ["brief", "clarification", "code", "inferred"]}],
     special=[{"status": "pass, with no requirement", "condition": "With no record in the family, the gate passes and gives no warning. The gate `G-SET` finds the empty family."}])

gate("G-TRACE",
     "Every record in `data/requirements/` with `mvp` equal to `1` and an empty `retired_in` cell. The `lifecycle_status` has no effect."
     " A requirement with `mvp` equal to `0` does not count.",
     f"A requirement passes when it has the three legs `decision`, `work` and `test`. {LEG}"
     " An edge to a decision or an ADR gives the leg `decision`. An edge to a work item or a slice gives `work`. An edge to a test gives `test`."
     f" {NO_LEG} A requirement fails when it lacks one leg or more. The gate reports the id of each failed requirement and not the legs.",
     [upsert(req("FR-003", mvp=1), edge("FR-003", "DEC-001", "derives_from"), edge("TEST-001", "FR-003", "tests"))],
     {"status": "fail", "failures": ["FR-003"]}, helpers=["g_trace_failures", "v_req_links"], after=[{"table": "g_trace_failures", "count": 1}], constants=[*LEG_CONST, {"name": "mvp", "value": 1}],
     special=[{"status": "pass, with a warning", "condition":
               "No requirement at all has `mvp` equal to `1`. The gate then looked at nothing, and the report holds a `warning`."
               " Mark the MVP set, unless the package has no scope yet."},
              {"status": "pass, with every MVP requirement retired", "condition":
               "A requirement has `mvp` equal to `1`, and each such requirement has a value in `retired_in`."
               " The gate passes with no warning, although it looked at nothing."}])

ALWAYS = sorted(t for t, _, _, c in srv.BASELINE_ENTITY_TYPES if c == "Always")
gate("G-SET",
     "Every record in `data/registry.md` whose `generation_class` is `Always`. The registry of this folder decides."
     " A family that the registry does not hold is not checked. A family with another class does not count.",
     "A family passes in two cases: it has one record or more, or `data/omissions.md` has a record with its `type_id` in `entity_type`."
     " A record counts with any status, and a retired one counts too. The family fails when it has no record and no omission."
     " To find the folder of a family, read `table` for its `type` under `families` in `reference/rules.json`."
     " The gate reports the `type_id` of each failed family.",
     [upsert({"type": "omission", "entity_type": "risk", "reason": "The team keeps its risks in another register."})],
     {"status": "fail", "failures": [t for t in ALWAYS if t in ("assumption", "constraint", "document-section", "narrative-document", "open-question", "prompt")]},
     helpers=["g_set_failures"],
     after=[{"table": "g_set_failures", "count": 6}, {"table": "g_set_failures", "where": {"type_id": "risk"}, "count": 0}],
     constants=[{"name": "the class that counts", "value": "Always"}, {"name": "families with this class in a new package", "value": ALWAYS}],
     special=[{"status": "pass, by an omission", "condition":
               "The family has no record, and `data/omissions.md` gives a `reason` for it. The schema refuses an empty `reason`."}])

gate("G-PROGRESS",
     "Every record in `data/acceptance_criteria/` with an empty `retired_in` cell. The `lifecycle_status` has no effect.",
     "First look at `data/audit_verdicts/`. With no record there, the gate passes."
     " With one record or more, each criterion of the population needs a record there whose `ac_id` names it."
     " A verdict of any value is enough, `Pending` included. A verdict on a retired criterion also starts the check for all the others."
     " A criterion with no verdict fails. The gate reports the id of each failed criterion."
     " This gate asks only for a verdict. The readiness rule `acs-met` asks for the value `Met`.",
     [audit(("AC-003", "Pending", "The run is planned.")),
      upsert({"type": "acceptance-criterion", "id": "AC-004", "title": "A draft has a greeting", "requirement_id": "FR-002", "slice_id": "SL-002"})],
     {"status": "fail", "failures": ["AC-004"]}, helpers=["g_progress_failures"], after=[{"table": "g_progress_failures", "count": 1}],
     constants=[{"name": "verdicts that count", "value": ["Met", "Partial", "Not-met", "Pending"]}],
     special=[{"status": "pass, with a warning", "condition":
               "No verdict exists, and one criterion or more has an empty `retired_in` cell."
               " The gate then looked at nothing, and the report holds a `warning` with the count of those criteria."},
              {"status": "pass, with no warning", "condition": "No verdict exists, and no criterion has an empty `retired_in` cell."}])

gate("G-COMPLETE",
     "Every text value under `data/`, with these limits:\n\n"
     "1. Read the entity records, `data/omissions.md` and the three columns of `data/trace-edges.md`."
     " Do not read `data/package.md` or `data/registry.md`.\n"
     "2. Leave out each record whose `lifecycle_status` is `Superseded` or `Obsolete`. A `Rejected` record counts. A value in `retired_in` has no effect.\n"
     "3. Leave out the column `custom_attributes` with its fields, the `entry` of a journal record and the `evidence` of a verdict.\n"
     "4. Read the value and not the file. The label lines, the hidden lines and the built text are not values.\n"
     "5. Read only a column whose `type` is `TEXT` under `columns` in `reference/rules.json`. Text in an `INTEGER` column does not count.\n"
     "6. The engine also reads some columns of a standup report. The export has no such record.",
     "Prepare each value first. Replace each part from three backticks to the next three backticks with its newlines only."
     " Then replace each code span in single backticks, on one line, with a space."
     " A fence of tildes stays, and so does a code span that covers two lines. The text after three backticks with no second three also stays.\n\n"
     "A value fails when it holds a placeholder. The whole words `TODO`, `TBD` and `FIXME` are placeholders."
     " So are the text `<placeholder>` and the words `lorem ipsum`."
     " So are two braces around text that holds no closing brace, as in `{{name}}`."
     " Upper case and lower case are equal. A letter, a digit or an underscore beside a whole word prevents the match."
     " So `todo` fails, and `TODOs` and `TODO_x` pass. The gate reports the id, the column and the first match of each value.\n\n"
     "A value also fails when it holds a wrong marker. A marker starts with `[NEEDS-CLARIFICATION` and ends at the next `]`, in any letter case."
     " It is right only in the form `[NEEDS-CLARIFICATION: OQ-001]`. Other text can follow the id."
     " The marker is wrong when the colon and the id do not come directly after the word. It is wrong when the id is not an `OQ-` id."
     " It is wrong when `data/open_questions/` has no such record."
     " It is wrong when the question has a value in `resolution` or `resolved_by`. The empty text counts as a value here."
     " It is wrong when the status of the question is `Superseded`, `Obsolete` or `Rejected`."
     " The gate reports the id, the column and the reason for each wrong marker. A record of `data/omissions.md` has its `entity_type` as its id. A row of `data/trace-edges.md` has its `from_id`.",
     [upsert({"type": "open-question", "id": "OQ-001", "title": "Which languages does the inbox hold?"},
             {"type": "open-question", "id": "OQ-002", "title": "Who owns the inbox?", "resolution": "The support lead."},
             req("FR-003", statement="The reply is polite. TBD"),
             req("FR-004", statement="The reply is in [NEEDS-CLARIFICATION: OQ-001]. The tool strips `TODO`."),
             req("FR-005", statement="The owner is [NEEDS-CLARIFICATION: OQ-002]."),
             req("FR-006", statement="TODO", lifecycle_status="Superseded"))],
     {"status": "fail", "failures": [{"id": "FR-003", "column": "statement", "matched": "TBD"},
                                     {"id": "FR-005", "column": "statement", "marker": "OQ-002 is resolved — remove the marker"}]},
     helpers=["_graded_text", "_strip_code", "_PLACEHOLDER_RE", "_scan_markers", "_MARKER_RE", "_LIVE_ROWS", "_REPORT_COLUMNS"],
     constants=[{"name": "the placeholder pattern, in any letter case", "value": srv._PLACEHOLDER_RE.pattern},
                {"name": "the marker pattern, in any letter case", "value": srv._MARKER_RE.pattern},
                {"name": "the code fence pattern, over lines", "value": srv._CODE_FENCE_RE.pattern},
                {"name": "the code span pattern", "value": srv._INLINE_CODE_RE.pattern},
                {"name": "statuses that do not count", "value": list(srv._RETIRED_STATUSES)},
                {"name": "statuses that make a cited question wrong", "value": ["Superseded", "Obsolete", "Rejected"]},
                {"name": "columns that do not count", "value": ["custom_attributes", "progress_entries.entry", "audit_verdicts.evidence"]}],
     special=[{"status": "pass, with a right marker", "condition":
               "A marker that cites an open question does not fail the gate. The readiness rule `clarifications-open` lists it."
               " A `Deferred` question with no resolution is still open here."},
              {"status": "a reference that the export left out", "condition": LEFT_OUT_REF.format("open_questions", "resolved_by")}])


def ends(rule_):
    if rule_ == "SAME_TYPE":
        return "SAME_TYPE"
    return {side: ("ANY" if kinds is None else sorted(kinds)) for side, kinds in zip(("from", "to"), rule_)}


gate("G-REL",
     "Every row of `data/trace-edges.md` whose two ends exist. A missing end is a failure of the gate `G-IDS`."
     " A row with the relation `relates_to` always passes. The status of the two entities has no effect.",
     "Find the type of each end. The folder of the link gives the table, and `families` in `reference/rules.json` gives the `type` of that table."
     " Then read the relation under `relations` in the same file."
     " The row passes when the type of `from_id` is in the `from` list and the type of `to_id` is in the `to` list."
     " The word `ANY` allows each type. With `SAME_TYPE`, the row passes when the two types are equal."
     " It fails in each other case. A relation that the file does not list also breaks the schema."
     " The gate reports each failed row with its two ids, their types and the relation."
     " The list has the name `mistyped`, and the gate has no `failures` list."
     " To correct a wrong row, remove it and write the row with the right relation. Use `relates_to` only when no typed relation fits.",
     [upsert(edge("DEC-001", "TEST-001", "relates_to"))], {"status": "pass", "mistyped": []},
     helpers=["_edge_rule_violations", "RELATION_RULES"],
     constants=[*({"name": f"relation `{r}`", "value": ends(v)} for r, v in sorted(srv.RELATION_RULES.items())),
                {"name": "relation `relates_to`", "value": "ANY"}],
     special=[{"status": "pass, with no edge", "condition": "With no row in the table, the gate passes and gives no warning."}],
     ready=None,
     note="The tool `entity_upsert` refuses a wrong relation, so no such write makes a failure to show."
          " The tool `package_adopt` writes its rows without that check, so a store can still hold one."
          " A failed row reads `TEST-001 (test) —implements→ FR-001 (requirement)` in the report.")


# ------------------------------------------------------------------ write

OUT.write_bytes((json.dumps({"entries": ENTRIES, "exclusions": []}, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
prose = []
for e in ENTRIES:
    prose += [e["population"], e["test"]]
    prose += [s["status"] + "." for s in e["special_statuses"]] + [s["condition"] for s in e["special_statuses"]]
    prose += [c["name"] + "." for c in e["constants"]]
    prose += [c["value"] + "." for c in e["constants"] if isinstance(c["value"], str) and " " in c["value"] and "\\" not in c["value"]]
(HERE / "prose.md").write_bytes(("\n\n".join(p for p in dict.fromkeys(prose) if p) + "\n").encode("utf-8"))
print(len(ENTRIES), "entries")
