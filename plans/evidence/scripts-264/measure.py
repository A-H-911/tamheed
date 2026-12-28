"""Measure the open grammar points of plan 264 on a store copy. Prints counts only, never row text.

usage: python -I measure.py <repo-root> <data-dir>
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

repo, data_dir = Path(sys.argv[1]), Path(sys.argv[2])
sys.path[:0] = [str(repo / "plugins" / "tamheed" / "server"), str(repo / "plugins" / "tamheed" / "db")]
import store  # noqa: E402
import tamheed_server as srv  # noqa: E402

conn = store.load(data_dir)
tables = store._tables(conn)
CONTROL = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u2028\u2029]")
RESERVED = {'""', "(long)", "(fenced)", "(fields)"}


def why_not_simple(v: str) -> list[str]:
    out = []
    if not 1 <= len(v) <= 120:
        out.append("length")
    if "\n" in v:
        out.append("newline")
    for ch, name in (("|", "pipe"), ("`", "backtick"), ("<", "lt"), ("[", "lbracket"),
                     ("]", "rbracket"), ("\\", "backslash"), ("\t", "tab")):
        if ch in v:
            out.append(name)
    if v != v.strip(" "):
        out.append("edge-space")
    if CONTROL.search(v):
        out.append("control")
    if v in RESERVED:
        out.append("reserved")
    return out


print("rows per store:", sum(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables))

# (a) label columns: how many are not simple, and why
label_cols = ("title", "term", "heading", "name", "label")
reasons, total_labels, only_tick_lt = Counter(), 0, 0
for t in tables:
    cols = store._columns(conn, t)
    for c in (c for c in cols if c in label_cols):
        for (v,) in conn.execute(f"SELECT {c} FROM {t} WHERE {c} IS NOT NULL"):
            total_labels += 1
            why = why_not_simple(v)
            reasons.update(why)
            if why and set(why) <= {"backtick", "lt"}:
                only_tick_lt += 1
            if why:
                reasons["ANY"] += 1
print("labels:", total_labels, "not simple:", reasons["ANY"], "only backtick or lt:", only_tick_lt)
print("label reasons:", dict(reasons))

# (a2) every TEXT value: the share of each form
forms = Counter()
marker = 0
for t in tables:
    info = conn.execute(f"PRAGMA table_info({t})").fetchall()
    for _cid, name, ctype, *_ in info:
        if ctype != "TEXT" or name == "custom_attributes":
            continue
        for (v,) in conn.execute(f"SELECT {name} FROM {t} WHERE typeof({name}) = 'text'"):
            if "<!-- tamheed:" in v:
                marker += 1
            if CONTROL.search(v):
                forms["fenced-control"] += 1
            elif why_not_simple(v):
                why = set(why_not_simple(v))
                forms["long-only-backtick-lt" if why <= {"backtick", "lt"} else "long"] += 1
            else:
                forms["simple"] += 1
print("text values by form:", dict(forms), "with marker text:", marker)

# (b) typeof over INTEGER columns
odd = Counter()
for t in tables:
    for _cid, name, ctype, *_ in conn.execute(f"PRAGMA table_info({t})").fetchall():
        for typ, n in conn.execute(f"SELECT typeof({name}), COUNT(*) FROM {t} GROUP BY 1"):
            want = {"INTEGER": {"integer", "null"}, "TEXT": {"text", "null"}}[ctype]
            if typ not in want:
                odd[f"{t}.{name}:{ctype}->{typ}"] += n
print("values whose storage class is not the declared one:", dict(odd))

# (c) custom_attributes: objects, non-objects, key shapes
objects = nonobjects = bad_key_objects = keys = bad_keys = 0
value_kinds = Counter()
for t in tables:
    if "custom_attributes" not in store._columns(conn, t):
        continue
    for (v,) in conn.execute(f"SELECT custom_attributes FROM {t} WHERE custom_attributes IS NOT NULL"):
        attrs = srv._attrs(v)
        if attrs is None:
            nonobjects += 1
            continue
        objects += 1
        bad = [k for k in attrs if why_not_simple(k)]
        keys += len(attrs)
        bad_keys += len(bad)
        bad_key_objects += bool(bad)
        for val in attrs.values():
            lit = json.dumps(val, ensure_ascii=False)
            if isinstance(val, str) and ("\n" in val or len(lit) > 120):
                value_kinds["string-long"] += 1
            elif len(lit) <= 120:
                value_kinds["inline-" + type(val).__name__] += 1
            else:
                value_kinds["fenced-" + type(val).__name__] += 1
print("custom_attributes: objects", objects, "non-objects", nonobjects, "keys", keys,
      "keys not simple", bad_keys, "objects with one", bad_key_objects)
print("custom field values:", dict(value_kinds))

# (d) the Links list: edges out, edges in, references in (with and without the journal)
read, skipped = srv._fk_columns(conn)
ids = [r[0] for r in conn.execute("SELECT id FROM entity_index")]
size = Counter()
size_all = Counter()
for a, b in conn.execute("SELECT from_id, to_id FROM trace_edges"):
    for x in (a, b):
        size[x] += 1
        size_all[x] += 1
for table, col in read:
    for (target,) in conn.execute(f"SELECT {col} FROM {table} WHERE {col} IS NOT NULL"):
        size[target] += 1
        size_all[target] += 1
for table, col in skipped:
    for (target,) in conn.execute(f"SELECT {col} FROM {table} WHERE {col} IS NOT NULL"):
        size_all[target] += 1


def summary(c: Counter) -> str:
    vals = sorted(c.values())
    if not vals:
        return "none"
    return (f"entities with links {len(vals)} of {len(ids)}, max {vals[-1]}, "
            f"p99 {vals[int(len(vals) * 0.99)]}, median {vals[len(vals) // 2]}, total {sum(vals)}")


print("links, journal columns skipped:", summary(size))
print("links, journal columns included:", summary(size_all))

# (e) ids that are not safe as a file name, and the longest id
unsafe = sum(1 for i in ids if not re.fullmatch(r"[A-Za-z0-9._-]+", i) or i.endswith("."))
print("ids:", len(ids), "need encoding:", unsafe, "longest:", max(map(len, ids), default=0))
print("registry rows with custom_attributes:",
      conn.execute("SELECT COUNT(*) FROM entity_types WHERE custom_attributes IS NOT NULL").fetchone()[0])
print("omission reasons over 120 chars:",
      conn.execute("SELECT COUNT(*) FROM omissions WHERE LENGTH(reason) > 120").fetchone()[0],
      "of", conn.execute("SELECT COUNT(*) FROM omissions").fetchone()[0])
