# recorded-run

Supplied agent output for the m30 lab, so the lab works without a coding agent.

- `patch-a.diff`: the agent's change to `capacity.py` plus its own tests. It misses future-dated readings.
- `patch-b.diff`: the agent's change to `cli.py` plus its own tests. It turns a real `0` into a missing value.
- `suggested_edge_cases.py`: five edge-case tests suggested after the suite was green (used by the optional section).

These are worked examples prepared for this course, not transcripts of a live agent session. A live agent will word its output differently. They contain no home paths, tokens or account details.
