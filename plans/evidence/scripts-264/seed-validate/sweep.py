"""Mechanical sweeps over every line and cell of data/, plus calls that seed.py does not make."""
import collections
import json
import pathlib
import re
import shutil
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import seed  # noqa
from seed import HERE, S, export, validate  # noqa


def mask(t):
    """For each line: is it an empty line between two parts?"""
    MARK = "\x00OUT"
    return [ln == MARK for ln in seed.outside(t, [MARK]).split("\n")[:-1]]


def changes(rel, t):
    ls = t.split("\n")[:-1]
    out = mask(t)
    j = lambda x: "\n".join(x) + "\n"
    for i, ln in enumerate(ls):
        pre, post = ls[:i], ls[i + 1:]
        if ln == "":
            k = "L" if out[i] else "F"
            yield k, "delete empty", i, j(pre + post)
            yield k, "double empty", i, j(pre + ["", ""] + post)
            continue
        yield "F", "delete line", i, j(pre + post)
        yield "F", "double line", i, j(pre + [ln, ln] + post)
        yield "F", "append Z", i, j(pre + [ln + "Z"] + post)
        yield "F", "prepend space", i, j(pre + [" " + ln] + post)
        if post and post[0] not in ("", ln) and not (rel.endswith("trace-edges.md") and i > 3):
            yield "F", "swap with next", i, j(pre + [post[0], ln] + post[1:])
        if ln.startswith("|") and ln.endswith("|"):
            cells = ln.split("|")[1:-1]
            for c, cell in enumerate(cells):
                for new in (" %s " % S, "  ", ' "" ', " " + cell.strip() + "z ", " RPT-001 (left out) "):
                    if new.strip() != cell.strip():
                        yield "F", "cell -> " + new.strip()[:3], i, j(pre + ["|" + "|".join(cells[:c] + [new] + cells[c + 1:]) + "|"] + post)
        for m in re.finditer(r"\]\(((?:\.\./)?)([a-z_]+)/", ln):
            for fam in ("risks", "tests", "progress_entries"):
                if fam != m.group(2):
                    yield "F", "link folder", i, j(pre + [ln[:m.start(2)] + fam + ln[m.end(2):]] + post)


def job(args):
    store, rel, w = args
    snap = export.read_store(HERE / store / store)
    vals = seed.values(snap)
    out = HERE / "work" / ("s%d" % w)
    shutil.copytree(HERE / store / "out", out)
    good = (out / rel).read_bytes()
    n, bad = collections.Counter(), []
    for kind, what, i, text in changes(rel, good.decode("utf-8")):
        if text.encode() == good:
            continue
        (out / rel).write_bytes(text.encode("utf-8"))
        try:
            r = validate.validate_snapshot(out, snap)
            code, f = r.code, "\n".join(r.findings)
        except BaseException as e:
            code, f = "CRASH", type(e).__name__
        n[kind, what, code] += 1
        issue = []
        if code != {"F": 1, "L": 0}[kind]:
            issue.append("code %s for %s" % (code, kind))
        lk = [v for v in [S, *vals] if v in f]
        if lk and rel != "data/trace-edges.md":
            issue.append("leak")
        if code == 1 and rel not in f:
            issue.append("not named")
        if any(not re.fullmatch(r"[ -~]*", x) for x in f.split("\n")):
            issue.append("not ascii")
        if issue:
            bad.append((store, rel, i + 1, what, issue))
    (out / rel).write_bytes(good)
    if validate.validate_snapshot(out, snap).code != 0:
        bad.append((store, rel, 0, "restored folder not clean", []))
    shutil.rmtree(out)
    return n, bad


def attempt(label, want, fn):
    try:
        r = fn()
        got, f = r.code, [ascii(x)[:200] for x in r.findings[:3]]
    except BaseException as e:
        got, f = "CRASH " + type(e).__name__, [traceback.format_exc()[-300:]]
    print("OK  " if got == want else "LOOK", label, "| want", want, "| got", got, "|", f if got != want else "")


def calls():
    full, host = HERE / "full", HERE / "hostile"
    snap = export.read_store(full / "full")
    v, vs = validate.validate, validate.validate_snapshot
    attempt("validate by package", 0, lambda: v(full / "out", full / "full"))
    attempt("str paths", 0, lambda: v(str(full / "out"), str(full / "full")))
    attempt("other store", 1, lambda: v(host / "out", full / "full"))
    attempt("other store, reverse", 1, lambda: v(full / "out", host / "hostile"))
    attempt("no such package", 2, lambda: v(full / "out", full / "nothing"))
    attempt("no such folder", 2, lambda: v(full / "nothing", full / "full"))
    attempt("folder is a file", 2, lambda: v(full / "out/reference/rules.json", full / "full"))
    e = HERE / "work" / "empty"
    e.mkdir(parents=True, exist_ok=True)
    attempt("empty folder", 2, lambda: v(e, full / "full"))
    # a broken store
    p2 = HERE / "work" / "pkg" / "full"
    shutil.copytree(full / "full", p2)
    q = p2 / "data" / "requirements.jsonl"
    b = q.read_bytes()
    q.write_bytes(b + b"{not json\n")
    attempt("store: not JSON", 2, lambda: v(full / "out", p2))
    q.write_bytes(b.replace(b"Draft a reply", b"Draft b reply"))
    attempt("store: a value changed after the export", 1, lambda: v(full / "out", p2))
    q.write_bytes(b)
    (p2 / "data" / "extra.jsonl").write_bytes(b"{}\n")
    attempt("store: unknown jsonl", 2, lambda: v(full / "out", p2))
    # pages
    pages = lambda s: {"index.md": b"# Index\n\ntext\n", "guide/format.md": b"# Format\n"}
    o = HERE / "work" / "pages"
    export.export_data(full / "full", o, pages)
    attempt("pages: clean", 0, lambda: vs(o, snap, pages))
    attempt("pages: folder has pages, none asked", 1, lambda: vs(o, snap))
    attempt("pages: asked, folder has none", 1, lambda: vs(full / "out", snap, pages))
    for lab, rel, new, want in [("CRLF", "index.md", b"# Index\r\n\r\ntext\r\n", 0), ("word", "index.md", b"# Index\n\ntaxt\n", 1),
                                ("empty line", "index.md", b"# Index\n\n\ntext\n", 1), ("BOM", "index.md", b"\xef\xbb\xbf# Index\n\ntext\n", 1),
                                ("no newline", "guide/format.md", b"# Format", 1), ("not UTF-8", "guide/format.md", b"# Format\xff\n", 1)]:
        old = (o / rel).read_bytes()
        (o / rel).write_bytes(new)
        attempt("pages: " + lab, want, lambda: vs(o, snap, pages))
        (o / rel).write_bytes(old)
    (o / "guide/extra.md").write_bytes(b"x\n")
    attempt("pages: extra page", 1, lambda: vs(o, snap, pages))
    (o / "guide/extra.md").unlink()
    (o / "guide/format.md").rename(o / "guide/Format.md")
    attempt("pages: letter case", 1, lambda: vs(o, snap, pages))
    # nesting depths
    d = HERE / "work" / "deep"
    shutil.copytree(host / "out", d)
    hs = export.read_store(host / "hostile")
    p = d / "data/requirements/FR-039.md"
    old = p.read_bytes()
    for n in (30, 63, 64, 65, 500, 990, 3000, 20000):
        x = b"0"
        t = ("[\n" + "\n".join("  " * k + "[" for k in range(1, n)) + "\n" if n < 1000 else "[" * n) + ("]" * n)
        p.write_bytes(old.replace(b'"a\\n<!-- tamheed:x"', t.encode()))
        attempt("depth %d in a field block" % n, 1, lambda: vs(d, hs))
        body = json.dumps(json.loads("[" * n + "]" * n), indent=2) if n < 900 else None
        if body:
            p.write_bytes(old.replace(b'"a\\n<!-- tamheed:x"', body.encode()))
            attempt("depth %d in a field block, well written" % n, 1, lambda: vs(d, hs))
    p.write_bytes(old)
    r = d / "reference/rules.json"
    old = r.read_bytes()
    for n in (100, 900, 1100, 3000, 10000, 50000):
        r.write_bytes(old.replace(b"{", b'{"x": ' + b"[" * n + b"]" * n + b",", 1))
        attempt("rules.json: extra key of depth %d" % n, 1, lambda: vs(d, hs))


def main():
    w = HERE / "work"
    if w.exists():
        shutil.rmtree(w)
    w.mkdir()
    calls()
    jobs = []
    for store in ("full", "hostile", "behind"):
        for p in sorted((HERE / store / "out" / "data").rglob("*.md")):
            jobs.append((store, p.relative_to(HERE / store / "out").as_posix(), len(jobs)))
    # one entity file of each family of behind is enough
    total, bad = collections.Counter(), []
    with ProcessPoolExecutor(12) as ex:
        for n, b in ex.map(job, jobs):
            total += n
            bad += b
    print("files", len(jobs), "runs", sum(total.values()))
    for k, v in sorted(total.items(), key=str):
        print("  ", k, v)
    print("issues", len(bad))
    kinds = collections.defaultdict(list)
    for b in bad:
        kinds[b[3], tuple(b[4])].append(b[:3])
    for k, v in kinds.items():
        print(k, len(v), v[:6])
    shutil.rmtree(w)


if __name__ == "__main__":
    main()
