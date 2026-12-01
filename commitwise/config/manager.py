"""Load, validate, update, and safely write global CommitWise config."""

import os
import tempfile
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, Optional

import tomlkit

from commitwise.config.paths import get_config_dir, get_config_path
from commitwise.config.schema import (
    ALLOWED_SETTINGS,
    default_config,
    validate_config,
)


class ConfigError(Exception):
    """Raised when CommitWise configuration cannot be read or updated."""


class ConfigManager:
    """Manage the single per-user CommitWise TOML configuration."""

    def __init__(
        self,
        config_path: Optional[Path] = None,
        config_dir: Optional[Path] = None,
    ) -> None:
        self.config_path = Path(config_path) if config_path else get_config_path()
        self.config_dir = (
            Path(config_dir) if config_dir else self.config_path.parent
        )

    def load(self) -> Dict[str, Any]:
        """Load the configuration, creating a default file on first use."""
        if not self.config_path.exists():
            config = default_config()
            self.save(config)
            return config

        try:
            with self.config_path.open("r", encoding="utf-8") as config_file:
                parsed = tomlkit.parse(config_file.read())
            config = self._to_plain_dict(parsed)
            validate_config(config)
            return config
        except (OSError, ValueError, tomlkit.exceptions.ParseError) as exc:
            raise ConfigError(
                "Unable to load configuration at {}: {}".format(
                    self.config_path, exc
                )
            ) from exc

    def save(self, config: Dict[str, Any]) -> None:
        """Validate and atomically save a complete configuration."""
        try:
            validate_config(config)
            document = tomlkit.document()
            for section_name, values in config.items():
                section = tomlkit.table()
                for key, value in values.items():
                    section.add(key, value)
                document.add(section_name, section)

            self.config_dir.mkdir(parents=True, exist_ok=True)
            file_descriptor, temporary_name = tempfile.mkstemp(
                prefix=".commitwise-",
                suffix=".toml.tmp",
                dir=str(self.config_dir),
            )
            try:
                with os.fdopen(file_descriptor, "w", encoding="utf-8", newline="\n") as temp_file:
                    temp_file.write(tomlkit.dumps(document))
                    temp_file.flush()
                    os.fsync(temp_file.fileno())
                os.replace(temporary_name, str(self.config_path))
            finally:
                if os.path.exists(temporary_name):
                    os.unlink(temporary_name)
        except (OSError, ValueError, TypeError) as exc:
            raise ConfigError("Unable to save configuration: {}".format(exc)) from exc

    def set_value(self, key: str, value: Any) -> Dict[str, Any]:
        """Update one allowlisted dotted setting and persist the result."""
        if key not in ALLOWED_SETTINGS:
            raise ConfigError("Unknown configuration setting: {}".format(key))

        expected_type = ALLOWED_SETTINGS[key]
        if expected_type is int:
            try:
                if isinstance(value, bool):
                    raise ValueError
                converted_value = int(value)
            except (TypeError, ValueError) as exc:
                raise ConfigError("{} must be an integer.".format(key)) from exc
        else:
            converted_value = str(value)

        config = self.load()
        section, name = key.split(".", 1)
        config[section][name] = converted_value
        try:
            validate_config(config)
        except ValueError as exc:
            raise ConfigError(str(exc)) from exc
        self.save(config)
        return config

    def get_masked_config(self) -> Dict[str, Any]:
        """Return configuration safe for display; never reveal the API key."""
        config = deepcopy(self.load())
        api_key = config["online"].get("api_key", "")
        if api_key:
            config["online"]["api_key"] = "********"
        return config

    @staticmethod
    def _to_plain_dict(parsed: Any) -> Dict[str, Any]:
        """Convert TOMLKit tables into ordinary Python dictionaries."""
        result: Dict[str, Any] = {}
        for section_name, values in parsed.items():
            if not hasattr(values, "items"):
                result[section_name] = values
                continue
            result[section_name] = {
                key: value.unwrap() if hasattr(value, "unwrap") else value
                for key, value in values.items()
            }
        return result
