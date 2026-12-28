"""Plan 264, M1: the field store's copy through reader, writer and Markdown reader.
Prints counts, names of tables and times only. Never a value of a row.

usage: python -I acmp_roundtrip.py <repo-root> <package-copy> [<out-dir to keep>]
"""
import sys
import tempfile
import time
from pathlib import Path

repo, package = Path(sys.argv[1]), Path(sys.argv[2])
keep = Path(sys.argv[3]) if len(sys.argv) > 3 else None
sys.path.insert(0, str(repo))
from tamheed_md import facts, mdparse, mdrender, source  # noqa: E402

clock = time.perf_counter()
try:
    snapshot = source.read(package)
except (source.WrongShape, source.Moved) as stop:
    sys.exit(f"source.read refused: {type(stop).__name__}: {ascii(str(stop))}")
t_read = time.perf_counter() - clock
rules = facts.rules()
rows = sum(len(v) for v in snapshot.tables.values())
print(f"read: {rows} rows in {len(snapshot.tables)} tables, {len(snapshot.left_out)} left-out items,"
      f" {t_read:.1f} s")

clock = time.perf_counter()
try:
    files = mdrender.render(snapshot, rules)
except ValueError as stop:
    sys.exit(f"render refused: {ascii(str(stop))[:600]}")
t_render = time.perf_counter() - clock
size = sum(len(b) for b in files.values())
print(f"render: {len(files)} files, {size / 1e6:.1f} MB, longest path {max(map(len, files))},"
      f" {t_render:.1f} s")

with tempfile.TemporaryDirectory() as tmp:
    out = keep or Path(tmp)
    for path, data in files.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    ref = out / "reference"
    ref.mkdir(exist_ok=True)
    import json
    (ref / "rules.json").write_bytes(
        (json.dumps(rules, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    clock = time.perf_counter()
    try:
        back = mdparse.parse(out)
    except mdparse.Malformed as stop:
        sys.exit(f"parse refused: {stop.file} line {stop.line}: {ascii(stop.reason)[:200]}")
    t_parse = time.perf_counter() - clock
    clock = time.perf_counter()
    blocks = mdparse.built(out)
    t_built = time.perf_counter() - clock

differ = []
for table in sorted(set(back) | set(snapshot.tables)):
    a, b = snapshot.tables.get(table), back.get(table)
    if a is None or b is None or len(a) != len(b):
        differ.append((table, "row count"))
        continue
    for x, y in zip(a, b):
        if list(x.items()) != list(y.items()) or [type(v) for v in x.values()] != [type(v) for v in y.values()]:
            differ.append((table, "a row"))
            break
print(f"parse: {sum(len(v) for v in back.values())} rows, {t_parse:.1f} s | built blocks: {len(blocks)},"
      f" {t_built:.1f} s")
print("tables that differ:", differ)
big = sorted(((len(b), p.rsplit('/', 1)[0]) for p, b in files.items()), reverse=True)[:3]
print("largest files (bytes, folder):", big)
