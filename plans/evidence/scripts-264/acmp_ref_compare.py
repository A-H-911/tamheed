"""Plan 264: the private reference against the writer on the field copy, byte for byte.
Two programs that did not see each other must give the same files. Prints counts only.

usage: python -I acmp_ref_compare.py <repo-root> <field-package-copy> <folder of ref.py>
"""
import collections
import sys
from pathlib import Path

repo, package, scripts = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(repo))
sys.path.insert(0, str(scripts))
import ref  # noqa: E402
from tamheed_md import facts, mdrender, source  # noqa: E402

snapshot = source.read(package)
rules = facts.rules()
mine, theirs = ref.render(snapshot, rules), mdrender.render(snapshot, rules)
only = sorted(set(mine) ^ set(theirs))
differ = sorted(p for p in set(mine) & set(theirs) if mine[p] != theirs[p])
by_folder = collections.Counter(p.rsplit("/", 1)[0] for p in differ)
print(f"reference {len(mine)} files, writer {len(theirs)} files, in one only: {len(only)},"
      f" bytes differ: {len(differ)}", dict(by_folder.most_common(6)))
forms = collections.Counter()
for text in (b.decode("utf-8") for b in mine.values()):
    forms["cells that are a link to a text"] += text.count("\u2026](")  # format 2: a preview ends with this
    forms["(fenced) cells"] += text.count("| (fenced) |")
    forms["(fields) cells"] += text.count("| (fields) |")
    forms["cells with the old word (long)"] += text.count("| (long) |")
    forms["json fences"] += text.count("\n```json\n") + text.count("\n````json\n")
    forms["text fences"] += text.count("\n```text\n") + text.count("\n````text\n")
print("shapes that this store exercises:", dict(forms))
