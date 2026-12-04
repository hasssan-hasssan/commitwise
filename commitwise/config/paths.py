"""Resolve CommitWise's per-user configuration paths."""

import os
from pathlib import Path

from platformdirs import user_config_path

APP_NAME = "CommitWise" if os.name == "nt" else "commitwise"


def get_config_dir() -> Path:
    """Return the roaming config directory on Windows and XDG config on Linux."""
    return Path(user_config_path(APP_NAME, appauthor=False, roaming=True))


def get_config_path() -> Path:
    """Return the path to the global TOML configuration file."""
    return get_config_dir() / "config.toml"
