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


def test_maintenance_with_good_telemetry_is_ok():
    assert classify_host({"free_disk_gib": 5.0, "in_maintenance": True}) == "OK"
    assert classify_host({"free_disk_gib": 20.0, "in_maintenance": True}) == "OK"


def test_maintenance_with_missing_disk_stays_unknown():
    assert classify_host({"free_disk_gib": None, "in_maintenance": True}) == "UNKNOWN"
    assert classify_host({"free_disk_gib": -1.0, "in_maintenance": True}) == "UNKNOWN"


def test_maintenance_with_stale_telemetry_stays_unknown():
    host = {"free_disk_gib": 5.0, "telemetry_age_seconds": 900, "in_maintenance": True}
    assert classify_host(host) == "UNKNOWN"


def test_not_in_maintenance_keeps_normal_bands():
    assert classify_host({"free_disk_gib": 5.0, "in_maintenance": False}) == "CRITICAL"
    assert classify_host({"free_disk_gib": 5.0}) == "CRITICAL"
