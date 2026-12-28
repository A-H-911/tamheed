"""Compare the entity links that Obsidian drew with the relations of the golden store.

usage: python graph_truth.py <repo-root> <graph.json written by ob_global.js>
"""
import json
import sys
from pathlib import Path

repo, graph_file = sys.argv[1], Path(sys.argv[2])
sys.argv = ["x", repo, str(graph_file.parent / "unused")]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_golden as g  # noqa: E402
import tamheed_md as md  # noqa: E402

raw = graph_file.read_text(encoding="utf-8")
graph = json.loads(raw[: raw.rindex("}") + 1])


def name(entity_id: str) -> str:
    return md.file_name(entity_id) + ".md"


truth = {(name(e["from_id"]), name(e["to_id"])) for e in g.TABLES["trace_edges"]}
for ref in g.RULES["references"]:
    for row in g.TABLES[ref["table"]]:
        if row[ref["column"]] is not None:
            truth.add((name(row["id"]), name(row[ref["column"]])))
drawn = {tuple(line.split(" -> ")) for line in graph["entityLinks"]}
print("nodes", graph["nodes"], "| nodes that are not entities", len(graph["otherNodes"]), "| lines", graph["links"])
print("relations of the store:", len(truth), "| arrows drawn:", len(drawn), "| equal:", truth == drawn)
print("only in the store:", sorted(truth - drawn), "| only drawn:", sorted(drawn - truth))
