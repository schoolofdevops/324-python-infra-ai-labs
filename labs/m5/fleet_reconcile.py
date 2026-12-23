# Two-rack fleet model with safe .get() lookups and pre-set duplicate detection

racks = {
    "R01": [
        {
            "hostname": "gpu-host-01",
            "rack": "R01",
            "serial": "SN-9001",
            "u_position": ("R01", 10),
            "free_disk_gib": 42.5,
            "total_disk_gib": 512.0,
            "power_redundant": True,
            "telemetry_age_seconds": 45,
            "free_gpus": 2,
            "gpu_serials": ["GPU-7001", "GPU-7002"],
        },
        {
            "hostname": "gpu-host-02",
            "rack": "R01",
            "serial": "SN-9003",
            "u_position": ("R01", 14),
            "free_disk_gib": 19.5,
            "total_disk_gib": 512.0,
            "power_redundant": True,
            "telemetry_age_seconds": 60,
            "free_gpus": 2,
            "gpu_serials": ["GPU-7003", "GPU-7003"],
        },
    ],
    "R02": [
        {
            "hostname": "app-node-01",
            "rack": "R02",
            "serial": "SN-9002",
            "u_position": ("R02", 6),
            "free_disk_gib": 38.4,
            "total_disk_gib": 256.0,
            "power_redundant": True,
            "telemetry_age_seconds": 30,
            "free_gpus": 0,
            "gpu_serials": [],
        },
        {
            "hostname": "gpu-host-03",
            "rack": "R02",
            "serial": "SN-9004",
            "u_position": ("R02", 10),
            "free_disk_gib": 31.0,
            "total_disk_gib": 512.0,
            # BMC payload omitted "power_redundant" during initial bring-up
            "telemetry_age_seconds": 50,
            "free_gpus": 2,
            "gpu_serials": ["GPU-7005", "GPU-7009"],
        },
    ],
}

# Fixed (rack, u_slot) tuple keys map physical coordinates to hostnames
slot_index = {
    ("R01", 10): "gpu-host-01",
    ("R01", 14): "gpu-host-02",
    ("R02", 6): "app-node-01",
    ("R02", 10): "gpu-host-03",
}

expected_gpu_serials = [
    "GPU-7001",
    "GPU-7002",
    "GPU-7003",
    "GPU-7004",
    "GPU-7005",
    "GPU-7006",
]

# Safe nested lookups: .get() + slicing without KeyError or IndexError
r01_hosts = racks.get("R01", [])
r02_hosts = racks.get("R02", [])
r03_hosts = racks.get("R03", [])

r01_u10_host = slot_index.get(("R01", 10), "UNASSIGNED")
r02_u18_host = slot_index.get(("R02", 18), "UNASSIGNED")

r02_last_host = r02_hosts[-1]
r02_last_power = r02_last_host.get("power_redundant")

if r02_last_power is None:
    r02_last_power_status = "UNKNOWN"
elif r02_last_power:
    r02_last_power_status = "OK"
else:
    r02_last_power_status = "CRITICAL"

# Concatenate raw PCIe GPU serial lists without mutating per-host lists
discovered_gpu_serials = (
    r01_hosts[0]["gpu_serials"]
    + r01_hosts[1]["gpu_serials"]
    + r02_hosts[0]["gpu_serials"]
    + r02_hosts[1]["gpu_serials"]
)

# Check duplicate serials BEFORE converting to sets
raw_gpu_count = len(discovered_gpu_serials)
expected_set = set(expected_gpu_serials)
discovered_set = set(discovered_gpu_serials)
unique_gpu_count = len(discovered_set)

duplicate_gpu_count = raw_gpu_count - unique_gpu_count
has_duplicate_gpus = raw_gpu_count != unique_gpu_count
dup_on_gpu_host_02 = len(r01_hosts[1]["gpu_serials"]) != len(set(r01_hosts[1]["gpu_serials"]))

missing_gpu_serials = sorted(expected_set - discovered_set)
unexpected_gpu_serials = sorted(discovered_set - expected_set)

if has_duplicate_gpus or len(missing_gpu_serials) > 0 or len(unexpected_gpu_serials) > 0:
    reconcile_status = "CRITICAL"
elif r02_last_power is None:
    reconcile_status = "UNKNOWN"
else:
    reconcile_status = "OK"

print(f"Racks modeled: R01={len(r01_hosts)} hosts, R02={len(r02_hosts)} hosts, R03={len(r03_hosts)} hosts")
print(f"Tuple lookup: ('R01', 10)->{r01_u10_host} | ('R02', 18)->{r02_u18_host}")
print(f"First two expected serials (slice): {expected_gpu_serials[:2]}")
print(f"Safe BMC check: {r02_last_host['hostname']} power_redundant={r02_last_power} -> power_status={r02_last_power_status}")
print(f"Duplicate check: has_duplicate_gpus={has_duplicate_gpus} (raw={raw_gpu_count}, unique={unique_gpu_count}, duplicates={duplicate_gpu_count}, dup_on_gpu_host_02={dup_on_gpu_host_02})")
print(f"Missing serials: {missing_gpu_serials}")
print(f"Unexpected serials: {unexpected_gpu_serials}")
print(f"Membership check: 'GPU-7004' in discovered_set -> {'GPU-7004' in discovered_set}")
print(f"Reconciliation status: {reconcile_status}")
