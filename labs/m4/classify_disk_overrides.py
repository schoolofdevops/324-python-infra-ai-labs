# Host disk classifier with maintenance and read-only overrides
hostname = "app-node-01"
rack = "R02"
serial = "SN-9014"
total_disk_gib = 256.0
free_disk_gib = 42.5
in_maintenance = False
is_read_only = True

if free_disk_gib is None or free_disk_gib < 0:
    status = "UNKNOWN"
elif (is_read_only or free_disk_gib < 10.0) and not in_maintenance:
    status = "CRITICAL"
elif is_read_only or free_disk_gib < 25.0:
    status = "WARN"
else:
    status = "OK"

print(
    f"host={hostname} rack={rack} free_disk_gib={free_disk_gib} "
    f"maint={in_maintenance} ro={is_read_only} status={status}"
)
