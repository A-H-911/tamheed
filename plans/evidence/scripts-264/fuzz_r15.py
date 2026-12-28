"""Plan 264, ruling 15: one-line changes to an exported folder of format 2, through `validate` with a
snapshot, `validate` with the folder alone, and (for each 25th change) `rebuild` on a copy.
`validate` reads raw text of a changed file by itself (reference cells, built blocks), so it
must give a Report for each change and never raise. Prints counts and exception names only.

usage: python fuzz_validate.py <repo-root> [<files per kind>]
"""
import collections
import sys
import tempfile
from pathlib import Path

repo = Path(sys.argv[1])
per_kind = int(sys.argv[2]) if len(sys.argv) > 2 else 2
sys.path.insert(0, str(repo))
sys.path.insert(0, str(repo / "tests" / "tamheed_md"))
import fixtures  # noqa: E402
import shutil

from tamheed_md import export, rebuild, validate  # noqa: E402

CHANGES = {
    "space after": lambda line: line + " ",
    "space before": lambda line: " " + line,
    "one more cell": lambda line: line + " x |" if line.startswith("|") else line + "|",
    "no last bar": lambda line: line[:-1] if line.endswith("|") else line + "x",
    "no first bar": lambda line: line[1:] if line.startswith("|") else "|" + line,
    "broken link": lambda line: line.replace("](", "] (", 1) if "](" in line else line.replace(" ", "", 1),
    "left out": lambda line: line.replace(") |", " (left out) |", 1) if line.endswith(") |") else line + " (left out)",
    "delete": None,
    "twice": lambda line: line + "\n" + line,
}

codes, raised, clean = collections.Counter(), collections.Counter(), collections.Counter()
alone, rebuilt, count = collections.Counter(), collections.Counter(), [0]
with tempfile.TemporaryDirectory() as tmp:
    package = fixtures.full(Path(tmp) / "store")
    out = Path(tmp) / "out"
    export.export_data(package, out)
    snapshot = export.read_store(package)
    assert validate.validate_snapshot(out, snapshot).code == 0
    picked: list[Path] = []
    seen: collections.Counter = collections.Counter()
    for path in sorted(out.rglob("*.md")):
        kind = path.parent.name if path.parent.name != "data" else path.name
        text = path.read_text(encoding="utf-8")
        wanted = ("](" in text and seen[kind] < per_kind) or kind in ("trace-edges.md", "package.md")
        if wanted and (kind not in seen or "(left out)" in text or seen[kind] < per_kind):
            seen[kind] += 1
            picked.append(path)
    picked = picked[:40]
    for path in picked:
        original = path.read_bytes()
        lines = original.decode("utf-8").split("\n")
        for at in range(0, len(lines), 3):
            for name, change in CHANGES.items():
                new = lines[:at] + ([] if change is None else [change(lines[at])]) + lines[at + 1:]
                path.write_bytes("\n".join(new).encode("utf-8"))
                try:
                    code = validate.validate_snapshot(out, snapshot).code
                    codes[code] += 1
                    alone[validate.validate(out).code] += 1
                    count[0] += 1
                    if count[0] % 25 == 0:
                        copy = Path(tmp) / "copy"
                        shutil.copytree(out, copy)
                        result = rebuild.rebuild(copy)
                        rebuilt[result.code] += 1
                        if result.code == 0 and validate.validate(copy).code != 0:
                            rebuilt["not clean after rebuild"] += 1
                        shutil.rmtree(copy)
                    line = lines[at]
                    kind = ("empty" if not line else "marker" if line.startswith("<!--") else
                            "delimiter" if set(line) <= set("|-: ") else "row" if line.startswith("|") else "text")
                    if code == 0:
                        clean[f"{name} / {kind}"] += 1
                except Exception as error:  # the point of the run: no change may raise
                    raised[f"{type(error).__name__} on '{name}' in {path.parent.name}/"] += 1
        path.write_bytes(original)
    assert validate.validate_snapshot(out, snapshot).code == 0
print("files changed:", len(picked), "| changes:", count[0], "| with a snapshot, by code:", dict(codes))
print("the folder alone, by code:", dict(alone), "| rebuild on a copy:", dict(rebuilt))
print("clean by change and line kind:", dict(sorted(clean.items())))
print("raised:", sum(raised.values()), dict(raised.most_common(12)))
