import httpx

from health import check_health


def client_for(status):
    transport = httpx.MockTransport(lambda request: httpx.Response(status))
    return httpx.Client(transport=transport, base_url="http://gpu-host-01.test")


def test_healthy_is_zero():
    assert check_health(client_for(200)) == 0


def test_unhealthy_is_one():
    assert check_health(client_for(503)) == 1
