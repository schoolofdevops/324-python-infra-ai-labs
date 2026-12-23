from utilization import utilization_state


def test_idle_and_busy():
    assert utilization_state({"utilization": 0}) == "IDLE"
    assert utilization_state({"utilization": 55}) == "BUSY"
