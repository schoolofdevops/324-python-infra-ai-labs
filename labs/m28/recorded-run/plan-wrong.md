# Plan from the agent (turn 1, read-only)

I have read labs/m28/work/classifier.py and the spec. No files have been changed.

1. In classify_host, add a check at the top of the function, before any other
   rule: if host.get("in_maintenance") is True, return "OK".
2. Leave the disk bands and the freshness limit as they are.
3. Run PYTHONPATH=labs/m28/work pytest labs/m28/work/tests -q.

Files to edit: labs/m28/work/classifier.py only.
Waiting for your approval before editing.
