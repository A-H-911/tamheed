"""Plan 264, the M1 stop: what a preview of a long title would show. Counts only, no text.

usage: python -I measure_titles.py <repo-root> <field-package-copy>
"""
import re
import statistics
import sys
from pathlib import Path

repo, package = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(repo))
from tamheed_md import facts, is_simple, source  # noqa: E402

snapshot = source.read(package)
rules = facts.rules()
families = [f["table"] for f in rules["families"]]
with_title = [t for t in families if any(c["name"] == "title" for c in rules["columns"][t])]
print("families:", len(families), "| with a title column:", len(with_title))
print("families with no title column:", [t for t in families if t not in with_title])

UNSAFE = set("|`<[]\\")


def cut(text: str, width: int) -> str:
    """Rule A: the first line, up to the first unsafe character, then the width."""
    line = text.split("\n", 1)[0]
    for at, ch in enumerate(line):
        if ch in UNSAFE:
            line = line[:at]
            break
    return line[:width].strip(" ")


def replace(text: str, width: int) -> str:
    """Rule B: the first line, each unsafe character replaced by a space, runs of spaces joined, then the width."""
    line = "".join(" " if ch in UNSAFE else ch for ch in text.split("\n", 1)[0])
    return re.sub(" +", " ", line)[:width].strip(" ")


print("\nper family: rows | long cells in the main text column | of them, long titles")
total_long, short_a, short_b, empty_a, empty_b, not_simple_a, not_simple_b = 0, 0, 0, 0, 0, 0, 0
first_unsafe = []
for table in families:
    rows = snapshot.tables[table]
    if table not in with_title or not rows:
        continue
    long_titles = [r["title"] for r in rows if isinstance(r["title"], str) and not is_simple(r["title"])]
    total_long += len(long_titles)
    for text in long_titles:
        a, b = cut(text, 80), replace(text, 80)
        short_a += len(a) < 20
        short_b += len(b) < 20
        empty_a += not a
        empty_b += not b
        not_simple_a += bool(a) and not is_simple(a)
        not_simple_b += bool(b) and not is_simple(b)
        line = text.split("\n", 1)[0]
        hit = next((i for i, ch in enumerate(line) if ch in UNSAFE), None)
        if hit is not None:
            first_unsafe.append(hit)
    if len(rows) >= 150:
        print(f"  {table}: {len(rows)} rows, {len(long_titles)} long titles")
print("\nlong titles in all families:", total_long)
print("rule A (cut at the first unsafe character): preview under 20 characters:", short_a, "| empty:", empty_a,
      "| not simple text:", not_simple_a)
print("rule B (replace each unsafe character by a space): preview under 20 characters:", short_b, "| empty:", empty_b,
      "| not simple text:", not_simple_b)
print("long titles with an unsafe character in the first line:", len(first_unsafe),
      "| of them in the first 20 characters:", sum(1 for h in first_unsafe if h < 20),
      "| in the first 80:", sum(1 for h in first_unsafe if h < 80),
      "| median place:", int(statistics.median(first_unsafe)) if first_unsafe else None)

# The tables with no title: what is their long column?
print("\nfamilies with no title column, rows and the column with the most long cells:")
for table in families:
    if table in with_title:
        continue
    rows = snapshot.tables[table]
    best = max(((sum(1 for r in rows if isinstance(r[c["name"]], str) and not is_simple(r[c["name"]])), c["name"])
                for c in rules["columns"][table] if c["name"] != "custom_attributes"), default=(0, None))
    print(f"  {table}: {len(rows)} rows, column {best[1]} has {best[0]} long cells")
