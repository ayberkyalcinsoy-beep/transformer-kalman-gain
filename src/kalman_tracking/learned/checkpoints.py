"""Saving and reading trained learned-gain filters (PLAN.md: every model goes to checkpoints/
with its weights, its configuration and its seed)."""

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import torch
from torch import nn

FORMAT_VERSION = 1


def save_checkpoint(
    path: str | Path, model: nn.Module, spec: Mapping[str, Any], details: Mapping[str, Any]
) -> Path:
    """Write the trained weights with the model configuration `spec` and `details` (seed,
    training summary, ...). `spec` and `details` must hold plain values (numbers, strings,
    lists, dicts). The file is never left half written."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    content = {
        **dict(details),
        "format_version": FORMAT_VERSION,
        "model": dict(spec),
        "state_dict": {name: value.detach().cpu() for name, value in model.state_dict().items()},
    }
    temporary = path.with_name(path.name + ".tmp")
    torch.save(content, temporary)
    os.replace(temporary, path)
    return path


def read_checkpoint(path: str | Path) -> dict[str, Any]:
    """Read a checkpoint; only plain values and tensors are accepted (`weights_only`)."""
    content = torch.load(path, map_location="cpu", weights_only=True)
    if not isinstance(content, dict) or content.get("format_version") != FORMAT_VERSION:
        raise ValueError(f"{path}: not a checkpoint of format version {FORMAT_VERSION}")
    return content
