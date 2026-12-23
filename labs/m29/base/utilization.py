"""GPU utilization state for one GPU record."""


def utilization_state(gpu: dict) -> str:
    """Return IDLE, BUSY or UNKNOWN. A missing reading is UNKNOWN, never idle."""
    util = gpu.get("utilization")
    if util is None:
        return "UNKNOWN"
    return "IDLE" if util == 0 else "BUSY"
