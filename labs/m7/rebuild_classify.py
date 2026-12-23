"""Optional recall exercise: standalone classify_host rebuilt without notes (M7)."""


def classify_host(
    host: dict[str, object],
    *,
    crit_gib: float = 10.0,
    warn_gib: float = 25.0,
) -> str:
    """Return canonical disk health (OK, WARN, CRITICAL, UNKNOWN) without mutating host."""
    raw_free = host.get("free_disk_gib")
    if raw_free is None or isinstance(raw_free, bool) or not isinstance(raw_free, (int, float)):
        return "UNKNOWN"
    free_gib: float | None = float(raw_free)
    if free_gib < 0.0:
        return "UNKNOWN"
    if free_gib < crit_gib:
        return "CRITICAL"
    if free_gib < warn_gib:
        return "WARN"
    return "OK"
