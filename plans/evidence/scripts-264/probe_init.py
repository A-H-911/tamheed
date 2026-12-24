"""Read the stream-json output of a headless `claude -p` run on stdin. Print what its
`system/init` event says about plugins, MCP servers and Tamheed tools. Names only."""
import json
import sys

label = sys.argv[1]
init = None
result = None
for line in sys.stdin:
    line = line.strip()
    if not line.startswith("{"):
        continue
    try:
        event = json.loads(line)
    except ValueError:
        continue
    if event.get("type") == "system" and event.get("subtype") == "init" and init is None:
        init = event
    if event.get("type") == "result":
        result = event
if init is None:
    print(label, "NO INIT EVENT")
    sys.exit(1)


def names(value):
    out = []
    for item in value or []:
        out.append(item.get("name") if isinstance(item, dict) else str(item))
    return out


def mentions(value, path=""):
    hits = []
    if isinstance(value, dict):
        for k, v in value.items():
            hits += mentions(v, f"{path}.{k}")
    elif isinstance(value, list):
        for v in value:
            hits += mentions(v, path)
    elif isinstance(value, str) and "tamheed" in value.lower():
        hits.append(path)
    return hits


tools = names(init.get("tools"))
print(label, "| init keys:", sorted(init.keys()))
print(label, "| plugins:", names(init.get("plugins")))
print(label, "| mcp_servers:", [(s.get("name"), s.get("status")) if isinstance(s, dict) else s
                                for s in init.get("mcp_servers") or []])
print(label, "| tools:", len(tools), "| tamheed tools:", sum("tamheed" in t.lower() for t in tools))
print(label, "| slash commands with tamheed:", sum("tamheed" in c.lower() for c in names(init.get("slash_commands"))),
      "| skills with tamheed:", sum("tamheed" in c.lower() for c in names(init.get("skills"))))
where = {}
for path in mentions(init):
    where[path] = where.get(path, 0) + 1
print(label, "| init fields that hold the word tamheed:", where)
if result:
    print(label, "| result:", result.get("subtype"), "| cost usd:", result.get("total_cost_usd"),
          "| is_error:", result.get("is_error"))
