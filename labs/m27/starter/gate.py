"""GPU eligibility gate for the opsgate toolkit (read-only, no network)."""
import json
import sys

MIN_FREE_MIB = 16384
MAX_AGE_SECONDS = 300


def classify_device(device):
    """Return (state, reason) for one device record."""
    free = device.get("free_mib")
    age = device.get("telemetry_age_seconds")
    if free is None or age is None:
        return "UNKNOWN", "missing telemetry"
    if isinstance(free, bool) or isinstance(age, bool):
        return "UNKNOWN", "malformed telemetry"
    if free < 0 or age < 0:
        return "UNKNOWN", "negative value"
    if age > MAX_AGE_SECONDS:
        return "UNKNOWN", "stale telemetry"
    if free < MIN_FREE_MIB:
        return "INELIGIBLE", "free memory below threshold"
    return "ELIGIBLE", "ok"


def decide(devices):
    """Map a list of device records to an exit code: 2 beats 1 beats 0."""
    if not devices:
        return 2
    states = [classify_device(d)[0] for d in devices]
    if "UNKNOWN" in states:
        return 2
    if "INELIGIBLE" in states:
        return 1
    return 0


def main(argv):
    if len(argv) != 2:
        print("usage: gate.py <devices.json>", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as handle:
            devices = json.load(handle)
    except (OSError, ValueError) as exc:
        print(f"cannot read input: {exc}", file=sys.stderr)
        return 2
    for device in sorted(devices, key=lambda d: d.get("hostname", "")):
        state, reason = classify_device(device)
        print(f"{device.get('hostname', '?')} {state} {reason}")
    return decide(devices)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
