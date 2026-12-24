from pathlib import Path

P = Path(__file__).with_name("build.py")
FIXES = [
    ("Each family has the column `last_referenced`, and only `work_bind` fills it. A null says that no binding named the \"\n"
     "      \"entity. A later write of the row that omits the column keeps the time.",
     "Each family has the column `last_referenced`. The engine itself fills it only in `work_bind`. `entity_upsert` accepts \"\n"
     "      \"a value from a caller, but it never asks for one. A later write that omits the column keeps the time."),
    ("null. No later write changes a row: a correction is a new row that names the old one in `corrects`.",
     "null. `progress_update` never changes a row that exists: a correction is a new row that names the old one in \"\n"
     "      \"`corrects`. Only a binding can write `last_referenced` on an old row."),
    ("Never change or remove an old file of this folder.",
     "Never remove an old file of this folder, and change only its `last_referenced`, for a binding."),
    ("`audit_record` appends one verdict row for each item and never changes an older verdict.",
     "`audit_record` appends one verdict row for each item, and it never changes a verdict that exists."),
    ("the engine fills an empty `confirmed_at` with \"\n", None),
    ("The store refuses the removal of a recorded standup report that another report depends on.",
     "The store refuses the removal of a recorded standup report in three cases. Another report names it as its base, or "
     "it corrects a report that still exists, or a later daily report exists."),
    ("For each one, read the verdict file with the highest number. When every one is `Met`, \"",
     "For each one, take the verdicts whose `ac_id` names it, and read the one with the highest number. A criterion with no "
     "verdict is not `Met`. When every one is `Met`, \""),
    ('has("progress_entries", {}, id="PE-<n>", event_type="forced-override", subject_id="SL-002",',
     'has("progress_entries", {}, id="PE-<n>", event_type="forced-override", subject_id="SL-002",\n'
     '                    entry="FORCED transition: SL-002 -> Implemented past blocking readiness failures (acs-met (1))"\n'
     '                          " — operator-confirmed override",'),
]
text = P.read_text(encoding="utf-8")
for old, new in FIXES:
    if new is None:
        continue
    assert text.count(old) == 1, (old[:50], text.count(old))
    text = text.replace(old, new)

# the feedback entry, whole: the condition reads the write, not the stored cell
start = text.index('      "When a feedback row moves from `Proposed`')
end = text.index('      ex("full", [up(FB)]')
text = text[:start] + '''      "When a feedback row becomes `Confirmed` from `Proposed` or `Rejected`, or starts as `Confirmed`, the engine writes the "
      "date of today in `confirmed_at`. It does so when the write gives no date, and it then replaces an older stored date. "
      "The form is `YYYY-MM-DD`, in UTC. A date that the write gives stays.",
      "When you write `Confirmed` in `lifecycle_status` of `data/feedback/<id>.md`, and the old status was `Proposed` or "
      "`Rejected`, also write `confirmed_at`. Write the date that the operator gave, or the date of today in UTC, with the "
      "form `YYYY-MM-DD`. Do not keep the date of an earlier confirmation." + BUILT,
''' + text[end:]
P.write_text(text, encoding="utf-8", newline="\n")
