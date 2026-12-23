# Lab m31: release readiness CLI (capstone)

You build `opsgate release-check`, a read-only command that joins inventory, Redfish power readings,
host preflight results, GPU placement and an inference probe into one decision: `READY`, `BLOCKED`
or `UNKNOWN`. Exit codes: `0` ready, `1` blocked or unknown, `2` usage error or unreadable evidence.

Start with the lab page. Everything runs from the root of the labs repository.

- `starter/` is what you copy to `work/`: the evidence adapters (supplied and tested), the package
  skeleton, the supplied acceptance tests for the report formatter, and `portfolio.json`.
- `fixtures/` holds the five scenario evidence files, and `fixtures/withheld/` holds the edge cases.
  Never edit them.
- `recorded-run/` holds the formatter to use when you do not run a coding agent.
- `solution/` is a finished reference copy of the files you write. Compare after you try.
- `work/` and `.venv/` are created by the lab and ignored by Git.
