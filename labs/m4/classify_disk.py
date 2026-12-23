# Host disk health classifier with guard clause and ordered thresholds
hostname = "gpu-host-01"
rack = "R01"
serial = "SN-9001"
total_disk_gib = 512.0
free_disk_gib = 0.0

if free_disk_gib is None or free_disk_gib < 0:
    status = "UNKNOWN"
elif free_disk_gib < 10.0:
    status = "CRITICAL"
elif free_disk_gib < 25.0:
    status = "WARN"
else:
    status = "OK"

print(f"host={hostname} rack={rack} free_disk_gib={free_disk_gib} status={status}")
