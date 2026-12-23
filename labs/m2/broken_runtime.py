"""Capacity ratio check for gpu-host-02 on rack R01 at CloudPulse."""

hostname = "gpu-host-02"
rack = "R01"
serial = "SN-9002"
free_disk_gib = 128.0
total_disk_gib = 0.0
power_redundant = True
telemetry_age_seconds = 30
free_gpus = 2

used_disk_gib = total_disk_gib - free_disk_gib
used_disk_pct = (used_disk_gib / total_disk_gib) * 100

print(f"=== Capacity Check: {hostname} ({rack} / {serial}) ===")
print(f"Disk usage : {used_disk_pct:.1f}% used ({free_disk_gib:.1f} GiB free of {total_disk_gib:.1f} GiB)")
print(f"Power PSU  : redundant={power_redundant} | telemetry_age={telemetry_age_seconds}s | free_gpus={free_gpus}")
