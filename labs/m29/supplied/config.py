"""Read on/off flags from a config dict."""


def is_enabled(config: dict) -> bool:
    """Config values arrive as strings."""
    return bool(config.get("enabled", "false"))
