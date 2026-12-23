"""Starter monolithic fleet audit script with mutation and default-argument bugs (M7)."""

import copy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
if not (Path(__file__).resolve().parent / "fleet_fixtures.py").exists():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fleet_fixtures import EMPTY_FLEET, FLEET_12, RACK_EXPECTED, RACK_ORDER, UNKNOWN_ONLY_FLEET


# BUG 1: Monolithic procedure mixes classification, summarization, and print() (returns None).
# BUG 2: Mutable default list alert_history=[] leaks hostnames across repeated calls.
def audit_and_print_fleet(hosts, alert_history=[]):
    total_seen = len(hosts)
    print(f"=== Fleet Disk & Rack Audit ({total_seen} hosts) ===")
    if not hosts:
        print("FLEET STATUS: UNKNOWN (0 hosts — no telemetry records)")
        print("Unhealthy hosts per rack (WARN/CRITICAL/UNKNOWN): none")
        print("Bottom 3 hosts by free disk space: none")
        return

    rack_unhealthy = {rack: 0 for rack in RACK_ORDER}
    rack_by_status = {rack: {"WARN": 0, "CRITICAL": 0, "UNKNOWN": 0} for rack in RACK_ORDER}
    first_full_disk = "none"
    ok_count = 0

    for host in hosts:
        free = host.get("free_disk_gib")
        if free is None or isinstance(free, bool) or free < 0:
            status = "UNKNOWN"
        elif free < 10.0:
            status = "CRITICAL"
        elif free < 25.0:
            status = "WARN"
        else:
            status = "OK"
        # BUG 3a: Mutates caller-owned host dictionary in place!
        host["status"] = status
        if first_full_disk == "none" and status != "UNKNOWN" and free == 0.0:
            first_full_disk = host["hostname"]
        if status == "OK":
            ok_count += 1
            continue
        alert_history.append(host["hostname"])
        rack = host["rack"]
        rack_unhealthy[rack] = rack_unhealthy.get(rack, 0) + 1
        rack_by_status[rack][status] += 1

    print(f"First full-disk blocker (0.0 GiB): {first_full_disk}")
    print("Unhealthy hosts per rack (WARN/CRITICAL/UNKNOWN):")
    for rack in RACK_ORDER:
        c = rack_by_status[rack]
        print(f"  {rack}: {rack_unhealthy[rack]}/{RACK_EXPECTED[rack]} unhealthy (WARN={c['WARN']}, CRITICAL={c['CRITICAL']}, UNKNOWN={c['UNKNOWN']})")

    # BUG 3b: Sorts caller list in place and pops bottom 3 hosts out of caller's list!
    hosts.sort(key=lambda h: (h["status"] == "UNKNOWN", h["free_disk_gib"] if h["status"] != "UNKNOWN" else 0.0, h["hostname"]))
    bottom_three = []
    while hosts and len(bottom_three) < 3 and hosts[0]["status"] != "UNKNOWN":
        bottom_three.append(hosts.pop(0))

    if not bottom_three:
        print("Bottom 3 hosts by free disk space: none")
    else:
        print("Bottom 3 hosts by free disk space:")
        for rank, h in enumerate(bottom_three, start=1):
            print(f"  {rank}. {h['hostname']} (rack={h['rack']}, free_disk_gib={h['free_disk_gib']}, status={h['status']})")

    unhealthy_total = total_seen - ok_count
    healthy_pct = (ok_count / total_seen) * 100
    overall = "OK" if unhealthy_total == 0 else "DEGRADED"
    print(f"FLEET STATUS: {overall} ({ok_count}/{total_seen} OK, {healthy_pct:.1f}% healthy, {unhealthy_total} unhealthy, alerts={len(alert_history)})")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "fleet"
    source = EMPTY_FLEET if mode == "empty" else UNKNOWN_ONLY_FLEET if mode == "unknown_only" else FLEET_12
    hosts = copy.deepcopy(source)
    snapshot = copy.deepcopy(hosts)
    if mode == "twice":
        print("--- Invocation 1 ---")
        audit_and_print_fleet(hosts)
        print("\n--- Invocation 2 ---")
        audit_and_print_fleet(hosts)
        unchanged = hosts == snapshot
        print(f"\nIdempotence check: caller_unchanged={unchanged} host_count={len(hosts)}/{len(snapshot)}")
        sys.exit(0 if unchanged else 1)
    audit_and_print_fleet(hosts)
