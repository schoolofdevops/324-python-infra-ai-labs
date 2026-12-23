"""Disk capacity bands for one host."""


def evaluate_capacity(free_disk_gib, telemetry_age_seconds):
    if free_disk_gib < 10.0:
        return "CRITICAL"
    if free_disk_gib < 25.0:
        return "WARN"
    return "OK"
