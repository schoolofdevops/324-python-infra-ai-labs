from opsgate.cli import main, needs_attention


def test_below_minimum_needs_attention():
    assert needs_attention(19) is True


def test_exactly_minimum_is_ok():
    assert needs_attention(20) is False


def test_unknown_needs_attention():
    assert needs_attention(None) is True


def test_main_exit_codes():
    assert main(["--free-gb", "25"]) == 0
    assert main(["--free-gb", "19"]) == 1
    assert main([]) == 1
