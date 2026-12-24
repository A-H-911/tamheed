"""Plan 264, T15: read the events of one run. Usage: python trial_events.py <trial-root> <job>

It prints what the session held at its start, each path that a tool call named outside the work
folder (such a run is void), how the run ended, and its cost.
"""
import json
import os
import sys
from pathlib import Path

root, job = Path(sys.argv[1]), sys.argv[2]
work = os.path.normcase(os.path.realpath(root / "run" / job / "work"))
events = [json.loads(line) for line in (root / "keys" / job / "events.jsonl").read_text(encoding="utf-8").splitlines()
          if line.strip()]


def outside(value: str) -> bool:
    if ".." in value.replace("\\", "/").split("/"):
        return True
    place = os.path.normcase(os.path.realpath(os.path.join(work, value.split("*")[0])))
    return os.path.commonpath([work, place]) != work if place[:1] == work[:1] else True


calls, escapes = {}, []
for event in events:
    if event.get("type") == "system" and event.get("subtype") == "init":
        print("init: tools", sorted(event.get("tools", [])))
        print("init: mcp servers", [s.get("name") for s in event.get("mcp_servers", [])],
              "| plugins", [p.get("name") for p in event.get("plugins", [])],
              "| model", event.get("model"), "| skills", len(event.get("skills", [])),
              "| agents", len(event.get("agents", [])))
    message = event.get("message")
    if isinstance(message, str):
        print("event with a text message:", event.get("type"), event.get("subtype"), message[:160])
    for part in (message.get("content") if isinstance(message, dict) else None) or []:
        if isinstance(part, dict) and part.get("type") == "tool_use":
            calls[part["name"]] = calls.get(part["name"], 0) + 1
            for key in ("file_path", "path", "pattern", "notebook_path"):
                value = (part.get("input") or {}).get(key)
                if isinstance(value, str) and key != "pattern" and outside(value):
                    escapes.append((part["name"], key))
                elif isinstance(value, str) and key == "pattern" and part["name"] == "Glob" and outside(value):
                    escapes.append((part["name"], key))
    if event.get("type") == "result":
        print("result:", event.get("subtype"), "| turns", event.get("num_turns"), "| cost usd",
              event.get("total_cost_usd"), "| denials", len(event.get("permission_denials") or []))
print("tool calls:", calls)
print("VOID: calls that named a place outside the work folder:" if escapes else "no call named a place outside the work folder",
      escapes or "")
