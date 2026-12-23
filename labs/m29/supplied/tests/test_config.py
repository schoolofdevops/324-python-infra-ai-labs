from config import is_enabled


def test_enabled_true_and_empty():
    assert is_enabled({"enabled": "true"}) is True
    assert is_enabled({"enabled": ""}) is False
