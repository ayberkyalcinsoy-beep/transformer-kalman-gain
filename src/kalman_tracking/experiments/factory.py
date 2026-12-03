"""Composition root: the only place where concrete classes are chosen from configuration."""

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from kalman_tracking.datasets import DatasetSpec
from kalman_tracking.experiments.config import ConfigError, merge_specs, require
from kalman_tracking.experiments.preliminary import PreliminaryExperiment
from kalman_tracking.experiments.registry import Registry
from kalman_tracking.filters import InteractingMultipleModel, KalmanFilter, StateEstimator
from kalman_tracking.models import (
    ConstantVelocity,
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


@MOTION_MODELS.register("constant_velocity")
def _constant_velocity(*, accel_std_mps2: float, dt_s: float) -> MotionModel:
    return ConstantVelocity(dt_s=dt_s, accel_std_mps2=accel_std_mps2)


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
    transition_matrix: Sequence[Sequence[float]],
    initial_mode_probabilities: Sequence[float],
    dt_s: float,
    measurement: MeasurementModel,
) -> StateEstimator:
    mode_filters = [
        KalmanFilter(MOTION_MODELS.build(mode, dt_s=dt_s), measurement) for mode in modes
    ]
    return InteractingMultipleModel(
        mode_filters, np.array(transition_matrix), np.array(initial_mode_probabilities)
    )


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
