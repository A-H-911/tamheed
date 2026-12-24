"""The bytes and the shape of the file, and each example against the EXACT list of the rule."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path("C:/Users/ahammo/Repos/tamheed")
sys.path.insert(0, str(REPO / "tests" / "tamheed_md"))
import census_tool as ct  # noqa: E402
import fixtures  # noqa: E402

raw = (REPO / "tamheed_md/census/readiness_a.json").read_bytes()
d = json.loads(raw)
assert b"\r" not in raw and raw.endswith(b"}\n") and not raw.endswith(b"\n\n")
assert raw.decode("utf-8") == json.dumps(d, ensure_ascii=False, indent=2) + "\n"
KEYS = {"id", "engine_source", "page", "helpers", "scope", "severity", "population", "test", "special_statuses", "constants", "example"}
assert all(set(e) == KEYS for e in d["entries"]) and len({e["id"] for e in d["entries"]}) == 25

# exact comparison: census_tool's `contains` is a subset test
real, seen = ct.check_result, {}
def keep(result, expect):
    seen["r"] = ct.normalize(result)
    return real(result, expect)
ct.check_result = keep
built, bad = {}, 0
for e in d["entries"]:
    assert not ct.run_example(e["example"], built)
    want = e["example"]["expect"]["result"]
    if "rules" in want:
        w = want["rules"][0]
        h = next(r for r in seen["r"]["rules"] if r["rule"] == w["rule"])
        same = all(sorted(h[k]) == sorted(v) if k == "entities" else h[k] == v for k, v in w.items())
        same = same and h["severity"] == e["severity"]
    else:
        (name, w), = want["gates"].items()
        same = all(h == v for k, v in w.items() for h in [seen["r"]["gates"][name][k]])
    bad += not same
    if not same:
        print("NOT EXACT", e["id"])
print("shape ok,", len(d["entries"]), "examples compared exactly,", bad, "differ")
