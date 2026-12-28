"""T0's second cross-check (plan 264): the writer of T5 against the private reference.
For each fixture: source.read -> mdrender.render and ref.render -> the same paths, the same bytes.
Prints names and counts only.

usage: python cross_check2.py <repo-root>
"""
import sys
import tempfile
from pathlib import Path

repo = Path(sys.argv[1])
sys.path.insert(0, str(repo))
sys.path.insert(0, str(repo / "tests" / "tamheed_md"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fixtures  # noqa: E402
import ref  # noqa: E402
from tamheed_md import facts, mdrender, source  # noqa: E402

rules = facts.rules()
bad = 0
for name, build in fixtures.ALL.items():
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = source.read(build(Path(tmp)))
    mine, theirs = ref.render(snapshot, rules), mdrender.render(snapshot, rules)
    only = sorted(set(mine) ^ set(theirs))
    differ = sorted(p for p in set(mine) & set(theirs) if mine[p] != theirs[p])
    bad += bool(only or differ)
    print(f"{name}: reference {len(mine)} files, writer {len(theirs)} files,"
          f" in one only: {len(only)}, bytes differ: {len(differ)}",
          [p.encode('ascii', 'replace').decode() for p in (only + differ)[:5]])
print("fixtures with a difference:", bad)
