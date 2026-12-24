"""Plan 264, T15, J1: pick the requirement, write the task, and later judge the answer.

    python -I trial_j1.py task <repo-root> <trial-root>
    python -I trial_j1.py judge <repo-root> <trial-root>

The expected links come from the engine's own `trace_query`, on the copy of the field package that
`trial.py prepare` put in `<trial-root>/keys/J1/engine`. The tool under test gives none of them.
The answer of the agent is the file `<trial-root>/run/J1/work/answer.json`:
{"incoming": [[from_id, relation], ...], "outgoing": [[to_id, relation], ...]}. Only counts are printed.
"""
import json
import sys
from pathlib import Path

repo, root = Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(repo / "plugins" / "tamheed" / "server"))
import tamheed_server as srv  # noqa: E402

home = root / "keys" / "J1"
package = next((home / "engine").iterdir())
srv.PACKAGE_ROOT = package.parent
opened = srv.package_open(package.name)
assert opened.get("ok"), opened.get("error")
try:
    def links(entity: str) -> tuple[set, set]:
        found = srv.trace_query(entity_id=entity, direction="both")
        assert found["ok"] and found["count"] == found["total"], "the engine cut the list"
        edges = found["edges"]
        return ({(e["from"], e["relation"]) for e in edges if e["to"] == entity},
                {(e["to"], e["relation"]) for e in edges if e["from"] == entity})

    if sys.argv[1] == "task":
        ids = [row["id"] for row in srv.entity_query("requirement", columns=["id"], limit=500)["rows"]]
        # the first requirement with links both ways and a count that a person can check by hand
        chosen = next(i for i in ids if 4 <= len(links(i)[0]) <= 12 and 2 <= len(links(i)[1]) <= 8)
        (home / "chosen.txt").write_text(chosen, encoding="utf-8")
        (home / "task.txt").write_text(
            f"List each trace link of the requirement `{chosen}`, in both directions. Work only on the files of this"
            " folder. Start at `index.md` and follow the guide in `guide/`. Do not run a program and change no file."
            " Write your answer in a new file `answer.json` in this folder, in this form:"
            ' `{"incoming": [["<id of the other entity>", "<relation>"]], "outgoing": [["<id of the other entity>",'
            ' "<relation>"]]}`. A link is incoming when it ends at the requirement.\n', encoding="utf-8")
        print("chosen: incoming", len(links(chosen)[0]), "outgoing", len(links(chosen)[1]))
    else:
        want_in, want_out = links((home / "chosen.txt").read_text(encoding="utf-8"))
        answer = json.loads((root / "run" / "J1" / "work" / "answer.json").read_text(encoding="utf-8"))
        have_in, have_out = ({tuple(x) for x in answer["incoming"]}, {tuple(x) for x in answer["outgoing"]})
        print("incoming: engine", len(want_in), "agent", len(have_in), "missed", len(want_in - have_in),
              "extra", len(have_in - want_in))
        print("outgoing: engine", len(want_out), "agent", len(have_out), "missed", len(want_out - have_out),
              "extra", len(have_out - want_out))
finally:
    srv.package_close()
