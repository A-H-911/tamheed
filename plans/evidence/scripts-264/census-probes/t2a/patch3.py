from pathlib import Path
p = Path(__file__).parent / "build.py"
s = p.read_text(encoding="utf-8")
PAIRS = [
    ("value. Text keeps its double quotes.", "value. In a cell of the field table, text keeps its double quotes."),
    ("Then do the step `lesson-exit-journal`.", "When the\"\n     \" status changes, then do the step `lesson-exit-journal`. A change of `superseded_by` alone adds no journal row."),
    ("When `superseded_by` is\"\n     \" filled, add", "When your change also\"\n     \" writes `superseded_by`, add"),
    ("with what it read at the start of the session. If a file changed since\"\n     \" then,",
     "with what it last read or wrote. If a file changed since\"\n     \" then,"),
    ("\"Each row needs an id that is text. The engine refuses a row with no id,",
     "\"Each entity needs an id that is text. The engine refuses an entity with no id,"),
    (" is there, use the column or choose another name.",
     " is there, use the column or choose another name. For the declaration of a family, compare with the columns of the"
     " family."),
]
for old, new in PAIRS:
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)
p.write_text(s, encoding="utf-8", newline="\n")
