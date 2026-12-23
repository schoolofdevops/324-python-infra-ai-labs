# gate.py overview

`gate.py` is a read-only GPU eligibility gate. It reads a JSON list of devices and prints one line
per device, sorted by hostname, then exits with a code.

## Classification

- `free_mib` or `telemetry_age_seconds` missing: `UNKNOWN` (missing telemetry).
- Either value a boolean: `UNKNOWN` (malformed).
- Either value negative: `UNKNOWN`.
- Age above 300 seconds: `UNKNOWN` (stale), checked before the memory threshold.
- Free memory below 16384 MiB: `INELIGIBLE`.
- Otherwise `ELIGIBLE`.

A free memory of exactly `0` is real data and lands in `INELIGIBLE`, not `UNKNOWN`.

## Exit code

- No devices: `2`.
- Any `UNKNOWN`: `2`.
- Else any `INELIGIBLE`: `1`.
- Else `0`.
- Unreadable file or wrong argument count: `2`.

## Tests

Six tests in `tests/test_gate.py`. They call the functions directly. None of them run `main` or check
the printed lines.

I did not run or edit anything.
