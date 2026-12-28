from pathlib import Path

p = Path(__file__).with_name("build.py")
t = p.read_text(encoding="utf-8")
PAIRS = [
    ("when the colon and the id do not come directly after the word, or when the id is not an `OQ-` id.",
     "when the colon and the id do not come directly after the word. It is wrong when the id is not an `OQ-` id."),
    ('" The references are the columns under `references` in `reference/rules.json`, the two ends of each row of `data/trace-edges.md`"\n'
     '     " and the `entity_type` of each record in `data/omissions.md`. A record',
     '" The references are the columns under `references` in `reference/rules.json` and the two ends of each row of `data/trace-edges.md`."\n'
     '     " The `entity_type` of each record in `data/omissions.md` is one too. A record'),
]
for a, b in PAIRS:
    if t.count(a) != 1:
        print("MISS", t.count(a), a[:70])
    t = t.replace(a, b)
p.write_bytes(t.encode("utf-8"))
