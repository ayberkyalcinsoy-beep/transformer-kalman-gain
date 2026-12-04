"""The turn-start sweep: the fixed scenario with its turn moved (PLAN.md, Faz 4, step 5).

In Phase 3 the GRU gain learned the timing of the v1 training tracks, whose first turn starts
30-60 s into a track: on Test-E, which flies 120 s straight before its turn, it trusted the
straight flight too long. The validation set comes from the same generator as the training set
and cannot show this. The sweep flies the fixed scenario of the evaluation settings (Test-E:
its speed, turn, radar and length) with the turn starting at other times, so that a method
whose error depends on when the turn comes shows it.

- Every start time has its own set of `runs` tracks with the same seed. Every run has its own
  noise streams and all tracks have the same number of steps, so a run has the same noise at
  every start time: the sets differ only in when the turn comes.
- The windows are those of the fixed scenario: before, in and after the turn. Their burn-in is
  that of the random sets, not that of the fixed scenario, so that an early turn has a window
  before it. The recovery threshold is computed as in the fixed scenario, from the reference
  filter before the turn.
- The spread of a method is how much its worst RMSE in the turn, over the start times, exceeds
  its best one: worst / best - 1. A filter that keeps no memory of how long the target has
  flown straight has a spread near 0. The criterion of a sweep bounds the spread of the methods
  it names.

scripts/sweep_turn_start.py is a thin wrapper around `run_turn_sweep`.
"""

import dataclasses
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from kalman_tracking.datasets import TrackSet, simulate_track_set
from kalman_tracking.evaluation import IN_TURN
from kalman_tracking.experiments.config import ConfigError, require
from kalman_tracking.experiments.data_pipeline import provenance
from kalman_tracking.experiments.evaluate import (
    EvaluationSettings,
    SetResult,
    check_groups,
    sampling_interval,
    score_fixed_scenario,
    score_groups,
)
from kalman_tracking.experiments.factory import build_dataset_specs, build_trackers
from kalman_tracking.experiments.pipeline import Experiment, resolve_checkpoints
from kalman_tracking.experiments.reporting import (
    interval_dict,
    result_dict,
    set_summary,
    write_csv,
    write_set_tables,
)
from kalman_tracking.experiments.runs import (
    append_log,
    commit_note,
    new_run_directory,
    write_json,
    write_yaml,
)
from kalman_tracking.visualization.evaluation import method_colors, plot_turn_sweep

SWEEP_VERSION = "turn_start_sweep"  # the version name of the generated sets (never stored)
PEAK = "peak"


def scenario_turn(generator: Mapping[str, Any]) -> tuple[float, float, float]:
    """The turn of a fixed scenario's generator: (its duration, its rate, the track length)."""
    segments = require(generator, "segments", "the generator of the fixed scenario")
    turns = [segment for segment in segments if float(segment["turn_rate_dps"]) != 0.0]
    if len(turns) != 1:
        raise ConfigError(
            f"the fixed scenario must fly exactly one turn segment, it flies {len(turns)}"
        )
    total_s = sum(float(segment["duration_s"]) for segment in segments)
    return float(turns[0]["duration_s"]), float(turns[0]["turn_rate_dps"]), total_s


def moved_turn(generator: Mapping[str, Any], start_s: float) -> dict[str, Any]:
    """The generator of a fixed scenario with its one turn starting at `start_s`.

    The turn keeps its rate and duration and the track its length: straight flight up to
    `start_s`, the turn, straight flight to the end. The other entries of the generator stay.
    """
    turn_s, rate_dps, total_s = scenario_turn(generator)
    rest_s = total_s - start_s - turn_s
    if start_s <= 0.0 or rest_s <= 0.0:
        raise ConfigError(
            f"a turn of {turn_s:g} s that starts at {start_s:g} s does not end inside the "
            f"{total_s:g} s of the fixed scenario"
        )
    return {
        **generator,
        "segments": [
            {"duration_s": start_s, "turn_rate_dps": 0.0},
            {"duration_s": turn_s, "turn_rate_dps": rate_dps},
            {"duration_s": rest_s, "turn_rate_dps": 0.0},
        ],
    }


def set_name(start_s: float) -> str:
    return f"turn_at_{start_s:g}s"


@dataclass(frozen=True)
class Spread:
    """How the RMSE of a method in the turn changes with the start of the turn.

    Attributes:
        best_s, best_m: the start time with the lowest RMSE in the turn, and that RMSE.
        worst_s, worst_m: the start time with the highest one, and that RMSE.
    """

    best_s: float
    best_m: float
    worst_s: float
    worst_m: float

    @property
    def excess(self) -> float:
        """worst / best - 1: 0.05 when the worst RMSE is 5 % above the best."""
        return self.worst_m / self.best_m - 1.0

    def within(self, limit: float) -> bool:
        """The worst RMSE is at most `limit` (0.05 for 5 %) above the best."""
        return self.worst_m <= (1.0 + limit) * self.best_m


def spread_of(values: Mapping[float, float]) -> Spread:
    """The spread of RMSE values by start time."""
    if not values:
        raise ValueError("a spread needs at least one start time")
    best = min(values, key=values.__getitem__)
    worst = max(values, key=values.__getitem__)
    return Spread(best, float(values[best]), worst, float(values[worst]))


@dataclass(frozen=True)
class SpreadCriterion:
    """The criterion of a sweep: the spread of every method it names is at most `limit`."""

    limit: float
    methods: tuple[str, ...]

    def verdicts(self, spreads: Mapping[str, Spread]) -> dict[str, bool]:
        return {name: spreads[name].within(self.limit) for name in self.methods}


@dataclass(frozen=True)
class SweepSettings:
    """The `sweep`, `criterion` and `figure` sections of a sweep config, read and checked.

    Attributes:
        start_times_s: when the turn starts, increasing.
        seed, runs: the seed and the number of runs of the set of every start time.
        criterion: the bound on the spread, if the sweep has one.
        band: a span of start times to shade in the figure, with its label.
        marker: a start time to mark in the figure, with its label (e.g. that of Test-E).
        dashed: methods drawn dashed in the figure, e.g. models trained on other data.
    """

    start_times_s: tuple[float, ...]
    seed: int
    runs: int
    criterion: SpreadCriterion | None = None
    band: tuple[float, float, str] | None = None
    marker: tuple[float, str] | None = None
    dashed: tuple[str, ...] = ()

    @classmethod
    def from_config(cls, config: Mapping[str, Any]) -> "SweepSettings":
        sweep = require(config, "sweep")
        starts = tuple(float(value) for value in require(sweep, "start_times_s", "sweep"))
        if not starts or list(starts) != sorted(set(starts)):
            raise ConfigError("sweep.start_times_s must be increasing, without repeats")
        runs = int(require(sweep, "runs", "sweep"))
        if runs < 1:
            raise ConfigError(f"sweep.runs must be at least 1, got {runs}")
        criterion = None
        if config.get("criterion") is not None:
            section = config["criterion"]
            limit = float(require(section, "max_spread", "criterion"))
            methods = tuple(str(name) for name in require(section, "methods", "criterion"))
            if limit < 0.0 or not methods:
                raise ConfigError("criterion needs a max_spread of 0 or more and its methods")
            criterion = SpreadCriterion(limit, methods)
        figure = config.get("figure") or {}
        band = marker = None
        if figure.get("band") is not None:
            section = figure["band"]
            band = (
                float(require(section, "from_s", "figure.band")),
                float(require(section, "to_s", "figure.band")),
                str(require(section, "label", "figure.band")),
            )
        if figure.get("marker") is not None:
            section = figure["marker"]
            marker = (
                float(require(section, "at_s", "figure.marker")),
                str(require(section, "label", "figure.marker")),
            )
        return cls(
            start_times_s=starts,
            seed=int(require(sweep, "seed", "sweep")),
            runs=runs,
            criterion=criterion,
            band=band,
            marker=marker,
            dashed=tuple(str(name) for name in figure.get("dashed") or ()),
        )

    def check_methods(self, methods: Sequence[str]) -> None:
        """The criterion and the figure name only methods of the sweep."""
        named = (self.criterion.methods if self.criterion else ()) + self.dashed
        unknown = [name for name in named if name not in methods]
        if unknown:
            raise ConfigError(f"criterion or figure names unknown method(s): {', '.join(unknown)}")


def scenario_entries(datasets_config: Mapping[str, Any], scenario: str) -> dict[str, Any]:
    """The entries of the fixed scenario's set that the sweep keeps: all but its seed, its
    number of tracks and its random streams."""
    sets = require(datasets_config, "sets")
    if scenario not in sets:
        raise ConfigError(f"the datasets config has no set '{scenario}'")
    entries = {
        key: value
        for key, value in (sets[scenario] or {}).items()
        if key not in ("seed", "tracks", "rng_mode")
    }
    require(entries, "generator", f"set '{scenario}'")
    return entries


def describe_scenario(
    datasets_config: Mapping[str, Any], scenario: str, sweep: SweepSettings, burn_in_s: float
) -> dict[str, Any]:
    """The facts of a sweep, for its record: the scenario, its turn, the seed and the runs."""
    generator = scenario_entries(datasets_config, scenario)["generator"]
    turn_s, rate_dps, total_s = scenario_turn(generator)
    return {
        "set": scenario,
        "speed_mps": generator.get("speed_mps"),
        "turn_s": turn_s,
        "turn_rate_dps": rate_dps,
        "total_s": total_s,
        "start_times_s": list(sweep.start_times_s),
        "seed": sweep.seed,
        "runs": sweep.runs,
        "burn_in_s": burn_in_s,
    }


def sweep_track_sets(
    datasets_config: Mapping[str, Any], scenario: str, sweep: SweepSettings
) -> dict[float, TrackSet]:
    """One set per start time: the fixed scenario `scenario` of the datasets config with its
    turn moved, `sweep.runs` tracks with the seed of the sweep and their own noise streams."""
    entries = scenario_entries(datasets_config, scenario)
    generator = entries["generator"]
    track_sets = {}
    for start_s in sweep.start_times_s:
        name = set_name(start_s)
        config = {
            "version": SWEEP_VERSION,
            "defaults": datasets_config.get("defaults") or {},
            "sets": {
                name: {
                    **entries,
                    "seed": sweep.seed,
                    "tracks": sweep.runs,
                    "rng_mode": "per_track",
                    "generator": moved_turn(generator, start_s),
                }
            },
        }
        track_sets[start_s] = simulate_track_set(build_dataset_specs(config)[name])
    return track_sets


@dataclass
class TurnSweep:
    """Everything measured in a sweep.

    Attributes:
        start_times_s: when the turn starts.
        results: by start time, the scores of the fixed scenario with the turn there.
        spreads: per method, how its RMSE in the turn changes with the start time.
        verdicts: per method of the criterion, whether its spread is within the bound.
    """

    start_times_s: tuple[float, ...]
    results: dict[float, SetResult]
    spreads: dict[str, Spread] = field(default_factory=dict)
    verdicts: dict[str, bool] = field(default_factory=dict)

    def values(self, metric: str) -> dict[str, list[float]]:
        """Per method, the RMSE in the turn (IN_TURN) or the peak error (PEAK) by start time."""
        methods = list(self.results[self.start_times_s[0]].scores)
        table: dict[str, list[float]] = {}
        for name in methods:
            table[name] = []
            for start_s in self.start_times_s:
                scores = self.results[start_s].scores[name]
                interval = scores.peak if metric == PEAK else scores.rmse[metric]
                assert interval is not None
                table[name].append(interval.value)
        return table


def score_sweep(
    track_sets: Mapping[float, TrackSet],
    methods: Mapping[str, Any],
    settings: EvaluationSettings,
    pairs: Sequence[Sequence[str]] = (),
    groups: Mapping[str, Sequence[str]] | None = None,
    criterion: SpreadCriterion | None = None,
) -> TurnSweep:
    """Score the methods on the set of every start time (see the module docstring)."""
    results = {}
    for start_s, track_set in track_sets.items():
        dt_s = sampling_interval(track_set)
        if start_s < settings.fixed_burn_in_s + dt_s:
            raise ConfigError(
                f"a turn at {start_s:g} s leaves no step before it after the burn-in of "
                f"{settings.fixed_burn_in_s:g} s"
            )
        trackers = build_trackers(
            methods, settings.filter_measurement_model, settings.initialization, dt_s
        )
        reference = build_trackers(
            {"reference": settings.reference},
            settings.filter_measurement_model,
            settings.initialization,
            dt_s,
        )["reference"]
        results[start_s] = score_fixed_scenario(track_set, trackers, reference, settings, pairs)
        score_groups(results[start_s], groups or {})
    sweep = TurnSweep(tuple(track_sets), results)
    sweep.spreads = {
        name: spread_of(dict(zip(sweep.start_times_s, values, strict=True)))
        for name, values in sweep.values(IN_TURN).items()
    }
    if criterion is not None:
        sweep.verdicts = criterion.verdicts(sweep.spreads)
    return sweep


def _percent(spread: Spread) -> str:
    return f"+{100.0 * spread.excess:.1f} %"


def _cell(interval: dict[str, float]) -> str:
    return f"{interval['value']:.0f} [{interval['low']:.0f}, {interval['high']:.0f}]"


def sweep_markdown(
    title: str,
    sweep: TurnSweep,
    scenario: Mapping[str, Any],
    criterion: SpreadCriterion | None,
    notes: Mapping[str, str],
    figure: str,
) -> str:
    """The summary.md of a sweep: the tables by start time, the spreads, then every set."""
    starts = sweep.start_times_s
    first = sweep.results[starts[0]]
    speed = scenario.get("speed_mps")
    lines = [f"# {title}", ""]
    lines += [f"- {key}: {value}" for key, value in notes.items()]
    lines += [
        "",
        f"The fixed scenario '{scenario['set']}' "
        + (f"({speed:g} m/s, " if speed is not None else "(")
        + f"a turn of {scenario['turn_s']:g} s at {scenario['turn_rate_dps']:g} °/s, "
        f"{scenario['total_s']:g} s in all) with its turn starting at "
        f"{', '.join(f'{s:g}' for s in starts)} s. {first.n_tracks} runs of {first.n_steps} "
        f"steps per start time, seed {scenario['seed']}, T = {first.dt_s:g} s; every run has its "
        "own noise streams, so a run has the same noise at every start time. Windows before, "
        f"in and after the turn, burn-in {first.details['burn_in_s']:g} s. Position RMSE in "
        "metres with the 95 % bootstrap interval.",
        "",
        f"![The scores by the start of the turn]({figure})",
        "",
    ]
    header = "| Method | " + " | ".join(f"{s:g} s" for s in starts) + " |"
    rule = "|---|" + "---|" * len(starts)
    for metric, heading in ((IN_TURN, "RMSE in the turn (m)"), (PEAK, "Peak error (m)")):
        lines += [f"{heading}, by the start of the turn:", "", header, rule]
        for name in first.scores:
            cells = []
            for start_s in starts:
                scores = sweep.results[start_s].scores[name]
                interval = scores.peak if metric == PEAK else scores.rmse[metric]
                cells.append(_cell(interval_dict(interval) or {}))
            lines.append(f"| {name} | " + " | ".join(cells) + " |")
        lines.append("")
    lines += [
        "Spread: how much the worst RMSE in the turn exceeds the best one, over the start times.",
        "",
    ]
    columns = ["Method", "Best (m)", "at (s)", "Worst (m)", "at (s)", "Spread"]
    if criterion is not None:
        columns.append(f"At most +{100.0 * criterion.limit:g} %")
    lines += ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    for name, spread in sweep.spreads.items():
        cells = [
            name,
            f"{spread.best_m:.1f}",
            f"{spread.best_s:g}",
            f"{spread.worst_m:.1f}",
            f"{spread.worst_s:g}",
            _percent(spread),
        ]
        if criterion is not None:
            verdict = sweep.verdicts.get(name)
            cells.append("" if verdict is None else ("yes" if verdict else "no"))
        lines.append("| " + " | ".join(cells) + " |")
    if criterion is not None:
        met = all(sweep.verdicts.values())
        lines += [
            "",
            f"Criterion: the spread of {', '.join(criterion.methods)} is at most "
            f"+{100.0 * criterion.limit:g} %: {'met' if met else 'not met'}.",
        ]
    lines += ["", "# Every start time", ""]
    return "\n".join(lines) + "\n" + "\n".join(set_summary(sweep.results[s]) for s in starts)


def _log_result(sweep: TurnSweep, criterion: SpreadCriterion | None) -> str:
    parts = [f"{name} {_percent(spread)}" for name, spread in sweep.spreads.items()]
    text = "spread of the RMSE in the turn over the start times: " + ", ".join(parts)
    if criterion is not None:
        met = "met" if all(sweep.verdicts.values()) else "not met"
        text += f"; criterion (at most +{100.0 * criterion.limit:g} %): {met}"
    return text


def run_turn_sweep(
    config: Mapping[str, Any],
    root: str | Path,
    results_dir: str | Path,
    day: date,
    log: bool = True,
) -> tuple[Path, TurnSweep]:
    """Fly the sweep of a config, score its methods and record the run.

    Writes results_dir/runs/<day>_<name>/ with config.yaml, metrics.json, summary.md, the CSV
    tables and the figure; with `log`, adds a line to results_dir/LOG.md.
    """
    root = Path(root)
    results_dir = Path(results_dir)
    origin = provenance(root)  # before the scoring: the code that runs
    experiment = Experiment.load(config, root)
    settings = dataclasses.replace(
        experiment.settings, fixed_burn_in_s=experiment.settings.burn_in_s
    )
    sweep_settings = SweepSettings.from_config(config)
    methods, checkpoints = resolve_checkpoints(require(config, "methods"), root)
    sweep_settings.check_methods(list(methods))
    groups = config.get("groups") or {}
    check_groups(groups, list(methods))
    scenario = settings.fixed_scenario_set
    facts = describe_scenario(
        experiment.datasets_config, scenario, sweep_settings, settings.fixed_burn_in_s
    )
    track_sets = sweep_track_sets(experiment.datasets_config, scenario, sweep_settings)
    sweep = score_sweep(
        track_sets,
        methods,
        settings,
        config.get("comparisons") or [],
        groups,
        sweep_settings.criterion,
    )

    run_dir = new_run_directory(results_dir / "runs", experiment.name, day)
    data: dict[str, Any] = {
        "version": experiment.layout.version,
        "scenario": scenario,
        "sets": {set_name(s): track_sets[s].metadata.get("spec") for s in sweep.start_times_s},
    }
    if checkpoints:
        data["checkpoints"] = checkpoints
    write_yaml(
        run_dir / "config.yaml",
        {
            "experiment": dict(config),
            "evaluation": dict(experiment.evaluation_config),
            "data": data,
        },
    )
    criterion = sweep_settings.criterion
    write_json(
        run_dir / "metrics.json",
        {
            "provenance": origin,
            "scenario": facts,
            "spreads": {
                name: {**dataclasses.asdict(spread), "spread": spread.excess}
                for name, spread in sweep.spreads.items()
            },
            "criterion": None
            if criterion is None
            else {
                "max_spread": criterion.limit,
                "methods": list(criterion.methods),
                "within": sweep.verdicts,
                "met": all(sweep.verdicts.values()),
            },
            "sets": {
                set_name(s): result_dict(sweep.results[s]) for s in sweep.start_times_s
            },
        },
    )
    tables = run_dir / "tables"
    for start_s in sweep.start_times_s:
        write_set_tables(sweep.results[start_s], tables)
    rows = []
    for start_s in sweep.start_times_s:
        for name, scores in sweep.results[start_s].scores.items():
            for window, interval in scores.rmse.items():
                rows.append([name, start_s, "rmse_m", window, interval.value, interval.low,
                             interval.high])
            peak = scores.peak
            assert peak is not None
            rows.append([name, start_s, "peak_m", "", peak.value, peak.low, peak.high])
    write_csv(
        tables / "turn_sweep.csv",
        ["method", "turn_start_s", "metric", "window", "value", "ci_low", "ci_high"],
        rows,
    )
    write_csv(
        tables / "spreads.csv",
        ["method", "best_m", "best_turn_start_s", "worst_m", "worst_turn_start_s", "spread",
         "within_criterion"],
        (
            [name, s.best_m, s.best_s, s.worst_m, s.worst_s, s.excess, sweep.verdicts.get(name)]
            for name, s in sweep.spreads.items()
        ),
    )
    figure = "figures/turn_sweep.png"
    plot_turn_sweep(
        sweep.start_times_s,
        {
            "RMSE in the turn (m)": sweep.values(IN_TURN),
            "Peak error (m)": sweep.values(PEAK),
        },
        run_dir / figure,
        method_colors(list(methods)),
        dashed=sweep_settings.dashed,
        band=sweep_settings.band,
        marker=sweep_settings.marker,
    )
    description = str(config.get("description", experiment.name))
    notes = {
        "Config": description,
        "Git commit": commit_note(origin),
        "Created": str(origin["created_at"]),
    }
    (run_dir / "summary.md").write_text(
        sweep_markdown(f"Run {run_dir.name}", sweep, facts, criterion, notes, figure),
        encoding="utf-8",
        newline="\n",
    )
    if log:
        append_log(
            results_dir / "LOG.md",
            day,
            f"[{run_dir.name}](runs/{run_dir.name}/summary.md)",
            description,
            _log_result(sweep, criterion),
        )
    return run_dir, sweep
