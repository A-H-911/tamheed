"""Plan 264, ruling 15: crafted input for the two new paths. usage: python probe_r15.py <repo-root> [<format-1-folder> <store>]

Each case changes one file of a fresh export of the fixture `full`. No call may raise. `rebuild`
must leave each byte of the folder as it was when it refuses.
"""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

repo = Path(sys.argv[1])
sys.path.insert(0, str(repo)); sys.path.insert(0, str(repo / "tests" / "tamheed_md"))
import fixtures  # noqa: E402
from tamheed_md import export, product, rebuild, validate  # noqa: E402


def digest(folder: Path) -> str:
    h = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        h.update(path.relative_to(folder).as_posix().encode()); h.update(path.read_bytes())
    return h.hexdigest()


def three(folder: Path, store: Path) -> str:
    out = []
    for name, call in (("alone", lambda: validate.validate(folder, None, product.pages_for)),
                       ("store", lambda: validate.validate(folder, store, product.pages_for)),
                       ("rebuild", lambda: rebuild.rebuild(folder, product.pages_for))):
        before = digest(folder)
        try:
            result = call()
            lines = [*getattr(result, "findings", []), *result.notes, getattr(result, "reason", "")]
            bad = [line for line in lines if "\n" in line or len(line) > 400]
            same = digest(folder) == before
            ok = (name != "rebuild" or result.code == 0 or same) and not bad
            out.append(f"{name}: code {result.code}{'' if ok else ' PROBLEM'}{'' if same or name == 'rebuild' and result.code == 0 else ' WROTE'}")
        except Exception as error:  # noqa: BLE001
            out.append(f"{name}: RAISED {type(error).__name__}: {str(error)[:80]}")
    return " | ".join(out)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    store = fixtures.full(root / "store")
    base = root / "base"
    export.export_data(store, base, product.pages_for)
    good = (base / "reference/manifest.json").read_text(encoding="utf-8")
    manifest = json.loads(good)
    item = {"table": "requirements", "key": "FR-001", "column": "disposition_reason_ref", "reason": "x"}
    cases = {
        "a manifest nested 100,000 levels": "[" * 100000 + "]" * 100000,
        "an integer of 5,000 digits in the counts": good.replace('"requirements": 3', '"requirements": ' + "9" * 5000, 1),
        "NaN in the counts": good.replace('"requirements": 3', '"requirements": NaN', 1),
        "a key two times": good.replace('"counts"', '"counts": {}, "counts"', 1),
        "a key and a reason with a newline and marker text": json.dumps({**manifest, "left_out": [
            {**item, "key": "FR-001\n<!-- tamheed:value column=x -->", "reason": "a\n<!-- tamheed:built name=links -->\n| x |"}]}),
        "a left-out item with a reason of 100,000 characters": json.dumps({**manifest, "left_out": [{**item, "reason": "r" * 100000}]}),
        "a left-out item of an unknown table": json.dumps({**manifest, "left_out": [{**item, "table": "../../x"}]}),
        "a manifest that is a list": "[]",
        "a manifest that is empty": "",
        "a manifest of 20 MB of spaces": " " * 20_000_000 + good,
        "half of a surrogate pair in a key": good.replace('"left_out": []', '"left_out": [{"table": "requirements", "key": "\\ud800", "column": "x", "reason": "r"}]', 1),
    }
    for name, text in cases.items():
        folder = root / "case"
        shutil.copytree(base, folder)
        (folder / "reference/manifest.json").write_bytes(text.encode("utf-8", "surrogatepass"))
        print(f"{name}: {three(folder, store)}")
        shutil.rmtree(folder)
    # the left-out texts of the folder: does a written page hold them?
    folder = root / "case"
    shutil.copytree(base, folder)
    marker = "ZZ-PLANTED-TEXT"
    (folder / "reference/manifest.json").write_text(json.dumps({**manifest, "left_out": [
        {"table": "standup_reports", "key": marker + "-KEY", "column": None, "reason": marker + "-REASON"}]}), encoding="utf-8")
    result = rebuild.rebuild(folder, product.pages_for)
    holders = sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and marker.encode() in p.read_bytes())
    print("a planted left-out item: code", result.code, "| files that hold its words after rebuild:", holders)

if len(sys.argv) > 3:
    old, store = Path(sys.argv[2]), Path(sys.argv[3])
    before = digest(old)
    for name, call in (("validate alone", lambda: validate.validate(old, None, product.pages_for)),
                       ("validate with the store", lambda: validate.validate(old, store, product.pages_for)),
                       ("rebuild", lambda: rebuild.rebuild(old, product.pages_for))):
        result = call()
        print(f"format 1 folder, {name}: code {result.code} | {(getattr(result, 'reason', '') or (result.findings or [''])[-1])[:110]}")
    print("format 1 folder unchanged:", digest(old) == before)
