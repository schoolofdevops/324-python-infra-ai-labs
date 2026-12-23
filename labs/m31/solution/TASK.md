# Task: write render_markdown()

## Goal
Implement `render_markdown(report)` in `src/opsgate/markdown_report.py`. It turns the release
report from `evaluate_release()` into a Markdown page that an on-call engineer can read.

## You may edit
- `src/opsgate/markdown_report.py` and nothing else.

## You must not touch
- `src/opsgate/decision.py`, `src/opsgate/adapters.py`, `src/opsgate/cli.py`
- anything under `tests/`

## Input
`report` is a dict with `decision` (`READY`, `BLOCKED` or `UNKNOWN`), `as_of`, and the lists
`blockers`, `unknowns` and `warnings`. Each list item has `resource`, `reason`, `observed_at`
and `next_check`. Do not change `report`.

## Output
- First line: `# Release check: <decision>`, then a line with the `as_of` time.
- One section per non-empty list: `## Blockers`, `## Unknowns`, `## Warnings`.
- One bullet per finding, with its resource, reason, observed time and next check.
- When all three lists are empty, one line saying so.
- The text ends with exactly one newline.

## Rules
- Standard library only. No new dependencies, no network, no printing.
- Do not change a test to make it pass.

## Done when
`python -m pytest -q labs/m31/work/tests` passes.
