import logging

import httpx

from request_log import log_failure


def test_failure_is_logged(caplog):
    request = httpx.Request("GET", "http://gpu-host-01.test/readings")
    with caplog.at_level(logging.ERROR):
        log_failure(request, 503)
    assert "503" in caplog.text
