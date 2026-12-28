from pathlib import Path
p = Path(__file__).parent / "build.py"
s = p.read_text(encoding="utf-8")
PAIRS = [
    ("In this folder, write one in the `event_type` cell only when a step of this guide tells\"\n     \" you to, in the same change as that step.",
     "In this folder, write one only when a step of this guide tells\"\n     \" you to. Write it in the same change as that step."),
    ("The write must\"\n     \" leave ten content cells as they are: `title`",
     "That write\"\n     \" must not change the content of a stored lesson. The content is ten cells: `title`"),
    ("While it is in one\"\n     \" of them, a change of `kind`, `title`, `detail`, `workaround`, `tool_path`, `tool_or_rule` or `confirmed_by` needs\"\n     \" that word too.",
     "While it is in one\"\n     \" of them, a change of seven cells needs that word too. They are `kind`, `title`, `detail`, `workaround`,\"\n     \" `tool_path`, `tool_or_rule` and `confirmed_by`."),
]
for old, new in PAIRS:
    assert s.count(old) == 1, old[:70]
    s = s.replace(old, new)
p.write_text(s, encoding="utf-8", newline="\n")
