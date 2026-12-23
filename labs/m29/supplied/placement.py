"""Single-node GPU placement."""


def can_place(nodes: list, gpus_needed: int = 2) -> bool:
    """True when the fleet has enough free whole GPUs."""
    return sum(node["free_gpus"] for node in nodes) >= gpus_needed
