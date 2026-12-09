"""Train a learned-gain filter with one seed and record the run (PLAN.md, Faz 3).

    python scripts/train.py --config configs/train_gru.yaml --seed 1

Writes the model to checkpoints/<date>_<name>_seed<seed>/model.pt and the run record to
results/runs/<date>_<name>_seed<seed>/ (config, metrics with the git commit and the history,
learning curve, summary.md), and adds a line to results/LOG.md. Only the training and
validation sets are read. A config with `base: <file>` changes only some entries of that
file's config (e.g. configs/train_gru_v2_1k.yaml); the run records the whole config.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError
from kalman_tracking.experiments.data_pipeline import resolve
from kalman_tracking.experiments.training import load_training_config, run_training
from kalman_tracking.learned import EpochRecord

REPO_ROOT = Path(__file__).resolve().parents[1]


def show_epoch(record: EpochRecord) -> None:
    print(
        f"epoch {record.epoch:3d}  stage {record.stage}  "
        f"train {record.train_rmse_m:7.1f} m  validation {record.validation_rmse_m:7.1f} m  "
        f"grad norm {record.grad_norm_median:7.2f} (max {record.grad_norm_max:8.2f})  "
        f"{record.seconds:5.1f} s",
        flush=True,
    )


def main() -> int:
    sys.stdout.reconfigure(errors="replace")  # a console without e.g. "Δ" prints "?"
    parser = argparse.ArgumentParser(description="Train a learned-gain filter.")
    parser.add_argument("--config", default="configs/train_gru.yaml")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--device", help="override the device of the config, e.g. cpu")
    parser.add_argument("--results-dir", default="results", help="runs/ and LOG.md go here")
    parser.add_argument("--checkpoints-dir", default="checkpoints")
    parser.add_argument("--no-log", action="store_true", help="do not add a line to LOG.md")
    args = parser.parse_args()

    try:
        config = load_training_config(resolve(REPO_ROOT, args.config), REPO_ROOT)
        run_dir, _ = run_training(
            config,
            REPO_ROOT,
            resolve(REPO_ROOT, args.results_dir),
            resolve(REPO_ROOT, args.checkpoints_dir),
            date.today(),
            seed=args.seed,
            device=args.device,
            log=not args.no_log,
            progress=show_epoch,
        )
    except ConfigError as error:
        parser.error(str(error))
    print((run_dir / "summary.md").read_text(encoding="utf-8"))
    print(f"wrote {run_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
