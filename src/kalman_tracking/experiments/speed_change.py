"""The error of the filters by a property of the tracks (Phase 6 and 7).

Phase 6: the change of ground speed within a real segment. The synthetic tracks fly at one
speed each; real aircraft speed up and slow down, and in a turn the wind changes their
ground speed. Phase 7: the closest approach of a track to the radar, where a bearing changes
fast and the linearization of the filters is worst (docs/analiz_plani_faz7.md).

The analysis splits the tracks of a set into equal-count bins of the property and gives the
RMSE of every method in each bin, with the correlation between the property and the excess
error of a method over a reference. It chooses nothing. scripts/analyze_speed_change.py is a
thin wrapper.
"""

import csv
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np

from kalman_tracking.datasets import TrackSet
from kalman_tracking.experiments.config import ConfigError, require
from kalman_tracking.experiments.data_pipeline import provenance, resolve
from kalman_tracking.experiments.pipeline import Experiment
from kalman_tracking.experiments.runs import (
    append_log,
    commit_note,
    new_run_directory,
    write_json,
    write_yaml,
)
from kalman_tracking.types import FloatArray


def speed_change_mps(track_set: TrackSet) -> FloatArray:
    """Highest minus lowest true ground speed of every track, in m/s."""
    speeds = np.linalg.norm(track_set.states[:, :, 2:4], axis=-1)
    return speeds.max(axis=1) - speeds.min(axis=1)


def closest_approach_km(track_set: TrackSet) -> FloatArray:
    """The smallest true distance of every track from the radar at the origin, in km."""
    return np.linalg.norm(track_set.states[:, :, :2], axis=-1).min(axis=1) / 1e3


@dataclass(frozen=True)
class TrackProperty:
    """A property the tracks are binned by: how it is computed, its key and unit in the
    records, and its name in the summary."""

    compute: Callable[[TrackSet], FloatArray]
    key: str
    unit: str
    label: str


PROPERTIES = {
    "speed_change": TrackProperty(speed_change_mps, "speed_change_mps", "mps", "Speed change (m/s)"),
    "closest_approach": TrackProperty(
        closest_approach_km, "closest_approach_km", "km", "Closest approach to the radar (km)"
    ),
}


def read_track_rmse(path: str | Path) -> dict[str, FloatArray]:
    """The per-track RMSE table of an evaluation run (<set>_tracks.csv), by method."""
    with open(path, encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ConfigError(f"{path} has no tracks")
    return {name: np.array([float(row[name]) for row in rows]) for name in rows[0] if name != "track"}


def pooled(values: FloatArray) -> float:
    """The RMSE over tracks from their RMSEs; every track of a set has the same number of
    scored steps, so this is the RMSE over all their steps."""
    return float(np.sqrt(np.mean(np.square(values))))


def speed_change_report(
    changes: FloatArray,
    track_rmse: Mapping[str, FloatArray],
    entities: Mapping[str, Sequence[str]],
    reference: str,
    bins: int,
    prop: TrackProperty = PROPERTIES["speed_change"],
) -> dict[str, Any]:
    """RMSE of every entity (a method, or the seeds of one: the mean of their RMSEs) in
    `bins` equal-count bins of the property `changes` of the tracks (by default the speed
    change), and the correlation over tracks between the property and the excess of the
    entity's per-track RMSE (mean over its members) over the reference's."""
    missing = [m for names in entities.values() for m in names if m not in track_rmse]
    if reference not in track_rmse:
        missing.append(reference)
    if missing:
        raise ConfigError(f"the run has no track RMSE of: {', '.join(missing)}")
    if bins < 1 or len(changes) < bins:
        raise ConfigError(f"bins must be between 1 and the number of tracks, got {bins}")
    order = np.argsort(changes, kind="stable")
    parts = np.array_split(order, bins)
    table = []
    for part in parts:
        table.append(
            {
                f"from_{prop.unit}": float(changes[part].min()),
                f"to_{prop.unit}": float(changes[part].max()),
                "tracks": int(len(part)),
                "rmse_m": {
                    name: float(np.mean([pooled(track_rmse[m][part]) for m in members]))
                    for name, members in entities.items()
                },
            }
        )
    correlation = {}
    for name, members in entities.items():
        excess = np.mean([track_rmse[m] for m in members], axis=0) - track_rmse[reference]
        correlation[name] = None if np.allclose(excess, 0.0) else float(np.corrcoef(changes, excess)[0, 1])
    return {
        "tracks": int(len(changes)),
        prop.key: {
            "median": float(np.median(changes)),
            "p90": float(np.percentile(changes, 90)),
        },
        "reference": reference,
        "bins": table,
        "correlation_with_excess_over_reference": correlation,
    }


def _summary_lines(
    name: str, report: Mapping[str, Any], prop: TrackProperty = PROPERTIES["speed_change"]
) -> list[str]:
    spread = report[prop.key]
    what = prop.label.split(" (")[0].lower()
    shown = prop.label.split("(")[-1].rstrip(")")
    tracks = "segments" if prop is PROPERTIES["speed_change"] else "tracks"
    lines = [
        f"## {name}",
        "",
        f"{report['tracks']} {tracks}; {what} median {spread['median']:.1f} {shown}, "
        f"90th percentile {spread['p90']:.1f} {shown}. Position RMSE after the burn-in (m) by "
        f"equal-count bins of the {what}; for seeds, the mean of their RMSEs.",
        "",
    ]
    entities = list(report["bins"][0]["rmse_m"])
    lines.append(f"| {prop.label} | {tracks.capitalize()} | " + " | ".join(entities) + " |")
    lines.append("|---|---|" + "---|" * len(entities))
    for row in report["bins"]:
        values = " | ".join(f"{row['rmse_m'][e]:.0f}" for e in entities)
        lines.append(
            f"| {row[f'from_{prop.unit}']:.1f}-{row[f'to_{prop.unit}']:.1f} | {row['tracks']} "
            f"| {values} |"
        )
    lines += ["", f"Correlation over {tracks} between the {what} and the excess RMSE "
              f"over {report['reference']}:", ""]
    for entity, value in report["correlation_with_excess_over_reference"].items():
        lines.append(f"- {entity}: {'-' if value is None else f'{value:+.2f}'}")
    return [*lines, ""]


def run_speed_change(
    config: Mapping[str, Any],
    root: str | Path,
    results_dir: str | Path,
    day: date,
    final: bool = False,
    log: bool = True,
    progress: Callable[[str], None] | None = None,
) -> tuple[Path, dict[str, Any]]:
    """Analyse the per-track tables of the runs of the config and record the run in
    results_dir/runs/<day>_<name>/ (config, metrics.json, summary.md); with `log`, a line in
    results_dir/LOG.md. The test sets need `final`, as in the evaluation."""
    root, results_dir = Path(root), Path(results_dir)
    origin = provenance(root)
    experiment = Experiment.load(config, root)
    runs = {str(k): str(v) for k, v in require(config, "runs").items()}
    names = experiment.check_sets(list(runs), final)
    entities = {str(k): [str(m) for m in v] for k, v in require(config, "entities").items()}
    reference = str(require(config, "reference"))
    bins = int(config.get("bins", 3))
    chosen = str(config.get("property", "speed_change"))
    if chosen not in PROPERTIES:
        raise ConfigError(f"property '{chosen}' unknown; known: {', '.join(PROPERTIES)}")
    prop = PROPERTIES[chosen]
    reports: dict[str, Any] = {}
    for name in names:
        track_set, _ = experiment.load_set(name)
        table = resolve(root, runs[name]) / "tables" / f"{name}_tracks.csv"
        track_rmse = read_track_rmse(table)
        if len(next(iter(track_rmse.values()))) != track_set.n_tracks:
            raise ConfigError(f"{table} does not hold the {track_set.n_tracks} tracks of {name}")
        reports[name] = {
            "run": runs[name],
            **speed_change_report(
                prop.compute(track_set), track_rmse, entities, reference, bins, prop
            ),
        }
        if progress is not None:
            progress(f"{name}: {track_set.n_tracks} tracks")
    run_dir = new_run_directory(results_dir / "runs", experiment.name, day)
    write_yaml(run_dir / "config.yaml", {"experiment": dict(config)})
    write_json(run_dir / "metrics.json", {"provenance": origin, "sets": reports})
    description = str(config.get("description", experiment.name))
    lines = [f"# Run {run_dir.name}", "", f"- Config: {description}",
             f"- Git commit: {commit_note(origin)}", f"- Created: {origin['created_at']}", ""]
    for name, report in reports.items():
        lines += [f"Run read: {report['run']}", "", *_summary_lines(name, report, prop)]
    (run_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    if log:
        first = next(iter(reports.values()))
        corr = first["correlation_with_excess_over_reference"]
        shown = ", ".join(f"{k} {v:+.2f}" for k, v in corr.items() if v is not None)
        append_log(
            results_dir / "LOG.md",
            day,
            f"[{run_dir.name}](runs/{run_dir.name}/summary.md)",
            description,
            f"{next(iter(reports))}: correlation of the {prop.label.split(' (')[0].lower()} "
            f"with the excess RMSE "
            f"over {reference}: {shown}",
        )
    return run_dir, reports
