"""Search the settings of a learned-gain filter on the validation set (PLAN.md, Faz 3 and 4).

    python scripts/search.py --config configs/search_gru.yaml

Trains every setting of the search config with its seed (`parallel` at a time); each training
is recorded like a run of scripts/train.py. The search itself is recorded in
results/runs/<date>_<name>/: the table of all settings and selected.yaml with the changes of
the setting with the lowest validation RMSE. Only the training and validation sets are read.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import resolve
from kalman_tracking.experiments.search import run_search

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.stdout.reconfigure(errors="replace")  # a console without e.g. "Δ" prints "?"
    parser = argparse.ArgumentParser(description="Search the settings of a learned filter.")
    parser.add_argument("--config", default="configs/search_gru.yaml")
    parser.add_argument("--results-dir", default="results", help="runs/ and LOG.md go here")
    parser.add_argument("--checkpoints-dir", default="checkpoints")
    parser.add_argument("--no-log", action="store_true", help="do not add lines to LOG.md")
    args = parser.parse_args()

    config = load_yaml(resolve(REPO_ROOT, args.config))
    try:
        run_dir, _ = run_search(
            config,
            REPO_ROOT,
            resolve(REPO_ROOT, args.results_dir),
            resolve(REPO_ROOT, args.checkpoints_dir),
            date.today(),
            log=not args.no_log,
            show_progress=True,
        )
    except ConfigError as error:
        parser.error(str(error))
    print((run_dir / "summary.md").read_text(encoding="utf-8"))
    print(f"wrote {run_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
