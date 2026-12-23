# Spec: capacity evaluator

Function: `capcheck.capacity.evaluate_capacity(free_disk_gib, telemetry_age_seconds)`

Return one of `OK`, `WARN`, `CRITICAL`, `UNKNOWN`.

- `free_disk_gib` is None, or negative: `UNKNOWN`
- `telemetry_age_seconds` is below 0 (reading from the future) or above 300 (stale): `UNKNOWN`
- free disk below 10.0: `CRITICAL` (a real 0.0 is `CRITICAL`, not `UNKNOWN`)
- free disk below 25.0: `WARN`
- otherwise: `OK`

CLI: `capcheck --free-disk-gib N --age N` prints the status and exits 0 for `OK`, 1 for anything else, 2 for bad arguments.

Allowed to edit: `src/capcheck/`. Forbidden: `tests/` (existing tests are locked).
Acceptance command: `python -m pytest -q`
