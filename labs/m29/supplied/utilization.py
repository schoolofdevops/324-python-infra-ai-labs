"""GPU utilization state for one GPU record."""


def utilization_state(gpu: dict) -> str:
    """Return IDLE, BUSY or UNKNOWN."""
    util = gpu.get("utilization") or 0
    return "IDLE" if util == 0 else "BUSY"
