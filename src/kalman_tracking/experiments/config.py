"""Reading experiment configuration files."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml


class ConfigError(ValueError):
    """Raised when a configuration is missing a value or names something unknown."""


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Read a YAML configuration file whose top level is a mapping."""
    with open(path, encoding="utf-8") as stream:
        content = yaml.safe_load(stream)
    if not isinstance(content, dict):
        raise ConfigError(f"{path}: the top level of a config file must be a mapping")
    return content


def require(section: Mapping[str, Any], key: str, where: str = "the config") -> Any:
    """Return section[key], or fail with a message that names the missing entry."""
    if not isinstance(section, Mapping) or key not in section:
        raise ConfigError(f"missing '{key}' in {where}")
    return section[key]
