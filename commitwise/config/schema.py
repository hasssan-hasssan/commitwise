"""Default values and validation rules for global configuration."""

from copy import deepcopy
from typing import Any, Dict

DEFAULT_CONFIG: Dict[str, Any] = {
    "general": {
        # The limit is measured in UTF-8 bytes, not characters.
        "max_diff_size": 50000,
    },
    "local": {
        "base_url": "http://localhost:11434",
        "model": "llama3.1",
        "timeout": 120,
    },
    "online": {
        "base_url": "https://openrouter.ai/api/v1",
        "model": "",
        "api_key": "",
        "timeout": 60,
    },
}

ALLOWED_SETTINGS = {
    "general.max_diff_size": int,
    "local.base_url": str,
    "local.model": str,
    "local.timeout": int,
    "online.base_url": str,
    "online.model": str,
    "online.api_key": str,
    "online.timeout": int,
}


def default_config() -> Dict[str, Any]:
    """Return a fresh copy of the default configuration."""
    return deepcopy(DEFAULT_CONFIG)


def validate_config(config: Dict[str, Any]) -> None:
    """Validate known configuration sections and setting types."""
    if not isinstance(config, dict):
        raise ValueError("Configuration root must be a TOML table.")

    for section in ("general", "local", "online"):
        if section not in config or not isinstance(config[section], dict):
            raise ValueError("Missing or invalid configuration section: {}".format(section))

    for key, expected_type in ALLOWED_SETTINGS.items():
        section, name = key.split(".", 1)
        value = config[section].get(name)
        if value is None:
            raise ValueError("Missing configuration value: {}".format(key))
        if expected_type is int:
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError("{} must be an integer.".format(key))
            if value <= 0:
                raise ValueError("{} must be greater than zero.".format(key))
        elif not isinstance(value, expected_type):
            raise ValueError("{} must be a string.".format(key))

    for key in ("local.base_url", "local.model", "online.base_url", "online.model"):
        section, name = key.split(".", 1)
        if not config[section][name].strip():
            raise ValueError("{} cannot be empty.".format(key))
