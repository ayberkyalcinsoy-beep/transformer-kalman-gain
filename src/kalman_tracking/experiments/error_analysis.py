"""Error analysis (PLAN.md, Faz 5; docs/analiz_plani.md, "Hata analizi").

The worst tracks of each method on one set of the main run, by their RMSE after the burn-in,
tagged with what the track flies: fast turns, turns at a high lateral acceleration, turns in
quick succession, short turns, and turns near the start of the track. The tags are defined
by thresholds set before any result was seen; their rate among the worst tracks is set
beside their rate among all tracks.

The track RMSE come from the main run (its table <set>_tracks.csv). For the figures, the
methods are run again on the worst tracks only, with the models of the main run; evaluation
is deterministic, so a check compares the RMSE found with those of the main run.
For a learned filter with several seeds, the seed in the middle on the validation set is
analysed; the validation RMSE come from the run that chose the training size (decision 19),
matched to the seeds by their checkpoint.
"""

import csv
import dataclasses
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from kalman_tracking.datasets import TrackSet
from kalman_tracking.evaluation import OVERALL, squared_position_error
from kalman_tracking.experiments.config import ConfigError, require
from kalman_tracking.experiments.data_pipeline import provenance, resolve
from kalman_tracking.experiments.evaluate import sampling_interval
from kalman_tracking.experiments.factory import build_trackers
from kalman_tracking.experiments.pipeline import Experiment, resolve_checkpoints
from kalman_tracking.experiments.reporting import write_csv
from kalman_tracking.experiments.runs import (
    append_log,
    commit_note,
    new_run_directory,
    write_json,
    write_yaml,
)
from kalman_tracking.types import BoolArray, FloatArray, IntArray
from kalman_tracking.visualization.errors import TrackPanel, plot_worst_tracks
from kalman_tracking.visualization.evaluation import method_colors

STANDARD_GRAVITY = 9.80665
TAGS = {  # key: what the summary calls it
    "fast_turn": "fast turn",
    "high_acceleration": "high acceleration",
    "consecutive_turns": "consecutive turns",
    "short_turn": "short turn",
    "track_start": "turn near the start",
}
TOLERANCE_M = 0.05  # largest difference allowed between the RMSE found and the main run's


@dataclass(frozen=True)
class TagThresholds:
    """The thresholds of the tags (docs/analiz_plani.md).

    Attributes:
        fast_turn_dps: a turn at least this fast (absolute rate) is fast.
        high_acceleration_g: a turn at least at this lateral acceleration (speed times rate,
            in units of standard gravity) is at a high acceleration.
        consecutive_gap_s: two turns of a track with at most this much straight flight
            between them follow each other.
        short_turn_s: a turn that starts and ends inside the track and lasts at most this
            long is short.
        early_turn_s: a turn that starts at or before this time (a turn under way when the
            track starts included) is near the start.
    """

    fast_turn_dps: float
    high_acceleration_g: float
    consecutive_gap_s: float
    short_turn_s: float
    early_turn_s: float

    @classmethod
    def from_config(cls, config: Mapping[str, Any]) -> "TagThresholds":
        return cls(**{
            key: float(require(config, key, "tags"))
            for key in ("fast_turn_dps", "high_acceleration_g", "consecutive_gap_s",
                        "short_turn_s", "early_turn_s")
        })


def track_tags(track_set: TrackSet, thresholds: TagThresholds) -> dict[str, BoolArray]:
    """By tag (TAGS), whether each track has it, shape (n_tracks,)."""
    turns = track_set.turns
    n_tracks = track_set.n_tracks
    rate = np.abs(turns.turn_rate_dps)
    acceleration_g = track_set.speeds_mps[turns.track] * np.radians(rate) / STANDARD_GRAVITY
    whole = (turns.start_s > 0.0) & turns.complete  # in v2 a track may start in a turn
    order = np.lexsort((turns.start_s, turns.track))
    track, start, end = turns.track[order], turns.start_s[order], turns.end_s[order]
    follows = (track[1:] == track[:-1]) & (start[1:] - end[:-1] <= thresholds.consecutive_gap_s)

    def tracks_with(mask: BoolArray, of: IntArray = turns.track) -> BoolArray:
        return np.bincount(of[mask], minlength=n_tracks) > 0

    return {
        "fast_turn": tracks_with(rate >= thresholds.fast_turn_dps),
        "high_acceleration": tracks_with(acceleration_g >= thresholds.high_acceleration_g),
        "consecutive_turns": tracks_with(follows, track[1:]),
        "short_turn": tracks_with(whole & (turns.end_s - turns.start_s
                                           <= thresholds.short_turn_s)),
        "track_start": tracks_with(turns.start_s <= thresholds.early_turn_s),
    }


def worst_tracks(track_rmse: FloatArray, count: int) -> IntArray:
    """The `count` tracks with the largest RMSE, worst first (ties: the lower index first)."""
    return np.argsort(-np.asarray(track_rmse, dtype=float), kind="stable")[:count]


def tag_rates(tags: Mapping[str, BoolArray], worst: Mapping[str, IntArray]) -> dict[str, Any]:
    """By tag, its share among all tracks and among the worst tracks of every method."""
    return {
        "all tracks": {tag: float(np.mean(mask)) for tag, mask in tags.items()},
        **{name: {tag: float(np.mean(mask[tracks])) for tag, mask in tags.items()}
           for name, tracks in worst.items()},
    }


def overlaps(worst: Mapping[str, IntArray]) -> dict[str, int]:
    """For every pair of methods, how many worst tracks they share."""
    return {f"{first} & {second}": len(set(worst[first].tolist()) & set(worst[second].tolist()))
            for first, second in combinations(worst, 2)}


def middle_member(members: Sequence[str], validation_rmse: Mapping[str, float]) -> str:
    """The member in the middle by validation RMSE (the upper middle for an even count)."""
    ordered = sorted(members, key=lambda name: (validation_rmse[name], name))
    return ordered[len(ordered) // 2]


def same_scoring(current: Mapping[str, Any], recorded: Mapping[str, Any]) -> bool:
    """Whether the evaluation settings score tracks as they did in a recorded run.

    `locked_sets` only says which sets need --final; it does not change a score. Sets locked
    later (Phase 6 added the real test sets) are allowed; a set unlocked since is not.
    """
    scoring = {key: value for key, value in current.items() if key != "locked_sets"}
    recorded_scoring = {key: value for key, value in recorded.items() if key != "locked_sets"}
    still_locked = set(recorded.get("locked_sets") or ()) <= set(current.get("locked_sets") or ())
    return scoring == recorded_scoring and still_locked


def _read_run(run_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    for name in ("config.yaml", "metrics.json"):
        if not (run_dir / name).exists():
            raise FileNotFoundError(f"{run_dir / name} is missing: is {run_dir} a run?")
    config = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8"))
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    return config, metrics


def validation_rmse_by_checkpoint(run_dir: Path) -> dict[str, float]:
    """The overall validation RMSE of every model of a run, by its checkpoint file."""
    config, metrics = _read_run(run_dir)
    if "validation" not in metrics["sets"]:
        raise ConfigError(f"{run_dir} did not score the validation set")
    scores = metrics["sets"]["validation"]["methods"]
    return {
        str(spec["checkpoint"]): float(scores[name]["rmse_m"][OVERALL]["value"])
        for name, spec in config["experiment"]["methods"].items()
        if isinstance(spec, Mapping) and "checkpoint" in spec
    }


def read_track_rmse(path: Path) -> dict[str, FloatArray]:
    """The table <set>_tracks.csv of a run: by method, the RMSE of every track."""
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: the run has no RMSE per track")
    with open(path, encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    methods = [name for name in rows[0] if name != "track"]
    return {name: np.array([float(row[name]) for row in rows]) for name in methods}


@dataclass(frozen=True)
class ErrorAnalysisPlan:
    """An error analysis config, read and checked against the main run.

    Attributes:
        set_name: the set analysed (a random set of the main run).
        count: the number of worst tracks of each method.
        methods: by the name in this analysis, the name of the method in the main run.
        thresholds: the thresholds of the tags.
    """

    set_name: str
    count: int
    methods: Mapping[str, str]
    thresholds: TagThresholds


def plan_analysis(config: Mapping[str, Any], run_config: Mapping[str, Any],
                  root: Path) -> ErrorAnalysisPlan:
    """The methods to analyse: the plain ones as named, and for every group of seeds the
    seed in the middle on the validation set of `selection_run`."""
    known = run_config["experiment"]["methods"]
    plain = [str(name) for name in config.get("methods") or ()]
    seeds = {str(label): [str(m) for m in members]
             for label, members in (config.get("seeds") or {}).items()}
    named = plain + [member for members in seeds.values() for member in members]
    unknown = [name for name in named if name not in known]
    if unknown:
        raise ConfigError(f"the main run has no method(s) {', '.join(unknown)}")
    methods = {name: name for name in plain}
    if seeds:
        selection = validation_rmse_by_checkpoint(resolve(root, require(config, "selection_run")))
        missing = [m for members in seeds.values() for m in members
                   if known[m].get("checkpoint") not in selection]
        if missing:
            raise ConfigError(f"the selection run did not score {', '.join(missing)} "
                              "(matched by checkpoint)")
        for label, members in seeds.items():
            rmse = {member: selection[known[member]["checkpoint"]] for member in members}
            methods[label] = middle_member(members, rmse)
    if not methods:
        raise ConfigError("the error analysis names no method")
    return ErrorAnalysisPlan(
        set_name=str(require(config, "set")),
        count=int(require(config, "worst")),
        methods=methods,
        thresholds=TagThresholds.from_config(require(config, "tags")),
    )


@dataclass(frozen=True)
class TrackRun:
    """A method run again on some tracks: by track, its estimated positions and errors."""

    positions: dict[int, FloatArray]
    errors_m: dict[int, FloatArray]
    rmse_m: dict[int, float]


def run_on_tracks(track_set: TrackSet, trackers: Mapping[str, Any], tracks: Sequence[int],
                  burn_in_s: float) -> dict[str, TrackRun]:
    """Every method on every given track, one track at a time."""
    scored = track_set.times > burn_in_s
    runs = {}
    for name, tracker in trackers.items():
        positions, errors, rmse = {}, {}, {}
        for track in tracks:
            part = slice(track, track + 1)
            estimates = tracker.for_tracks(part).track(track_set.measurements[part])
            squared = squared_position_error(estimates, track_set.states[part])[0]
            positions[track] = np.asarray(estimates[0, :, :2])
            errors[track] = np.sqrt(squared)
            rmse[track] = float(np.sqrt(np.mean(squared[scored])))
        runs[name] = TrackRun(positions, errors, rmse)
    return runs


def _tags_of(tags: Mapping[str, BoolArray], track: int) -> list[str]:
    return [TAGS[tag] for tag, mask in tags.items() if mask[track]]


def summary_markdown(title: str, notes: Mapping[str, str], plan: ErrorAnalysisPlan,
                     content: Mapping[str, Any]) -> str:
    names = list(plan.methods)
    lines = [f"# {title}", ""]
    lines += [f"- {key}: {value}" for key, value in notes.items()]
    lines += [
        "",
        f"## Worst {plan.count} tracks of each method on {plan.set_name}",
        "",
        "Track RMSE after the burn-in, in m; the same track under every method.",
        "",
        "| Worst of | Track | " + " | ".join(names) + " | Tags |",
        "|" + "---|" * (len(names) + 3),
    ]
    for name in names:
        for entry in content["worst"][name]:
            cells = " | ".join(f"{entry['rmse_m'][other]:.0f}" for other in names)
            lines.append(f"| {name} | {entry['track']} | {cells} | "
                         f"{', '.join(entry['tags']) or '-'} |")
    rates = content["tag_rates"]
    lines += [
        "",
        "## Tags",
        "",
        "Share of the tracks with each tag, in %: among all tracks of the set and among the "
        "worst tracks of each method.",
        "",
        "| Tag | " + " | ".join(rates) + " |",
        "|" + "---|" * (len(rates) + 1),
    ]
    for tag, words in TAGS.items():
        lines.append(f"| {words} | "
                     + " | ".join(f"{100 * rates[who][tag]:.0f}" for who in rates) + " |")
    lines += ["", "Thresholds: " + ", ".join(f"{key} {value:g}"
                                             for key, value in content["thresholds"].items()),
              "", "## Shared worst tracks", ""]
    lines += [f"- {pair}: {shared} of {plan.count}" for pair, shared in content["overlaps"].items()]
    check = content["check"]
    lines += ["", f"Check: the methods were run again on {check['tracks']} tracks; the largest "
              f"difference from the RMSE of the main run is {check['largest_difference_m']:.4f} m "
              f"(allowed {TOLERANCE_M} m)."]
    return "\n".join(lines) + "\n"


def run_error_analysis(
    config: Mapping[str, Any],
    root: str | Path,
    results_dir: str | Path,
    day: date,
    final: bool = False,
    log: bool = True,
) -> tuple[Path, dict[str, Any]]:
    """Analyse the worst tracks of the methods of a main run and record the run.

    Writes results_dir/runs/<day>_<name>/ with config.yaml, metrics.json, summary.md, the
    CSV tables and the figures; with `log`, adds a line to results_dir/LOG.md.
    """
    root = Path(root)
    results_dir = Path(results_dir)
    origin = provenance(root)
    main_dir = resolve(root, require(config, "run"))
    run_config, _ = _read_run(main_dir)
    plan = plan_analysis(config, run_config, root)
    experiment = Experiment.load(run_config["experiment"], root)
    if not same_scoring(dict(experiment.evaluation_config), run_config["evaluation"]):
        raise ConfigError(f"the scoring settings changed since {main_dir.name}")
    experiment.check_sets([plan.set_name], final)
    if plan.set_name not in run_config["experiment"]["sets"]:
        raise ConfigError(f"{main_dir.name} did not score {plan.set_name}")
    track_set, record = experiment.load_set(plan.set_name)
    if record["sha256"] != run_config["data"]["sets"][plan.set_name]["sha256"]:
        raise ValueError(f"{plan.set_name} is not the set {main_dir.name} scored")
    found = read_track_rmse(main_dir / "tables" / f"{plan.set_name}_tracks.csv")
    specs = {name: run_config["experiment"]["methods"][source]
             for name, source in plan.methods.items()}
    methods, checkpoints = resolve_checkpoints(specs, root)
    recorded = run_config["data"].get("checkpoints", {})
    changed = [path for path, digest in checkpoints.items() if recorded.get(path) != digest]
    if changed:
        raise ValueError(f"model(s) {', '.join(changed)} differ from those {main_dir.name} scored")

    settings = experiment.settings
    track_rmse = {name: found[source] for name, source in plan.methods.items()}
    worst = {name: worst_tracks(values, plan.count) for name, values in track_rmse.items()}
    tags = track_tags(track_set, plan.thresholds)
    tracks = sorted({int(track) for indices in worst.values() for track in indices})
    trackers = build_trackers(methods, settings.filter_measurement_model,
                              settings.initialization, sampling_interval(track_set), track_set)
    runs = run_on_tracks(track_set, trackers, tracks, settings.burn_in_s)
    largest = max(abs(runs[name].rmse_m[track] - track_rmse[name][track])
                  for name in runs for track in tracks)
    if largest > TOLERANCE_M:
        raise ValueError(f"the methods run again differ from {main_dir.name} by {largest:.3f} m")

    content: dict[str, Any] = {
        "provenance": origin,
        "main_run": main_dir.name,
        "set": plan.set_name,
        "methods": dict(plan.methods),
        "thresholds": dataclasses.asdict(plan.thresholds),
        "worst": {
            name: [{"track": int(track),
                    "rmse_m": {other: float(track_rmse[other][track]) for other in plan.methods},
                    "tags": _tags_of(tags, int(track))}
                   for track in indices]
            for name, indices in worst.items()
        },
        "tag_rates": tag_rates(tags, worst),
        "overlaps": overlaps(worst),
        "check": {"tracks": len(tracks), "largest_difference_m": largest},
    }
    run_dir = new_run_directory(results_dir / "runs", str(require(config, "name")), day)
    write_yaml(run_dir / "config.yaml", {"analysis": dict(config), "data": {
        "sets": {plan.set_name: record}, "checkpoints": checkpoints}})
    write_json(run_dir / "metrics.json", content)
    write_csv(run_dir / "tables" / "worst_tracks.csv",
              ["worst_of", "rank", "track", *plan.methods, *TAGS],
              ([name, rank, entry["track"], *entry["rmse_m"].values(),
                *(bool(tags[tag][entry["track"]]) for tag in TAGS)]
               for name, entries in content["worst"].items()
               for rank, entry in enumerate(entries, start=1)))
    write_csv(run_dir / "tables" / "tag_rates.csv", ["tag", *content["tag_rates"]],
              ([tag, *(rates[tag] for rates in content["tag_rates"].values())] for tag in TAGS))
    colors = method_colors(list(plan.methods))
    for number, (name, indices) in enumerate(worst.items(), start=1):
        panels = [
            TrackPanel(
                title=f"track {track}: {track_rmse[name][track]:.0f} m"
                + (f"; {', '.join(_tags_of(tags, int(track)))}" if _tags_of(tags, int(track))
                   else ""),
                truth=track_set.states[track, :, :2],
                estimate=runs[name].positions[int(track)],
                errors={other: runs[other].errors_m[int(track)] for other in plan.methods},
                turns=[(float(start), float(end)) for start, end in zip(
                    track_set.turns.start_s[track_set.turns.track == track],
                    track_set.turns.end_s[track_set.turns.track == track], strict=True)],
            )
            for track in indices
        ]
        plot_worst_tracks(panels, track_set.times, settings.burn_in_s, name, colors,
                          run_dir / "figures" / f"worst_{number}.png",
                          f"{plan.set_name}: the {plan.count} worst tracks of {name}")
    notes = {
        "Config": str(config.get("description", config["name"])),
        "Main run": main_dir.name,
        "Methods": ", ".join(f"{name} ({source})" if name != source else name
                             for name, source in plan.methods.items()),
        "Git commit": commit_note(origin),
        "Created": str(origin["created_at"]),
    }
    (run_dir / "summary.md").write_text(
        summary_markdown(f"Run {run_dir.name}", notes, plan, content), encoding="utf-8",
        newline="\n",
    )
    if log:
        rates = content["tag_rates"]
        append_log(
            results_dir / "LOG.md",
            day,
            f"[{run_dir.name}](runs/{run_dir.name}/summary.md)",
            str(config.get("description", config["name"])),
            f"{plan.set_name}, worst {plan.count} tracks; fast turns: all tracks "
            f"{100 * rates['all tracks']['fast_turn']:.0f} %, "
            + ", ".join(f"{name} {100 * rates[name]['fast_turn']:.0f} %" for name in plan.methods),
        )
    return run_dir, content
