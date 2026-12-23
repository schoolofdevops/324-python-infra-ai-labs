# Plan from the agent (turn 1, read-only), after the reviewer asked about ordering

I have read labs/m28/work/classifier.py and the spec. No files have been changed.

1. In classify_host, keep the two UNKNOWN checks (missing or negative disk,
   stale or future telemetry) exactly where they are, first.
2. Directly after them, add: if host.get("in_maintenance") is True, return "OK".
   Only the value True counts, so a missing key or False keeps the normal bands.
3. Leave the disk bands and the freshness limit as they are.
4. Run PYTHONPATH=labs/m28/work pytest labs/m28/work/tests -q.

Files to edit: labs/m28/work/classifier.py only. Expected change: 3 added lines.
Waiting for your approval before editing.
