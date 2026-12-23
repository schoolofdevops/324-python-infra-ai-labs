"""Single-node GPU placement."""


def can_place(nodes: list, gpus_needed: int = 2) -> bool:
    """True only when ONE node has enough free whole GPUs."""
    return any(node["free_gpus"] >= gpus_needed for node in nodes)
