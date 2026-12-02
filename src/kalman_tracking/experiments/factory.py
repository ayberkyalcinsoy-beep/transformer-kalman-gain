"""Composition root: the only place where concrete classes are chosen from configuration."""

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from kalman_tracking.experiments.config import ConfigError, require
from kalman_tracking.experiments.preliminary import PreliminaryExperiment
from kalman_tracking.experiments.registry import Registry
from kalman_tracking.filters import InteractingMultipleModel, KalmanFilter, StateEstimator
from kalman_tracking.models import (
    ConstantVelocity,
    MeasurementModel,
    MotionModel,
    PositionMeasurement,
)
from kalman_tracking.simulation import FixedScenarioGenerator, Radar, Segment, TrajectoryGenerator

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
