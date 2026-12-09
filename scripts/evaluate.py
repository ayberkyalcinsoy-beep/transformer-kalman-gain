"""Score the methods of an experiment config and record the run (docs/olcutler.md).

    python scripts/evaluate.py --config configs/baselines.yaml
    python scripts/evaluate.py --config ... --final     # Phase 5 only: allows the test sets

Writes results/runs/<date>_<name>/ (config, metrics with the git commit, CSV tables,
figures, summary.md) and adds a line to results/LOG.md. Test-A to Test-D are refused
without --final (PLAN.md, test set discipline).
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import resolve
from kalman_tracking.experiments.pipeline import run_evaluation

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.stdout.reconfigure(errors="replace")  # a console without e.g. "Δ" prints "?"
    parser = argparse.ArgumentParser(description="Score the methods of an experiment config.")
    parser.add_argument("--config", default="configs/baselines.yaml")
    parser.add_argument("--results-dir", default="results", help="runs/ and LOG.md go here")
    parser.add_argument("--no-log", action="store_true", help="do not add a line to LOG.md")
    parser.add_argument(
        "--final", action="store_true", help="allow the locked test sets (Phase 5 only)"
    )
    args = parser.parse_args()

    config = load_yaml(resolve(REPO_ROOT, args.config))
    try:
        run_dir, results = run_evaluation(
            config,
            REPO_ROOT,
            resolve(REPO_ROOT, args.results_dir),
            date.today(),
            final=args.final,
            log=not args.no_log,
        )
    except ConfigError as error:
        parser.error(str(error))
    print((run_dir / "summary.md").read_text(encoding="utf-8"))
    print(f"wrote {run_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
