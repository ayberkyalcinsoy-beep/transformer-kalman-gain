"""Reproduce Table 1 of the proposal with the kalman_tracking package.

Usage: python scripts/run_preliminary.py [--config configs/preliminary.yaml]
"""

import argparse
from pathlib import Path

from kalman_tracking.experiments.config import load_yaml
from kalman_tracking.experiments.factory import build_preliminary_experiment
from kalman_tracking.experiments.preliminary import format_report

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "configs" / "preliminary.yaml"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config", type=Path, default=DEFAULT_CONFIG, help="experiment config (YAML)"
    )
    args = parser.parse_args()
    experiment = build_preliminary_experiment(load_yaml(args.config))
    print(format_report(experiment.run()))


if __name__ == "__main__":
    main()
