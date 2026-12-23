# Findings on the agent map

- Claim checked: stale telemetry is ineligible and exits with 1.
- Source: gate.py returns UNKNOWN when the age is above 300 seconds, and decide() returns 2 for any UNKNOWN device.
- Evidence: gate.py on fixtures/fleet-stale.json prints "UNKNOWN stale telemetry" and exits 2.
- Verdict: the claim is wrong. Stale telemetry is UNKNOWN and exits 2, even when free memory is also low.
