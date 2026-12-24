"""One-time corrections of build.py and probe2.py after the first run."""
from pathlib import Path

HERE = Path(__file__).parent
FIXES = {"build.py": [
    ("ask the operator and get an explicit confirmation.", "ask the operator and wait for the explicit confirmation."),
    ("Text that is not JSON gets the \"\n      \"same refusal.", "The engine refuses text that is not JSON \"\n      \"in the same way."),
    ("and no entity gets a time.", "and the engine then writes no time."),
    ("An approved ADR or criterion gets the time too.", "It writes the time on an approved ADR or criterion too."),
    ("The engine refuses a change of `name`, \"\n      \"`profile`, `package_version`, `created_at` or `custom_attributes`.",
     "The engine refuses a change of `name`. \"\n      \"It refuses each write that names `profile`, `package_version`, `created_at` or `custom_attributes`."),
    ("When a feedback row becomes `Confirmed` and the write gives no `confirmed_at`, the engine writes the date of today. ",
     "When a feedback row moves from `Proposed` or `Rejected` to `Confirmed`, the engine fills an empty `confirmed_at` with "
     "the date of today. A new row that starts as `Confirmed` follows the same rule. "),
    ("in `created_at`, {UTC}. No later write changes it.", "in `created_at`, {UTC}. No later header write changes it."),
    ("the name of the package one time. No later write changes it.", "the name of the package one time. No later header write changes it."),
    ("the profile that its caller chose. No later write changes it.", "the profile that its caller chose. No later header write changes it."),
    ("Then name each failed rule with its count of entities in parentheses, and end with \"\n      \"`— operator-confirmed override`. "
     "With no failed rule, write no such row. The folder has no lock.",
     "Then put the list of the failed rules in parentheses, and end with \"\n      \"`— operator-confirmed override`. "
     "Write each rule as `<rule> (<count of entities>)`, with a semicolon and a space between two rules. For a phase or a "
     "slice that starts as `Implemented`, the list is `born-Implemented (no readiness measured)`. "
     "When an existing one has no failed rule, write no such row. The folder has no lock."),
], "probe2.py": [('"id": "SL-050", "title": "n",', '"id": "SL-050", "title": "n", "phase_id": "PH-1",')]}
for name, pairs in FIXES.items():
    text = (HERE / name).read_text(encoding="utf-8")
    for old, new in pairs:
        assert text.count(old) == 1, (name, old[:40], text.count(old))
        text = text.replace(old, new)
    (HERE / name).write_text(text, encoding="utf-8", newline="\n")
