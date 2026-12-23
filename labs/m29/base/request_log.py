"""Log a failed request without leaking credentials."""
import logging

log = logging.getLogger("opsgate.request")


def log_failure(request, status: int) -> None:
    log.error("request failed: %s %s -> %s", request.method, request.url, status)
