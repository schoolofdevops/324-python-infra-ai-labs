# Initial disk alert draft for host preflight (contains defects to diagnose)
hostname = "gpu-host-01"
rack = "R01"
serial = "SN-9001"
total_disk_gib = 512.0
free_disk_gib = 0.0

if not free_disk_gib:
    status = "UNKNOWN"
elif free_disk_gib < 25.0:
    status = "WARN"
elif free_disk_gib < 10.0:
    status = "CRITICAL"
else:
    status = "OK"

print(f"host={hostname} rack={rack} free_disk_gib={free_disk_gib} status={status}")
