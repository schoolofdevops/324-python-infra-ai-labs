"""CloudPulse opsgate Project 1: pure classify, summarize, and render functions (M7)."""

import copy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
if not (Path(__file__).resolve().parent / "fleet_fixtures.py").exists():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fleet_fixtures import EMPTY_FLEET, FLEET_12, RACK_EXPECTED, RACK_ORDER, UNKNOWN_ONLY_FLEET


def classify_host(
    host: dict[str, object],
    *,
    crit_gib: float = 10.0,
    warn_gib: float = 25.0,
) -> str:
    """Return canonical disk health (OK, WARN, CRITICAL, UNKNOWN) without mutating host."""
    raw_free = host.get("free_disk_gib")
    if raw_free is None or isinstance(raw_free, bool) or not isinstance(raw_free, (int, float)):
        return "UNKNOWN"
    free_gib: float | None = float(raw_free)
    if free_gib < 0.0:
        return "UNKNOWN"
    if free_gib < crit_gib:
        return "CRITICAL"
    if free_gib < warn_gib:
        return "WARN"
    return "OK"


def summarize_fleet(
    hosts: list[dict[str, object]],
    rack_order: list[str] | None = None,
    expected_per_rack: dict[str, int] | None = None,
    *,
    crit_gib: float = 10.0,
    warn_gib: float = 25.0,
) -> dict[str, object]:
    """Compute pure per-rack counts and bottom-three disk rankings without mutating inputs."""
    active_racks: list[str] = list(RACK_ORDER) if rack_order is None else list(rack_order)
    slot_targets: dict[str, int] = (
        dict(RACK_EXPECTED) if expected_per_rack is None else dict(expected_per_rack)
    )

    if not hosts:
        empty_pct: float | None = None
        return {
            "total_hosts": 0,
            "overall_status": "UNKNOWN",
            "ok_count": 0,
            "unhealthy_count": 0,
            "healthy_pct": empty_pct,
            "first_full_disk": "none",
            "active_racks": active_racks,
            "expected_per_rack": slot_targets,
            "rack_unhealthy": {},
            "rack_by_status": {},
            "bottom_three": [],
            "alert_hosts": [],
        }

    rack_unhealthy: dict[str, int] = {rack: 0 for rack in active_racks}
    rack_by_status: dict[str, dict[str, int]] = {
        rack: {"WARN": 0, "CRITICAL": 0, "UNKNOWN": 0} for rack in active_racks
    }
    rankable_entries: list[dict[str, object]] = []
    alert_hosts: list[str] = []
    first_full_disk = "none"
    ok_count = 0

    for host in hosts:
        status = classify_host(host, crit_gib=crit_gib, warn_gib=warn_gib)
        hostname = str(host["hostname"])
        rack = str(host["rack"])

        if status != "UNKNOWN":
            free_val = float(host["free_disk_gib"])  # type: ignore[arg-type]
            if first_full_disk == "none" and free_val == 0.0:
                first_full_disk = hostname
            rankable_entries.append(
                {
                    "hostname": hostname,
                    "rack": rack,
                    "free_disk_gib": free_val,
                    "status": status,
                }
            )

        if status == "OK":
            ok_count += 1
            continue

        alert_hosts.append(hostname)
        if rack not in rack_unhealthy:
            active_racks.append(rack)
            rack_unhealthy[rack] = 0
            rack_by_status[rack] = {"WARN": 0, "CRITICAL": 0, "UNKNOWN": 0}
        rack_unhealthy[rack] += 1
        rack_by_status[rack][status] += 1

    bottom_three = sorted(
        rankable_entries,
        key=lambda item: (float(item["free_disk_gib"]), str(item["hostname"])),  # type: ignore[arg-type]
    )[:3]

    total_hosts = len(hosts)
    unhealthy_count = total_hosts - ok_count
    healthy_pct: float | None = (ok_count / total_hosts) * 100
    overall_status = "OK" if unhealthy_count == 0 else "DEGRADED"

    return {
        "total_hosts": total_hosts,
        "overall_status": overall_status,
        "ok_count": ok_count,
        "unhealthy_count": unhealthy_count,
        "healthy_pct": healthy_pct,
        "first_full_disk": first_full_disk,
        "active_racks": active_racks,
        "expected_per_rack": slot_targets,
        "rack_unhealthy": rack_unhealthy,
        "rack_by_status": rack_by_status,
        "bottom_three": bottom_three,
        "alert_hosts": alert_hosts,
    }


def render_report(summary: dict[str, object]) -> str:
    """Format a fleet summary dictionary into a multi-line terminal report string."""
    total_hosts = int(summary["total_hosts"])  # type: ignore[arg-type]
    lines: list[str] = [f"=== Fleet Disk & Rack Audit ({total_hosts} hosts) ==="]

    if total_hosts == 0:
        lines.append("FLEET STATUS: UNKNOWN (0 hosts — no telemetry records)")
        lines.append("Unhealthy hosts per rack (WARN/CRITICAL/UNKNOWN): none")
        lines.append("Bottom 3 hosts by free disk space: none")
        return "\n".join(lines)

    lines.append(f"First full-disk blocker (0.0 GiB): {summary['first_full_disk']}")
    lines.append("Unhealthy hosts per rack (WARN/CRITICAL/UNKNOWN):")

    active_racks: list[str] = summary["active_racks"]  # type: ignore[assignment]
    expected_map: dict[str, int] = summary["expected_per_rack"]  # type: ignore[assignment]
    rack_unhealthy: dict[str, int] = summary["rack_unhealthy"]  # type: ignore[assignment]
    rack_by_status: dict[str, dict[str, int]] = summary["rack_by_status"]  # type: ignore[assignment]

    for rack in active_racks:
        counts = rack_by_status[rack]
        expected = expected_map.get(rack, 0)
        lines.append(
            f"  {rack}: {rack_unhealthy[rack]}/{expected} unhealthy "
            f"(WARN={counts['WARN']}, CRITICAL={counts['CRITICAL']}, UNKNOWN={counts['UNKNOWN']})"
        )

    bottom_three: list[dict[str, object]] = summary["bottom_three"]  # type: ignore[assignment]
    if not bottom_three:
        lines.append("Bottom 3 hosts by free disk space: none")
    else:
        lines.append("Bottom 3 hosts by free disk space:")
        for rank, entry in enumerate(bottom_three, start=1):
            lines.append(
                f"  {rank}. {entry['hostname']} "
                f"(rack={entry['rack']}, free_disk_gib={entry['free_disk_gib']}, status={entry['status']})"
            )

    ok_count = int(summary["ok_count"])  # type: ignore[arg-type]
    unhealthy_count = int(summary["unhealthy_count"])  # type: ignore[arg-type]
    healthy_pct = float(summary["healthy_pct"])  # type: ignore[arg-type]
    alert_hosts: list[str] = summary["alert_hosts"]  # type: ignore[assignment]
    lines.append(
        f"FLEET STATUS: {summary['overall_status']} "
        f"({ok_count}/{total_hosts} OK, {healthy_pct:.1f}% healthy, "
        f"{unhealthy_count} unhealthy, alerts={len(alert_hosts)})"
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run CLI fleet audit modes while keeping pure calculation separate from terminal print."""
    args = sys.argv[1:] if argv is None else argv
    mode = args[0] if args else "fleet"
    source = EMPTY_FLEET if mode == "empty" else UNKNOWN_ONLY_FLEET if mode == "unknown_only" else FLEET_12
    hosts = copy.deepcopy(source)
    snapshot = copy.deepcopy(hosts)

    if mode == "twice":
        report_1 = render_report(summarize_fleet(hosts))
        report_2 = render_report(summarize_fleet(hosts))
        reports_equal = report_1 == report_2
        caller_unchanged = hosts == snapshot
        print("--- Invocation 1 ---")
        print(report_1)
        print("\n--- Invocation 2 ---")
        print(report_2)
        print(
            f"\nIdempotence check: reports_equal={reports_equal} "
            f"caller_unchanged={caller_unchanged} host_count={len(hosts)}"
        )
        return 0 if (reports_equal and caller_unchanged) else 1

    print(render_report(summarize_fleet(hosts)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
