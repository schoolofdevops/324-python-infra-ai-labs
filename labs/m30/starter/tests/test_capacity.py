import pytest

from capcheck.capacity import evaluate_capacity


@pytest.mark.parametrize(
    "free, expected",
    [(0.0, "CRITICAL"), (9.9, "CRITICAL"), (10.0, "WARN"), (24.9, "WARN"), (25.0, "OK"), (42.5, "OK")],
)
def test_disk_bands(free, expected):
    assert evaluate_capacity(free, 45) == expected
