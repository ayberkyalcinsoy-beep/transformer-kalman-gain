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


def merge_specs(base: Mapping[str, Any], override: Mapping[str, Any]) -> dict[str, Any]:
    """Merge two config sections; values in `override` win.

    Nested sections are merged key by key, except when `override` names a different `type`:
    then it replaces the section of `base` as a whole.
    """
    merged = dict(base)
    for key, value in override.items():
        current = merged.get(key)
        same_type = (
            isinstance(value, Mapping)
            and isinstance(current, Mapping)
            and value.get("type", current.get("type")) == current.get("type")
        )
        merged[key] = merge_specs(current, value) if same_type else value
    return merged
