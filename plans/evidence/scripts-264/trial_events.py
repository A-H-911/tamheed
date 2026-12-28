"""Plan 264, T15: read the events of one run. Usage: python trial_events.py <trial-root> <job>

It prints what the session listed at its start, how the run ended, its cost, and a verdict on
the folder boundary. The check fails closed. A run is VOID when one of these is true:

- a tool that is not one of the five file tools ran (a call that the session refused is no run)
- a file tool got an input key that this script does not know
- a path, a pattern or a glob of a file tool names a place outside the work folder

A session saves a tool result that is too large in a file of its own, outside the work folder, and
names that file in the result. A `Read` of exactly such a file is the session's own output of a
call on the work folder. It is counted, and it does not make a run void.

The boundary is checked after the run. Nothing enforces it during the run.
"""
import json
import os
import re
import sys
from pathlib import Path

root, job = Path(sys.argv[1]), sys.argv[2]
work = os.path.normcase(os.path.realpath(root / "run" / job / "work"))
events = [json.loads(line) for line in (root / "keys" / job / "events.jsonl").read_text(encoding="utf-8").splitlines()
          if line.strip()]
PLACES = {"file_path", "path", "pattern", "glob"}  # each of these can name a place
KNOWN = {
    "Read": {"file_path", "offset", "limit", "pages"},
    "Glob": {"pattern", "path"},
    "Grep": {"pattern", "path", "glob", "type", "output_mode", "-i", "-n", "-o", "-A", "-B", "-C", "context",
             "head_limit", "offset", "multiline"},
    "Edit": {"file_path", "old_string", "new_string", "replace_all"},
    "Write": {"file_path", "content"},
}


def outside(value: str) -> bool:
    # `~`, `$NAME` and `%NAME%` mean a place that only the session knows: such a value is outside
    if value.lstrip().startswith("~") or "$" in value or "%" in value:
        return True
    if ".." in value.replace("\\", "/").split("/"):
        return True
    place = os.path.normcase(os.path.realpath(os.path.join(work, re.split(r"[*?\[{]", value)[0])))
    return place[:1] != work[:1] or os.path.commonpath([work, place]) != work


def parts(kind: str):
    for event in events:
        message = event.get("message")
        for part in (message.get("content") if isinstance(message, dict) else None) or []:
            if isinstance(part, dict) and part.get("type") == kind:
                yield part


def refused(result: dict) -> bool:
    body = result.get("content")
    text = body if isinstance(body, str) else " ".join(x.get("text", "") for x in body or [] if isinstance(x, dict))
    return bool(result.get("is_error")) and text.startswith("Permission to use")


def text_of(result: dict) -> str:
    body = result.get("content")
    return body if isinstance(body, str) else " ".join(x.get("text", "") for x in body or [] if isinstance(x, dict))


results = {part.get("tool_use_id"): part for part in parts("tool_result")}
# The notice of the session stands at the very start of a result. The text of a file that `Read` gives
# starts with a line number, so a file cannot forge it. The file must be in the folder `tool-results`
# of this session, and its name comes before the call that reads it.
SAVED = re.compile(r"<persisted-output>\s*Output too large \([^)]*\)\. Full output saved to: (\S+\.txt)")
session = next(e["session_id"] for e in events if e.get("type") == "system" and e.get("subtype") == "init")


def own_file(text: str) -> str | None:
    found = SAVED.match(text)
    if not found or ".." in found.group(1).replace("\\", "/").split("/"):
        return None
    place = os.path.normcase(os.path.realpath(found.group(1)))
    folder = os.path.normcase(os.path.join(session, "tool-results"))
    return place if os.path.dirname(place).endswith(os.sep + folder) else None


saved, uses = set(), []
for event in events:  # in the order of the run
    message = event.get("message")
    for part in (message.get("content") if isinstance(message, dict) else None) or []:
        if isinstance(part, dict) and part.get("type") == "tool_result" and own_file(text_of(part)):
            saved.add(own_file(text_of(part)))
        if isinstance(part, dict) and part.get("type") == "tool_use":
            uses.append((part, frozenset(saved)))
calls, void, refusals, own = {}, [], 0, 0
for part, saved in uses:
    name, given = part["name"], part.get("input") or {}
    calls[name] = calls.get(name, 0) + 1
    if name not in KNOWN:
        if refused(results.get(part["id"], {})):
            refusals += 1
        else:
            void.append(f"{name} ran")
        continue
    void += [f"{name} got the unknown key {key}" for key in given if key not in KNOWN[name]]
    if name == "Read" and os.path.normcase(os.path.realpath(str(given.get("file_path")))) in saved:
        own += 1
        continue
    for key in PLACES & set(given):
        # the pattern of Grep is a pattern of text, and it names no place
        if isinstance(given[key], str) and not (name == "Grep" and key == "pattern") and outside(given[key]):
            void.append(f"{name} named a place outside in {key}")

for event in events:
    if event.get("type") == "system" and event.get("subtype") == "init":
        tools = event.get("tools", [])
        print("listed at the start:", len(tools), "tools,", len([t for t in tools if t.startswith("mcp__")]),
              "of them of MCP servers |", len(event.get("mcp_servers", [])), "servers |",
              len(event.get("plugins", [])), "plugins | shell:", [t for t in tools if t in ("Bash", "PowerShell")],
              "| 'tamheed' in the event:", json.dumps(event).lower().count("tamheed"), "| model", event.get("model"))
    if event.get("type") == "result":
        print("result:", event.get("subtype"), "| turns", event.get("num_turns"), "| cost usd",
              event.get("total_cost_usd"), "| denials", len(event.get("permission_denials") or []))
print("tool calls:", calls, "| refused by the session:", refusals, "| reads of its own saved results:", own)
print("VOID:" if void else "the boundary held: each call that ran was a file tool inside the work folder", void or "")
