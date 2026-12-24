#!/bin/bash
# Plan 264, T15: run one job of the trial. Usage: run_job.sh <trial-root> <job> <model> <cap-usd>
# The agent holds only the export: no plugin, no settings, no shell. It reads, searches and edits files.
# The events and the task are outside its folder, in keys/<job>.
# The trial of 2026-12-25 ran WITHOUT the line `--disallowedTools`, and a plain `cat` of the shell got
# through in one job. The line is here for a later run. No run has tested it yet: run J0 first and read
# its events. The folder is no real boundary: the file tools can name a place outside it, so
# `trial_events.py` checks each call after the run. A container would enforce it.
keys="$1/keys/$2"
cd "$1/run/$2/work" || exit 2
if [ "$2" = "J0" ]; then task="Give the name of each tool that you can call, one for each line, and nothing else."
else task="$(cat "$keys/task.txt")"; fi
claude -p "$task" --setting-sources "" --permission-mode dontAsk \
  --allowedTools Read Glob Grep Edit Write --disallowedTools Bash PowerShell --model "$3" --max-budget-usd "$4" \
  --output-format stream-json --verbose > "$keys/events.jsonl" 2> "$keys/stderr.txt"
echo "exit $?"
