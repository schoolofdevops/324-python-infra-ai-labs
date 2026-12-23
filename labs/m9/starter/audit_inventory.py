"""Cross-check the asset register (CSV), the discovery dump (JSON) and the rack policy (YAML)."""
import csv
import json
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent
OUT_PATH = HERE / "out" / "audit.json"


def fail(message):
    """Unreadable input is not a finding. Say why on stderr and stop with exit code 2."""
    print(f"error: {message}", file=sys.stderr)
    sys.exit(2)


def require_file(path):
    if not path.is_file():
        fail(f"{path.name} not found")
    return path


def finding(resource, status, reason, source):
    """One audit result. The source says exactly where to look."""
    return {
        "resource": resource,
        "status": status,
        "reason": reason,
        "source": source,
        "observed_at": None,
    }


def load_assets():
    path = require_file(HERE / "assets.csv")
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_discovered():
    path = require_file(HERE / "discovered.json")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def load_policy():
    path = require_file(HERE / "rack-policy.yaml")
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)["racks"]


def first_by_serial(assets):
    """The first register row for each serial. Later rows with the same serial are duplicates."""
    first = {}
    for asset in assets:
        first.setdefault(asset["serial"], asset)
    return first


def main():
    assets = load_assets()
    discovered = load_discovered()
    racks = load_policy()
    print(f"assets rows        : {len(assets)}")
    print(f"discovered records : {len(discovered)}")
    print(f"policy racks       : {sorted(racks)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
