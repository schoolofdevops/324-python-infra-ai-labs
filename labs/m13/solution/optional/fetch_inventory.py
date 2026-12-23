"""Fetch every page of the host inventory from the mock API."""
import os
import sys

import httpx

BASE_URL = os.environ.get("LAB_BASE_URL", "http://127.0.0.1:8713")
MAX_PAGES = 50
TIMEOUT = httpx.Timeout(2.0)


def get_json(client, path, params=None):
    response = client.get(path, params=params)
    response.raise_for_status()
    return response.json()


def fetch_hosts(client):
    hosts = []
    cursor = None
    for page in range(1, MAX_PAGES + 1):
        print(f"Fetching page {page}...")
        params = {"cursor": cursor} if cursor else None
        data = get_json(client, "/api/hosts", params)
        hosts.extend(data["hosts"])
        cursor = data["next_cursor"]
        if cursor is None:
            return hosts, page
    raise RuntimeError(f"stopped after {MAX_PAGES} pages, the server never ended the list")


def redacted(headers):
    return {k: ("[redacted]" if k.lower() == "authorization" else v) for k, v in headers.items()}


def fetch_linked(client, path):
    items = []
    url = path
    for page in range(1, MAX_PAGES + 1):
        print(f"Fetching page {page}...")
        response = client.get(url)
        response.raise_for_status()
        items.extend(response.json())
        next_link = response.links.get("next")
        if next_link is None:
            return items, page
        url = next_link["url"]
    raise RuntimeError(f"stopped after {MAX_PAGES} pages, the server never ended the list")


def main():
    token = os.environ.get("LAB_TOKEN", "")
    if not token:
        print("Error [config] LAB_TOKEN is not set")
        return 2
    args = sys.argv[1:]
    follow_links = "--links" in args
    paths = [a for a in args if a != "--links"]
    path = paths[0] if paths else None
    headers = {"Authorization": f"Bearer {token}"}
    try:
        with httpx.Client(base_url=BASE_URL, headers=headers, timeout=TIMEOUT) as client:
            if os.environ.get("LAB_DEBUG"):
                print("Request headers:", redacted(client.headers))
            if follow_links:
                builds, pages = fetch_linked(client, path or "/api/builds")
                print(f"Fetched {len(builds)} builds across {pages} pages.")
                return 0
            if path:
                print(get_json(client, path))
                return 0
            hosts, pages = fetch_hosts(client)
            print(f"Fetched {len(hosts)} hosts across {pages} pages.")
            return 0
    except httpx.TimeoutException:
        print(f"Error [transport] no answer within {TIMEOUT.read} seconds")
    except httpx.ConnectError:
        print("Error [transport] cannot connect to the API")
    except httpx.HTTPStatusError as exc:
        print(f"Error [status] HTTP {exc.response.status_code}")
    except ValueError:
        print("Error [body] response is not valid JSON")
    except RuntimeError as exc:
        print(f"Error [pagination] {exc}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
