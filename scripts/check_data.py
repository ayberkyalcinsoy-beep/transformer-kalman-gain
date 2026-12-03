"""Check the generated datasets and draw the figures of the data card.

    python scripts/check_data.py                 # every set in configs/datasets.yaml
    python scripts/check_data.py --sets test_e   # only some sets

For every set: the file matches its manifest record and a fresh regeneration byte for
byte; the quality checks of PLAN.md (Faz 1) pass. Across sets: no shared seeds or tracks,
the fixed scenario reproduces Table 1 of the proposal, and the Kalman filter passes the
matched-model test. Writes checks.json, summary.json and the figures to the results
directory of the config. Exits with 1 if any check fails.
"""

import argparse
import sys
from pathlib import Path

from kalman_tracking.datasets.checks import CheckResult
from kalman_tracking.experiments.config import ConfigError, load_yaml, require
from kalman_tracking.experiments.data_pipeline import (
    DataLayout,
    audit_datasets,
    draw_figures,
    provenance,
    resolve,
    write_audit,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def show(owner: str, results: list[CheckResult]) -> None:
    failed = [result.name for result in results if not result.passed]
    verdict = "pass" if not failed else "FAIL: " + ", ".join(failed)
    print(f"{owner:16s} {len(results):2d} checks  {verdict}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the generated datasets.")
    parser.add_argument("--config", default="configs/datasets.yaml")
    parser.add_argument("--sets", nargs="+", help="sets to check (default: all)")
    args = parser.parse_args()

    config = load_yaml(resolve(REPO_ROOT, args.config))
    try:
        audit, track_sets = audit_datasets(config, REPO_ROOT, args.sets, report=show)
    except ConfigError as error:
        parser.error(str(error))
    for result in audit.across_sets:
        show(result.name, [result])

    layout = DataLayout.from_config(config, REPO_ROOT)
    results_dir = resolve(REPO_ROOT, require(config, "results_dir"))
    written = write_audit(audit, results_dir, provenance(REPO_ROOT))
    written += draw_figures(config.get("figures") or {}, track_sets, results_dir)
    for path in written:
        print(f"wrote {layout.show(path)}")
    if not audit.passed:
        print("FAILED: " + "; ".join(audit.failures()))
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
