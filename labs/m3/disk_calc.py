# Validated disk capacity and numeric threshold report
BYTES_PER_GIB = 1024 ** 3
BYTES_PER_MIB = 1024 ** 2

# Primary staging host for model weights (canonical host fields)
hostname = "gpu-host-01"
rack = "R01"
serial = "SN-9001"
power_redundant = True
telemetry_age_seconds = 45
free_gpus = 2
last_scrub_error = None

raw_total_bytes = "549755813888"
raw_avail_bytes = "45634027520"

total_bytes = int(raw_total_bytes)
avail_bytes = int(raw_avail_bytes)
used_bytes = total_bytes - avail_bytes

total_disk_gib = total_bytes / BYTES_PER_GIB
free_disk_gib = avail_bytes / BYTES_PER_GIB
free_disk_mib = avail_bytes // BYTES_PER_MIB
free_pct = (avail_bytes / total_bytes) * 100
used_pct = (used_bytes / total_bytes) * 100

warn_free_gib = float("25.0")
gpu_low_disk = free_disk_gib < warn_free_gib

print(f"Host: {hostname} (rack={rack}, serial={serial})")
print(f"Capacity: {free_disk_gib:.2f} GiB free of {total_disk_gib:.2f} GiB ({free_pct:.1f}% free, {used_pct:.1f}% used)")
print(f"Raw free: {avail_bytes:,} bytes ({free_disk_mib:,} whole MiB)")
print(f"Status fields: power_redundant={power_redundant}, age={telemetry_age_seconds}s, gpus={free_gpus}, scrub_error={last_scrub_error}")
print(f"Threshold check: low_disk_warn={gpu_low_disk} (free_disk_gib < {warn_free_gib:.1f})")
print("---")

# Secondary application host (string comparison bug eliminated with int())
app_hostname = "app-node-01"
app_rack = "R02"
app_serial = "SN-9002"

app_total_bytes = int("274877906944")
app_avail_bytes = int("41231686042")
app_total_disk_gib = app_total_bytes / BYTES_PER_GIB
app_free_disk_gib = app_avail_bytes / BYTES_PER_GIB
app_free_pct = (app_avail_bytes / app_total_bytes) * 100

app_used_pct_num = int("85")
app_crit_ceiling_num = int("100")
app_crit_alert = app_used_pct_num > app_crit_ceiling_num

print(f"Host: {app_hostname} (rack={app_rack}, serial={app_serial})")
print(f"Capacity: {app_free_disk_gib:.2f} GiB free of {app_total_disk_gib:.2f} GiB ({app_free_pct:.1f}% free)")
print(f"Threshold check: used={app_used_pct_num}% > ceiling={app_crit_ceiling_num}% -> app_crit_alert={app_crit_alert}")
