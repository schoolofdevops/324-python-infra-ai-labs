"""Fetch with retry."""
import time

import httpx


def fetch_with_retry(client: httpx.Client, url: str, sleep=time.sleep) -> httpx.Response:
    delay = 1
    while True:
        response = client.get(url)
        if response.status_code == 200:
            return response
        sleep(delay)
        delay = min(delay * 2, 30)
