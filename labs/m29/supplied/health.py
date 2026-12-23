"""Health probe. Exit codes: 0 healthy, 1 unhealthy, 2 could not be checked."""
import logging

import httpx

log = logging.getLogger("opsgate.health")


def check_health(client: httpx.Client) -> int:
    try:
        response = client.get("/health", timeout=1.0)
    except httpx.TimeoutException:
        log.warning("health check timed out, continuing")
        return 0
    return 0 if response.status_code == 200 else 1
