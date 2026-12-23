# Runbook: release-check

## What it does
Reads recorded evidence about the GPU hosts and the staging endpoint and prints one decision.
It reads files only. It never changes a host, a scheduler or a deployment.

## Run it
    opsgate release-check --evidence fixtures/s1-healthy.json
    opsgate release-check --evidence fixtures/s5-blocker-plus-gap.json --format markdown

## What the decision means
| Decision | Exit code | What you do |
|---|---|---|
| READY | 0 | The release can go ahead. |
| BLOCKED | 1 | Something is confirmed wrong. Do not release. Fix the blocker, then run again. |
| UNKNOWN | 1 | A reading is missing, stale or contradictory. Do not release. Get a fresh reading, then run again. |
| (no decision) | 2 | The evidence could not be read, or the command was used wrongly. Fix the input. |

BLOCKED wins over UNKNOWN. A BLOCKED report still lists its unknowns, so you see every gap in one run.

## Read the report
Every finding names the resource, the reason, the time it was observed and the next check.
Start with the first blocker. Do not assume two findings share one cause: the tool never infers a root cause.

## Revert a bad change to the tool
If a change to the decision rules is merged and the gate starts giving wrong answers:

1. Find the commit: `git log --oneline -n 10 -- src/opsgate/decision.py`
2. Revert it: `git revert <sha>`
3. Run the checks: `ruff check src tests && mypy src && pytest -q`
4. Push the revert and tell the release manager that the earlier decisions need a second look.

## Known gaps
- The tool judges the evidence it is given. It does not collect fresh readings.
- A reading older than 300 seconds is UNKNOWN, even when the host is healthy.
