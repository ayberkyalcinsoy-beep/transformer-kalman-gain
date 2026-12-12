"""Reproduce Table 1 of the proposal with the kalman_tracking package.

Usage: python scripts/run_preliminary.py [--config configs/preliminary.yaml] [--json PATH]

With --json the result is also written as JSON (the final report reads its numbers from
results/preliminary/table1.json).
"""

import argparse
import dataclasses
import json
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
    parser.add_argument("--json", type=Path, help="also write the result to this JSON file")
    args = parser.parse_args()
    experiment = build_preliminary_experiment(load_yaml(args.config))
    result = experiment.run()
    print(format_report(result))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(dataclasses.asdict(result), indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.json}")


if __name__ == "__main__":
    main()
