"""Read on/off flags from a config dict."""


def is_enabled(config: dict) -> bool:
    """Config values arrive as strings. Only the text 'true' means enabled."""
    return str(config.get("enabled", "false")).strip().lower() == "true"
