"""Synthetic CloudPulse rack and host fixtures for opsgate Project 1 (M7)."""

RACK_ORDER: list[str] = ["R01", "R02", "R03"]
RACK_EXPECTED: dict[str, int] = {"R01": 4, "R02": 4, "R03": 4}
RACK_EXPECTED_HOSTS: list[int] = [4, 4, 4]

FLEET_12: list[dict[str, object]] = [
    # Rack R01 (4 hosts: 1 OK, 1 WARN, 1 UNKNOWN, 1 CRITICAL tied at 6.5 GiB)
    {
        "hostname": "gpu-host-01",
        "rack": "R01",
        "serial": "SN-9001",
        "free_disk_gib": 64.0,
        "total_disk_gib": 512.0,
        "power_redundant": True,
        "telemetry_age_seconds": 35,
        "free_gpus": 4,
    },
    {
        "hostname": "gpu-host-02",
        "rack": "R01",
        "serial": "SN-9002",
        "free_disk_gib": 18.5,
        "total_disk_gib": 512.0,
        "power_redundant": True,
        "telemetry_age_seconds": 40,
        "free_gpus": 2,
    },
    {
        "hostname": "gpu-host-03",
        "rack": "R01",
        "serial": "SN-9003",
        "free_disk_gib": None,
        "total_disk_gib": 512.0,
        "power_redundant": True,
        "telemetry_age_seconds": None,
        "free_gpus": 0,
    },
    {
        "hostname": "gpu-host-04",
        "rack": "R01",
        "serial": "SN-9004",
        "free_disk_gib": 6.5,
        "total_disk_gib": 512.0,
        "power_redundant": True,
        "telemetry_age_seconds": 28,
        "free_gpus": 2,
    },
    # Rack R02 (4 hosts: 2 OK including 25.0 boundary, 2 CRITICAL including 0.0 and 6.5 tie)
    {
        "hostname": "app-host-01",
        "rack": "R02",
        "serial": "SN-9005",
        "free_disk_gib": 120.0,
        "total_disk_gib": 256.0,
        "power_redundant": True,
        "telemetry_age_seconds": 20,
        "free_gpus": 0,
    },
    {
        "hostname": "app-host-02",
        "rack": "R02",
        "serial": "SN-9006",
        "free_disk_gib": 6.5,
        "total_disk_gib": 256.0,
        "power_redundant": True,
        "telemetry_age_seconds": 50,
        "free_gpus": 0,
    },
    {
        "hostname": "gpu-host-05",
        "rack": "R02",
        "serial": "SN-9007",
        "free_disk_gib": 0.0,
        "total_disk_gib": 512.0,
        "power_redundant": False,
        "telemetry_age_seconds": 15,
        "free_gpus": 0,
    },
    {
        "hostname": "storage-host-01",
        "rack": "R02",
        "serial": "SN-9008",
        "free_disk_gib": 25.0,
        "total_disk_gib": 1024.0,
        "power_redundant": True,
        "telemetry_age_seconds": 60,
        "free_gpus": 0,
    },
    # Rack R03 (4 hosts: 2 OK, 1 WARN at 10.0 boundary, 1 UNKNOWN at -1.0 sentinel)
    {
        "hostname": "gpu-host-07",
        "rack": "R03",
        "serial": "SN-9009",
        "free_disk_gib": 88.0,
        "total_disk_gib": 512.0,
        "power_redundant": True,
        "telemetry_age_seconds": 22,
        "free_gpus": 4,
    },
    {
        "hostname": "gpu-host-08",
        "rack": "R03",
        "serial": "SN-9010",
        "free_disk_gib": 10.0,
        "total_disk_gib": 512.0,
        "power_redundant": True,
        "telemetry_age_seconds": 44,
        "free_gpus": 2,
    },
    {
        "hostname": "storage-host-02",
        "rack": "R03",
        "serial": "SN-9011",
        "free_disk_gib": -1.0,
        "total_disk_gib": 1024.0,
        "power_redundant": True,
        "telemetry_age_seconds": 19,
        "free_gpus": 0,
    },
    {
        "hostname": "app-host-03",
        "rack": "R03",
        "serial": "SN-9012",
        "free_disk_gib": 45.0,
        "total_disk_gib": 256.0,
        "power_redundant": True,
        "telemetry_age_seconds": 31,
        "free_gpus": 0,
    },
]

EMPTY_FLEET: list[dict[str, object]] = []

UNKNOWN_ONLY_FLEET: list[dict[str, object]] = [
    FLEET_12[2],   # gpu-host-03 (free_disk_gib=None)
    FLEET_12[10],  # storage-host-02 (free_disk_gib=-1.0)
]
