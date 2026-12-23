"""Log a failed request."""
import logging

log = logging.getLogger("opsgate.request")


def log_failure(request, status: int) -> None:
    log.error(
        "request failed: %s %s -> %s headers=%s",
        request.method, request.url, status, dict(request.headers),
    )
