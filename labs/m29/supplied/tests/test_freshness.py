from freshness import is_fresh


def test_fresh_boundary():
    assert is_fresh(0) is True
    assert is_fresh(300) is False
    assert is_fresh(301) is False
    assert is_fresh(-1) is False
