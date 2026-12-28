import json
from pathlib import Path
p=Path(__file__).with_name("build.py"); s=p.read_text(encoding="utf-8")
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
r('line(501, P(FMT,','line(501, P(OPS,'); r('line(584, P(FMT,','line(584, P(OPS,')
r('and write each finding as a `Proposed` row with its file and line in `source_span`."','and write each finding with its file and line in `source_span`. Never write one as `Approved` or `Implemented`."')
r("On a confirm it makes a package with `Proposed` rows, and it names","On a confirm it makes a package in which no row is `Approved` or `Implemented`. It names")
r('"Write each row that you take from code as `Proposed`. Only the operator approves it."','"Never write a row that you take from code as `Approved` or `Implemented`. Only the operator approves it."')
r("Read `data/trace-edges.md`, and keep the rows whose id has the prefix of the family.","Read the `Links` list and the reference cells in each file under `data/<table>/`. `families` in `reference/rules.json` gives the table of each family.")
p.write_text(s,encoding="utf-8",newline="\n")
