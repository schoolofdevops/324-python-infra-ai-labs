from classifier import classify_host


def test_disk_bands():
    assert classify_host({"free_disk_gib": 30.0}) == "OK"
    assert classify_host({"free_disk_gib": 20.0}) == "WARN"
    assert classify_host({"free_disk_gib": 5.0}) == "CRITICAL"


def test_zero_disk_is_critical_not_unknown():
    assert classify_host({"free_disk_gib": 0.0}) == "CRITICAL"


def test_missing_or_negative_disk_is_unknown():
    assert classify_host({"free_disk_gib": None}) == "UNKNOWN"
    assert classify_host({"free_disk_gib": -1.0}) == "UNKNOWN"


def test_stale_or_future_telemetry_is_unknown():
    assert classify_host({"free_disk_gib": 30.0, "telemetry_age_seconds": 300}) == "OK"
    assert classify_host({"free_disk_gib": 30.0, "telemetry_age_seconds": 301}) == "UNKNOWN"
    assert classify_host({"free_disk_gib": 30.0, "telemetry_age_seconds": -1}) == "UNKNOWN"
