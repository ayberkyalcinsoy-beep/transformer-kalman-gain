"""The error of the filters by the change of ground speed within a real segment (Phase 6).

    python scripts/analyze_speed_change.py --config configs/speed_change_real.yaml --final

A post-hoc analysis of the real evaluation runs: it reads their per-track tables and the
true speeds of the sets, and chooses nothing. The real test sets need --final, as in
scripts/evaluate.py. Writes results/runs/<date>_<name>/ and adds a line to results/LOG.md.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import resolve
from kalman_tracking.experiments.speed_change import run_speed_change

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Error by the speed change of real segments.")
    parser.add_argument("--config", default="configs/speed_change_real.yaml")
    parser.add_argument("--final", action="store_true", help="allow the locked test sets")
    parser.add_argument("--results-dir", default="results", help="runs/ and LOG.md go here")
    parser.add_argument("--no-log", action="store_true", help="do not add a line to LOG.md")
    args = parser.parse_args()
    try:
        run_dir, _ = run_speed_change(
            load_yaml(resolve(REPO_ROOT, args.config)),
            REPO_ROOT,
            resolve(REPO_ROOT, args.results_dir),
            date.today(),
            final=args.final,
            log=not args.no_log,
            progress=lambda message: print(message, flush=True),
        )
    except ConfigError as error:
        parser.error(str(error))
    print((run_dir / "summary.md").read_text(encoding="utf-8"))
    print(f"wrote {run_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
