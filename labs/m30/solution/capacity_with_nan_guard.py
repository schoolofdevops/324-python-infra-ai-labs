"""Disk capacity bands for one host."""
import math

MAX_AGE_SECONDS = 300


def evaluate_capacity(free_disk_gib, telemetry_age_seconds):
    if free_disk_gib is None or math.isnan(free_disk_gib) or free_disk_gib < 0:
        return "UNKNOWN"
    if telemetry_age_seconds < 0:
        return "UNKNOWN"
    if telemetry_age_seconds > MAX_AGE_SECONDS:
        return "UNKNOWN"
    if free_disk_gib < 10.0:
        return "CRITICAL"
    if free_disk_gib < 25.0:
        return "WARN"
    return "OK"
