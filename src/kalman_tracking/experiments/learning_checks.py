"""The learning checks of Phase 3 on the real data (PLAN.md, Faz 3, "Önce küçük kontroller").

1. With dK = 0, the learned filter is the Kalman filter with the fixed gain K0.
2. The network can memorize a few training tracks: the training code works.
3. Trained on tracks without turns, it approaches the low-q Kalman filter.
6. One seed gives one training, on the device and with the threads that train.

Checks 4 (the gradients reach the whole chain) and 5 (a batch gives the estimates of the
tracks one by one) are unit tests in tests/test_learned_filter.py. Only the training and
validation sets are read. scripts/check_learning.py is a thin wrapper around
`run_learning_checks`.
"""

from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, replace
from datetime import date
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np
import torch

from kalman_tracking.datasets import TrackSet
from kalman_tracking.evaluation.metrics import rmse, squared_position_error, stepwise_rmse
from kalman_tracking.experiments.config import load_yaml, merge_specs, require
from kalman_tracking.experiments.data_pipeline import provenance, resolve
from kalman_tracking.experiments.factory import build_learned_filter, build_trackers
from kalman_tracking.experiments.pipeline import Experiment
from kalman_tracking.experiments.reporting import write_csv
from kalman_tracking.experiments.runs import (
    append_log,
    commit_note,
    new_run_directory,
    write_json,
    write_yaml,
)
from kalman_tracking.experiments.training import (
    TrainingData,
    load_training_data,
    training_seeds,
    training_settings,
    training_stages,
    use_deterministic_torch,
)
from kalman_tracking.filters import Tracker
from kalman_tracking.learned import (
    EpochRecord,
    LearnedGainEstimator,
    LearnedGainFilter,
    Stage,
    TrainingResult,
    TrainingSettings,
    fit,
)
from kalman_tracking.state import POSITION
from kalman_tracking.types import FloatArray
from kalman_tracking.visualization.training import plot_step_curves, plot_training_curve

FIXED_GAIN = "KF, fixed gain K0"
LOW_Q = "KF, low q"
NETWORK_NAMES = {"gru": "GRU", "transformer": "Transformer"}  # by the type in the model config


def no_turns_name(model_spec: Mapping[str, Any]) -> str:
    """The name of the filter that check 3 trains without turns, after its network: "GRU,
    trained without turns" as in the records of Phase 3."""
    kind = str(require(require(model_spec, "network", "the model config"), "type", "model.network"))
    return f"{NETWORK_NAMES.get(kind, kind)}, trained without turns"


class Tracks(NamedTuple):
    """Measurements (n, steps, m) and true states (n, steps, d) of some tracks."""

    measurements: FloatArray
    states: FloatArray


@dataclass(frozen=True)
class CheckOutcome:
    """The answer to one check: whether it passed, one line for the summary, the numbers."""

    number: int
    question: str
    passed: bool
    finding: str
    details: dict[str, Any]


@dataclass(frozen=True)
class Setup:
    """What the checks share: the model config, the data and how to train.

    `progress` is called after every epoch with the name of the training and its record.
    """

    model_spec: Mapping[str, Any]
    training: TrainingSettings
    data: TrainingData
    measurement_spec: Mapping[str, Any]
    initialization: Mapping[str, Any]
    seed: int
    device: str
    progress: Callable[[str, EpochRecord], None] | None = None

    @property
    def scored_steps(self) -> np.ndarray:
        return self.data.validation.times > self.data.burn_in_s

    def new_model(self, seed: int) -> LearnedGainFilter:
        """The untrained filter, with the initial weights of `seed`."""
        torch.manual_seed(training_seeds(seed)[0])
        return build_learned_filter(self.model_spec, self.data.dt_s, self.data.measurement)

    def train(
        self,
        name: str,
        train: Tracks,
        validation: Tracks,
        settings: TrainingSettings,
        seed: int,
    ) -> tuple[LearnedGainFilter, TrainingResult]:
        """Train a new model as scripts/train.py does, on the given tracks."""
        model = self.new_model(seed)
        report = None
        if self.progress is not None:
            progress = self.progress

            def report(record: EpochRecord) -> None:
                progress(name, record)

        result = fit(
            model,
            self.data.pieces(*train),
            self.data.scored(*validation),
            settings,
            np.random.default_rng(training_seeds(seed)[1]),
            self.device,
            report,
        )
        return model, result

    def trackers(self, methods: Mapping[str, Any]) -> dict[str, Tracker]:
        """Classical filters, started like every method of the experiments."""
        return build_trackers(
            methods, self.measurement_spec, self.initialization, self.data.dt_s
        )

    def learned_tracker(self, model: LearnedGainFilter) -> Tracker:
        return Tracker(LearnedGainEstimator(model), self.data.initializer)

    def fixed_gain_spec(self) -> dict[str, Any]:
        return {"type": "fixed_gain_kalman", "motion": dict(require(self.model_spec, "base"))}


def without_turns(track_set: TrackSet) -> Tracks:
    """The tracks of a set that fly no turn."""
    keep = np.all(track_set.turn_rates_dps == 0.0, axis=1)
    if not keep.any():
        raise ValueError(f"set '{track_set.name}' has no track without turns")
    return Tracks(track_set.measurements[keep], track_set.states[keep])


def check_fixed_gain(setup: Setup, validation: Tracks, tolerance_m: float) -> CheckOutcome:
    """Check 1: the untrained filter (the last layer starts at zero, so dK = 0) against the
    Kalman filter with the fixed gain K0, on the validation tracks."""
    learned = setup.learned_tracker(setup.new_model(setup.seed)).track(validation.measurements)
    fixed = setup.trackers({FIXED_GAIN: setup.fixed_gain_spec()})[FIXED_GAIN]
    fixed_estimates = fixed.track(validation.measurements)
    largest = float(np.max(np.abs(learned[..., POSITION] - fixed_estimates[..., POSITION])))
    errors = {
        name: rmse(squared_position_error(estimates, validation.states), setup.scored_steps)
        for name, estimates in (("untrained", learned), (FIXED_GAIN, fixed_estimates))
    }
    n_tracks = len(validation.measurements)
    return CheckOutcome(
        number=1,
        question="With dK = 0, is the learned filter the Kalman filter with the fixed gain K0?",
        passed=largest <= tolerance_m,
        finding=f"largest position difference {largest:.3g} m on {n_tracks} validation tracks "
        f"(allowed: {tolerance_m:g} m); RMSE after the burn-in {errors['untrained']:.2f} m "
        f"and {errors[FIXED_GAIN]:.2f} m",
        details={
            "tracks": n_tracks,
            "largest_position_difference_m": largest,
            "tolerance_m": tolerance_m,
            "rmse_after_burn_in_m": errors,
        },
    )


def check_memorize(
    setup: Setup, tracks: Tracks, epochs: int, pass_ratio: float
) -> tuple[CheckOutcome, TrainingResult]:
    """Check 2: train on a few tracks and score on the same tracks. Passing needs an RMSE no
    causal filter reaches on new tracks, so only memorizing them passes.

    The learning rate stays constant. The decay of the training config waits for the
    validation RMSE to stall; here the validation tracks are the training tracks, so every
    swing of the full-batch steps would lower the rate, and the check would measure that
    schedule instead of whether the network can learn the tracks."""
    n_tracks = len(tracks.measurements)
    settings = replace(
        setup.training,
        batch_size=n_tracks,
        validation_batch_size=n_tracks,
        stages=(Stage(piece_steps=None, epochs=epochs),),
        lr_decay=None,
    )
    _, result = setup.train("check 2", tracks, tracks, settings, setup.seed)
    ratio = result.best_validation_rmse_m / result.initial_validation_rmse_m
    return CheckOutcome(
        number=2,
        question=f"Can the network memorize {n_tracks} training tracks?",
        passed=ratio <= pass_ratio,
        finding=f"RMSE on those tracks after the burn-in: {result.initial_validation_rmse_m:.1f} m "
        f"before training, {result.best_validation_rmse_m:.1f} m at epoch {result.best_epoch} "
        f"of {len(result.history)} ({ratio:.0%} of the start; needed: {pass_ratio:.0%} or less)",
        details={
            "tracks": n_tracks,
            "epochs": len(result.history),
            "initial_rmse_m": result.initial_validation_rmse_m,
            "best_rmse_m": result.best_validation_rmse_m,
            "best_epoch": result.best_epoch,
            "ratio": ratio,
            "pass_ratio": pass_ratio,
        },
    ), result


def check_straight(
    setup: Setup,
    train: Tracks,
    validation: Tracks,
    stages: tuple[Stage, ...],
    low_q_spec: Mapping[str, Any],
    pass_share: float,
) -> tuple[CheckOutcome, TrainingResult, dict[str, FloatArray]]:
    """Check 3: train and validate on tracks without turns, then compare with the low-q
    Kalman filter and the fixed-gain filter on the validation tracks. Passing needs the
    trained filter to close `pass_share` of the gap between those two. Also returns the
    RMSE at every step of the three filters."""
    model, result = setup.train(
        "check 3", train, validation, replace(setup.training, stages=stages), setup.seed
    )
    trackers = setup.trackers({LOW_Q: low_q_spec, FIXED_GAIN: setup.fixed_gain_spec()})
    learned = no_turns_name(setup.model_spec)
    trackers[learned] = setup.learned_tracker(model)
    squared = {
        name: squared_position_error(tracker.track(validation.measurements), validation.states)
        for name, tracker in trackers.items()
    }
    errors = {name: rmse(values, setup.scored_steps) for name, values in squared.items()}
    share = (errors[FIXED_GAIN] - errors[learned]) / (errors[FIXED_GAIN] - errors[LOW_Q])
    n_tracks = (len(train.measurements), len(validation.measurements))
    outcome = CheckOutcome(
        number=3,
        question="Trained on tracks without turns, does it approach the low-q Kalman filter?",
        passed=share >= pass_share,
        finding=f"RMSE after the burn-in on {n_tracks[1]} validation tracks without turns: "
        f"{errors[learned]:.1f} m, against {errors[LOW_Q]:.1f} m ({LOW_Q}) and "
        f"{errors[FIXED_GAIN]:.1f} m ({FIXED_GAIN}); it closes {share:.0%} of the gap "
        f"(needed: {pass_share:.0%})",
        details={
            "train_tracks": n_tracks[0],
            "validation_tracks": n_tracks[1],
            "rmse_after_burn_in_m": errors,
            "gap_closed": share,
            "pass_share": pass_share,
            "best_epoch": result.best_epoch,
            "epochs": len(result.history),
        },
    )
    order = (learned, LOW_Q, FIXED_GAIN)
    return outcome, result, {name: stepwise_rmse(squared[name]) for name in order}


def _curve(result: TrainingResult) -> list[tuple[float, float]]:
    return [(record.train_rmse_m, record.validation_rmse_m) for record in result.history]


def check_repeatable(setup: Setup, train: Tracks, validation: Tracks) -> CheckOutcome:
    """Check 6: two short trainings with one seed and a third with the next seed. One epoch of
    the first stage and one of whole tracks."""
    first = setup.training.stages[0].piece_steps
    settings = replace(setup.training, stages=(Stage(first, 1), Stage(None, 1)))
    seeds = (setup.seed, setup.seed, setup.seed + 1)
    runs = [
        setup.train(f"check 6, run {run} (seed {seed})", train, validation, settings, seed)
        for run, seed in enumerate(seeds, 1)
    ]
    curves = [_curve(result) for _, result in runs]
    weights = [model.state_dict() for model, _ in runs]
    same_weights = all(torch.equal(weights[0][name], weights[1][name]) for name in weights[0])
    same = curves[0] == curves[1] and same_weights
    differs = curves[2] != curves[0]
    return CheckOutcome(
        number=6,
        question="Does one seed give one training on this device?",
        passed=same and differs,
        finding=f"seed {seeds[0]} twice: {'the same' if same else 'different'} losses and "
        f"weights; seed {seeds[2]}: {'different' if differs else 'the same'} losses "
        f"({len(train.measurements)} training tracks, {len(curves[0])} epochs)",
        details={
            "train_tracks": len(train.measurements),
            "seeds": list(seeds),
            "curves": curves,
            "same_seed_same_curve": curves[0] == curves[1],
            "same_seed_same_weights": same_weights,
            "next_seed_differs": differs,
        },
    )


def _summary(title: str, outcomes: list[CheckOutcome], notes: Mapping[str, str]) -> str:
    lines = [f"# {title}", "", "| Check | Question | Passed | Finding |", "|---|---|---|---|"]
    lines += [
        f"| {o.number} | {o.question} | {'yes' if o.passed else 'NO'} | {o.finding} |"
        for o in outcomes
    ]
    lines += ["", "Checks 4 and 5 are unit tests (tests/test_learned_filter.py).", ""]
    lines += ["| | |", "|---|---|"] + [f"| {key} | {value} |" for key, value in notes.items()]
    lines += [
        "",
        "![Check 2](figures/check2_learning_curve.png)",
        "",
        "![Check 3](figures/check3_learning_curve.png)",
        "",
        "![Check 3, error at every step](figures/check3_step_rmse.png)",
        "",
    ]
    return "\n".join(lines)


def run_learning_checks(
    config: Mapping[str, Any],
    root: str | Path,
    results_dir: str | Path,
    day: date,
    device: str | None = None,
    log: bool = True,
    progress: Callable[[str, EpochRecord], None] | None = None,
) -> tuple[Path, list[CheckOutcome]]:
    """Run checks 1, 2, 3 and 6 with the model, the data and the training settings of a
    training config, with the config's `training_changes` (e.g. other training tracks), and
    record the run in results_dir/runs/<day>_<name>/; with `log`, add a line to
    results_dir/LOG.md. `device` overrides the device of the training config."""
    root = Path(root)
    results_dir = Path(results_dir)
    origin = provenance(root)  # before the checks: the code that runs
    training_config = merge_specs(
        load_yaml(resolve(root, require(config, "training_config"))),
        config.get("training_changes") or {},
    )
    experiment = Experiment.load(training_config, root)
    checks = require(config, "checks")
    data = load_training_data(experiment, training_config)
    threads = use_deterministic_torch(training_config.get("threads"))
    setup = Setup(
        model_spec=require(training_config, "model"),
        training=training_settings(training_config),
        data=data,
        measurement_spec=experiment.settings.filter_measurement_model,
        initialization=experiment.settings.initialization,
        seed=int(require(config, "seed")),
        device=str(device or training_config.get("device", "cpu")),
        progress=progress,
    )
    train, validation = data.train, data.validation
    whole = Tracks(validation.measurements, validation.states)
    section = require(checks, "fixed_gain", "checks")
    outcomes = [check_fixed_gain(setup, whole, float(require(section, "tolerance_m")))]

    section = require(checks, "memorize", "checks")
    few = int(require(section, "tracks", "checks.memorize"))
    memorized, memorize_result = check_memorize(
        setup,
        Tracks(train.measurements[:few], train.states[:few]),
        int(require(section, "epochs", "checks.memorize")),
        float(require(section, "pass_ratio", "checks.memorize")),
    )
    outcomes.append(memorized)

    section = require(checks, "straight", "checks")
    straight, straight_result, curves = check_straight(
        setup,
        without_turns(train),
        without_turns(validation),
        training_stages(require(section, "stages", "checks.straight"), "checks.straight"),
        require(section, "compare", "checks.straight"),
        float(require(section, "pass_share", "checks.straight")),
    )
    outcomes.append(straight)

    section = require(checks, "repeat", "checks")
    count = int(require(section, "tracks", "checks.repeat"))
    outcomes.append(
        check_repeatable(setup, Tracks(train.measurements[:count], train.states[:count]), whole)
    )

    name = str(require(config, "name"))
    run_dir = new_run_directory(results_dir / "runs", name, day)
    write_yaml(
        run_dir / "config.yaml",
        {
            "checks": dict(config),
            "training": dict(training_config),
            "evaluation": dict(experiment.evaluation_config),
            "data": {"version": experiment.layout.version, "sets": data.records},
            "device": setup.device,
            "threads": threads,
        },
    )
    write_json(
        run_dir / "metrics.json",
        {
            "provenance": {**origin, "torch_version": torch.__version__},
            "device": setup.device,
            "threads": threads,
            "checks": [asdict(outcome) for outcome in outcomes],
            "histories": {
                "check2": [asdict(record) for record in memorize_result.history],
                "check3": [asdict(record) for record in straight_result.history],
            },
            "check3_step_rmse_m": {"times_s": validation.times, **curves},
        },
    )
    write_csv(
        run_dir / "tables" / "checks.csv",
        ["check", "question", "passed", "finding"],
        [[o.number, o.question, o.passed, o.finding] for o in outcomes],
    )
    figures = run_dir / "figures"
    plot_training_curve(
        memorize_result, figures / "check2_learning_curve.png",
        f"Check 2: {memorized.details['tracks']} training tracks, scored on themselves",
    )
    plot_training_curve(
        straight_result, figures / "check3_learning_curve.png",
        "Check 3: trained and validated on tracks without turns",
    )
    plot_step_curves(
        validation.times, curves, data.burn_in_s, figures / "check3_step_rmse.png",
        f"Check 3: {straight.details['validation_tracks']} validation tracks without turns",
    )
    description = str(config.get("description", name))
    notes = {
        "Config": description,
        "Model": str(training_config.get("description", require(training_config, "name"))),
        "Seed": str(setup.seed),
        "Device": f"{setup.device}, {threads} CPU threads (torch {torch.__version__})",
        "Git commit": commit_note(origin),
        "Created": str(origin["created_at"]),
    }
    (run_dir / "summary.md").write_text(
        _summary(f"Run {run_dir.name}", outcomes, notes), encoding="utf-8", newline="\n"
    )
    if log:
        passed = [str(o.number) for o in outcomes if o.passed]
        failed = [str(o.number) for o in outcomes if not o.passed]
        append_log(
            results_dir / "LOG.md",
            day,
            f"[{run_dir.name}](runs/{run_dir.name}/summary.md)",
            description,
            f"passed: {', '.join(passed) or 'none'}; failed: {', '.join(failed) or 'none'}. "
            f"Check 2: {memorized.finding}. Check 3: {straight.finding}",
        )
    return run_dir, outcomes
