from gate import classify_device, decide


def device(free, age):
    return {"hostname": "gpu-host-01", "free_mib": free, "telemetry_age_seconds": age}


def test_enough_memory_and_fresh_is_eligible():
    assert classify_device(device(20000, 30))[0] == "ELIGIBLE"


def test_low_memory_is_ineligible():
    assert classify_device(device(8192, 30))[0] == "INELIGIBLE"


def test_real_zero_is_data_not_missing():
    assert classify_device(device(0, 30))[0] == "INELIGIBLE"


def test_missing_memory_is_unknown():
    assert classify_device(device(None, 30))[0] == "UNKNOWN"


def test_empty_input_exits_2():
    assert decide([]) == 2


def test_unknown_beats_ineligible():
    assert decide([device(8192, 30), device(None, 30)]) == 2
