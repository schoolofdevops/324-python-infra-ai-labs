# Broken fleet lookup: crashes with KeyError when BMC omits "power_redundant"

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

r01_first_host = racks["R01"][0]
r02_last_host = racks["R02"][-1]

print(f"R01 first: {r01_first_host['hostname']} redundant_psu={r01_first_host['power_redundant']}")
print(f"R02 last:  {r02_last_host['hostname']} redundant_psu={r02_last_host['power_redundant']}")
