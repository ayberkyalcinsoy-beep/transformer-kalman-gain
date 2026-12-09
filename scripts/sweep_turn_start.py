"""Fly the fixed scenario with its turn moved and score the methods (PLAN.md, Faz 4, step 5).

    python scripts/sweep_turn_start.py --config configs/sweep_gru_v2.yaml

Writes results/runs/<date>_<name>/ (config, metrics with the git commit, CSV tables, the
figure, summary.md) and adds a line to results/LOG.md. The sweep is defined in
src/kalman_tracking/experiments/turn_sweep.py.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import resolve
from kalman_tracking.experiments.turn_sweep import run_turn_sweep

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.stdout.reconfigure(errors="replace")  # a console without e.g. "Δ" prints "?"
    parser = argparse.ArgumentParser(description="Score the methods with the turn moved.")
    parser.add_argument("--config", required=True)
    parser.add_argument("--results-dir", default="results", help="runs/ and LOG.md go here")
    parser.add_argument("--no-log", action="store_true", help="do not add a line to LOG.md")
    args = parser.parse_args()

    config = load_yaml(resolve(REPO_ROOT, args.config))
    try:
        run_dir, _ = run_turn_sweep(
            config,
            REPO_ROOT,
            resolve(REPO_ROOT, args.results_dir),
            date.today(),
            log=not args.no_log,
        )
    except ConfigError as error:
        parser.error(str(error))
    print((run_dir / "summary.md").read_text(encoding="utf-8"))
    print(f"wrote {run_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
