"""Tuning the classical filters on the validation set (PLAN.md, Faz 2).

The Kalman filter's process noise is searched on a grid. The IMM has more settings; they
are searched one at a time on a grid (coordinate search), from several starting points.
Both minimise the overall position RMSE on the validation set (docs/olcutler.md).
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np

from kalman_tracking.datasets import PHASE_NAMES, TrackSet
from kalman_tracking.evaluation import OVERALL, label_masks, squared_position_error
from kalman_tracking.experiments.config import ConfigError, require
from kalman_tracking.experiments.data_pipeline import provenance
from kalman_tracking.experiments.evaluate import EvaluationSettings, sampling_interval
from kalman_tracking.experiments.factory import build_trackers
from kalman_tracking.experiments.pipeline import Experiment
from kalman_tracking.experiments.reporting import write_csv
from kalman_tracking.experiments.runs import (
    append_log,
    commit_note,
    new_run_directory,
    write_json,
    write_yaml,
)
from kalman_tracking.visualization.evaluation import plot_q_search

Params = dict[str, Any]
Scores = dict[str, float]

STRAIGHT_EXIT = "to_straight"
UNIFORM_EXIT = "uniform"
TURN_EXITS = (STRAIGHT_EXIT, UNIFORM_EXIT)
OBJECTIVE = OVERALL  # the tuning objective of docs/olcutler.md: overall validation RMSE


def grid_values(spec: Sequence[float] | Mapping[str, Sequence[float]]) -> list[float]:
    """Grid values given as a list, or as {geomspace: [low, high, count]}.

    Geometric grids are rounded to three significant digits, so that the values read well
    in tables and configs.
    """
    if isinstance(spec, Mapping):
        low, high, count = require(spec, "geomspace", "a grid")
        values = np.geomspace(float(low), float(high), int(count))
        return [float(f"{value:.3g}") for value in values]
    values = [float(value) for value in spec]
    if not values:
        raise ConfigError("a grid needs at least one value")
    return values


class ValidationObjective:
    """Position RMSE of a method spec on one set: overall and per phase.

    The methods start and are scored exactly as in the evaluation (docs/olcutler.md), but
    without bootstrap intervals or timing, so that many specs can be tried quickly.
    """

    def __init__(self, track_set: TrackSet, settings: EvaluationSettings) -> None:
        self._track_set = track_set
        self._settings = settings
        self._dt_s = sampling_interval(track_set)
        self._masks = label_masks(
            track_set.phases, PHASE_NAMES, track_set.times > settings.burn_in_s
        )
        self.calls = 0

    def __call__(self, spec: Mapping[str, Any]) -> Scores:
        tracker = build_trackers(
            {"method": spec},
            self._settings.filter_measurement_model,
            self._settings.initialization,
            self._dt_s,
        )["method"]
        squared = squared_position_error(
            tracker.track(self._track_set.measurements), self._track_set.states
        )
        self.calls += 1
        return {phase: float(np.sqrt(squared[mask].mean())) for phase, mask in self._masks.items()}


def kalman_spec(accel_std_mps2: float) -> dict[str, Any]:
    """Config of a Kalman filter with the CV model."""
    return {
        "type": "kalman",
        "motion": {"type": "constant_velocity", "accel_std_mps2": float(accel_std_mps2)},
    }


def rate_names(n_rates: int) -> list[str]:
    """Names of the turn-rate parameters of an IMM with `n_rates` rates per direction."""
    return [f"turn_rate_{index + 1}_dps" for index in range(n_rates)]


def imm_spec(params: Mapping[str, Any], n_rates: int) -> dict[str, Any]:
    """Config of an IMM with one CV mode and CT modes turning left and right.

    Mode 0 is CV; then, for every rate, a left and a right CT mode. The CV mode lasts
    `straight_sojourn_s` on average and every CT mode `turn_sojourn_s`. The CV mode exits to
    every CT mode with equal probability; a CT mode exits to the CV mode (`to_straight`) or
    to every other mode with equal probability (`uniform`). All CT modes share one process
    noise.
    """
    modes = [{"type": "constant_velocity", "accel_std_mps2": float(params["cv_accel_std_mps2"])}]
    for name in rate_names(n_rates):
        for sign in (1.0, -1.0):
            modes.append(
                {
                    "type": "coordinated_turn",
                    "turn_rate_dps": sign * float(params[name]),
                    "accel_std_mps2": float(params["ct_accel_std_mps2"]),
                }
            )
    n_modes = len(modes)
    others = 1.0 / (n_modes - 1)
    exits = [[0.0] + [others] * (n_modes - 1)]
    for mode in range(1, n_modes):
        if params["turn_exit"] == STRAIGHT_EXIT:
            row = [1.0] + [0.0] * (n_modes - 1)
        elif params["turn_exit"] == UNIFORM_EXIT:
            row = [others] * n_modes
            row[mode] = 0.0
        else:
            raise ConfigError(
                f"turn_exit must be one of {TURN_EXITS}, got {params['turn_exit']!r}"
            )
        exits.append(row)
    return {
        "type": "imm",
        "modes": modes,
        "sojourn_s": [float(params["straight_sojourn_s"])]
        + [float(params["turn_sojourn_s"])] * (n_modes - 1),
        "exit_probabilities": exits,
    }


def rates_increase(params: Mapping[str, Any]) -> bool:
    """Whether the turn rates of a multi-rate IMM are strictly increasing."""
    n_rates = sum(1 for name in params if name.startswith("turn_rate_"))
    rates = [params[name] for name in rate_names(n_rates)]
    return all(first < second for first, second in zip(rates, rates[1:], strict=False))


@dataclass(frozen=True)
class Trial:
    """One evaluated setting."""

    params: Params
    scores: Scores


@dataclass
class CoordinateSearch:
    """Outcome of a coordinate search.

    Attributes:
        best: the setting where no single-parameter change on the grid improves the score.
        trials: every setting evaluated, in order (repeats are looked up, not re-run).
        sweeps: number of passes over the parameters.
    """

    best: Trial
    trials: list[Trial] = field(default_factory=list)
    sweeps: int = 0


def _key(params: Mapping[str, Any]) -> tuple[tuple[str, Any], ...]:
    return tuple(sorted(params.items()))


def coordinate_search(
    evaluate: Callable[[Params], Scores],
    grid: Mapping[str, Sequence[Any]],
    start: Mapping[str, Any],
    objective: str,
    valid: Callable[[Mapping[str, Any]], bool] = lambda params: True,
    max_sweeps: int = 20,
    cache: dict[tuple[tuple[str, Any], ...], Trial] | None = None,
) -> CoordinateSearch:
    """Minimise `objective` over a grid, one parameter at a time.

    Each sweep goes through the parameters in order. For each, every grid value is tried
    with the other parameters held; the best value is kept if it is strictly better. The
    search stops after a sweep without change, so the final setting cannot be improved by
    changing any single parameter on the grid.

    Args:
        evaluate: scores of a setting; must include `objective`.
        grid: the values of every parameter.
        start: the starting setting; every value must be on the grid.
        valid: settings that fail this test are skipped (e.g. rates that do not increase).
        cache: earlier trials, shared between searches on the same objective.
    """
    if set(start) != set(grid):
        raise ConfigError(f"the start must set exactly the parameters {sorted(grid)}")
    for name, value in start.items():
        if value not in grid[name]:
            raise ConfigError(f"start value {name}={value!r} is not on the grid {grid[name]}")
    if not valid(start):
        raise ConfigError(f"the start {dict(start)} is not a valid setting")
    cache = {} if cache is None else cache
    search = CoordinateSearch(best=Trial(dict(start), {}))

    def trial(params: Params) -> Trial:
        key = _key(params)
        if key not in cache:
            cache[key] = Trial(dict(params), evaluate(params))
            search.trials.append(cache[key])
        return cache[key]

    current = trial(dict(start))
    for _ in range(max_sweeps):
        search.sweeps += 1
        changed = False
        for name, values in grid.items():
            candidates = [{**current.params, name: value} for value in values]
            tried = [trial(params) for params in candidates if valid(params)]
            best = min(tried, key=lambda item: item.scores[objective])
            if best.scores[objective] < current.scores[objective]:
                current = best
                changed = True
        if not changed:
            break
    search.best = current
    return search


def neighbours(
    best: Mapping[str, Any],
    grid: Mapping[str, Sequence[Any]],
    cache: Mapping[tuple[tuple[str, Any], ...], Trial],
) -> list[tuple[str, Any, Scores]]:
    """Scores of every single-parameter change of `best` on the grid that was evaluated.

    After a converged coordinate search these are all of them: they show how sensitive the
    score is to each parameter around the optimum.
    """
    rows = []
    for name, values in grid.items():
        for value in values:
            key = _key({**best, name: value})
            if key in cache:
                rows.append((name, value, cache[key].scores))
    return rows


@dataclass
class BankResult:
    """Coordinate searches of one IMM mode bank (one number of turn rates)."""

    n_rates: int
    grid: dict[str, list[Any]]
    searches: list[CoordinateSearch]
    cache: dict[tuple[tuple[str, Any], ...], Trial]

    @property
    def best(self) -> Trial:
        return min(
            (search.best for search in self.searches), key=lambda trial: trial.scores[OBJECTIVE]
        )

    @property
    def best_params(self) -> Params:
        """The best setting, with the parameters in the order of the grid."""
        return {name: self.best.params[name] for name in self.grid}


def _imm_grid(grid_config: Mapping[str, Any], n_rates: int) -> dict[str, list[Any]]:
    """The search grid of a bank: shared settings plus one rate parameter per rate."""
    where = "imm.grid"
    rates = grid_values(require(grid_config, "turn_rate_dps", where))
    exits = [str(value) for value in require(grid_config, "turn_exit", where)]
    unknown = [value for value in exits if value not in TURN_EXITS]
    if unknown:
        raise ConfigError(f"unknown turn_exit value(s) {unknown}; known: {TURN_EXITS}")
    grid: dict[str, list[Any]] = {
        "cv_accel_std_mps2": grid_values(require(grid_config, "cv_accel_std_mps2", where)),
        "ct_accel_std_mps2": grid_values(require(grid_config, "ct_accel_std_mps2", where)),
    }
    grid.update({name: rates for name in rate_names(n_rates)})
    grid["straight_sojourn_s"] = grid_values(require(grid_config, "straight_sojourn_s", where))
    grid["turn_sojourn_s"] = grid_values(require(grid_config, "turn_sojourn_s", where))
    grid["turn_exit"] = exits
    return grid


_NUMERIC = ("cv_accel_std_mps2", "ct_accel_std_mps2", "straight_sojourn_s", "turn_sojourn_s")


def _start_params(start: Mapping[str, Any], n_rates: int) -> Params:
    """A start from the config, where `turn_rate_dps` lists the rates of the bank."""
    params = {
        key: float(value) if key in _NUMERIC else value
        for key, value in start.items()
        if key != "turn_rate_dps"
    }
    rates = list(require(start, "turn_rate_dps", "a start"))
    if len(rates) != n_rates:
        raise ConfigError(f"a start of a bank with {n_rates} rate(s) lists {len(rates)}")
    params.update(
        {name: float(rate) for name, rate in zip(rate_names(n_rates), rates, strict=True)}
    )
    return params


def search_kalman(
    objective: Callable[[Mapping[str, Any]], Scores], values: Sequence[float]
) -> list[Trial]:
    """Scores of the Kalman filter at every process noise value."""
    return [Trial({"accel_std_mps2": value}, objective(kalman_spec(value))) for value in values]


def _quiet(message: str) -> None:
    """A progress callback that reports nothing."""


def search_imm_bank(
    objective: Callable[[Mapping[str, Any]], Scores],
    n_rates: int,
    grid: dict[str, list[Any]],
    starts: Sequence[Mapping[str, Any]],
    max_sweeps: int,
    progress: Callable[[str], None] = _quiet,
) -> BankResult:
    """Coordinate searches of one bank from every start, sharing the evaluated settings."""
    cache: dict[tuple[tuple[str, Any], ...], Trial] = {}
    searches = []
    for index, start in enumerate(starts):
        search = coordinate_search(
            lambda params: objective(imm_spec(params, n_rates)),
            grid,
            _start_params(start, n_rates),
            OBJECTIVE,
            valid=rates_increase,
            max_sweeps=max_sweeps,
            cache=cache,
        )
        searches.append(search)
        progress(
            f"  start {index + 1}: {search.best.scores[OBJECTIVE]:.1f} m after "
            f"{search.sweeps} sweeps, {len(search.trials)} new settings"
        )
    return BankResult(n_rates=n_rates, grid=grid, searches=searches, cache=cache)


def _on_edge(value: Any, values: Sequence[Any]) -> bool:
    """Whether a numeric grid value is the smallest or the largest one."""
    numeric = [item for item in values if isinstance(item, float)]
    return isinstance(value, float) and len(numeric) > 1 and value in (min(numeric), max(numeric))


def _imm_summary_rows(name: str, bank: BankResult) -> list[str]:
    best = bank.best
    lines = [f"### {name}", ""]
    lines += ["| Start | Sweeps | New settings | Overall RMSE (m) |", "|---|---|---|---|"]
    for index, search in enumerate(bank.searches):
        lines.append(
            f"| {index + 1} | {search.sweeps} | {len(search.trials)} | "
            f"{search.best.scores[OBJECTIVE]:.1f} |"
        )
    lines += ["", "Best setting:", ""]
    for key, value in bank.best_params.items():
        edge = " (edge of the grid)" if _on_edge(value, bank.grid[key]) else ""
        lines.append(f"- {key}: {value}{edge}")
    scores = ", ".join(f"{phase} {value:.1f}" for phase, value in best.scores.items())
    lines += ["", f"RMSE (m): {scores}", ""]
    return lines


def run_tuning(
    config: Mapping[str, Any],
    root: str | Path,
    results_dir: str | Path,
    day: date,
    log: bool = True,
    progress: Callable[[str], None] | None = None,
) -> tuple[Path, dict[str, Any]]:
    """Search the Kalman filter's q and the IMM settings on one set and record the run.

    Writes results_dir/runs/<day>_<name>/ with the searches (CSV), the selected methods
    (selected.yaml, in the format of the `methods` section of an experiment config), the
    q search figure, metrics.json and summary.md; with `log`, a line in results_dir/LOG.md.
    Returns the run folder and the selected methods.
    """
    say = progress or _quiet
    root, results_dir = Path(root), Path(results_dir)
    origin = provenance(root)  # before the search, which may take long: the code that runs
    experiment = Experiment.load(config, root)
    (set_name,) = experiment.check_sets([str(require(config, "set"))], final=False)
    track_set, record = experiment.load_set(set_name)
    objective = ValidationObjective(track_set, experiment.settings)

    kalman = require(config, "kalman")
    q_values = grid_values(require(kalman, "accel_std_mps2", "kalman"))
    say(f"Kalman filter: {len(q_values)} values of q on '{set_name}'")
    kalman_trials = search_kalman(objective, q_values)
    kalman_best = min(kalman_trials, key=lambda trial: trial.scores[OBJECTIVE])
    best_q = float(kalman_best.params["accel_std_mps2"])
    say(f"  best q {best_q:g} m/s^2: {kalman_best.scores[OBJECTIVE]:.1f} m")

    imm = require(config, "imm")
    grid_config = require(imm, "grid", "imm")
    max_sweeps = int(imm.get("max_sweeps", 20))
    bank_configs = require(imm, "banks", "imm")
    if not bank_configs:
        raise ConfigError("imm.banks needs at least one mode bank")
    banks: dict[str, BankResult] = {}
    for name, bank in bank_configs.items():
        n_rates = int(require(bank, "turn_rates", f"imm.banks.{name}"))
        say(f"{name}: coordinate search from {len(require(bank, 'starts', name))} starts")
        banks[name] = search_imm_bank(
            objective,
            n_rates,
            _imm_grid(grid_config, n_rates),
            require(bank, "starts", f"imm.banks.{name}"),
            max_sweeps,
            say,
        )
    imm_name = min(banks, key=lambda name: banks[name].best.scores[OBJECTIVE])

    selected: dict[str, Any] = {"KF, best q": kalman_spec(best_q)}
    for name, bank in banks.items():
        selected[name] = imm_spec(bank.best.params, bank.n_rates)

    run_dir = new_run_directory(results_dir / "runs", str(require(config, "name")), day)
    write_yaml(
        run_dir / "config.yaml",
        {
            "experiment": dict(config),
            "evaluation": dict(experiment.evaluation_config),
            "data": {"version": experiment.layout.version, "sets": {set_name: record}},
        },
    )
    write_yaml(run_dir / "selected.yaml", selected)
    phases = list(kalman_best.scores)
    write_csv(
        run_dir / "tables" / "kalman_search.csv",
        ["accel_std_mps2", *(f"rmse_{phase}_m" for phase in phases)],
        ([trial.params["accel_std_mps2"], *trial.scores.values()] for trial in kalman_trials),
    )
    # The bank with the most turn rates has every parameter, in the order of the grid.
    parameter_names = list(max(banks.values(), key=lambda bank: bank.n_rates).grid)
    write_csv(
        run_dir / "tables" / "imm_search.csv",
        ["bank", "start", "order", *parameter_names, *(f"rmse_{phase}_m" for phase in phases)],
        (
            [name, index + 1, order + 1, *(trial.params.get(key, "") for key in parameter_names),
             *trial.scores.values()]
            for name, bank in banks.items()
            for index, search in enumerate(bank.searches)
            for order, trial in enumerate(search.trials)
        ),
    )
    write_csv(
        run_dir / "tables" / "imm_neighbours.csv",
        ["bank", "parameter", "value", *(f"rmse_{phase}_m" for phase in phases)],
        (
            [name, parameter, value, *scores.values()]
            for name, bank in banks.items()
            for parameter, value, scores in neighbours(bank.best.params, bank.grid, bank.cache)
        ),
    )
    plot_q_search(
        q_values,
        {phase: [trial.scores[phase] for trial in kalman_trials] for phase in phases},
        best_q,
        run_dir / "figures" / "kalman_q_search.png",
        marked={"low q": 0.5, "high q": 6.0},
    )
    metrics = {
        "provenance": origin,
        "set": set_name,
        "objective": f"{OBJECTIVE} position RMSE",
        "evaluations": objective.calls,
        "kalman": {
            "best_accel_std_mps2": best_q,
            "best_rmse_m": kalman_best.scores,
            "best_on_grid_edge": _on_edge(best_q, q_values),
            "search": [{"accel_std_mps2": t.params["accel_std_mps2"], "rmse_m": t.scores}
                       for t in kalman_trials],
        },
        "imm": {
            "selected_bank": imm_name,
            "banks": {
                name: {
                    "turn_rates": bank.n_rates,
                    "grid": bank.grid,
                    "best_params": bank.best_params,
                    "best_rmse_m": bank.best.scores,
                    "starts": [
                        {"best_params": search.best.params, "best_rmse_m": search.best.scores,
                         "sweeps": search.sweeps, "new_settings": len(search.trials)}
                        for search in bank.searches
                    ],
                }
                for name, bank in banks.items()
            },
        },
        "selected": selected,
    }
    write_json(run_dir / "metrics.json", metrics)

    lines = [
        f"# Run {run_dir.name}",
        "",
        f"- Config: {config.get('description', require(config, 'name'))}",
        f"- Git commit: {commit_note(origin)}",
        f"- Set: {set_name}, {track_set.n_tracks} tracks; objective: {OBJECTIVE} position RMSE",
        f"- Settings evaluated: {objective.calls}",
        "",
        "## Kalman filter",
        "",
        f"Best acceleration std {best_q:g} m/s² "
        + ("(edge of the grid) " if _on_edge(best_q, q_values) else "")
        + "with RMSE (m): "
        + ", ".join(f"{phase} {value:.1f}" for phase, value in kalman_best.scores.items()),
        "",
        "## IMM",
        "",
    ]
    for name, bank in banks.items():
        lines += _imm_summary_rows(name, bank)
    lines.append(f"Selected: {imm_name}.")
    (run_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    if log:
        imm_parts = ", ".join(
            f"{name} {bank.best.scores[OBJECTIVE]:.0f}" for name, bank in banks.items()
        )
        append_log(
            results_dir / "LOG.md",
            day,
            f"[{run_dir.name}](runs/{run_dir.name}/summary.md)",
            str(config.get("description", require(config, "name"))),
            f"{set_name} overall RMSE (m): KF best q = {best_q:g} m/s² "
            f"{kalman_best.scores[OBJECTIVE]:.0f}; {imm_parts}",
        )
    return run_dir, selected
