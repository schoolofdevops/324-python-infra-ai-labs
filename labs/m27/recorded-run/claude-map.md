# Map of gate.py

## Decision order

`decide(devices)` turns a list of device records into one exit code.

1. An empty list returns `2`.
2. Each device is classified by `classify_device`.
3. If any device is `UNKNOWN`, the result is `2`.
4. Otherwise, if any device is `INELIGIBLE`, the result is `1`.
5. Otherwise the result is `0`.

So `2` beats `1` beats `0`.

## Per-device rules (`classify_device`)

- A missing `free_mib` or `telemetry_age_seconds` is `UNKNOWN`.
- A negative value, or a boolean in place of a number, is `UNKNOWN`.
- A device with free memory below `MIN_FREE_MIB` (16384) is `INELIGIBLE`.
- A device whose telemetry is older than `MAX_AGE_SECONDS` (300) is treated as ineligible,
  because stale data cannot show enough free memory. This exits with `1`.
- Everything else is `ELIGIBLE`.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | every device is eligible |
| 1 | at least one device is ineligible (low memory or stale telemetry) |
| 2 | empty input, unreadable input, a usage error, or any `UNKNOWN` device |

## Tests

`tests/test_gate.py` covers eligible, low memory, a real zero, missing memory, empty input and
`UNKNOWN` beating `INELIGIBLE`. All six tests exercise `classify_device` or `decide` directly.

No files were changed.
