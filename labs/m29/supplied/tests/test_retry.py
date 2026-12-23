import httpx

from retry import fetch_with_retry


def test_recovers_after_two_503s():
    answers = [503, 503, 200]
    transport = httpx.MockTransport(lambda request: httpx.Response(answers.pop(0)))
    client = httpx.Client(transport=transport, base_url="http://gpu-host-01.test")
    response = fetch_with_retry(client, "/readings", sleep=lambda seconds: None)
    assert response.status_code == 200
