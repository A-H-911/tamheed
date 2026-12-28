"""Plan 264, the M1 stop: three versions of one family table of the field copy, for the
operator's eyes. Writes into a vault copy in the scratchpad only. Prints counts only.

usage: python -I mock_tables.py <repo-root> <field-package-copy> <vault-copy> <table>
"""
import re
import sys
from pathlib import Path

repo, package, vault, table = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
sys.path.insert(0, str(repo))
from tamheed_md import file_name, is_simple, source  # noqa: E402

UNSAFE = set("|`<[]\\")


def preview(text: str, width: int) -> str:
    """The first line, each unsafe or control character as a space, runs of spaces as one, then the width."""
    line = "".join(" " if ch in UNSAFE or ord(ch) < 32 else ch for ch in text.split("\n", 1)[0])
    return re.sub(" +", " ", line).strip(" ")[:width].strip(" ")


rows = {row["id"]: row for row in source.read(package).tables[table]}
lines = (vault / "data" / f"{table}.md").read_text(encoding="utf-8").split("\n")
header = next(i for i, line in enumerate(lines) if line.startswith("| id |"))
at = [c.strip() for c in lines[header].strip("|").split("|")].index("title")
by_name = {file_name(i): r for i, r in rows.items()}
out = {"now": [], "preview-80": [], "token-and-preview-60": []}
changed = 0
for i, line in enumerate(lines):
    line = line.replace(f"]({table}/", f"](../data/{table}/")
    if i <= header + 1 or not line.startswith("|"):
        for name in out:
            out[name].append(line)
        continue
    cells = line.split(" | ")
    name = re.search(r"\]\(\.\./data/[a-z_]+/([^)]+)\.md\)", cells[0]).group(1).replace("%25", "%")
    title = by_name[name]["title"]
    target = re.search(r"\((\.\./data/[^)]+)\)", cells[0]).group(1)
    out["now"].append(line)
    if isinstance(title, str) and not is_simple(title):
        changed += 1
        for key, text in (("preview-80", preview(title, 80) + "\u2026"),
                          ("token-and-preview-60", "(long) " + preview(title, 60) + "\u2026")):
            out[key].append(" | ".join(cells[:at] + [f"[{text}]({target})"] + cells[at + 1:]))
    else:
        out["preview-80"].append(line)
        out["token-and-preview-60"].append(line)
(vault / "mock").mkdir(exist_ok=True)
for key, text in out.items():
    (vault / "mock" / f"{table}-{key}.md").write_text("\n".join(text), encoding="utf-8", newline="\n")
print(f"{table}: {len(rows)} rows, {changed} title cells changed, 3 files in mock/")
