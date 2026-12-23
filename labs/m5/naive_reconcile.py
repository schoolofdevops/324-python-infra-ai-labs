# Naive set reconciliation: converts discovered list to set() before checking duplicates

expected_gpu_serials = [
    "GPU-7001",
    "GPU-7002",
    "GPU-7003",
    "GPU-7004",
    "GPU-7005",
    "GPU-7006",
]

# Raw PCIe GPU serial lists reported across R01 and R02 hosts
gpu_host_01_gpus = ["GPU-7001", "GPU-7002"]
gpu_host_02_gpus = ["GPU-7003", "GPU-7003"]
app_node_01_gpus = []
gpu_host_03_gpus = ["GPU-7005", "GPU-7009"]

discovered_gpu_serials = (
    gpu_host_01_gpus + gpu_host_02_gpus + app_node_01_gpus + gpu_host_03_gpus
)

slot_count_match = len(discovered_gpu_serials) == len(expected_gpu_serials)

# BUG: Early set() conversion silently discards the second "GPU-7003" entry!
expected_set = set(expected_gpu_serials)
discovered_set = set(discovered_gpu_serials)

missing_gpu_serials = sorted(expected_set - discovered_set)
unexpected_gpu_serials = sorted(discovered_set - expected_set)

print(f"PCIe slots scanned: {len(discovered_gpu_serials)} | Expected count: {len(expected_gpu_serials)}")
print(f"Slot count match: {slot_count_match}")
print(f"Missing serials: {missing_gpu_serials}")
print(f"Unexpected serials: {unexpected_gpu_serials}")
print("Duplicate serials detected: False (not checked before set conversion)")
