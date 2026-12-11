"""Building the real sets of Phase 6 from the exported ADS-B points.

scripts/build_real_data.py is a thin wrapper around this module. The pipeline itself is in
kalman_tracking.realdata; here it meets the config, the data manifest and the reports.
"""

import json
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from kalman_tracking.datasets.manifest import sha256_of_file
from kalman_tracking.experiments.config import ConfigError, load_yaml, require
from kalman_tracking.experiments.data_pipeline import (
    DataLayout,
    GenerationOutcome,
    resolve,
    select_sets,
    store_set,
)
from kalman_tracking.experiments.factory import MEASUREMENT_MODELS
from kalman_tracking.experiments.provenance import git_state
from kalman_tracking.realdata.pipeline import (
    SPEED_CLASSES,
    PipelineSettings,
    RealSegment,
    Residuals,
    check_day_split,
    gaps_by_day,
    real_track_set,
    segments_of_flights,
    select_segments,
)
from kalman_tracking.realdata.raw import load_raw_flights
from kalman_tracking.simulation import Radar


@dataclass(frozen=True)
class RealData:
    """The segments of the exported flights, with the settings that made them.

    `raw_sha256` is the digest of the raw file, or of the digests of the raw files when there
    are several.
    """

    config: Mapping[str, Any]
    settings: PipelineSettings
    segments: list[RealSegment]
    counts: Counter
    raw_files: tuple[Path, ...]
    raw_sha256: str
    gaps: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, config: Mapping[str, Any], root: str | Path) -> "RealData":
        root = Path(root)
        evaluation = load_yaml(resolve(root, require(config, "evaluation")))
        settings = PipelineSettings.from_config(
            require(config, "pipeline"), burn_in_s=float(require(evaluation, "burn_in_s"))
        )
        raw = require(config, "raw")
        if "files" in raw:  # several files (Phase 6 addendum: one per adsb.lol day)
            files = [resolve(root, name) for name in raw["files"]]
        else:  # one file (Phase 6: the traffic samples)
            files = [resolve(root, require(raw, "traffic_samples"))]
        missing = [str(path) for path in files if not path.exists()]
        if missing:
            raise FileNotFoundError(
                f"missing: {', '.join(missing)}; run scripts/export_traffic_samples.py in "
                ".venv-real (Phase 6) or scripts/extract_adsblol.py (the addendum)"
            )
        segments: list[RealSegment] = []
        counts: Counter = Counter()
        gaps: dict[str, Any] = {}
        for path in files:
            raw = load_raw_flights(path)
            more, more_counts = segments_of_flights(raw, settings)
            segments.extend(more)
            counts.update(more_counts)
            for day, values in gaps_by_day(raw, settings).items():
                gaps[day] = np.concatenate([gaps[day], values]) if day in gaps else values
        digests = [sha256_of_file(path) for path in files]
        # One file: its own digest, as in Phase 6. Several: the digest of their digests.
        digest = digests[0] if len(digests) == 1 else _sha_of({"files": digests})
        return cls(config, settings, segments, counts, tuple(files), digest, gaps)

    def usable(self, segment: RealSegment) -> bool:
        return segment.usable(self.settings)

    def per_day(self) -> dict[str, dict[str, Any]]:
        """For every UTC day: its sources and flights, and its turning segments by speed class."""
        days: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"sources": set(), "flights": set(), **{name: 0 for name in SPEED_CLASSES}}
        )
        for segment in self.segments:
            day = days[segment.day]
            day["sources"].add(segment.source)
            day["flights"].add(segment.flight_id)
            if self.usable(segment):
                day[segment.speed_class(self.settings.speed_range_mps)] += 1
        return {
            name: {
                **{key: value for key, value in day.items() if key not in ("sources", "flights")},
                "flights": len(day["flights"]),
                "sources": sorted(day["sources"]),
            }
            for name, day in sorted(days.items())
        }

    def totals(self) -> dict[str, int]:
        settings = self.settings
        turning = [s for s in self.segments if s.has_turn_after(settings.times, settings.burn_in_s)]
        usable = [segment for segment in turning if self.usable(segment)]
        classes = Counter(s.speed_class(settings.speed_range_mps) for s in usable)
        return {
            **dict(self.counts),
            "segments_turning": len(turning),
            "segments_turning_with_glitch": len(turning) - len(usable),
            "segments_usable": len(usable),
            **{f"usable_{name}": classes.get(name, 0) for name in SPEED_CLASSES},
        }


GAP_LIMITS_S = (5.0, 30.0, 32.0, 35.0, 60.0)


def gap_summary(gaps: Any) -> dict[str, float | int]:
    """Quantiles of the gaps between kept points and the share longer than each limit."""
    gaps = np.asarray(gaps, dtype=float)
    if len(gaps) == 0:
        return {"gaps": 0}
    return {
        "gaps": len(gaps),
        **{f"p{q}_s": float(np.percentile(gaps, q)) for q in (50, 90, 99)},
        "max_s": float(gaps.max()),
        **{f"share_over_{limit:g}_s": float(np.mean(gaps > limit)) for limit in GAP_LIMITS_S},
    }


def pooled_residuals(segments: Sequence[RealSegment]) -> dict[str, float | int]:
    """The smoothing check (PLAN.md, Faz 6): offsets of the raw points from the smoothed
    paths, pooled over the segments."""
    total = Residuals()
    for segment in segments:
        total = total + segment.residuals
    return total.summary()


def set_segments(data: RealData) -> dict[str, list[RealSegment]]:
    """The segments of every set of the config, after checking that no day is in two parts."""
    parts = require(data.config, "parts")
    check_day_split(parts)
    chosen = {}
    for name, entry in require(data.config, "sets").items():
        part = require(entry, "part")
        if part not in parts:
            raise ConfigError(f"set '{name}': unknown part '{part}'; known: {', '.join(parts)}")
        chosen[name] = select_segments(
            data.segments, data.settings, parts[part], require(entry, "speeds")
        )
    return chosen


def build_real_sets(
    data: RealData,
    root: str | Path,
    config_label: str,
    names: Sequence[str] | None = None,
    force: bool = False,
    report: Callable[[GenerationOutcome], None] | None = None,
) -> tuple[list[GenerationOutcome], dict[str, list[RealSegment]]]:
    """Write the real sets and record them in the data manifest."""
    layout = DataLayout.from_config(data.config, root)
    sets = require(data.config, "sets")
    chosen = set_segments(data)
    radar_config = require(data.config, "radar")
    radar = Radar(MEASUREMENT_MODELS.build(radar_config))
    git = git_state(layout.root)
    outcomes = []
    for name in select_sets(list(sets), names):
        started = time.perf_counter()
        entry = sets[name]
        seed = int(require(entry, "seed"))
        spec = {
            "pipeline": dict(require(data.config, "pipeline")),
            "radar": radar_config,
            "part": entry["part"],
            "days": list(data.config["parts"][entry["part"]]),
            "speeds": entry["speeds"],
            "raw_sha256": data.raw_sha256,
        }
        track_set = real_track_set(
            name, chosen[name], data.settings, radar, seed, metadata={"spec": spec}
        )
        record = {
            "seed": seed,
            "config": config_label,
            "raw_sha256": data.raw_sha256,
            "spec_sha256": _sha_of(spec),
        }
        outcome = store_set(layout, name, track_set, record, git, force, started)
        outcomes.append(outcome)
        if report is not None:
            report(outcome)
    return outcomes, chosen


def _sha_of(content: Mapping[str, Any]) -> str:
    import hashlib

    return hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()
