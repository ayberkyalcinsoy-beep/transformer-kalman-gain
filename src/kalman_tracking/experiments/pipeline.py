"""Running an experiment config end to end: load the sets, score the methods, record the run.

scripts/evaluate.py is a thin wrapper around `run_evaluation`.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from kalman_tracking.datasets import TrackSet, load_track_set
from kalman_tracking.datasets.manifest import read_manifest, sha256_of_file
from kalman_tracking.experiments.config import ConfigError, load_yaml, require
from kalman_tracking.experiments.data_need import (
    DataNeedPlan,
    data_need_markdown,
    data_need_rows,
    fewest_tracks,
    memorization_panel,
    rmse_panels,
    training_records,
)
from kalman_tracking.experiments.data_pipeline import DataLayout, provenance, resolve
from kalman_tracking.experiments.evaluate import (
    OVERALL,
    EvaluationSettings,
    SetResult,
    check_groups,
    sampling_interval,
    score_fixed_scenario,
    score_gap_closed,
    score_groups,
    score_random_set,
    score_verdicts,
    verdict_pairs,
)
from kalman_tracking.experiments.factory import build_trackers
from kalman_tracking.experiments.reporting import (
    result_dict,
    summary_markdown,
    write_csv,
    write_set_tables,
)
from kalman_tracking.experiments.views import (
    FigurePlan,
    figure_view,
    series_names,
    spread_of,
    turn_rate_spreads,
)
from kalman_tracking.experiments.runs import (
    append_log,
    commit_note,
    new_run_directory,
    write_json,
    write_yaml,
)
from kalman_tracking.visualization.evaluation import (
    method_colors,
    plot_aligned_curves,
    plot_condition,
    plot_data_need,
    plot_step_rmse,
    plot_turn_rate,
)
from kalman_tracking.visualization.style import CATEGORICAL


@dataclass(frozen=True)
class Experiment:
    """An experiment config with the configs it points to, read and checked.

    Attributes:
        config: the experiment config itself.
        evaluation_config: the scoring settings it names (configs/evaluation.yaml).
        datasets_config: the datasets config it names (configs/datasets.yaml).
        settings: `evaluation_config`, checked.
        layout: where the sets of `datasets_config` are stored.
    """

    config: Mapping[str, Any]
    evaluation_config: Mapping[str, Any]
    datasets_config: Mapping[str, Any]
    settings: EvaluationSettings
    layout: DataLayout

    @classmethod
    def load(cls, config: Mapping[str, Any], root: str | Path) -> "Experiment":
        root = Path(root)
        evaluation_config = load_yaml(resolve(root, require(config, "evaluation")))
        datasets_config = load_yaml(resolve(root, require(config, "datasets")))
        return cls(
            config=config,
            evaluation_config=evaluation_config,
            datasets_config=datasets_config,
            settings=EvaluationSettings.from_config(evaluation_config),
            layout=DataLayout.from_config(datasets_config, root),
        )

    @property
    def name(self) -> str:
        return str(require(self.config, "name"))

    def check_sets(self, names: Sequence[str], final: bool) -> list[str]:
        """The sets to score; locked test sets only when `final` is set (Phase 5)."""
        known = list(require(self.datasets_config, "sets"))
        unknown = [name for name in names if name not in known]
        if unknown:
            raise ConfigError(f"unknown set(s): {', '.join(unknown)}; known: {', '.join(known)}")
        locked = [name for name in names if name in self.settings.locked_sets]
        if locked and not final:
            raise ConfigError(
                f"set(s) {', '.join(locked)} are test sets that only Phase 5 may score "
                "(PLAN.md, test set discipline); pass --final to score them"
            )
        return list(dict.fromkeys(names))

    def load_set(self, name: str) -> tuple[TrackSet, dict[str, Any]]:
        """Load a set after checking its file against the data manifest."""
        path = self.layout.file_of(name)
        if not path.exists():
            raise FileNotFoundError(
                f"{self.layout.show(path)} is missing; run scripts/generate_data.py first"
            )
        recorded = read_manifest(self.layout.manifest).get("sets", {})
        expected = recorded.get(self.layout.key_of(name), {}).get("sha256")
        found = sha256_of_file(path)
        if found != expected:
            raise ValueError(
                f"{self.layout.show(path)} does not match the data manifest; regenerate it"
            )
        record = {"file": self.layout.show(path), "sha256": found}
        return load_track_set(path), record


def resolve_checkpoints(
    methods: Mapping[str, Any], root: str | Path
) -> tuple[dict[str, Any], dict[str, str]]:
    """The methods with their checkpoint files as absolute paths, and the SHA-256 of every
    checkpoint file, by its path in the config. Methods without a checkpoint are unchanged."""
    resolved: dict[str, Any] = {}
    digests: dict[str, str] = {}
    for name, spec in methods.items():
        if isinstance(spec, Mapping) and "checkpoint" in spec:
            path = resolve(Path(root), spec["checkpoint"])
            if not path.exists():
                raise FileNotFoundError(f"method '{name}': {path} is missing; train it first")
            digests[str(spec["checkpoint"])] = sha256_of_file(path)
            spec = {**spec, "checkpoint": str(path)}
        resolved[name] = spec
    return resolved, digests


def _log_result(results: Sequence[SetResult]) -> str:
    """One line for the results log: overall RMSE of every method on every set."""
    parts = []
    for result in results:
        values = ", ".join(
            f"{name} {scores.rmse[OVERALL].value:.0f}" for name, scores in result.scores.items()
        )
        parts.append(f"{result.name} overall RMSE (m): {values}")
    return "; ".join(parts)


def plot_across_sets(
    results: Sequence[SetResult],
    groups: Mapping[str, Sequence[str]],
    plan: FigurePlan,
    colors: Mapping[str, str],
    directory: Path,
) -> list[Path]:
    """The figures that put several sets side by side (RQ2): the turn RMSE by turn rate and
    the RMSE against a condition of the sets. The `hidden` methods are left out."""
    by_name = {result.name: result for result in results}
    shown = [name for name in colors if name not in plan.hidden]
    written = []
    if plan.turn_rate_sets:
        by_set = {
            name: {series: turn_rate_spreads(by_name[name], series, groups) for series in shown}
            for name in plan.turn_rate_sets
        }
        # The first set is the training distribution: the rates beyond its bins are unseen.
        first = by_name[plan.turn_rate_sets[0]].details.get("turn_rate_bins_steps", {})
        edges = [float(label.split("-")[1]) for label, steps in first.items() if steps > 0]
        unseen = max(edges) if edges and len(plan.turn_rate_sets) > 1 else None
        written.append(plot_turn_rate(by_set, directory / "turn_rate_rmse.png", colors, unseen))
    for number, (label, values) in enumerate(plan.conditions.items(), start=1):
        panels = {
            title: {series: {name: spread_of(by_name[name], series, phase) for name in values}
                    for series in shown}
            for title, phase in (("Overall", OVERALL), ("In the turns", "turn"))
        }
        written.append(plot_condition(values, panels, label,
                                      directory / f"condition_{number}_rmse.png", colors))
    return written


def report_data_need(
    results: Sequence[SetResult],
    plan: DataNeedPlan,
    groups: Mapping[str, Sequence[str]],
    records: Mapping[str, Mapping[str, float]],
    run_dir: Path,
) -> tuple[dict[str, Any], str]:
    """The RQ3 part of a run: its table, its figures, and its entry in metrics.json and in
    the summary."""
    rows = data_need_rows(results, plan, groups, records)
    answer = fewest_tracks(rows, plan.answer_set)
    write_csv(
        run_dir / "tables" / "rq3.csv",
        ["method", "tracks", "set", "measure", "mean", "min", "max", "verdict"],
        (
            [row["method"], row["tracks"], row["set"], measure, *values, verdict]
            for row in rows
            for measure, values, verdict in (
                *((f"rmse_m.{phase}", row["rmse_m"][phase], row["verdict"][phase])
                  for phase in row["rmse_m"]),
                *((key, row[key], "") for key in ("memorization_m", "best_epoch",
                                                   "training_minutes")),
            )
        ),
    )
    colors = method_colors([*plan.methods, *plan.references])
    panels, lines = rmse_panels(rows, results, plan.references)
    plot_data_need(panels, run_dir / "figures" / "rq3_rmse.png", colors, lines)
    first = [row for row in rows if row["set"] == results[0].name]
    plot_data_need({"Memorization": memorization_panel(first)},
                   run_dir / "figures" / "rq3_memorization.png", colors,
                   ylabel="Memorization (m)")
    content = {"against": plan.against, "answer_set": plan.answer_set, "rows": rows,
               "fewest_tracks": answer}
    return content, data_need_markdown(rows, plan, answer)


def figure_series(
    methods: Sequence[str],
    groups: Mapping[str, Sequence[str]],
    plan: FigurePlan,
    names: Sequence[str],
    settings: EvaluationSettings,
) -> list[str]:
    """The lines that need a colour in the figures of a run (`series_names`), none when the
    run draws no method figures. The hidden methods are drawn only for the fixed scenario;
    a run without it that has more lines than a figure has colours gives them none (Phase 6:
    the synthetic-only and the adapted methods side by side). Otherwise every line keeps its
    colour, as in the runs before."""
    if not plan.methods:
        return []
    series = series_names(list(methods), groups)
    if len(series) > len(CATEGORICAL) and settings.fixed_scenario_set not in names:
        series = [name for name in series if name not in plan.hidden]
    return series


def run_evaluation(
    config: Mapping[str, Any],
    root: str | Path,
    results_dir: str | Path,
    day: date,
    final: bool = False,
    log: bool = True,
) -> tuple[Path, list[SetResult]]:
    """Score the methods of an experiment config on its sets and record the run.

    Writes results_dir/runs/<day>_<name>/ with config.yaml, metrics.json, summary.md, the CSV
    tables and the figures; with `log`, adds a line to results_dir/LOG.md.
    """
    root = Path(root)
    results_dir = Path(results_dir)
    origin = provenance(root)  # before the scoring: the code that runs
    experiment = Experiment.load(config, root)
    settings = experiment.settings
    methods, checkpoints = resolve_checkpoints(require(config, "methods"), root)
    verdicts = config.get("verdicts") or {}
    pairs = [tuple(pair) for pair in config.get("comparisons") or []]
    pairs += [pair for pair in verdict_pairs(verdicts) if pair not in pairs]
    groups = config.get("groups") or {}
    check_groups(groups, list(methods))
    gap = config.get("gap_closed")
    if gap is not None:
        gap = tuple(str(require(gap, key, "gap_closed")) for key in ("baseline", "bound"))
        unknown = [name for name in gap if name not in methods]
        if unknown:
            raise ConfigError(f"gap_closed names unknown method(s): {', '.join(unknown)}")
    names = experiment.check_sets(require(config, "sets"), final)
    plan = FigurePlan.from_config(config.get("figures"), list(methods), names, groups)
    colors = method_colors(figure_series(list(methods), groups, plan, names, settings))
    data_need = None
    if config.get("rq3") is not None:
        data_need = DataNeedPlan.from_config(config["rq3"], list(methods), groups, names)
        added = data_need.verdicts(groups)
        clash = [name for name in added if name in verdicts]
        if clash:
            raise ConfigError(f"rq3 adds verdict(s) the config already has: {', '.join(clash)}")
        verdicts = {**verdicts, **added}
        pairs += [pair for pair in verdict_pairs(added) if pair not in pairs]
        records = training_records(data_need, groups, methods, results_dir / "runs")

    results, data = [], {}
    for name in names:
        track_set, data[name] = experiment.load_set(name)
        dt_s = sampling_interval(track_set)
        trackers = build_trackers(
            methods, settings.filter_measurement_model, settings.initialization, dt_s, track_set
        )
        if name == settings.fixed_scenario_set:
            reference = build_trackers(
                {"reference": settings.reference},
                settings.filter_measurement_model,
                settings.initialization,
                dt_s,
            )["reference"]
            results.append(score_fixed_scenario(track_set, trackers, reference, settings, pairs))
        else:
            results.append(score_random_set(track_set, trackers, settings, pairs))
        score_groups(results[-1], groups)
        score_verdicts(results[-1], verdicts)
        if gap is not None:
            score_gap_closed(results[-1], *gap)

    run_dir = new_run_directory(results_dir / "runs", experiment.name, day)
    inputs: dict[str, Any] = {"version": experiment.layout.version, "sets": data}
    if checkpoints:
        inputs["checkpoints"] = checkpoints
    write_yaml(
        run_dir / "config.yaml",
        {
            "experiment": dict(config),
            "evaluation": dict(experiment.evaluation_config),
            "data": inputs,
        },
    )
    metrics: dict[str, Any] = {
        "provenance": origin,
        "sets": {result.name: result_dict(result) for result in results},
    }
    extra = ""
    if data_need is not None:
        metrics["rq3"], extra = report_data_need(results, data_need, groups, records, run_dir)
    write_json(run_dir / "metrics.json", metrics)
    for result in results:
        write_set_tables(result, run_dir / "tables")
        if not plan.methods:
            continue
        shown, bands = figure_view(result, groups, plan.hidden)
        if shown.step_rmse:
            plot_step_rmse(shown, run_dir / "figures" / f"{result.name}_step_rmse.png", colors,
                           bands)
        if shown.aligned:
            plot_aligned_curves(
                shown, run_dir / "figures" / f"{result.name}_aligned_rmse.png", colors, bands
            )
    if plan.methods:
        plot_across_sets(results, groups, plan, colors, run_dir / "figures")
    notes = {
        "Config": str(config.get("description", experiment.name)),
        "Git commit": commit_note(origin),
        "Created": str(origin["created_at"]),
    }
    (run_dir / "summary.md").write_text(
        summary_markdown(f"Run {run_dir.name}", results, notes) + extra, encoding="utf-8",
        newline="\n",
    )
    if log:
        append_log(
            results_dir / "LOG.md",
            day,
            f"[{run_dir.name}](runs/{run_dir.name}/summary.md)",
            str(config.get("description", experiment.name)),
            _log_result(results),
        )
    return run_dir, results
