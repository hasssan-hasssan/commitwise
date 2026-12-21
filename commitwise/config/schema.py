"""Default values and validation rules for global configuration."""
from copy import deepcopy
from typing import Any, Dict
from urllib.parse import urlparse

DEFAULT_CONFIG: Dict[str, Any] = {
    "general": {"max_diff_size": 50000},
    "local": {"base_url": "http://localhost:11434", "model": "llama3.1", "timeout": 120},
    "online": {"base_url": "https://openrouter.ai/api/v1", "model": "", "api_key": "", "timeout": 60},
}
ALLOWED_SETTINGS = {
    "general.max_diff_size": int, "local.base_url": str, "local.model": str,
    "local.timeout": int, "online.base_url": str, "online.model": str,
    "online.api_key": str, "online.timeout": int,
}

def default_config() -> Dict[str, Any]:
    return deepcopy(DEFAULT_CONFIG)

def validate_config(config: Dict[str, Any]) -> None:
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
    for key in ("local.base_url", "local.model", "online.base_url"):
        section, name = key.split(".", 1)
        value = config[section][name]
        if not value.strip():
            raise ValueError("{} cannot be empty.".format(key))
    for key in ("local.base_url", "online.base_url"):
        section, name = key.split(".", 1)
        parsed = urlparse(config[section][name])
        if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.username or parsed.password:
            raise ValueError("{} must be a valid HTTP(S) URL without embedded credentials.".format(key))
    if any(ord(char) < 32 for char in config["online"]["api_key"]):
        raise ValueError("online.api_key cannot contain control characters.")
