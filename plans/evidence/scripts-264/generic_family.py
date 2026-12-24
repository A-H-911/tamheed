"""Plan 264, question 3: does a family that the engine does not have go through the writer and
the reader, from made-up rules alone? Prints counts only.

usage: python generic_family.py <repo-root>
"""
import copy
import json
import sys
import tempfile
from pathlib import Path

repo = Path(sys.argv[1])
sys.path.insert(0, str(repo))
sys.path.insert(0, str(repo / "tests" / "tamheed_md"))
import fixtures  # noqa: E402
from tamheed_md import Snapshot, facts, mdparse, mdrender, source  # noqa: E402

rules = copy.deepcopy(facts.rules())
TABLE = "zz_gadgets"
rules["columns"][TABLE] = [
    {"name": "id", "type": "TEXT", "notnull": True, "pk": True, "default": None},
    {"name": "title", "type": "TEXT", "notnull": True, "pk": False, "default": None},
    {"name": "rank", "type": "INTEGER", "notnull": False, "pk": False, "default": None},
    {"name": "about", "type": "TEXT", "notnull": False, "pk": False, "default": None},
    {"name": "custom_attributes", "type": "TEXT", "notnull": False, "pk": False, "default": None},
]
rules["families"].append({"type": "gadget", "table": TABLE, "label": "Gadgets", "prefix": "ZZ", "class": "Optional"})
rules["references"].append({"table": TABLE, "column": "about", "target": "entity_index", "in_links": True})
rules["references"].sort(key=lambda r: (r["table"], r["column"]))

with tempfile.TemporaryDirectory() as tmp:
    snapshot = source.read(fixtures.sparse(Path(tmp) / "store"))
    some_id = next(rows[0]["id"] for table, rows in snapshot.tables.items()
                   if rows and "id" in rows[0] and table in {f["table"] for f in rules["families"]})
    tables = dict(snapshot.tables)
    tables[TABLE] = [
        {"id": "ZZ-001", "title": "A short title", "rank": 7, "about": some_id, "custom_attributes": None},
        {"id": "ZZ-002", "title": "A long title.\n\nWith a second paragraph and a `code` span.", "rank": None,
         "about": None, "custom_attributes": json.dumps({"k": [1, "1", True]}, ensure_ascii=False)},
    ]
    made = Snapshot(tables, snapshot.left_out, {**snapshot.registry_status, TABLE: "registered"})
    files = mdrender.render(made, rules)
    out = Path(tmp) / "out"
    for path, data in files.items():
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        (out / path).write_bytes(data)
    (out / "reference").mkdir(exist_ok=True)
    (out / "reference" / "rules.json").write_bytes(
        (json.dumps(rules, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    back = mdparse.parse(out)
    blocks = mdparse.built(out)

mine = [p for p in files if f"/{TABLE}" in p]
same = back[TABLE] == tables[TABLE] and [[type(v) for v in r.values()] for r in back[TABLE]] == \
    [[type(v) for v in r.values()] for r in tables[TABLE]]
print("files of the made-up family:", len(mine), "| rows read back equal, with type:", same,
      "| built blocks of it:", sum(1 for k in blocks if f"/{TABLE}" in k),
      "| all other tables equal:", all(back[t] == tables[t] for t in tables if t != TABLE))
