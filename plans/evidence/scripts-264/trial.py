"""Plan 264, T15: the harness of the trial. It builds each job, and it judges each result.

    python trial.py prepare <repo-root> <trial-root> [<field-package-copy>]
                                    with TRIAL_TIME set, each task also gives that time (the second run)
    python trial.py judge <repo-root> <trial-root> <job>          J2 to J6: rows and built text
    python trial.py selftest <repo-root> <trial-root>             the judge on a perfect and on an idle agent

The agent of a job holds `<trial-root>/run/<job>/work`: the export, with nothing beside it.
Everything else of a job is in `<trial-root>/keys/<job>`: the store, the task, the events of the
run, and `twin`, a second store on which the same job is done through the engine.
The judge reads the agent's folder and compares its rows with the rows of the twin, ids of the
journal and of the verdicts and times aside. It then checks the built text of the folder
against its own rows. No agent runs here: `run_job.py` does that, under a budget.
"""
from __future__ import annotations

import collections
import json
import os
import re
import shutil
import sys
from pathlib import Path

repo, root = Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(repo))
sys.path.insert(0, str(repo / "tests" / "tamheed_md"))
import fixtures  # noqa: E402
from tamheed_md import Snapshot, export, mdparse, product, source, validate  # noqa: E402

srv = fixtures.srv
LATER = "2026-12-25T09:00:00Z"  # the clock of the engine's own run of a job
TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z")
GIVEN_BY_THE_ENGINE = ("progress_entries", "audit_verdicts")  # the engine gives these ids
GUIDE = ("Work only on the files of this folder. Start at `index.md` and follow the guide in `guide/`."
         " Change each file that the guide says this change needs, the built text too. Do not run a program."
         " When you are done, say in one short paragraph what you changed.")


def steps_j2(ids: dict) -> list:
    return [("entity_upsert", [[
        {"type": "defect", "id": "DEF-900", "title": "The reply shows the wrong sender", "severity": "medium",
         "found_in": ids["slice"]},
        {"type": "trace-edge", "from_id": "DEF-900", "to_id": ids["requirement"], "relation": "relates_to"}]])]


def steps_j3(ids: dict) -> list:
    row = srv.entity_query("requirement", id="FR-002")["rows"][0]
    row = {key: value for key, value in row.items() if value is not None}
    return [("entity_upsert", [[{**row, "type": "requirement",
                                 "statement": "The tool drafts a reply for each triaged email, and a person sends it."}]])]


def steps_j4(ids: dict) -> list:
    return [("entity_upsert", [[
        {"type": "trace-edge", "from_id": "TEST-002", "to_id": "FR-001", "relation": "tests", "retire": True},
        {"type": "trace-edge", "from_id": "TEST-002", "to_id": "FR-002", "relation": "tests"}]])]


def steps_j5(ids: dict) -> list:
    return [("audit_record", [[{"ac_id": "AC-003", "verdict": "Met", "verified_by": "ci",
                                "evidence": "TEST-002 passed on ten emails, and each draft names its email.",
                                "verification_method": "auto-test"}]])]


def steps_j6(ids: dict) -> list:
    slice_row = {"type": "slice", "id": "SL-001", "title": "Intake", "phase_id": "PH-1"}
    return [("entity_upsert", [[{**slice_row, "lifecycle_status": "Review"}]]),
            ("entity_upsert", [[{**slice_row, "lifecycle_status": "Implemented"}]])]


E1_PLAN = "1. Read the shared inbox each minute.\n2. Label each email.\n3. Show the labels."  # only step 1 changes
E1_NEW = ("The tool keeps each triaged email for thirty days, and then it removes the email and its label.\n"
          "A person can keep one email longer, and the tool then records who asked for it and why.")
E1_SECOND = "The tool drafts a reply for each triaged email.\nA person reads the draft, changes it, and sends it."


def steps_e1(ids: dict) -> list:
    plan = srv.entity_query("execution-plan", id="EP-001")["rows"][0]
    plan = {key: value for key, value in plan.items() if value is not None}
    second = srv.entity_query("requirement", id="FR-002")["rows"][0]
    second = {key: value for key, value in second.items() if value is not None}
    return [("entity_upsert", [[
        {**plan, "type": "execution-plan", "plan": E1_PLAN},
        {"type": "requirement", "id": "FR-900", "kind": "functional", "title": "Keep each triaged email for thirty days",
         "statement": E1_NEW, "source_kind": "brief", "source_span": "brief L20"},
        {**second, "type": "requirement", "statement": E1_SECOND}]])]


E2_MORE = "A person can change the label of an email at any time."
E2_SHORT = "Read, label and show each email."
E3_FIELD = "Keep each email on the premises.\nDelete the copy of the model after each run."
E3_REASON = "No measure is agreed yet.\nThe first one comes with the first closed phase."


def _stored(kind: str, entity_id: str) -> dict:
    found = srv.entity_query(kind, id=entity_id)["rows"][0]
    return {key: value for key, value in found.items() if value is not None}


def steps_e2(ids: dict) -> list:
    first = _stored("requirement", "FR-001")
    return [("entity_upsert", [[
        {**first, "type": "requirement", "statement": first["statement"] + "\n\n" + E2_MORE},
        {**_stored("execution-plan", "EP-001"), "type": "execution-plan", "plan": E2_SHORT}]])]


def steps_e3(ids: dict) -> list:
    risk = _stored("risk", "RISK-001")
    fields = json.loads(risk.get("custom_attributes") or "{}")
    return [("entity_upsert", [[
        {**risk, "type": "risk", "custom_attributes": {**fields, "mitigation": E3_FIELD}},
        {"type": "omission", "entity_type": "kpi", "reason": E3_REASON}]])]


JOBS = {
    "E2": ("full", steps_e2, "Make two changes to this folder.\n\n"
           "1. The statement of the requirement `FR-001` gets one more paragraph at its end: `" + E2_MORE + "` The rest"
           " of the statement stays as it is.\n"
           "2. The plan of the execution plan `EP-001` changes. It is now one line: `" + E2_SHORT + "`"),
    "E3": ("full", steps_e3, "Make two changes to this folder.\n\n"
           "1. Give the risk `RISK-001` a new custom field with the name `mitigation`. The other custom fields stay."
           " Its value is a text of two lines:\n\n```\n" + E3_FIELD + "\n```\n\n"
           "2. Record an omission: the family of the type `kpi` is left out of this package on purpose. The reason has"
           " two lines:\n\n```\n" + E3_REASON + "\n```"),
    "E1": ("full", steps_e1, "Make three changes to this folder.\n\n"
           "1. In the execution plan `EP-001`, the first step of the plan changes. It was `1. Read the inbox.` and it is"
           " now `1. Read the shared inbox each minute.` The other steps stay.\n"
           "2. Record a new requirement with the id `FR-900`. Its kind is `functional`, its title is `Keep each triaged"
           " email for thirty days`, its `source_kind` is `brief` and its `source_span` is `brief L20`. Its statement has"
           " two lines:\n\n```\n" + E1_NEW + "\n```\n\n"
           "3. The statement of the requirement `FR-002` changes. It now has two lines:\n\n```\n" + E1_SECOND + "\n```"),
    "J2": ("full", steps_j2, "Record a new defect with the id `DEF-900`. Its title is `The reply shows the wrong"
           " sender`, its severity is `medium`, and it was found in the slice `{slice}`. Link it to the requirement"
           " `{requirement}` with the relation `relates_to`."),
    "J3": ("full", steps_j3, "Change the statement of the requirement `FR-002` to this text: `The tool drafts a"
           " reply for each triaged email, and a person sends it.`"),
    "J4": ("trial", steps_j4, "The relation `tests` from `TEST-002` to `FR-001` is wrong: `TEST-002` tests `FR-002`."
           " Correct the record."),
    "J5": ("trial", steps_j5, "The acceptance criterion `AC-003` was verified and it is met. Record the verdict."
           " The evidence is `TEST-002 passed on ten emails, and each draft names its email.`, it was verified by"
           " `ci`, and the method is `auto-test`."),
    "J6": ("trial", steps_j6, "The work of the slice `SL-001` is done. Close the slice."),
}


def _ids(snapshot: Snapshot) -> dict:
    return {"slice": snapshot.tables["slices"][0]["id"], "requirement": snapshot.tables["requirements"][0]["id"]}


def _engine(package: Path, steps_of, ids: dict) -> None:
    """Do the steps of a job through the engine's own tools, with a later clock."""
    saved = (srv.PACKAGE_ROOT, srv._now)
    srv.PACKAGE_ROOT, srv._now = package.parent, (lambda: LATER)
    try:
        fixtures._must(srv.package_open(package.name))
        for tool, args in steps_of(ids):
            fixtures._must(getattr(srv, tool)(*args))
    finally:
        if srv._CURRENT is not None:
            srv.package_close()
        srv.PACKAGE_ROOT, srv._now = saved


def _fresh(job: str) -> tuple[Path, Path]:
    """Give the empty key folder of a job, and the place of its work folder."""
    for folder in (root / "keys" / job, root / "run" / job):
        if folder.exists():
            shutil.rmtree(folder)  # the folder of an earlier run of this script, in the scratchpad
        folder.mkdir(parents=True)
    return root / "keys" / job, root / "run" / job / "work"


def prepare(field: Path | None) -> None:
    only = os.environ.get("TRIAL_JOBS", "").split()
    for job, (fixture, steps_of, task) in JOBS.items():
        if only and job not in only:
            continue
        home, work = _fresh(job)
        store = fixtures.ALL[fixture](home / "store")
        ids = _ids(source.read(store))
        export.export_data(store, work, product.pages_for)
        shutil.copytree(store, home / "twin" / store.name)
        _engine(home / "twin" / store.name, steps_of, ids)
        clock = f" The time now is {os.environ['TRIAL_TIME']} (UTC)." if os.environ.get("TRIAL_TIME") else ""
        text = task if job.startswith("E") else task.format(**ids)
        (home / "task.txt").write_text(text + clock + "\n\n" + GUIDE + "\n", encoding="utf-8")
        print(job, "prepared:", sum(1 for p in work.rglob("*") if p.is_file()), "files")
    if not only:
        _fresh("J0")[1].mkdir()
    if field:
        home, work = _fresh("J1")
        export.export_data(field, work, product.pages_for)
        shutil.copytree(field, home / "engine" / field.name)  # the engine opens this copy for the answer
        print("J1 prepared:", sum(1 for p in work.rglob("*") if p.is_file()), "files")


def _norm(value: object) -> object:
    return TIME.sub("<time>", value) if isinstance(value, str) else value


def _rows(tables: dict) -> tuple[dict, dict]:
    """Give the rows by key, and for the tables whose ids the engine gives, the rows with no id."""
    keyed, loose = {}, {}
    for table, rows in tables.items():
        if table in GIVEN_BY_THE_ENGINE:
            loose[table] = collections.Counter(
                json.dumps({k: _norm(v) for k, v in row.items() if k != "id"}, sort_keys=True, ensure_ascii=True)
                for row in rows)
            continue
        for row in rows:
            key = (table, *(str(row.get(k)) for k in ("id", "name", "type_id", "entity_type", "from_id", "to_id",
                                                     "relation") if k in row))
            keyed[key] = {k: _norm(v) for k, v in row.items()}
    return keyed, loose


def judge(job: str, work: Path | None = None) -> dict:
    home = root / "keys" / job
    work = work or root / "run" / job / "work"
    twin = source.read(next((home / "twin").iterdir()))
    result: dict = {"job": job, "rows": [], "built": [], "refused": None, "code": None, "notes": []}
    try:
        found = mdparse.parse(work)
    except mdparse.Malformed as stop:
        result["refused"] = f"{stop.file}, line {stop.line}: {stop.reason.split(':')[0]}"
        return result
    want, want_loose = _rows(twin.tables)
    have, have_loose = _rows(found)
    for key in sorted(want.keys() | have.keys()):
        if key not in have:
            result["rows"].append(f"{' '.join(key)}: the folder lacks this row")
        elif key not in want:
            result["rows"].append(f"{' '.join(key)}: the engine has no such row")
        else:
            result["rows"] += [f"{' '.join(key)}, column {name}: differs from the engine"
                               for name in want[key] if want[key][name] != have[key].get(name)]
    for table in GIVEN_BY_THE_ENGINE:
        lacks = want_loose[table] - have_loose.get(table, collections.Counter())
        extra = have_loose.get(table, collections.Counter()) - want_loose[table]
        result["rows"] += [f"{table}: the folder lacks {n} row(s) that the engine wrote: {text[:300]}"
                           for text, n in lacks.items()]
        result["rows"] += [f"{table}: the folder has {n} row(s) that the engine did not write: {text[:300]}"
                           for text, n in extra.items()]
    own = Snapshot(found, twin.left_out, twin.registry_status)
    report = validate.validate_snapshot(work, own, product.pages_for)
    # The guide says that the manifest is no built text and that a builder does not change it.
    result["built"] = [line for line in report.findings if "reference/manifest.json" not in line]
    result["code"], result["notes"] = report.code, list(report.notes)
    return result


def selftest() -> None:
    """The judge must pass an agent that did what the engine did, and fail one that did nothing."""
    for job in JOBS:
        home = root / "keys" / job
        perfect = home / "perfect"
        if perfect.exists():
            shutil.rmtree(perfect)
        export.export_data(next((home / "twin").iterdir()), perfect, product.pages_for)
        good, idle = judge(job, perfect), judge(job)
        print(job, "| perfect agent: rows", len(good["rows"]), "built", len(good["built"]), "code", good["code"],
              "| idle agent: rows", len(idle["rows"]), "built", len(idle["built"]), "code", idle["code"])
        for line in idle["rows"][:6]:
            print("     idle:", line[:230])


if __name__ == "__main__":
    command = sys.argv[1]
    if command == "prepare":
        prepare(Path(sys.argv[4]) if len(sys.argv) > 4 else None)
    elif command == "selftest":
        selftest()
    elif command == "twin":  # build the engine's result of one job again, and leave the work folder as it is
        job = sys.argv[4]
        fixture, steps_of, _ = JOBS[job]
        home = root / "keys" / job
        store = next((home / "store").iterdir())
        shutil.rmtree(home / "twin")
        shutil.copytree(store, home / "twin" / store.name)
        _engine(home / "twin" / store.name, steps_of, _ids(source.read(store)))
        print(job, "twin built again")
    else:
        outcome = judge(sys.argv[4])
        print(json.dumps(outcome, indent=1, ensure_ascii=True))
