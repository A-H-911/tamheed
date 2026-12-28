"""Cross-check the hand-written codec goldens against the scratch reference (ref.py).

usage: python check_goldens.py <repo-root>
Prints the name of each case that differs, never a value.
"""
import json
import sys
from pathlib import Path

repo = Path(sys.argv[1])
sys.path.insert(0, str(repo))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
import tamheed_md as md  # noqa: E402

golden = repo / "tests" / "tamheed_md" / "golden"
bad = 0


def same(a: object, b: object) -> bool:
    return json.dumps(a) == json.dumps(b) and type(a) is type(b)


values = json.loads((golden / "values.json").read_text(encoding="utf-8"))["cases"]
for case in values:
    want = md.Written(case["form"], case["text"])
    got = ref.encode(case["value"], case["sql_type"])
    try:
        back = ref.decode(want, case["sql_type"])
    except ref.Refused as exc:
        back = f"REFUSED: {exc}"
    if got != want or not same(back, case["value"]):
        bad += 1
        print("values:", case["name"], "| form", got.form, "vs", want.form,
              "| text equal", got.text == want.text, "| decode ok", same(back, case["value"]),
              "| lens", len(got.text), len(want.text))

attrs = json.loads((golden / "attrs.json").read_text(encoding="utf-8"))["cases"]
for case in attrs:
    want = md.Written(case["form"], case["text"])
    got = ref.encode_attr(case["value"])
    try:
        back = ref.decode_attr(want)
    except ref.Refused as exc:
        back = f"REFUSED: {exc}"
    if got != want or not same(back, case["value"]):
        bad += 1
        print("attrs:", case["name"], "| form", got.form, "vs", want.form,
              "| text equal", got.text == want.text, "| decode ok", same(back, case["value"]),
              "| lens", len(got.text), len(want.text))

refused = json.loads((golden / "refused.json").read_text(encoding="utf-8"))["cases"]
for case in refused:
    w = md.Written(case["form"], case["text"])
    try:
        if case["kind"] == "column":
            ref.decode(w, case["sql_type"])
        else:
            ref.decode_attr(w)
    except ref.Refused:
        continue
    bad += 1
    print("refused: NOT refused:", case["name"])

names = [c["name"] for c in values] + [c["name"] for c in attrs] + [c["name"] for c in refused]
dupes = {n for n in names if names.count(n) > 1}
print("cases:", len(values), len(attrs), len(refused), "| differ:", bad, "| names used twice in one list:",
      sum(1 for lst in (values, attrs, refused) for n in {c["name"] for c in lst}
          if [c["name"] for c in lst].count(n) > 1))
for path in sorted(golden.glob("*.json")):
    raw = path.read_bytes()
    print(path.name, "CR" if b"\r" in raw else "lf-only", "BOM" if raw.startswith(b"\xef\xbb\xbf") else "no-bom")
