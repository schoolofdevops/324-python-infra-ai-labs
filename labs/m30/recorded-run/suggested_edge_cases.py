"""Five edge-case tests suggested by a coding agent after the suite was green.
Recorded output: a live agent will word these differently."""
from capcheck.capacity import evaluate_capacity


def test_nan_disk_is_unknown():
    assert evaluate_capacity(float("nan"), 45) == "UNKNOWN"


def test_exactly_ten_gib_is_warn():
    assert evaluate_capacity(10.0, 45) == "WARN"


def test_age_300_is_fresh():
    assert evaluate_capacity(42.5, 300) == "OK"


def test_age_zero_is_fresh():
    assert evaluate_capacity(30.0, 0) == "OK"


def test_integer_disk_value_is_accepted():
    assert evaluate_capacity(50, 45) == "OK"
