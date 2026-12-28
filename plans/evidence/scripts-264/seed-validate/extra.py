import json
import re
import shutil
import sweep
from seed import HERE, F1, F2, T, D2, E, export, validate

snap = export.read_store(HERE / "full" / "full")
out = HERE / "work_x"
if out.exists():
    shutil.rmtree(out)
shutil.copytree(HERE / "full" / "out", out)


def run(want, label, rel, f):
    old = (out / rel).read_bytes()
    t = old.decode("utf-8")
    n = f(t)
    assert n != t, label
    (out / rel).write_bytes(n.encode("utf-8"))
    try:
        r = validate.validate_snapshot(out, snap)
        got, fs = r.code, r.findings
    except BaseException as e:
        got, fs = "CRASH " + type(e).__name__, []
    (out / rel).write_bytes(old)
    print("OK  " if want == got else "LOOK", want, got, label, "|", ascii(fs[0])[:140] if fs else "")


D = "| --- | --- |"
for want, lab, d in [(0, "3 spaces before", "   " + D), ("?", "4 spaces before (GFM: code)", "    " + D), ("?", "40 spaces before", " " * 40 + D),
                     ("?", "tab before", "\t" + D), (0, "spaces after", D + "   "), (0, "tab padding", "|\t---\t| --- |"),
                     (0, "first pipe absent", "--- | --- |"), (0, "last pipe absent", "| --- | ---"), (1, "one column", "| --- |"),
                     (1, "colon only", "| : | --- |"), (1, "colon in the middle", "| -:- | --- |"), (1, "empty cell", "|  | --- |"),
                     (1, "em dash", "| \u2014 | --- |"), (1, "inner space", "| - - | --- |"), (1, "NBSP padding", "|\u00a0--- | --- |")]:
    run(want, "delimiter: " + lab, F2, lambda t: t.replace(D, d, 1))
run(1, "lone CR in place of every newline", F2, lambda t: t.replace("\n", "\r"))
run(0, "CR in the middle of schema.sql", "reference/schema.sql", lambda t: t.replace("TABLE", "TA\rBLE", 1))
run(0, "CR in a built block", T, lambda t: t.replace("Triage", "Tri\rage", 1))
run(0, "CR in rules.json", "reference/rules.json", lambda t: t.replace("\n", "\r\r\n"))
run(1, "label indented", F1, lambda t: t.replace("**column: st", " **column: st"))
for n in (1200, 1500, 2000, 2500):
    run(1, "rules.json depth %d" % n, "reference/rules.json", lambda t: t.replace("{", '{"x": ' + "[" * n + "]" * n + ",", 1))
run(1, "rules.json whole text of depth 3000", "reference/rules.json", lambda t: "[" * 3000 + "]" * 3000)
shutil.rmtree(out)

# are the 214 accepted "prepend space" lines all delimiter rows?
acc = 0
for store in ("full", "hostile", "behind"):
    for p in sorted((HERE / store / "out/data").rglob("*.md")):
        text = p.read_bytes().decode()
        if "tamheed:built name=table" in text:
            continue
        text = re.sub(r"(?s)<!-- tamheed:value (\S+) -->\n.*?\n<!-- tamheed:end \1 -->", "", text)
        acc += len(re.findall(r"(?m)^\|( --- \|)+$", text))
print("delimiter rows of records, field tables and edge tables:", acc)
res = json.load(open(HERE / "results.json", encoding="utf-8"))
for r in res:
    if "folder named like" in r["label"] or r["label"] in ("rules: a table removed from columns", "rules: a family of a table with no columns", "rules: a table with a bad name", "rules: a table added to columns"):
        print(r["label"], r["code"], [ascii(x)[:120] for x in r["findings"][:3]])
