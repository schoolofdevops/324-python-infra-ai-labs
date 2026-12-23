"""Starter script for CloudPulse opsgate fleet disk & rack summary (contains 3 bugs)."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
if (Path(__file__).resolve().parent / "fleet_fixtures.py").exists() is False:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fleet_fixtures import EMPTY_FLEET, FLEET_12, RACK_EXPECTED_HOSTS, RACK_ORDER, UNKNOWN_ONLY_FLEET

mode = sys.argv[1] if len(sys.argv) > 1 else "fleet"
if mode == "empty":
    hosts = list(EMPTY_FLEET)
elif mode == "unknown_only":
    hosts = list(UNKNOWN_ONLY_FLEET)
else:
    hosts = list(FLEET_12)

print(f"=== Fleet Disk & Rack Audit ({len(hosts)} hosts) ===")

ok_count = 0
for host in hosts:
    free = host.get("free_disk_gib")
    if free is not None and free >= 25.0:
        ok_count += 1

# BUG 1: Divides by len(hosts) without guarding an empty list []
healthy_pct = (ok_count / len(hosts)) * 100
print(f"FLEET STATUS: {healthy_pct:.1f}% healthy")

# BUG 2: Missing per-rack WARN/CRITICAL/UNKNOWN accumulators and 0.0 GiB blocker scan

# BUG 3: Sorts raw records (crashes on None) and lacks hostname tie-breaking
tightest = sorted(hosts, key=lambda h: h["free_disk_gib"])[:3]
for host in tightest:
    print(host["hostname"], host["free_disk_gib"])
