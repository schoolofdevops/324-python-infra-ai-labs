MAX_AGE_SECONDS = 300


def classify_host(host: dict) -> str:
    disk = host.get("free_disk_gib")
    age = host.get("telemetry_age_seconds")

    if disk is None or disk < 0:
        return "UNKNOWN"
    if age is not None and (age < 0 or age > MAX_AGE_SECONDS):
        return "UNKNOWN"

    if host.get("in_maintenance") is True:
        return "OK"

    if disk < 10.0:
        return "CRITICAL"
    if disk < 25.0:
        return "WARN"
    return "OK"
