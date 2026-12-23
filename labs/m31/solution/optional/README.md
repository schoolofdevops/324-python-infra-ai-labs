# Release readiness CLI

Read-only release gate for GPU and LLM deployments. It joins inventory, Redfish power readings,
host preflight results, GPU placement and an inference smoke probe, then prints READY, BLOCKED
or UNKNOWN.

## Install and run
    python3 -m venv .venv && . .venv/bin/activate
    pip install -e ".[dev]"
    opsgate release-check --evidence fixtures/s1-healthy.json
    opsgate release-check --evidence fixtures/s5-blocker-plus-gap.json --format markdown

## Exit codes
| Code | Meaning |
|---|---|
| 0 | READY |
| 1 | BLOCKED or UNKNOWN |
| 2 | Usage error or unreadable evidence |

## Rules
- BLOCKED wins over UNKNOWN, and a BLOCKED report still lists its unknowns.
- A reading older than 300 seconds is UNKNOWN. A real zero is data, not UNKNOWN.
- Two healthy whole GPUs must be free on the same node.
- Every finding names the resource, reason, observed time and next check.

## Checks
    ruff check src tests && ruff format --check src tests && mypy src && pytest -q

See RUNBOOK.md for on-call steps and WALKTHROUGH.md for the five-minute tour.
