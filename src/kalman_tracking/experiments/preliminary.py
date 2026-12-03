"""The preliminary simulation of the proposal: one turn, Monte Carlo over the radar noise."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from kalman_tracking.evaluation import (
    AFTER_TURN,
    BEFORE_TURN,
    IN_TURN,
    peak_error,
    recovery_time,
    rmse,
    single_turn_phases,
    squared_position_error,
    stepwise_rmse,
)
from kalman_tracking.filters.base import GaussianState, StateEstimator
from kalman_tracking.simulation.generators import TrajectoryGenerator
from kalman_tracking.simulation.radar import Radar
from kalman_tracking.simulation.trajectory import Turn
from kalman_tracking.types import FloatArray

PHASE_LABELS = {BEFORE_TURN: "Before turn", IN_TURN: "In turn", AFTER_TURN: "After turn"}


@dataclass(frozen=True)
class PreliminaryResult:
    """Outcome of the preliminary simulation.

    Attributes:
        monte_carlo_runs: number of noise realisations.
        phase_rmse_m: position RMSE per estimator name and phase.
        reference_estimator: the estimator the peak and recovery figures refer to.
        peak_error_m: largest step RMSE of the reference estimator after the burn-in.
        peak_time_after_turn_start_s: when that peak occurs, counted from the start of the turn.
        recovery_threshold_m: step RMSE below which the reference estimator counts as recovered.
        recovery_time_s: time from the end of the turn until recovery; None if it never recovers.
    """

    monte_carlo_runs: int
    phase_rmse_m: dict[str, dict[str, float]]
    reference_estimator: str
    peak_error_m: float
    peak_time_after_turn_start_s: float
    recovery_threshold_m: float
    recovery_time_s: float | None


@dataclass(frozen=True, eq=False)
class PreliminaryExperiment:
    """Monte Carlo comparison of estimators on a fixed scenario with a single turn.

    Every run uses the same true trajectory with fresh measurement noise. All estimators
    start from the true initial state with the given initial covariance.

    Attributes:
        burn_in_s: time at the start of the track that is excluded from all metrics.
        reference_estimator: the estimator whose peak error and recovery time are reported.
        recovery_threshold_factor: the reference estimator counts as recovered when its step
            RMSE is below this factor times its own RMSE before the turn.
    """

    generator: TrajectoryGenerator
    radar: Radar
    estimators: Mapping[str, StateEstimator]
    initial_covariance: FloatArray
    monte_carlo_runs: int
    seed: int
    burn_in_s: float
    reference_estimator: str
    recovery_threshold_factor: float

    def run(self) -> PreliminaryResult:
        """Simulate the scenario, measure it `monte_carlo_runs` times and evaluate."""
        rng = np.random.default_rng(self.seed)
        trajectory = self.generator.generate(rng)
        # The state at t = 0 is the starting point; measurements arrive from the first step on.
        truth = trajectory.states[1:]
        measurements = self.radar.measure(
            np.broadcast_to(truth, (self.monte_carlo_runs, *truth.shape)), rng
        )
        return self.evaluate(
            trajectory.times[1:], truth, measurements, trajectory.states[0], trajectory.turns
        )

    def evaluate(
        self,
        times: FloatArray,
        truth: FloatArray,
        measurements: FloatArray,
        initial_state: FloatArray,
        turns: Sequence[Turn],
    ) -> PreliminaryResult:
        """Run the estimators on given measurements and compute the Table 1 figures.

        Args:
            times: step times, shape (n_steps,).
            truth: true states, shape (n_steps, 4) or (runs, n_steps, 4).
            measurements: shape (runs, n_steps, 2).
            initial_state: true state at t = 0, where all estimators start.
            turns: the turns of the scenario; there must be exactly one.
        """
        if self.reference_estimator not in self.estimators:
            raise ValueError(f"unknown reference estimator '{self.reference_estimator}'")
        if len(turns) != 1:
            raise ValueError(f"the scenario must contain exactly one turn, found {len(turns)}")
        turn = turns[0]
        initial = GaussianState(np.asarray(initial_state), self.initial_covariance)

        masks = single_turn_phases(times, turn.start_s, turn.end_s, self.burn_in_s)
        squared_errors = {
            name: squared_position_error(estimator.estimate(measurements, initial), truth)
            for name, estimator in self.estimators.items()
        }
        phase_rmse = {
            name: {phase: rmse(errors, mask) for phase, mask in masks.items()}
            for name, errors in squared_errors.items()
        }

        step_rmse = stepwise_rmse(squared_errors[self.reference_estimator])
        peak = peak_error(step_rmse, times, times > self.burn_in_s)
        before_turn_rmse = phase_rmse[self.reference_estimator][BEFORE_TURN]
        threshold = self.recovery_threshold_factor * before_turn_rmse
        return PreliminaryResult(
            monte_carlo_runs=int(measurements.shape[0]),
            phase_rmse_m=phase_rmse,
            reference_estimator=self.reference_estimator,
            peak_error_m=peak.value_m,
            peak_time_after_turn_start_s=peak.time_s - turn.start_s,
            recovery_threshold_m=threshold,
            recovery_time_s=recovery_time(step_rmse, times, turn.end_s, threshold),
        )


def format_report(result: PreliminaryResult) -> str:
    """Plain-text table of the result, in the layout of Table 1 of the proposal."""
    name_width = max(len(name) for name in result.phase_rmse_m) + 2
    lines = [
        f"Position RMSE (m), {result.monte_carlo_runs} Monte Carlo runs",
        "Filter".ljust(name_width) + "".join(label.rjust(13) for label in PHASE_LABELS.values()),
    ]
    for name, by_phase in result.phase_rmse_m.items():
        lines.append(
            name.ljust(name_width) + "".join(f"{by_phase[phase]:13.0f}" for phase in PHASE_LABELS)
        )
    if result.recovery_time_s is None:
        recovery = "it does not recover before the end of the track"
    else:
        recovery = f"it recovers {result.recovery_time_s:.0f} s after the end of the turn"
    lines += [
        "",
        f"{result.reference_estimator}: peak error {result.peak_error_m:.0f} m, "
        f"{result.peak_time_after_turn_start_s:.0f} s after the start of the turn; {recovery} "
        f"(step RMSE below {result.recovery_threshold_m:.0f} m).",
    ]
    return "\n".join(lines)
