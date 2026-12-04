"""Shared test fixtures."""

from pathlib import Path
from typing import Any

import pytest

from kalman_tracking.experiments.config import load_yaml

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def preliminary_config(repo_root: Path) -> dict[str, Any]:
    return load_yaml(repo_root / "configs" / "preliminary.yaml")


@pytest.fixture(scope="session")
def datasets_config(repo_root: Path) -> dict[str, Any]:
    return load_yaml(repo_root / "configs" / "datasets.yaml")


@pytest.fixture(scope="session")
def datasets_v2_config(repo_root: Path) -> dict[str, Any]:
    return load_yaml(repo_root / "configs" / "datasets_v2.yaml")

