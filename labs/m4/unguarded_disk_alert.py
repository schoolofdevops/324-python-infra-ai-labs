# Broken attempt that removed 'if not free_disk_gib:' without adding 'is None'
hostname = "gpu-host-01"
rack = "R01"
free_disk_gib = None

if free_disk_gib < 10.0:
    status = "CRITICAL"
else:
    status = "OK"

print(f"host={hostname} rack={rack} free_disk_gib={free_disk_gib} status={status}")
