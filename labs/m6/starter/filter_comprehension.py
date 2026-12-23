"""Optional lab starter: compare a single-clause filter vs a multi-condition accumulator."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
if (Path(__file__).resolve().parent / "fleet_fixtures.py").exists() is False:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fleet_fixtures import FLEET_12, RACK_ORDER

# TODO (Optional): Refactor this single-clause filter loop into a one-line list comprehension.
gpu_ready_hosts = []
for host in FLEET_12:
    if host["free_gpus"] >= 2:
        gpu_ready_hosts.append(host["hostname"])

# Keep this multi-condition per-rack accumulator as an explicit for loop for readability.
rack_unhealthy = {}
for rack in RACK_ORDER:
    rack_unhealthy[rack] = 0

for host in FLEET_12:
    free = host.get("free_disk_gib")
    if free is None or free < 0:
        status = "UNKNOWN"
    elif free < 10.0:
        status = "CRITICAL"
    elif free < 25.0:
        status = "WARN"
    else:
        status = "OK"

    if status == "OK":
        continue
    rack = host["rack"]
    rack_unhealthy[rack] = rack_unhealthy.get(rack, 0) + 1

print("GPU-ready candidate hosts (>=2 free GPUs):", gpu_ready_hosts)
print("Per-rack unhealthy counts (explicit loop):", rack_unhealthy)
