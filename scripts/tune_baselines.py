"""Tune the classical filters on the validation set (PLAN.md, Faz 2).

    python scripts/tune_baselines.py                      # configs/tuning.yaml
    python scripts/tune_baselines.py --results-dir DIR    # write the run somewhere else

Searches the process noise of the Kalman filter and the settings of the IMM, minimising the
overall position RMSE on the validation set. Writes results/runs/<date>_<name>/ with the
searches, the selected methods (selected.yaml) and a summary, and adds a line to
results/LOG.md.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import resolve
from kalman_tracking.experiments.tuning import run_tuning

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Tune the classical filters on validation.")
    parser.add_argument("--config", default="configs/tuning.yaml")
    parser.add_argument("--results-dir", default="results", help="runs/ and LOG.md go here")
    parser.add_argument("--no-log", action="store_true", help="do not add a line to LOG.md")
    args = parser.parse_args()

    config = load_yaml(resolve(REPO_ROOT, args.config))
    try:
        run_dir, _ = run_tuning(
            config,
            REPO_ROOT,
            resolve(REPO_ROOT, args.results_dir),
            date.today(),
            log=not args.no_log,
            progress=lambda message: print(message, flush=True),
        )
    except ConfigError as error:
        parser.error(str(error))
    print(f"wrote {run_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
