"""Fetch one host reading from a telemetry endpoint."""
import json
import urllib.request


def fetch_reading(url, timeout=2.0):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        body = json.load(response)
    return body["free_disk_gib"], body["telemetry_age_seconds"]
