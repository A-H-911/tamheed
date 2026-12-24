"""T0's cross-check before the writer exists (plan 264): for each fixture,
store -> source.read -> ref.render (the private reference) -> files -> mdparse.parse,
and the rows must equal the snapshot with type. Prints names and counts only.

usage: python cross_check.py <repo-root>
"""
import json
import sys
import tempfile
from pathlib import Path

repo = Path(sys.argv[1])
sys.path.insert(0, str(repo))
sys.path.insert(0, str(repo / "tests" / "tamheed_md"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fixtures  # noqa: E402
import ref  # noqa: E402
from tamheed_md import facts, mdparse, source  # noqa: E402

rules = facts.rules()
bad = 0
for name, build in fixtures.ALL.items():
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = source.read(build(Path(tmp)))
        files = ref.render(snapshot, rules)
        out = Path(tmp) / "out"
        for path, data in files.items():
            target = out / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        (out / "reference").mkdir(parents=True, exist_ok=True)
        (out / "reference" / "rules.json").write_bytes(
            (json.dumps(rules, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
        try:
            tables = mdparse.parse(out)
        except mdparse.Malformed as exc:
            bad += 1
            print(f"{name}: REFUSED file={exc.file!a} line={exc.line} word={str(exc.reason).split(':')[0]!a}")
            continue
        differ = []
        for table, rows in snapshot.tables.items():
            got = tables.get(table)
            if got is None or len(got) != len(rows):
                differ.append(f"{table}: {len(rows)} rows in the store, {None if got is None else len(got)} read")
                continue
            for want, have in zip(rows, got):
                for column, value in want.items():
                    if column not in have or type(have[column]) is not type(value) or have[column] != value:
                        differ.append(f"{table}.{column} of row {list(want.values())[0]!a}")
        bad += bool(differ)
        blocks = mdparse.built(out)
        print(f"{name}: {len(files)} files, {sum(len(r) for r in snapshot.tables.values())} rows,"
              f" {len(blocks)} built blocks, differences: {len(differ)}", differ[:4])
print("fixtures with a difference:", bad)
