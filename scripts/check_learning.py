"""Run the learning checks of Phase 3 on the real data and record the run (PLAN.md, Faz 3).

    python scripts/check_learning.py --config configs/learning_checks.yaml

Checks 1, 2, 3 and 6 with the model and the training settings of the training config the
checks config names. Writes results/runs/<date>_<name>/ (config, metrics with the git commit,
checks.csv, learning curves, summary.md) and adds a line to results/LOG.md. Only the training
and validation sets are read; no model is kept.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import resolve
from kalman_tracking.experiments.learning_checks import run_learning_checks
from kalman_tracking.learned import EpochRecord

REPO_ROOT = Path(__file__).resolve().parents[1]


def show_epoch(name: str, record: EpochRecord) -> None:
    print(
        f"{name}: epoch {record.epoch:4d}  train {record.train_rmse_m:7.1f} m  "
        f"validation {record.validation_rmse_m:7.1f} m  {record.seconds:5.1f} s",
        flush=True,
    )


def main() -> int:
    sys.stdout.reconfigure(errors="replace")  # a console without e.g. "Δ" prints "?"
    parser = argparse.ArgumentParser(description="Run the learning checks of Phase 3.")
    parser.add_argument("--config", default="configs/learning_checks.yaml")
    parser.add_argument("--device", help="override the device of the training config")
    parser.add_argument("--results-dir", default="results", help="runs/ and LOG.md go here")
    parser.add_argument("--no-log", action="store_true", help="do not add a line to LOG.md")
    args = parser.parse_args()

    config = load_yaml(resolve(REPO_ROOT, args.config))
    try:
        run_dir, outcomes = run_learning_checks(
            config,
            REPO_ROOT,
            resolve(REPO_ROOT, args.results_dir),
            date.today(),
            device=args.device,
            log=not args.no_log,
            progress=show_epoch,
        )
    except ConfigError as error:
        parser.error(str(error))
    print((run_dir / "summary.md").read_text(encoding="utf-8"))
    print(f"wrote {run_dir}")
    return 0 if all(outcome.passed for outcome in outcomes) else 1


if __name__ == "__main__":
    sys.exit(main())
