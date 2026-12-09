"""Trace the learned gains on Test-E: the gain over time and the attention (PLAN.md, Faz 4,
"Analiz").

    python scripts/analyze_gain.py --config configs/gain_analysis_v2.yaml

Writes results/runs/<date>_<name>/ (config, metrics with the git commit, CSV tables, the
figures, summary.md) and adds a line to results/LOG.md. The analysis is defined in
src/kalman_tracking/experiments/gain_analysis.py.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import resolve
from kalman_tracking.experiments.gain_analysis import run_gain_analysis

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.stdout.reconfigure(errors="replace")  # a console without e.g. "Δ" prints "?"
    parser = argparse.ArgumentParser(description="Trace the learned gains on Test-E.")
    parser.add_argument("--config", required=True)
    parser.add_argument("--results-dir", default="results", help="runs/ and LOG.md go here")
    parser.add_argument("--no-log", action="store_true", help="do not add a line to LOG.md")
    args = parser.parse_args()

    config = load_yaml(resolve(REPO_ROOT, args.config))
    try:
        run_dir, _ = run_gain_analysis(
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
