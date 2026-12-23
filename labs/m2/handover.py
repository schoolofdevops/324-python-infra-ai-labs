"""Shift handover summary for Priya on rack R01 at CloudPulse."""

BYTES_PER_GIB = 1024 ** 3

hostname = "gpu-host-01"
rack = "R01"
serial = "SN-9001"
free_disk_gib = 42.5
total_disk_gib = 512.0
power_redundant = True
telemetry_age_seconds = 45
free_gpus = 2

used_disk_gib = total_disk_gib - free_disk_gib
free_disk_bytes = int(free_disk_gib * BYTES_PER_GIB)

print(f"=== Shift Handover: {hostname} ({rack} / {serial}) ===")
print(f"Free disk : {free_disk_gib:.1f} GiB of {total_disk_gib:.1f} GiB ({free_disk_bytes} bytes)")
print(f"Used disk : {used_disk_gib:.1f} GiB")
print(f"Power PSU : redundant={power_redundant} | telemetry_age={telemetry_age_seconds}s | free_gpus={free_gpus}")
