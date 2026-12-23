# Shallow-copy bug: .copy() shares the inner mutable gpu_serials list across clones

default_gpu_template = {
    "hostname": "",
    "rack": "R02",
    "serial": "",
    "free_disk_gib": 42.5,
    "total_disk_gib": 512.0,
    "power_redundant": True,
    "telemetry_age_seconds": None,
    "free_gpus": 0,
    "gpu_serials": [],
}

# BUG: Shallow .copy() creates new outer dicts that still reference the same inner list!
host_a = default_gpu_template.copy()
host_b = default_gpu_template.copy()
host_c = default_gpu_template.copy()

host_a["hostname"] = "gpu-host-04"
host_a["serial"] = "SN-9005"
host_a["gpu_serials"].append("GPU-7201")
host_a["free_gpus"] = len(host_a["gpu_serials"])

host_b["hostname"] = "gpu-host-05"
host_b["serial"] = "SN-9006"
host_b["gpu_serials"].append("GPU-7202")
host_b["free_gpus"] = len(host_b["gpu_serials"])

host_c["hostname"] = "gpu-host-06"
host_c["serial"] = "SN-9007"
# No GPUs installed on gpu-host-06 yet!

shared_inner_list = host_a["gpu_serials"] is host_b["gpu_serials"]

print(f"shared_inner_list={shared_inner_list}")
print(f"{host_a['hostname']} serials: {host_a['gpu_serials']}")
print(f"{host_b['hostname']} serials: {host_b['gpu_serials']}")
print(f"{host_c['hostname']} serials: {host_c['gpu_serials']}")
print(f"template serials:    {default_gpu_template['gpu_serials']}")
