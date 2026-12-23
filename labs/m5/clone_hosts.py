# Deep-copy fix: copy.deepcopy() duplicates both the outer dict and nested lists
import copy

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

host_a = copy.deepcopy(default_gpu_template)
host_b = copy.deepcopy(default_gpu_template)
host_c = copy.deepcopy(default_gpu_template)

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
host_c["free_gpus"] = len(host_c["gpu_serials"])

shared_inner_list = host_a["gpu_serials"] is host_b["gpu_serials"]

print(f"shared_inner_list={shared_inner_list}")
print(f"{host_a['hostname']} serials: {host_a['gpu_serials']} (free_gpus={host_a['free_gpus']})")
print(f"{host_b['hostname']} serials: {host_b['gpu_serials']} (free_gpus={host_b['free_gpus']})")
print(f"{host_c['hostname']} serials: {host_c['gpu_serials']} (free_gpus={host_c['free_gpus']})")
print(f"template serials:    {default_gpu_template['gpu_serials']}")
