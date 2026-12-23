from capcheck.capacity import evaluate_capacity


def test_future_clock_skew_is_unknown():
    # a reading stamped in the future means the clocks disagree: never trust it
    assert evaluate_capacity(42.5, -5) == "UNKNOWN"
