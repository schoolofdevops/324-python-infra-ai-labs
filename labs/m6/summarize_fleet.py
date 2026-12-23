"""CloudPulse opsgate fleet disk & rack summary (M6 completed script)."""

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

if not hosts:
    print("FLEET STATUS: UNKNOWN (0 hosts — no telemetry records)")
    print("Unhealthy hosts per rack (WARN/CRITICAL/UNKNOWN): none")
    print("Bottom 3 hosts by free disk space: none")
    sys.exit(0)

rack_unhealthy = {rack: 0 for rack in RACK_ORDER}
rack_by_status = {rack: {"WARN": 0, "CRITICAL": 0, "UNKNOWN": 0} for rack in RACK_ORDER}
status_by_hostname = {}
rankable_hosts = []
ok_count = 0

for row_num, host in enumerate(hosts, start=1):
    free = host.get("free_disk_gib")
    if free is None or free < 0:
        status = "UNKNOWN"
    elif free < 10.0:
        status = "CRITICAL"
    elif free < 25.0:
        status = "WARN"
    else:
        status = "OK"

    name = host["hostname"]
    rack = host["rack"]
    status_by_hostname[name] = status
    print(f"[{row_num:02d}] {name:15} rack={rack} free_gib={str(free):5} status={status}")

    if status != "UNKNOWN":
        rankable_hosts.append(host)

    if status == "OK":
        ok_count += 1
        continue

    rack_unhealthy[rack] = rack_unhealthy.get(rack, 0) + 1
    rack_by_status[rack][status] += 1

first_full_disk = "none"
idx = 0
while idx < len(hosts):
    if hosts[idx].get("free_disk_gib") == 0.0:
        first_full_disk = hosts[idx]["hostname"]
        break
    idx += 1

print(f"\nFirst full-disk blocker (0.0 GiB): {first_full_disk}")

print("\nUnhealthy hosts per rack (WARN/CRITICAL/UNKNOWN):")
for rack, expected in zip(RACK_ORDER, RACK_EXPECTED_HOSTS, strict=True):
    counts = rack_by_status[rack]
    print(
        f"  {rack}: {rack_unhealthy[rack]}/{expected} unhealthy "
        f"(WARN={counts['WARN']}, CRITICAL={counts['CRITICAL']}, UNKNOWN={counts['UNKNOWN']})"
    )

bottom_three = sorted(
    rankable_hosts,
    key=lambda h: (h["free_disk_gib"], h["hostname"]),
)[:3]

if not bottom_three:
    print("\nBottom 3 hosts by free disk space: none")
else:
    print("\nBottom 3 hosts by free disk space:")
    for rank, host in enumerate(bottom_three, start=1):
        name = host["hostname"]
        print(
            f"  {rank}. {name} "
            f"(rack={host['rack']}, free_disk_gib={host['free_disk_gib']}, status={status_by_hostname[name]})"
        )

unhealthy_total = len(hosts) - ok_count
healthy_pct = (ok_count / len(hosts)) * 100
overall = "OK" if unhealthy_total == 0 else "DEGRADED"
print(f"\nFLEET STATUS: {overall} ({ok_count}/{len(hosts)} OK, {healthy_pct:.1f}% healthy, {unhealthy_total} unhealthy)")
