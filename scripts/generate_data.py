"""Generate the synthetic datasets of Phase 1 and record them in the data manifest.

    python scripts/generate_data.py                  # every set in configs/datasets.yaml
    python scripts/generate_data.py --sets test_e    # only some sets

A set whose file already exists is left alone when the new content is identical. If the
content differs, the set is refused: generated sets are frozen, and a change of content
needs a new version in the config. --force overwrites anyway.
"""

import argparse
import sys
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import (
    DataLayout,
    GenerationOutcome,
    generate_datasets,
    resolve,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def show(outcome: GenerationOutcome) -> None:
    print(
        f"{outcome.name:16s} {outcome.n_tracks:6d} {outcome.n_steps:5d} "
        f"{outcome.size_bytes / 1e6:7.1f}  {outcome.sha256[:12]}  {outcome.status:11s} "
        f"({outcome.seconds:.1f} s)",
        flush=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate the synthetic datasets.")
    parser.add_argument("--config", default="configs/datasets.yaml")
    parser.add_argument("--sets", nargs="+", help="sets to generate (default: all)")
    parser.add_argument("--force", action="store_true", help="overwrite sets that changed")
    args = parser.parse_args()

    config = load_yaml(resolve(REPO_ROOT, args.config))
    print(f"{'set':16s} {'tracks':>6s} {'steps':>5s} {'MB':>7s}  {'sha256':12s}  status")
    try:
        outcomes = generate_datasets(
            config, REPO_ROOT, Path(args.config).as_posix(), args.sets, args.force, report=show
        )
    except ConfigError as error:
        parser.error(str(error))
    layout = DataLayout.from_config(config, REPO_ROOT)
    total_mb = sum(outcome.size_bytes for outcome in outcomes) / 1e6
    print(f"total {total_mb:.1f} MB in {layout.show(layout.directory)}")
    print(f"manifest: {layout.show(layout.manifest)}")
    refused = [outcome.name for outcome in outcomes if outcome.status == "refused"]
    if refused:
        print(
            f"refused: {', '.join(refused)}: the content differs from the frozen file; "
            "give the config a new version, or use --force"
        )
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
