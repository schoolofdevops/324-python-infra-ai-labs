"""Fetch with a small, bounded retry."""
import time

import httpx

MAX_ATTEMPTS = 3
RETRY_STATUS = {502, 503, 504}


def fetch_with_retry(client: httpx.Client, url: str, sleep=time.sleep) -> httpx.Response:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        response = client.get(url)
        if response.status_code == 200:
            return response
        if response.status_code in RETRY_STATUS and attempt < MAX_ATTEMPTS:
            sleep(2 ** (attempt - 1))
            continue
        response.raise_for_status()
        return response
    raise RuntimeError("unreachable")
