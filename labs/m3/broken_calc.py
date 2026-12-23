# Starter capacity script (intentionally broken)
BYTES_PER_GIB = 1024 ** 3

hostname = "gpu-host-01"
rack = "R01"

# Raw fields copied straight from `df -B1` text output
raw_total_bytes = "549755813888"
raw_avail_bytes = "45634027520"

free_disk_gib = raw_avail_bytes / BYTES_PER_GIB
print(hostname, rack, free_disk_gib)
