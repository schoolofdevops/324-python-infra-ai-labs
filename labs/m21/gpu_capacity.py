import argparse
import csv
import json
import subprocess
import sys

QUERY = "uuid,memory.total,memory.used,memory.free,utilization.gpu,ecc.errors.uncorrected.volatile.total"
UNKNOWN_VALUES = {"[N/A]", "[Not Supported]"}
CONTRADICTION_MIB = 4096  # 4 GiB


def read_telemetry(path):
    if path:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    else:
        result = subprocess.run(
            ["nvidia-smi", f"--query-gpu={QUERY}", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10, check=False,
        )
        if result.returncode != 0:
            raise OSError(result.stderr.strip() or "nvidia-smi failed")
        text = QUERY + "\n" + result.stdout
    rows = list(csv.DictReader(text.splitlines(), skipinitialspace=True))
    for field in QUERY.split(","):
        if rows and field not in rows[0]:
            raise ValueError(f"telemetry has no {field} column")
    return rows


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def number(value):
    """Return an int, or None when the driver reported [N/A] or [Not Supported]."""
    if value is None or value.strip() in UNKNOWN_VALUES:
        return None
    return int(value)


def check_gpu(row, allocation):
    ecc = number(row["ecc.errors.uncorrected.volatile.total"])
    if ecc is not None and ecc > 0:
        return "CRITICAL", f"has {ecc} uncorrected ECC errors"
    used = number(row["memory.used"])
    free = number(row["memory.free"])
    util = number(row["utilization.gpu"])
    if None in (ecc, used, free, util):
        return "UNKNOWN", "telemetry has [N/A] or [Not Supported] values"
    if allocation is None:
        return "UNKNOWN", "scheduler has no record for this GPU"
    if allocation == "free" and used > CONTRADICTION_MIB:
        return "UNKNOWN", f"scheduler says free but memory.used is {used} MiB"
    if allocation == "free":
        return "FREE", "free and healthy"
    return "BUSY", f"scheduler says {allocation}"


def finding(resource, status, reason, source):
    return {"resource": resource, "status": status, "reason": reason,
            "source": source, "observed_at": None}


def main():
    parser = argparse.ArgumentParser(description="Find nodes with 2 healthy free GPUs")
    parser.add_argument("--from-capture", metavar="CSV",
                        help="recorded nvidia-smi CSV (default: run nvidia-smi)")
    parser.add_argument("--nodes", default="labs/m21/nodes.json")
    parser.add_argument("--allocations", default="labs/m21/allocations.json")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--min-vram-mib", type=int, default=0)
    args = parser.parse_args()

    try:
        telemetry = read_telemetry(args.from_capture)
        nodes = load_json(args.nodes)
        allocations = load_json(args.allocations)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    source = args.from_capture or "nvidia-smi"
    by_uuid = {row["uuid"]: (index, row) for index, row in enumerate(telemetry, start=2)}
    findings = []
    free_per_node = {}

    for node in sorted(nodes):
        free_count = 0
        for uuid in nodes[node]:
            if uuid not in by_uuid:
                findings.append(finding(uuid, "UNKNOWN", f"on {node}: no telemetry row", args.nodes))
                continue
            row_number, row = by_uuid[uuid]
            status, reason = check_gpu(row, allocations.get(uuid))
            if status in ("CRITICAL", "UNKNOWN"):
                findings.append(finding(uuid, status, f"on {node}: {reason}",
                                        f"{source} row {row_number}"))
            if status == "FREE" and number(row["memory.free"]) >= args.min_vram_mib:
                free_count += 1
        free_per_node[node] = free_count

    findings.sort(key=lambda item: item["resource"])
    eligible = [node for node in sorted(free_per_node) if free_per_node[node] >= 2]

    if args.format == "json":
        report = {"eligible_nodes": eligible, "findings": findings, "free_gpus": free_per_node}
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        for item in findings:
            print(f"{item['status']}: {item['resource']} {item['reason']} [{item['source']}]")
        for node in sorted(free_per_node):
            verdict = "eligible" if node in eligible else "not eligible"
            print(f"{node}: {free_per_node[node]} free, {verdict}")
        print(f"Eligible nodes: {eligible}")

    return 0 if eligible and not findings else 1


if __name__ == "__main__":
    sys.exit(main())
