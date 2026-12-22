"""Draw the picture of the data slide of the final presentation, one per language: example
tracks of the simulated training set and of the real ADS-B flights, on one scale.

    .venv\\Scripts\\python scripts/plot_data_figure.py

The sets, the tracks, the words and the output paths are in `slides.data_figure` of
configs/report.yaml. The sets must exist (data/ is not in git): the simulated one is made by
scripts/generate_data.py --config configs/datasets_v2.yaml, the real one by
scripts/build_real_data.py --config configs/realdata_adsblol.yaml.
"""

import argparse
import sys
from pathlib import Path

from kalman_tracking.datasets.storage import load_track_set
from kalman_tracking.experiments.config import ConfigError, load_yaml, require
from kalman_tracking.visualization.datasets import plot_track_rows

REPO_ROOT = Path(__file__).resolve().parents[1]


def in_language(value, language: str) -> str:
    """A text that is one string or {en: ..., tr: ...}."""
    if isinstance(value, dict):
        if language not in value:
            raise ConfigError(f"no '{language}' text in {value}")
        return str(value[language])
    return str(value)


def main() -> int:
    parser = argparse.ArgumentParser(description="Draw the picture of the data slide.")
    parser.add_argument("--config", default="configs/report.yaml")
    args = parser.parse_args()
    try:
        config = load_yaml(REPO_ROOT / args.config)
        spec = require(require(config, "slides"), "data_figure", "slides")
        rows = []
        for row in require(spec, "rows", "data_figure"):
            path = REPO_ROOT / require(row, "set", "a data_figure row")
            if not path.is_file():
                raise ConfigError(f"set not found: {path.relative_to(REPO_ROOT)} (see the docstring)")
            rows.append((row["title"], load_track_set(path), [int(track) for track in row["tracks"]]))
        labels = require(spec, "labels", "data_figure")
        for language, picture in require(spec, "pictures", "data_figure").items():
            words = {key: in_language(value, language) for key, value in labels.items()}
            titled = [(in_language(title, language), track_set, tracks) for title, track_set, tracks in rows]
            written = plot_track_rows(titled, REPO_ROOT / picture, words)
            print(f"{language}: {written.relative_to(REPO_ROOT).as_posix()}")
    except (ConfigError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
