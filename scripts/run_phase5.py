"""Run every Phase 5 run in the order of the analysis plan (docs/analiz_plani.md, "Koşu sırası"):
the tables and figures of Phase 5 from the trained models, with one command.

    python scripts/run_phase5.py --final
    python scripts/run_phase5.py --final --results-dir <dir> --no-log   # a copy elsewhere

1. configs/select_size_v2.yaml: decision 19 on the validation set.
2. configs/final_v2.yaml: the main run on Test-A to Test-E.
3. configs/rq3_v2.yaml: RQ3 on validation and Test-A.
4. configs/ablation_v2.yaml: K0 + ΔK against ΔK alone.
5. configs/sweep_v2_60k.yaml: the turn-start sweep of the 60k models.
6. configs/error_analysis_v2.yaml: the worst tracks of the main run (it reads the main run
   named in its config, in results/runs/).

The test sets are scored only with --final (PLAN.md, test set discipline). Every run writes
its folder under <results-dir>/runs/ and, without --no-log, a line in <results-dir>/LOG.md.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import resolve
from kalman_tracking.experiments.error_analysis import run_error_analysis
from kalman_tracking.experiments.pipeline import run_evaluation
from kalman_tracking.experiments.turn_sweep import run_turn_sweep

REPO_ROOT = Path(__file__).resolve().parents[1]
EVALUATIONS = ["select_size_v2", "final_v2", "rq3_v2", "ablation_v2"]
SWEEP = "sweep_v2_60k"
ERRORS = "error_analysis_v2"


def main() -> int:
    sys.stdout.reconfigure(errors="replace")  # a console without e.g. "Δ" prints "?"
    parser = argparse.ArgumentParser(description="Run the Phase 5 runs in the planned order.")
    parser.add_argument("--results-dir", default="results", help="runs/ and LOG.md go here")
    parser.add_argument("--no-log", action="store_true", help="do not add lines to LOG.md")
    parser.add_argument("--final", action="store_true",
                        help="allow the locked test sets (Phase 5 only)")
    args = parser.parse_args()
    if not args.final:
        parser.error("the Phase 5 runs score the test sets: pass --final")

    results_dir = resolve(REPO_ROOT, args.results_dir)
    today = date.today()
    log = not args.no_log

    def config(name: str) -> dict:
        return load_yaml(REPO_ROOT / "configs" / f"{name}.yaml")

    try:
        for name in EVALUATIONS:
            run_dir, _ = run_evaluation(config(name), REPO_ROOT, results_dir, today,
                                        final=True, log=log)
            print(f"wrote {run_dir}")
        run_dir, _ = run_turn_sweep(config(SWEEP), REPO_ROOT, results_dir, today, log=log)
        print(f"wrote {run_dir}")
        run_dir, _ = run_error_analysis(config(ERRORS), REPO_ROOT, results_dir, today,
                                        final=True, log=log)
        print(f"wrote {run_dir}")
    except ConfigError as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
