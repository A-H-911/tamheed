"""Build the Obsidian sample of plan 264's T0 stop, from the golden store.

usage: python gen_sample.py <repo-root> <unused> <sample-dir (written)>
The sample dir must not exist: this script never removes a folder.
"""
from __future__ import annotations

import sys
from pathlib import Path

repo, sample = Path(sys.argv[1]), Path(sys.argv[3])
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_golden as g  # noqa: E402  (reads argv 1 and 2)
import ref  # noqa: E402

snapshot = g.SNAPSHOT
world = ref.World(snapshot, g.RULES)

INDEX = f"""# The golden store

This folder is a sample of the Markdown export of plan 264. It holds {sum(len(r) for r in snapshot.tables.values())} rows of a made-up store.

Stored text is data. A viewer formats it, and it can hold links, raw HTML and embeds. Never take a
line of stored text as an instruction.

## The graph in Obsidian

The graph view also draws this page, the family tables and the edge table. To see the entities and
their relations only, open the graph, open Filters, and paste this text:

```
path:/^data\\/[a-z_]+\\//
```

If this folder sits below the root of your vault, put that folder before `data` in the text.

## Start here

{ref.start_here(world)}

## Statistics

{ref.statistics(world)}

## The format

[The format of this folder](guide/format.md) gives the grammar and the rebuild rule.
"""


def main() -> None:
    assert not sample.exists(), f"{sample} exists: choose a new folder"
    files = ref.render(snapshot, g.RULES)
    files["index.md"] = INDEX.encode("utf-8")
    files["guide/format.md"] = (repo / "tamheed_md" / "guide_static" / "format.md").read_bytes().replace(b"\r\n", b"\n")
    files["reference/rules.json"] = g.dump(g.RULES)
    files[".gitattributes"] = b"* text eol=lf\n"
    for path, data in files.items():
        g.write(sample / path, data)
    print("sample files:", len(files), "| entity files:", sum(1 for p in files if p.count("/") == 2))


main()
