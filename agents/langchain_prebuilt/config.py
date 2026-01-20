"""Configuration for LangChain ReAct Agent."""

# Default configuration for LangChain ReAct agent
DEFAULT_CONFIG = {
    "model": "claude-sonnet-4-5",
    "temperature": 0.7,
    "max_iterations": 15,
    "verbose": True,
    "max_tokens": 4096,
}


def get_agent_config(overrides: dict = None) -> dict:
    """Get agent configuration with optional overrides.

    Args:
        overrides: Dictionary of config values to override

    Returns:
        Complete configuration dictionary
    """
    config = DEFAULT_CONFIG.copy()
    if overrides:
        config.update(overrides)
    return config
