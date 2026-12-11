"""Build the real sets of Phase 6 and its addendum from the exported ADS-B points.

    python scripts/build_real_data.py --survey   # segments per UTC day, no files written
    python scripts/build_real_data.py            # write the sets of configs/realdata.yaml
    python scripts/build_real_data.py --config configs/realdata_adsblol.yaml   # the addendum

The raw points come from scripts/export_traffic_samples.py (in .venv-real) or, for the
addendum, from scripts/extract_adsblol.py. The sets go to data/real/<version>/ and the data
manifest; the counts and the smoothing check go to <results_dir>/summary.json. Sets are
frozen like the synthetic ones: a set whose content changed is refused unless --force is
given.
"""

import argparse
import json
import sys
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml, require
from kalman_tracking.experiments.data_pipeline import GenerationOutcome, resolve
from kalman_tracking.datasets import load_track_set
from kalman_tracking.experiments.pipeline import Experiment
from kalman_tracking.experiments.real_data import (
    RealData,
    build_real_sets,
    gap_summary,
    pooled_residuals,
)
from kalman_tracking.files import write_bytes_atomically
from kalman_tracking.visualization.datasets import plot_example_tracks
from kalman_tracking.visualization.realdata import distribution_summary, plot_synthetic_vs_real

REPO_ROOT = Path(__file__).resolve().parents[1]


def show(outcome: GenerationOutcome) -> None:
    print(
        f"{outcome.name:16s} {outcome.n_tracks:6d} {outcome.size_bytes / 1e6:7.1f}  "
        f"{outcome.sha256[:12]}  {outcome.status}",
        flush=True,
    )


def raw_files_entry(data: RealData) -> dict[str, str | list[str]]:
    """The raw file (Phase 6) or files (the addendum) for the summary."""
    names = [path.relative_to(REPO_ROOT).as_posix() for path in data.raw_files]
    return {"raw_file": names[0]} if len(names) == 1 else {"raw_files": names}


def print_survey(data: RealData) -> None:
    print(f"{'day':10s} {'flights':>7s} {'in_range':>8s} {'slower':>6s} {'faster':>6s}  sources")
    for day, row in data.per_day().items():
        sources = ", ".join(row["sources"])
        print(
            f"{day:10s} {row['flights']:7d} {row['in_range']:8d} {row['slower']:6d} "
            f"{row['faster']:6d}  {sources[:90]}"
        )
    print(json.dumps(data.totals(), indent=1))
    print("smoothing check, all segments:", json.dumps(pooled_residuals(data.segments), indent=1))
    print("gaps between kept points, by day:")
    for day, gaps in data.gaps.items():
        print(f"  {day}: {json.dumps(gap_summary(gaps))}")


def draw_figures(
    config: dict, outcomes: list[GenerationOutcome], results: Path
) -> dict[str, dict[str, float | int]]:
    """The comparison with the synthetic set and example segments of the real sets."""
    compare = require(config, "compare_with")
    synthetic_name = require(compare, "set")
    experiment = Experiment.load(
        {"evaluation": require(config, "evaluation"), "datasets": require(compare, "datasets")},
        REPO_ROOT,
    )
    synthetic, _ = experiment.load_set(synthetic_name)
    real = {outcome.name: load_track_set(outcome.path) for outcome in outcomes}
    shown = [synthetic] + [real[name] for name in require(compare, "real_sets")]
    labels = {synthetic_name: f"synthetic {synthetic_name} (v2)"}
    plot_synthetic_vs_real(
        shown, results / "synthetic_vs_real.png", labels, float(compare["max_lateral_accel_g"])
    )
    for name in require(compare, "real_sets"):
        plot_example_tracks(real[name], results / f"examples_{name}.png", count=20)
    return {
        labels[synthetic_name]: distribution_summary(synthetic),
        **{name: distribution_summary(track_set) for name, track_set in real.items()},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the real sets of Phase 6.")
    parser.add_argument("--config", default="configs/realdata.yaml")
    parser.add_argument("--survey", action="store_true", help="count segments per day only")
    parser.add_argument("--sets", nargs="+", help="sets to build (default: all)")
    parser.add_argument("--force", action="store_true", help="overwrite sets that changed")
    args = parser.parse_args()

    config = load_yaml(resolve(REPO_ROOT, args.config))
    try:
        data = RealData.load(config, REPO_ROOT)
        if args.survey:
            print_survey(data)
            return 0
        outcomes, chosen = build_real_sets(
            data, REPO_ROOT, Path(args.config).as_posix(), args.sets, args.force, report=show
        )
    except ConfigError as error:
        parser.error(str(error))
    summary = {
        **raw_files_entry(data),
        "raw_sha256": data.raw_sha256,
        "totals": data.totals(),
        "per_day": data.per_day(),
        "sets": {
            name: {
                "segments": len(segments),
                "flights": len({segment.flight_id for segment in segments}),
                "days": sorted({segment.day for segment in segments}),
                "smoothing_check": pooled_residuals(segments),
            }
            for name, segments in chosen.items()
        },
    }
    results = resolve(REPO_ROOT, require(config, "results_dir"))
    summary["distributions"] = draw_figures(config, outcomes, results)
    target = results / "summary.json"
    write_bytes_atomically(target, (json.dumps(summary, indent=2) + "\n").encode("utf-8"))
    print(f"summary and figures: {results.relative_to(REPO_ROOT).as_posix()}")
    refused = [outcome.name for outcome in outcomes if outcome.status == "refused"]
    if refused:
        print(f"refused: {', '.join(refused)}: the content differs from the frozen file")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
