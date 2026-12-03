"""Composition root: the only place where concrete classes are chosen from configuration."""

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from kalman_tracking.datasets import DatasetSpec
from kalman_tracking.experiments.config import ConfigError, merge_specs, require
from kalman_tracking.experiments.preliminary import PreliminaryExperiment
from kalman_tracking.experiments.registry import Registry
from kalman_tracking.filters import (
    Initializer,
    InteractingMultipleModel,
    KalmanFilter,
    StateEstimator,
    Tracker,
    TwoPointInitializer,
    sojourn_transition_matrix,
    stationary_distribution,
)
from kalman_tracking.models import (
    ConstantVelocity,
    CoordinatedTurn,
    MeasurementModel,
    MotionModel,
    PositionMeasurement,
)
from kalman_tracking.simulation import (
    FixedScenarioGenerator,
    Radar,
    RandomManeuverGenerator,
    Segment,
    TrajectoryGenerator,
)

MOTION_MODELS: Registry[MotionModel] = Registry("motion model")
MEASUREMENT_MODELS: Registry[MeasurementModel] = Registry("measurement model")
TRAJECTORY_GENERATORS: Registry[TrajectoryGenerator] = Registry("trajectory generator")
ESTIMATORS: Registry[StateEstimator] = Registry("estimator")
INITIALIZERS: Registry[Initializer] = Registry("initializer")


@MOTION_MODELS.register("constant_velocity")
def _constant_velocity(*, accel_std_mps2: float, dt_s: float) -> MotionModel:
    return ConstantVelocity(dt_s=dt_s, accel_std_mps2=accel_std_mps2)


@MOTION_MODELS.register("coordinated_turn")
def _coordinated_turn(*, turn_rate_dps: float, accel_std_mps2: float, dt_s: float) -> MotionModel:
    return CoordinatedTurn(dt_s=dt_s, turn_rate_dps=turn_rate_dps, accel_std_mps2=accel_std_mps2)


@MEASUREMENT_MODELS.register("position")
def _position(*, noise_std_m: float) -> MeasurementModel:
    return PositionMeasurement(noise_std_m=noise_std_m)


@TRAJECTORY_GENERATORS.register("fixed")
def _fixed_scenario(
    *,
    sampling_interval_s: float,
    speed_mps: float,
    segments: Sequence[Mapping[str, float]],
    initial_position_m: Sequence[float] = (0.0, 0.0),
    initial_heading_deg: float = 0.0,
) -> TrajectoryGenerator:
    try:
        flown = [Segment(**segment) for segment in segments]
    except TypeError as error:
        raise ConfigError(f"invalid segment in the scenario: {error}") from error
    return FixedScenarioGenerator(
        segments=flown,
        speed_mps=speed_mps,
        dt_s=sampling_interval_s,
        initial_position_m=(float(initial_position_m[0]), float(initial_position_m[1])),
        initial_heading_deg=initial_heading_deg,
    )


@TRAJECTORY_GENERATORS.register("random_maneuver")
def _random_maneuver(
    *,
    sampling_interval_s: float,
    duration_s: float,
    speed_mps: Sequence[float],
    turn_rate_dps: Sequence[float],
    turn_duration_s: Sequence[float],
    first_leg_s: Sequence[float],
    straight_leg_s: Sequence[float],
    straight_only_probability: float,
    max_lateral_accel_g: float,
    initial_range_m: Sequence[float],
) -> TrajectoryGenerator:
    return RandomManeuverGenerator(
        duration_s=duration_s,
        dt_s=sampling_interval_s,
        speed_mps=speed_mps,
        turn_rate_dps=turn_rate_dps,
        turn_duration_s=turn_duration_s,
        first_leg_s=first_leg_s,
        straight_leg_s=straight_leg_s,
        straight_only_probability=straight_only_probability,
        max_lateral_accel_g=max_lateral_accel_g,
        initial_range_m=initial_range_m,
    )


@ESTIMATORS.register("kalman")
def _kalman(
    *, motion: Mapping[str, Any], dt_s: float, measurement: MeasurementModel
) -> StateEstimator:
    return KalmanFilter(MOTION_MODELS.build(motion, dt_s=dt_s), measurement)


@ESTIMATORS.register("imm")
def _imm(
    *,
    modes: Sequence[Mapping[str, Any]],
    dt_s: float,
    measurement: MeasurementModel,
    transition_matrix: Sequence[Sequence[float]] | None = None,
    sojourn_s: Sequence[float] | None = None,
    exit_probabilities: Sequence[Sequence[float]] | None = None,
    initial_mode_probabilities: Sequence[float] | None = None,
) -> StateEstimator:
    """IMM over Kalman filters, one per motion model in `modes`.

    The mode switching is given either per step, as `transition_matrix`, or in seconds, as
    the mean time `sojourn_s` spent in each mode (with optional `exit_probabilities`; see
    `sojourn_transition_matrix`). The second form holds for every sampling interval. Without
    `initial_mode_probabilities` the chain starts from its stationary distribution.
    """
    if (transition_matrix is None) == (sojourn_s is None):
        raise ConfigError("an imm needs exactly one of 'transition_matrix' and 'sojourn_s'")
    if transition_matrix is not None and exit_probabilities is not None:
        raise ConfigError("'exit_probabilities' belongs with 'sojourn_s', not 'transition_matrix'")
    mode_filters = [
        KalmanFilter(MOTION_MODELS.build(mode, dt_s=dt_s), measurement) for mode in modes
    ]
    if transition_matrix is not None:
        transition = np.array(transition_matrix, dtype=float)
    else:
        assert sojourn_s is not None
        transition = sojourn_transition_matrix(sojourn_s, dt_s, exit_probabilities)
    initial = (
        stationary_distribution(transition)
        if initial_mode_probabilities is None
        else np.array(initial_mode_probabilities, dtype=float)
    )
    return InteractingMultipleModel(mode_filters, transition, initial)


@INITIALIZERS.register("two_point")
def _two_point(*, measurement: MeasurementModel, dt_s: float) -> Initializer:
    return TwoPointInitializer(measurement=measurement, dt_s=dt_s)


def build_trackers(
    methods: Mapping[str, Mapping[str, Any]],
    measurement: Mapping[str, Any],
    initialization: Mapping[str, Any],
    dt_s: float,
) -> dict[str, Tracker]:
    """Build every method of an experiment, by name, for tracks sampled every `dt_s` seconds.

    All methods assume the same measurement model and start in the same way.
    """
    measurement_model = MEASUREMENT_MODELS.build(measurement)
    initializer = INITIALIZERS.build(initialization, measurement=measurement_model, dt_s=dt_s)
    trackers = {}
    for name, spec in methods.items():
        try:
            estimator = ESTIMATORS.build(spec, dt_s=dt_s, measurement=measurement_model)
        except (TypeError, ValueError) as error:  # ConfigError is a ValueError
            raise ConfigError(f"method '{name}': {error}") from error
        trackers[name] = Tracker(estimator, initializer)
    return trackers


def build_preliminary_experiment(config: Mapping[str, Any]) -> PreliminaryExperiment:
    """Build the preliminary simulation of the proposal from its configuration."""
    scenario = require(config, "scenario")
    dt_s = float(require(scenario, "sampling_interval_s", "scenario"))
    filter_model = MEASUREMENT_MODELS.build(require(config, "filter_measurement_model"))
    initial = require(config, "initial_state")
    position_variance = float(require(initial, "position_std_m", "initial_state")) ** 2
    velocity_variance = float(require(initial, "velocity_std_mps", "initial_state")) ** 2
    evaluation = require(config, "evaluation")
    recovery = require(evaluation, "recovery", "evaluation")
    return PreliminaryExperiment(
        generator=TRAJECTORY_GENERATORS.build(scenario),
        radar=Radar(MEASUREMENT_MODELS.build(require(config, "radar"))),
        estimators={
            name: ESTIMATORS.build(spec, dt_s=dt_s, measurement=filter_model)
            for name, spec in require(config, "estimators").items()
        },
        initial_covariance=np.diag(
            [position_variance, position_variance, velocity_variance, velocity_variance]
        ),
        monte_carlo_runs=int(require(config, "monte_carlo_runs")),
        seed=int(require(config, "seed")),
        burn_in_s=float(require(evaluation, "burn_in_s", "evaluation")),
        reference_estimator=str(require(recovery, "estimator", "evaluation.recovery")),
        recovery_threshold_factor=float(
            require(recovery, "threshold_factor", "evaluation.recovery")
        ),
    )


def build_dataset_specs(config: Mapping[str, Any]) -> dict[str, DatasetSpec]:
    """Build the specification of every set in a datasets config (configs/datasets.yaml).

    Each set is its `defaults` merged with the set's own entries (see `merge_specs`). The
    sampling interval of the set is passed on to its trajectory generator.
    """
    version = str(require(config, "version"))
    defaults = config.get("defaults") or {}
    specs: dict[str, DatasetSpec] = {}
    seed_owner: dict[int, str] = {}
    for name, override in require(config, "sets").items():
        where = f"set '{name}'"
        spec = merge_specs(defaults, override or {})
        seed = int(require(spec, "seed", where))
        if seed in seed_owner:
            raise ConfigError(f"sets '{seed_owner[seed]}' and '{name}' use the same seed {seed}")
        seed_owner[seed] = name
        dt_s = float(require(spec, "sampling_interval_s", where))
        try:
            generator = TRAJECTORY_GENERATORS.build(
                require(spec, "generator", where), sampling_interval_s=dt_s
            )
            radar = Radar(MEASUREMENT_MODELS.build(require(spec, "radar", where)))
        except ConfigError:
            raise
        except ValueError as error:
            raise ConfigError(f"{where}: {error}") from error
        specs[name] = DatasetSpec(
            name=name,
            generator=generator,
            radar=radar,
            n_tracks=int(require(spec, "tracks", where)),
            seed=seed,
            post_turn_window_s=float(require(spec, "post_turn_window_s", where)),
            rng_mode=spec.get("rng_mode", "per_track"),
            metadata={"version": version, "spec": spec},
        )
    return specs
