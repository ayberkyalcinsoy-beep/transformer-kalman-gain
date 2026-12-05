"""How the learned gain changes over a track, and which past steps the transformer reads
(PLAN.md, Faz 4, "Analiz").

The set is the fixed scenario of the evaluation settings (Test-E): all its runs fly the same
turn at the same time, so the mean over the runs at a step is a mean at one moment of the
turn.

- The gain K = K0 + dK of every step. Its position rows and its velocity rows are two 2 x 2
  blocks, each written in the frame of the target: axis 0 along its true velocity, axis 1 to
  its left, so that the parts do not depend on the heading. "along" is the correction along
  the track for an innovation along the track and "cross" the correction across the track
  for an innovation across it; "along_from_cross" and "cross_from_along" are the couplings.
  K0 is the same in every direction: its along and cross parts are equal at every heading and
  its couplings are zero.
- For the transformer gains, the attention with which the newest step reads the step of every
  age in its window, per layer, averaged over the runs and the heads.
- The windows are those of the evaluation: before, in and after the turn.
- With a `sweep` section, the same scenario with its turn moved, as in the turn-start sweep
  (experiments/turn_sweep.py): whether the gain rises when the turn starts, wherever it
  starts.

scripts/analyze_gain.py is a thin wrapper around `run_gain_analysis`.
"""

import warnings
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np

from kalman_tracking.datasets import TrackSet
from kalman_tracking.evaluation import AFTER_TURN, BEFORE_TURN, IN_TURN, single_turn_phases
from kalman_tracking.experiments.config import ConfigError, require
from kalman_tracking.experiments.data_pipeline import provenance
from kalman_tracking.experiments.evaluate import (
    EvaluationSettings,
    check_groups,
    sampling_interval,
    single_turn,
)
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
from kalman_tracking.experiments.turn_sweep import SweepSettings, sweep_track_sets
from kalman_tracking.filters import Tracker
from kalman_tracking.learned import (
    AttentionRecorder,
    LearnedGainEstimator,
    TransformerGainNetwork,
)
from kalman_tracking.state import POSITION, VELOCITY
from kalman_tracking.types import BoolArray, FloatArray
from kalman_tracking.visualization.evaluation import method_colors
from kalman_tracking.visualization.gains import (
    Line,
    plot_attention,
    plot_gain_by_turn_start,
    plot_gain_parts,
)

BASE = "K0"
WINDOWS = (BEFORE_TURN, IN_TURN, AFTER_TURN)
BLOCKS = {"position": POSITION, "velocity": VELOCITY}
COMPONENTS = {
    "along": (0, 0),
    "cross": (1, 1),
    "along_from_cross": (0, 1),
    "cross_from_along": (1, 0),
}
PARTS = tuple(f"{block}_{component}" for block in BLOCKS for component in COMPONENTS)
MAIN_PARTS = ("position_along", "position_cross", "velocity_along", "velocity_cross")
COUPLINGS = tuple(part for part in PARTS if part not in MAIN_PARTS)
SWEEP_PARTS = ("position_cross", "velocity_cross")
TITLES = {
    "position_along": "Position gain along the track",
    "position_cross": "Position gain across the track",
    "velocity_along": "Velocity gain along the track (1/s)",
    "velocity_cross": "Velocity gain across the track (1/s)",
    "position_along_from_cross": "Position gain along the track, from across it",
    "position_cross_from_along": "Position gain across the track, from along it",
    "velocity_along_from_cross": "Velocity gain along the track, from across it (1/s)",
    "velocity_cross_from_along": "Velocity gain across the track, from along it (1/s)",
}


def track_frame(blocks: FloatArray, velocities: FloatArray) -> FloatArray:
    """2 x 2 gain blocks (..., 2, 2) in the frame of targets with velocities (..., 2): axis 0
    along the velocity, axis 1 to its left. With R the rotation from that frame to the frame
    of the radar, a block B becomes R^T B R."""
    heading = np.arctan2(velocities[..., 1], velocities[..., 0])
    cos, sin = np.cos(heading), np.sin(heading)
    rotation = np.stack(
        [np.stack([cos, -sin], axis=-1), np.stack([sin, cos], axis=-1)], axis=-2
    )
    return np.swapaxes(rotation, -1, -2) @ blocks @ rotation


def gain_parts(gains: FloatArray, velocities: FloatArray) -> dict[str, FloatArray]:
    """The parts (PARTS) of gains (..., state_dim, measurement_dim) in the frame of targets
    with velocities (..., 2): by part, an array of shape (...)."""
    parts = {}
    for block, rows in BLOCKS.items():
        local = track_frame(gains[..., rows, :], velocities)
        for component, (row, column) in COMPONENTS.items():
            parts[f"{block}_{component}"] = local[..., row, column]
    return parts


@dataclass(frozen=True)
class GainTrace:
    """What a learned-gain tracker computed on a set of tracks.

    Attributes:
        gains: K0 + dK at every step, (n_tracks, n_steps, state_dim, measurement_dim); NaN at
            the steps of the initializer.
        base_gain: K0, (state_dim, measurement_dim).
        attention: for a transformer gain, the weights by age (`AttentionRecorder.by_age`),
            (layers, n_tracks, n_steps, heads, window), NaN at the steps of the initializer;
            otherwise None.
    """

    gains: FloatArray
    base_gain: FloatArray
    attention: FloatArray | None = None


def _pad_steps(values: FloatArray, steps: int, axis: int) -> FloatArray:
    """NaN for the first `steps` steps along `axis`."""
    pad = [(0, 0)] * values.ndim
    pad[axis] = (steps, 0)
    return np.pad(values, pad, constant_values=np.nan)


def trace(tracker: Tracker, measurements: FloatArray, attention: bool = True) -> GainTrace:
    """Run a learned-gain tracker on measurements (n_tracks, n_steps, measurement_dim) and keep
    its gains and, for a transformer gain if `attention` is set, its attention weights.

    The estimates are those of `tracker.track`. To give its weights, the attention is computed
    written out, which changes the gains by float rounding only.
    """
    measurements = np.asarray(measurements, dtype=float)
    if measurements.ndim != 3:
        raise ValueError(f"expected measurements (n_tracks, n_steps, m), got {measurements.shape}")
    estimator = tracker.estimator
    if not isinstance(estimator, LearnedGainEstimator):
        raise ConfigError(f"a {type(estimator).__name__} has no learned gain to analyse")
    model = estimator.model
    recorder = None
    if attention and isinstance(model.network, TransformerGainNetwork):
        recorder = AttentionRecorder(model.network)
        estimator = LearnedGainEstimator(model.with_network(recorder))
    start = tracker.initializer.initialize(measurements)
    used = tracker.initializer.n_measurements
    _, gains = estimator.estimate_with_gains(measurements[:, used:], start.state)
    weights = None if recorder is None else _pad_steps(recorder.by_age(), used, axis=2)
    base_gain = model.base_gain.detach().double().cpu().numpy()
    return GainTrace(_pad_steps(gains, used, axis=1), base_gain, weights)


def _quiet(function: Any, *args: Any, **kwargs: Any) -> Any:
    """A numpy NaN reduction without the warning for all-NaN slices (the initializer's steps)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return function(*args, **kwargs)


@dataclass
class SetAnalysis:
    """The gains and the attention of the methods on a set whose runs fly one turn.

    Attributes:
        name, n_tracks, dt_s: the set.
        times: the step times (s).
        turn: the start and the end of the turn (s).
        burn_in_s: steps up to it enter no window.
        windows: by window (before, in and after the turn), the steps in it.
        base_gain: K0, the same for every method.
        base: by part, the part of K0 at every step, mean over the runs.
        means, stds: by method and part, the mean and the standard deviation over the runs at
            every step.
        attention: by transformer method, the weights by age at every step, mean over the
            runs and the heads, (layers, n_steps, window).
    """

    name: str
    n_tracks: int
    dt_s: float
    times: FloatArray
    turn: tuple[float, float]
    burn_in_s: float
    windows: dict[str, BoolArray]
    base_gain: FloatArray | None = None
    base: dict[str, FloatArray] = field(default_factory=dict)
    means: dict[str, dict[str, FloatArray]] = field(default_factory=dict)
    stds: dict[str, dict[str, FloatArray]] = field(default_factory=dict)
    attention: dict[str, FloatArray] = field(default_factory=dict)

    def window_means(self, curve: FloatArray) -> dict[str, float]:
        """The mean of a curve over the steps of every window."""
        return {name: float(np.mean(curve[mask])) for name, mask in self.windows.items()}


def analyse_set(
    track_set: TrackSet, trackers: Mapping[str, Tracker], burn_in_s: float, attention: bool = True
) -> SetAnalysis:
    """Trace every tracker on a set whose runs fly one turn (see the module docstring)."""
    if not trackers:
        raise ConfigError("the gain analysis needs at least one method")
    times = np.asarray(track_set.times, dtype=float)
    turn = single_turn(track_set)
    analysis = SetAnalysis(
        name=track_set.name,
        n_tracks=track_set.n_tracks,
        dt_s=sampling_interval(track_set),
        times=times,
        turn=turn,
        burn_in_s=burn_in_s,
        windows=single_turn_phases(times, turn[0], turn[1], burn_in_s),
    )
    velocities = np.asarray(track_set.states, dtype=float)[..., VELOCITY]
    for name, tracker in trackers.items():
        found = trace(tracker, track_set.measurements, attention)
        if analysis.base_gain is None:
            analysis.base_gain = found.base_gain
        elif not np.allclose(found.base_gain, analysis.base_gain, rtol=1e-6, atol=0.0):
            raise ConfigError("the methods have different K0; analyse them apart")
        parts = gain_parts(found.gains, velocities)
        analysis.means[name] = {part: _quiet(np.nanmean, v, axis=0) for part, v in parts.items()}
        analysis.stds[name] = {part: _quiet(np.nanstd, v, axis=0) for part, v in parts.items()}
        if found.attention is not None:
            analysis.attention[name] = _quiet(np.nanmean, found.attention, axis=(1, 3))
    assert analysis.base_gain is not None
    base = np.broadcast_to(analysis.base_gain, (*velocities.shape[:-1], *analysis.base_gain.shape))
    analysis.base = {part: v.mean(axis=0) for part, v in gain_parts(base, velocities).items()}
    return analysis


def entities_of(methods: Sequence[str], groups: Mapping[str, Sequence[str]]) -> list[str]:
    """What the figures draw: the groups in the order of the config, then the methods in no
    group."""
    grouped = {member for members in groups.values() for member in members}
    return list(groups) + [name for name in methods if name not in grouped]


def lines_of(
    curves: Mapping[str, FloatArray], groups: Mapping[str, Sequence[str]]
) -> dict[str, Line]:
    """By entity (`entities_of`): a group is the mean of its methods' curves with their range,
    a method in no group its own curve."""
    lines = {}
    for name in entities_of(list(curves), groups):
        if name in groups:
            stack = np.stack([curves[member] for member in groups[name]])
            lines[name] = Line(stack.mean(axis=0), stack.min(axis=0), stack.max(axis=0))
        else:
            lines[name] = Line(np.asarray(curves[name]))
    return lines


def window_table(
    analysis: SetAnalysis, groups: Mapping[str, Sequence[str]]
) -> dict[str, dict[str, dict[str, float]]]:
    """By K0, method and group, by window, by part: the mean over the window's steps. That of
    a group is the mean over its methods."""
    curves: dict[str, Mapping[str, FloatArray]] = {BASE: analysis.base, **analysis.means}
    for group, members in groups.items():
        curves[group] = {
            part: np.mean([analysis.means[member][part] for member in members], axis=0)
            for part in PARTS
        }
    table: dict[str, dict[str, dict[str, float]]] = {}
    for name, parts in curves.items():
        table[name] = {window: {} for window in analysis.windows}
        for part, curve in parts.items():
            for window, value in analysis.window_means(curve).items():
                table[name][window][part] = value
    return table


def attention_summary(weights: FloatArray, windows: Mapping[str, BoolArray]) -> dict[str, Any]:
    """For weights by age (layers, n_steps, window): per window, the mean weight of every age
    (layers, window) and the mean age read (layers,), in steps."""
    ages = np.arange(weights.shape[-1])
    with np.errstate(invalid="ignore"):
        mean_age = np.nansum(weights * ages, axis=-1) / np.nansum(weights, axis=-1)
    return {
        name: {
            "weights_by_age": _quiet(np.nanmean, weights[:, mask], axis=1),
            "mean_age_steps": _quiet(np.nanmean, mean_age[:, mask], axis=1),
        }
        for name, mask in windows.items()
    }


def analyse_sweep(
    datasets_config: Mapping[str, Any],
    sweep: SweepSettings,
    methods: Mapping[str, Any],
    settings: EvaluationSettings,
) -> dict[float, SetAnalysis]:
    """The gains on the fixed scenario with its turn moved (experiments/turn_sweep.py), by the
    start of the turn; the burn-in is that of the random sets, as in the sweep."""
    analyses = {}
    track_sets = sweep_track_sets(datasets_config, settings.fixed_scenario_set, sweep)
    for start_s, track_set in track_sets.items():
        dt_s = sampling_interval(track_set)
        if start_s < settings.burn_in_s + dt_s:
            raise ConfigError(
                f"a turn at {start_s:g} s leaves no step before it after the burn-in of "
                f"{settings.burn_in_s:g} s"
            )
        trackers = build_trackers(
            methods, settings.filter_measurement_model, settings.initialization, dt_s
        )
        analyses[start_s] = analyse_set(track_set, trackers, settings.burn_in_s, attention=False)
    return analyses


def _number(value: float) -> str:
    return f"{value:.6g}"


def _gain_rows(analysis: SetAnalysis) -> Iterator[list[Any]]:
    for part, curve in analysis.base.items():
        for time, value in zip(analysis.times, curve, strict=True):
            yield [BASE, f"{time:g}", part, _number(value), ""]
    for name, means in analysis.means.items():
        for part in PARTS:
            for time, mean, std in zip(
                analysis.times, means[part], analysis.stds[name][part], strict=True
            ):
                if np.isfinite(mean):
                    yield [name, f"{time:g}", part, _number(mean), _number(std)]


def _attention_rows(analysis: SetAnalysis) -> Iterator[list[Any]]:
    for name, weights in analysis.attention.items():
        for layer, by_step in enumerate(weights, start=1):
            for time, by_age in zip(analysis.times, by_step, strict=True):
                for age, weight in enumerate(by_age):
                    if np.isfinite(weight):
                        yield [name, layer, f"{time:g}", age, _number(weight)]


def _window_rows(table: Mapping[str, Mapping[str, Mapping[str, float]]]) -> Iterator[list[Any]]:
    for name, by_window in table.items():
        for window, values in by_window.items():
            for part, value in values.items():
                yield [name, window, part, _number(value)]


def _attention_window_rows(attention: Mapping[str, Any]) -> Iterator[list[Any]]:
    for name, summary in attention.items():
        for window, values in summary.items():
            for layer, by_age in enumerate(values["weights_by_age"], start=1):
                mean_age = _number(values["mean_age_steps"][layer - 1])
                for age, weight in enumerate(by_age):
                    yield [name, layer, window, age, _number(weight), mean_age]


def _sweep_curves(
    swept: Mapping[float, SetAnalysis], groups: Mapping[str, Sequence[str]], part: str
) -> dict[str, dict[float, tuple[FloatArray, FloatArray]]]:
    """By entity, by the start of the turn: the time from the start of the turn and the mean
    of a part over the runs, at the steps after the burn-in."""
    curves: dict[str, dict[float, tuple[FloatArray, FloatArray]]] = {}
    for start_s, result in swept.items():
        scored = result.times > result.burn_in_s
        lines = lines_of({name: means[part] for name, means in result.means.items()}, groups)
        for name, line in lines.items():
            curves.setdefault(name, {})[start_s] = (
                result.times[scored] - start_s,
                line.values[scored],
            )
    return curves


_WINDOW_LABELS = {BEFORE_TURN: "before", IN_TURN: "in turn", AFTER_TURN: "after"}


def _markdown_table(
    heading: str, table: Mapping[str, Mapping[str, Mapping[str, float]]], parts: Sequence[str]
) -> list[str]:
    columns = [
        f"{part.split('_', 1)[1]}, {_WINDOW_LABELS[window]}" for part in parts for window in WINDOWS
    ]
    lines = [heading, "", "| Method | " + " | ".join(columns) + " |"]
    lines.append("|---|" + "---|" * len(columns))
    for name, by_window in table.items():
        cells = [f"{by_window[window][part]:.4f}" for part in parts for window in WINDOWS]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return [*lines, ""]


def gain_markdown(
    title: str,
    analysis: SetAnalysis,
    table: Mapping[str, Mapping[str, Mapping[str, float]]],
    attention: Mapping[str, Any],
    swept: Mapping[float, Mapping[str, Mapping[str, Mapping[str, float]]]] | None,
    notes: Mapping[str, str],
    figures: Mapping[str, str],
) -> str:
    """The summary.md of a gain analysis: the figures and the means over the windows."""
    start, end = analysis.turn
    lines = [f"# {title}", ""]
    lines += [f"- {key}: {value}" for key, value in notes.items()]
    lines += [
        "",
        f"The gain K = K0 + dK of the learned filters at every step of '{analysis.name}' "
        f"({analysis.n_tracks} runs, T = {analysis.dt_s:g} s, the turn from {start:g} to "
        f"{end:g} s), mean over the runs. Each block of K (its position rows and its velocity "
        "rows) is written in the frame of the target: along its true velocity and across it, "
        "to its left. K0 is the settled gain of the Kalman filter with the best q, the same in "
        "every direction. A group is the mean over its methods, with their range shaded. "
        f"Windows: before the turn ({analysis.burn_in_s:g}, {start:g}] s, in it "
        f"({start:g}, {end:g}] s, after it ({end:g}, {analysis.times[-1]:g}] s. The tables "
        "are means over the windows; tables/gains.csv has every step. The y axes hold the steps "
        "after the burn-in: the first steps, where the gain falls from its start, run off them.",
        "",
        f"![The gain over time]({figures['gains']})",
        "",
    ]
    lines += _markdown_table("Position gain, mean over each window:", table, MAIN_PARTS[:2])
    lines += _markdown_table("Velocity gain (1/s), mean over each window:", table, MAIN_PARTS[2:])
    lines += [
        "The couplings: an innovation along the track moving the estimate across it, and the "
        "reverse (tables/gain_windows.csv).",
        "",
        f"![The couplings]({figures['couplings']})",
        "",
    ]
    if attention:
        lines += [
            "The attention of the transformer gains: the weight with which the newest step reads "
            "the step of every age in its window (age 0: the step itself), mean over the runs "
            "and the heads. The figure shows the last layer; the tables have every layer.",
            "",
            f"![The attention]({figures['attention']})",
            "",
            "| Method | Layer | Mean age read, before (steps) | in turn | after | Weight of the "
            "step itself, before | in turn | after |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for name, summary in attention.items():
            for layer in range(len(summary[BEFORE_TURN]["mean_age_steps"])):
                ages = [summary[window]["mean_age_steps"][layer] for window in WINDOWS]
                own = [summary[window]["weights_by_age"][layer][0] for window in WINDOWS]
                lines.append(
                    f"| {name} | {layer + 1} | "
                    + " | ".join(f"{age:.2f}" for age in ages)
                    + " | "
                    + " | ".join(f"{weight:.3f}" for weight in own)
                    + " |"
                )
        lines.append("")
    if swept:
        starts = list(swept)
        lines += [
            "With the turn moved (the scenario of the turn-start sweep, the steps after its "
            "burn-in): the velocity gain across the track, mean before the turn and in it (1/s).",
            "",
            f"![The gain with the turn moved]({figures['sweep']})",
            "",
            "| Method | " + " | ".join(f"turn at {s:g} s" for s in starts) + " |",
            "|---|" + "---|" * len(starts),
        ]
        for name in swept[starts[0]]:
            cells = [
                f"{swept[s][name][BEFORE_TURN]['velocity_cross']:.4f} -> "
                f"{swept[s][name][IN_TURN]['velocity_cross']:.4f}"
                for s in starts
            ]
            lines.append(f"| {name} | " + " | ".join(cells) + " |")
        lines.append("")
    return "\n".join(lines)


def _log_result(table: Mapping[str, Any], entities: Sequence[str]) -> str:
    parts = [
        f"{name} {table[name][BEFORE_TURN]['velocity_cross']:.4f} -> "
        f"{table[name][IN_TURN]['velocity_cross']:.4f}"
        for name in [BASE, *entities]
    ]
    return "velocity gain across the track, mean before -> in the turn (1/s): " + ", ".join(parts)


def run_gain_analysis(
    config: Mapping[str, Any],
    root: str | Path,
    results_dir: str | Path,
    day: date,
    log: bool = True,
) -> tuple[Path, SetAnalysis]:
    """Trace the learned gains of a config on the fixed scenario and record the run.

    Writes results_dir/runs/<day>_<name>/ with config.yaml, metrics.json, summary.md, the CSV
    tables and the figures; with `log`, adds a line to results_dir/LOG.md.
    """
    root = Path(root)
    results_dir = Path(results_dir)
    origin = provenance(root)  # before the analysis: the code that runs
    experiment = Experiment.load(config, root)
    settings = experiment.settings
    methods, checkpoints = resolve_checkpoints(require(config, "methods"), root)
    groups = config.get("groups") or {}
    check_groups(groups, list(methods))
    entities = entities_of(list(methods), groups)
    dashed = [str(name) for name in (config.get("figure") or {}).get("dashed") or ()]
    unknown = [name for name in dashed if name not in entities]
    if unknown:
        raise ConfigError(
            f"figure.dashed names unknown method(s) or group(s): {', '.join(unknown)}"
        )
    colors = method_colors(entities)
    sweep = SweepSettings.from_config(config) if config.get("sweep") is not None else None

    track_set, record = experiment.load_set(settings.fixed_scenario_set)
    trackers = build_trackers(
        methods,
        settings.filter_measurement_model,
        settings.initialization,
        sampling_interval(track_set),
    )
    analysis = analyse_set(track_set, trackers, settings.fixed_burn_in_s)
    swept = None
    if sweep is not None:
        swept = analyse_sweep(experiment.datasets_config, sweep, methods, settings)

    run_dir = new_run_directory(results_dir / "runs", experiment.name, day)
    data: dict[str, Any] = {  # only learned gains are analysed, so every method has a model
        "version": experiment.layout.version,
        "sets": {track_set.name: record},
        "checkpoints": checkpoints,
    }
    write_yaml(
        run_dir / "config.yaml",
        {
            "experiment": dict(config),
            "evaluation": dict(experiment.evaluation_config),
            "data": data,
        },
    )
    table = window_table(analysis, groups)
    attention = {
        name: attention_summary(weights, analysis.windows)
        for name, weights in analysis.attention.items()
    }
    swept_tables = None if swept is None else {s: window_table(a, groups) for s, a in swept.items()}
    write_json(
        run_dir / "metrics.json",
        {
            "provenance": origin,
            "set": {
                "name": analysis.name,
                "runs": analysis.n_tracks,
                "dt_s": analysis.dt_s,
                "turn_start_s": analysis.turn[0],
                "turn_end_s": analysis.turn[1],
                "burn_in_s": analysis.burn_in_s,
            },
            "base_gain": analysis.base_gain,
            "groups": {name: list(members) for name, members in groups.items()},
            "windows": table,
            "attention": attention,
            "sweep": None
            if swept is None or swept_tables is None
            else {
                "burn_in_s": settings.burn_in_s,
                "sets": {
                    f"{s:g}": {"turn_s": list(swept[s].turn), "windows": swept_tables[s]}
                    for s in swept
                },
            },
        },
    )
    tables = run_dir / "tables"
    write_csv(tables / "gains.csv", ["method", "time_s", "part", "mean", "std"],
              _gain_rows(analysis))
    write_csv(tables / "gain_windows.csv", ["method", "window", "part", "value"],
              _window_rows(table))
    figures = {"gains": "figures/gain_over_time.png", "couplings": "figures/gain_couplings.png"}
    for key, parts in (("gains", MAIN_PARTS), ("couplings", COUPLINGS)):
        plot_gain_parts(
            analysis.times,
            {
                TITLES[part]: lines_of(
                    {name: means[part] for name, means in analysis.means.items()}, groups
                )
                for part in parts
            },
            {TITLES[part]: analysis.base[part] for part in parts},
            analysis.turn,
            run_dir / figures[key],
            colors,
            dashed=dashed,
            burn_in_s=analysis.burn_in_s,
            title=f"{analysis.name}: the gain at every step, mean over {analysis.n_tracks} runs",
        )
    if attention:
        write_csv(tables / "attention.csv", ["method", "layer", "time_s", "age_steps", "weight"],
                  _attention_rows(analysis))
        write_csv(
            tables / "attention_windows.csv",
            ["method", "layer", "window", "age_steps", "weight", "mean_age_steps"],
            _attention_window_rows(attention),
        )
        figures["attention"] = "figures/attention.png"
        plot_attention(
            analysis.times,
            {name: weights[-1] for name, weights in analysis.attention.items()},
            {
                name: {window: values["weights_by_age"][-1] for window, values in summary.items()}
                for name, summary in attention.items()
            },
            analysis.turn,
            run_dir / figures["attention"],
            burn_in_s=analysis.burn_in_s,
            title=f"{analysis.name}: attention of the last layer, mean over the runs and heads",
        )
    if swept is not None:
        figures["sweep"] = "figures/gain_by_turn_start.png"
        curves = {TITLES[part]: _sweep_curves(swept, groups, part) for part in SWEEP_PARTS}
        first = next(iter(swept.values()))
        plot_gain_by_turn_start(
            {label: {name: row[name] for name in entities} for label, row in curves.items()},
            first.turn[1] - first.turn[0],
            run_dir / figures["sweep"],
            base={TITLES[part]: float(np.mean(analysis.base[part])) for part in SWEEP_PARTS},
            title="The gain with the turn moved, mean over the runs",
        )
        write_csv(
            tables / "gain_by_turn_start.csv",
            ["method", "turn_start_s", "time_from_turn_start_s", "part", "mean"],
            (
                [name, f"{start_s:g}", f"{offset:g}", part, _number(value)]
                for part, label in ((part, TITLES[part]) for part in SWEEP_PARTS)
                for name in entities
                for start_s, (offsets, values) in curves[label][name].items()
                for offset, value in zip(offsets, values, strict=True)
                if np.isfinite(value)
            ),
        )
    description = str(config.get("description", experiment.name))
    notes = {
        "Config": description,
        "Git commit": commit_note(origin),
        "Created": str(origin["created_at"]),
    }
    order = [BASE, *entities, *(name for name in methods if name not in entities)]
    (run_dir / "summary.md").write_text(
        gain_markdown(
            f"Run {run_dir.name}",
            analysis,
            {name: table[name] for name in order},
            attention,
            None if swept_tables is None else {
                s: {name: by_name[name] for name in order} for s, by_name in swept_tables.items()
            },
            notes,
            figures,
        ),
        encoding="utf-8",
        newline="\n",
    )
    if log:
        append_log(
            results_dir / "LOG.md",
            day,
            f"[{run_dir.name}](runs/{run_dir.name}/summary.md)",
            description,
            _log_result(table, entities),
        )
    return run_dir, analysis
