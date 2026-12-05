"""Training a learned-gain filter from a training config, and recording the run.

scripts/train.py is a thin wrapper around `run_training`.
"""

import os
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import torch

from kalman_tracking.datasets import TrackSet
from kalman_tracking.datasets.manifest import sha256_of_file
from kalman_tracking.experiments.config import ConfigError, load_yaml, merge_specs, require
from kalman_tracking.experiments.data_pipeline import provenance, resolve
from kalman_tracking.experiments.evaluate import sampling_interval
from kalman_tracking.experiments.factory import (
    INITIALIZERS,
    MEASUREMENT_MODELS,
    build_learned_filter,
)
from kalman_tracking.experiments.pipeline import Experiment
from kalman_tracking.experiments.reporting import write_csv
from kalman_tracking.experiments.runs import (
    append_log,
    commit_note,
    new_run_directory,
    write_json,
    write_yaml,
)
from kalman_tracking.filters import Initializer
from kalman_tracking.learned import (
    EpochRecord,
    FilterData,
    LearnedGainFilter,
    LearningRateDecay,
    Stage,
    TrainingResult,
    TrainingSettings,
    filter_data,
    fit,
    parameter_count,
    save_checkpoint,
    validation_rmse,
)
from kalman_tracking.models import MeasurementModel
from kalman_tracking.visualization.training import plot_training_curve


def load_training_config(path: str | Path, root: str | Path) -> dict[str, Any]:
    """A training config from its file. With `base: <file>` it is the config of that file
    with this file's entries merged in (`merge_specs`); the RQ3 trainings, for instance,
    change only the training set of the main config (PLAN.md, Faz 5). The base is a whole
    config, without a base of its own. The result keeps `base`, so the run records it."""
    config = load_yaml(path)
    if "base" not in config:
        return config
    base = load_yaml(resolve(Path(root), str(config["base"])))
    if "base" in base:
        raise ConfigError(f"the base {config['base']} has a base itself")
    return merge_specs(base, config)


def training_stages(entries: Any, where: str = "training") -> tuple[Stage, ...]:
    """Training stages from a config list of {piece_steps, epochs, patience}; piece_steps
    and patience may be left out (whole tracks, no early stop)."""
    try:
        return tuple(
            Stage(
                piece_steps=None if entry.get("piece_steps") is None else int(entry["piece_steps"]),
                epochs=int(require(entry, "epochs", f"a stage of {where}")),
                patience=None if entry.get("patience") is None else int(entry["patience"]),
            )
            for entry in entries
        )
    except ValueError as error:
        raise ConfigError(f"{where}: {error}") from error


def training_settings(config: Mapping[str, Any]) -> TrainingSettings:
    """The `training` section of a training config, read and checked."""
    section = require(config, "training")
    values = {
        key: require(section, key, "training")
        for key in ("batch_size", "learning_rate", "grad_clip_norm", "validation_batch_size")
    }
    stages = training_stages(require(section, "stages", "training"))
    decay = section.get("lr_decay")
    try:
        return TrainingSettings(
            batch_size=int(values["batch_size"]),
            learning_rate=float(values["learning_rate"]),
            grad_clip_norm=float(values["grad_clip_norm"]),
            validation_batch_size=int(values["validation_batch_size"]),
            stages=stages,
            lr_decay=None
            if decay is None
            else LearningRateDecay(
                factor=float(require(decay, "factor", "training.lr_decay")),
                patience=int(require(decay, "patience", "training.lr_decay")),
                minimum=float(decay.get("minimum", 0.0)),
            ),
            min_improvement_m=float(section.get("min_improvement_m", 0.0)),
        )
    except ValueError as error:
        raise ConfigError(f"training: {error}") from error


def training_seeds(seed: int) -> tuple[int, int]:
    """Separate seeds for the initial weights and for the order of the training pieces, both
    drawn from the seed of the run (PLAN.md: seeds are fixed separately)."""
    weights, order = np.random.SeedSequence(seed).generate_state(2)
    return int(weights), int(order)


def use_deterministic_torch(threads: int | None = None) -> int:
    """Make every torch operation deterministic, so that one seed gives one training
    (PLAN.md, Faz 3, check 6), and fix the number of CPU threads: on the CPU the rounding,
    and so the training, depends on it. None keeps the current number. Returns the number
    of threads. It holds for the whole process; cuBLAS reads its workspace setting when
    CUDA starts."""
    if threads is not None:
        if int(threads) < 1:
            raise ConfigError(f"threads must be at least 1, got {threads}")
        torch.set_num_threads(int(threads))
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    torch.use_deterministic_algorithms(True)
    return torch.get_num_threads()


@dataclass(frozen=True)
class TrainingData:
    """The sets of a training config, read and checked, and how the filters start on them.

    Attributes:
        train: the training set, its first `train_tracks` tracks only.
        validation: the validation set.
        records: file, SHA-256 and number of tracks of both sets, for config.yaml.
        dt_s: their sampling interval.
        measurement: the filters' measurement model (configs/evaluation.yaml).
        initializer: the filters' start (configs/evaluation.yaml).
        burn_in_s: steps up to this time are not scored.
    """

    train: TrackSet
    validation: TrackSet
    records: dict[str, Any]
    dt_s: float
    measurement: MeasurementModel
    initializer: Initializer
    burn_in_s: float

    def scored(self, measurements: np.ndarray, states: np.ndarray) -> FilterData:
        """Whole tracks to score after the burn-in, e.g. the validation tracks."""
        return filter_data(
            measurements,
            states,
            self.initializer,
            scored=self.validation.times > self.burn_in_s,
        )

    def pieces(
        self, measurements: np.ndarray, states: np.ndarray
    ) -> Callable[[int | None], FilterData]:
        """The training pieces of every stage: tracks cut into pieces of a number of steps,
        or whole tracks for None."""

        def cut(steps: int | None) -> FilterData:
            return filter_data(measurements, states, self.initializer, steps)

        return cut


def load_training_data(experiment: Experiment, config: Mapping[str, Any]) -> TrainingData:
    """Read the training and validation sets of a training config; no other set is read."""
    train_name = str(require(config, "train_set"))
    validation_name = str(require(config, "validation_set"))
    experiment.check_sets([train_name, validation_name], final=False)
    train_set, train_record = experiment.load_set(train_name)
    if config.get("train_tracks") is not None:
        train_set = train_set.head(int(config["train_tracks"]))
    validation_set, validation_record = experiment.load_set(validation_name)
    dt_s = sampling_interval(train_set)
    if sampling_interval(validation_set) != dt_s:
        raise ConfigError("the training and validation sets have different sampling intervals")
    settings = experiment.settings
    measurement = MEASUREMENT_MODELS.build(settings.filter_measurement_model)
    return TrainingData(
        train=train_set,
        validation=validation_set,
        records={
            train_name: {**train_record, "tracks": train_set.n_tracks},
            validation_name: {**validation_record, "tracks": validation_set.n_tracks},
        },
        dt_s=dt_s,
        measurement=measurement,
        initializer=INITIALIZERS.build(settings.initialization, measurement=measurement, dt_s=dt_s),
        burn_in_s=settings.burn_in_s,
    )


@dataclass(frozen=True)
class GeneralizationGap:
    """RMSE after the burn-in on the training tracks and on the validation tracks, before
    training (the Kalman filter with the fixed gain K0) and with the kept weights
    (docs/olcutler.md, "Ezberleme").

    The gap is the validation RMSE minus the training RMSE. Before training it only shows
    how much the two sets differ; how much it grows during training is what the network
    learned that holds on its training tracks only: memorization.
    """

    train_before_m: float
    train_after_m: float
    validation_before_m: float
    validation_after_m: float

    @property
    def before_m(self) -> float:
        return self.validation_before_m - self.train_before_m

    @property
    def after_m(self) -> float:
        return self.validation_after_m - self.train_after_m

    @property
    def memorization_m(self) -> float:
        return self.after_m - self.before_m

    def as_dict(self) -> dict[str, Any]:
        return {
            "rmse_after_burn_in_m": {
                "train": {"before": self.train_before_m, "after": self.train_after_m},
                "validation": {
                    "before": self.validation_before_m,
                    "after": self.validation_after_m,
                },
            },
            "gap_m": {"before": self.before_m, "after": self.after_m},
            "memorization_m": self.memorization_m,
        }


def tracks_rmse(
    model: LearnedGainFilter, tracks: FilterData, device: str, batch_size: int
) -> float:
    """Pooled RMSE of the model over the scored steps of whole tracks, as in the validation."""
    model.to(device)
    return validation_rmse(model, tracks.to(device, model.base_gain.dtype), batch_size)


def _history_table(history: tuple[EpochRecord, ...]) -> tuple[list[str], list[list[Any]]]:
    header = list(EpochRecord.__dataclass_fields__)
    return header, [[getattr(record, name) for name in header] for record in history]


def _summary(title: str, rows: Mapping[str, str]) -> str:
    lines = [f"# {title}", "", "| | |", "|---|---|"]
    lines += [f"| {key} | {value} |" for key, value in rows.items()]
    lines += ["", "![Learning curve](figures/training_curve.png)", ""]
    return "\n".join(lines)


def run_training(
    config: Mapping[str, Any],
    root: str | Path,
    results_dir: str | Path,
    checkpoints_dir: str | Path,
    day: date,
    seed: int,
    device: str | None = None,
    log: bool = True,
    progress: Callable[[EpochRecord], None] | None = None,
) -> tuple[Path, TrainingResult]:
    """Train the learned filter of a training config with one seed and record the run.

    Writes results_dir/runs/<day>_<name>_seed<seed>/ (config, metrics with the git commit,
    the history and the memorization, history.csv, the learning curve, summary.md) and the
    trained model with its config to checkpoints_dir/<the same folder name>/ (model.pt,
    config.yaml); with `log`, adds a line to results_dir/LOG.md. `device` overrides the
    device of the config.
    """
    root = Path(root)
    results_dir = Path(results_dir)
    origin = provenance(root)  # before the training: the code that runs
    experiment = Experiment.load(config, root)
    model_spec = require(config, "model")
    training = training_settings(config)
    device = str(device or config.get("device", "cpu"))
    data = load_training_data(experiment, config)
    validation = data.scored(data.validation.measurements, data.validation.states)
    pieces = data.pieces(data.train.measurements, data.train.states)

    threads = use_deterministic_torch(config.get("threads"))
    weights_seed, order_seed = training_seeds(seed)
    torch.manual_seed(weights_seed)
    model = build_learned_filter(model_spec, data.dt_s, data.measurement)
    # The training tracks are scored like the validation tracks, before and after training,
    # to measure memorization; scoring changes nothing in the training itself.
    train_tracks = data.scored(data.train.measurements, data.train.states)
    batch_size = training.validation_batch_size
    train_before = tracks_rmse(model, train_tracks, device, batch_size)
    result = fit(
        model, pieces, validation, training, np.random.default_rng(order_seed), device, progress
    )
    gap = GeneralizationGap(
        train_before_m=train_before,
        train_after_m=tracks_rmse(model, train_tracks, device, batch_size),
        validation_before_m=result.initial_validation_rmse_m,
        validation_after_m=result.best_validation_rmse_m,
    )

    run_dir = new_run_directory(results_dir / "runs", f"{experiment.name}_seed{seed}", day)
    checkpoint = Path(checkpoints_dir) / run_dir.name / "model.pt"
    if checkpoint.exists():
        raise FileExistsError(f"{checkpoint} already exists; it is not overwritten")
    save_checkpoint(
        checkpoint,
        model,
        model_spec,
        {
            "seed": seed,
            "run": run_dir.name,
            "git_commit": origin["git_commit"],
            "best_epoch": result.best_epoch,
            "best_validation_rmse_m": result.best_validation_rmse_m,
        },
    )
    show = experiment.layout.show
    recorded = {
        "training": dict(config),
        "evaluation": dict(experiment.evaluation_config),
        "data": {"version": experiment.layout.version, "sets": data.records},
        "seed": seed,
        "seeds": {"weights": weights_seed, "order": order_seed},
        "device": device,
        "threads": threads,
    }
    write_yaml(run_dir / "config.yaml", recorded)
    write_yaml(checkpoint.parent / "config.yaml", recorded)
    seconds = sum(record.seconds for record in result.history)
    parameters = parameter_count(model)
    write_json(
        run_dir / "metrics.json",
        {
            "provenance": {**origin, "torch_version": torch.__version__},
            "device": device,
            "threads": threads,
            "parameters": parameters,
            "base_gain": model.base_gain.cpu().numpy(),
            "initial_validation_rmse_m": result.initial_validation_rmse_m,
            "best_epoch": result.best_epoch,
            "best_validation_rmse_m": result.best_validation_rmse_m,
            "generalization": gap.as_dict(),
            "epochs": len(result.history),
            "training_seconds": seconds,
            "checkpoint": {"file": show(checkpoint), "sha256": sha256_of_file(checkpoint)},
            "history": [asdict(record) for record in result.history],
        },
    )
    write_csv(run_dir / "tables" / "history.csv", *_history_table(result.history))
    description = str(config.get("description", experiment.name))
    plot_training_curve(
        result, run_dir / "figures" / "training_curve.png", f"{description}, seed {seed}"
    )
    found = (
        f"{result.best_validation_rmse_m:.1f} m at epoch {result.best_epoch} "
        f"of {len(result.history)}"
    )
    train_name, validation_name = data.records
    rows = {
        "Config": description,
        "Seed": f"{seed} (weights {weights_seed}, order {order_seed})",
        "Device": f"{device}, {threads} CPU threads (torch {torch.__version__})",
        "Data": f"{train_name}: {data.train.n_tracks} tracks; "
        f"{validation_name}: {data.validation.n_tracks} tracks",
        "Parameters": f"{parameters:,}",
        "Validation RMSE before training (K0)": f"{result.initial_validation_rmse_m:.1f} m",
        "Best validation RMSE": found,
        "Training tracks, RMSE after the burn-in": f"{gap.train_before_m:.1f} m before training "
        f"(K0), {gap.train_after_m:.1f} m with the kept weights",
        "Memorization": f"{gap.memorization_m:.1f} m: validation minus training RMSE "
        f"{gap.after_m:+.1f} m with the kept weights, {gap.before_m:+.1f} m before training",
        "Learning rate": f"{result.history[0].learning_rate:.2g} at the start, "
        f"{result.history[-1].learning_rate:.2g} in the last epoch",
        "Training time": f"{seconds / 60:.1f} min",
        "Checkpoint": show(checkpoint),
        "Git commit": commit_note(origin),
        "Created": str(origin["created_at"]),
    }
    (run_dir / "summary.md").write_text(
        _summary(f"Training run {run_dir.name}", rows), encoding="utf-8", newline="\n"
    )
    if log:
        append_log(
            results_dir / "LOG.md",
            day,
            f"[{run_dir.name}](runs/{run_dir.name}/summary.md)",
            f"{description}, seed {seed}",
            f"validation RMSE after the burn-in (m): {result.initial_validation_rmse_m:.0f} "
            f"before training (K0), {found}; training tracks {gap.train_after_m:.1f} m, "
            f"memorization {gap.memorization_m:.1f} m; {parameters:,} parameters; "
            f"{seconds / 60:.0f} min on {device}",
        )
    return run_dir, result
