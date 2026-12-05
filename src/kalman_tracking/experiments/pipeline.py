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
from kalman_tracking.experiments.data_pipeline import DataLayout, provenance, resolve
from kalman_tracking.experiments.evaluate import (
    OVERALL,
    EvaluationSettings,
    SetResult,
    check_groups,
    sampling_interval,
    score_fixed_scenario,
    score_groups,
    score_random_set,
)
from kalman_tracking.experiments.factory import build_trackers
from kalman_tracking.experiments.reporting import result_dict, summary_markdown, write_set_tables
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
    plot_step_rmse,
)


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
    pairs = config.get("comparisons") or []
    groups = config.get("groups") or {}
    check_groups(groups, list(methods))
    names = experiment.check_sets(require(config, "sets"), final)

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
    write_json(
        run_dir / "metrics.json",
        {"provenance": origin, "sets": {result.name: result_dict(result) for result in results}},
    )
    colors = method_colors(list(methods))
    for result in results:
        write_set_tables(result, run_dir / "tables")
        if result.step_rmse:
            plot_step_rmse(result, run_dir / "figures" / f"{result.name}_step_rmse.png", colors)
        if result.aligned:
            plot_aligned_curves(
                result, run_dir / "figures" / f"{result.name}_aligned_rmse.png", colors
            )
    notes = {
        "Config": str(config.get("description", experiment.name)),
        "Git commit": commit_note(origin),
        "Created": str(origin["created_at"]),
    }
    (run_dir / "summary.md").write_text(
        summary_markdown(f"Run {run_dir.name}", results, notes), encoding="utf-8", newline="\n"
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
