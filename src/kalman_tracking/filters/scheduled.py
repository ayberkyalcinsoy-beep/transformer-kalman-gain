"""A Kalman filter whose motion model is given for every track and step.

With the legs each track really flies, it is the upper-bound reference of PLAN.md, Faz 5
(decision 20): a filter that knows when every turn starts and ends and how fast it turns.
No real tracker knows this; the filter shows roughly the lowest error these measurements
allow.
"""

from collections.abc import Sequence

import numpy as np

from kalman_tracking.filters.base import (
    GaussianEstimator,
    GaussianState,
    PerTrackEstimator,
    batch_shape_of,
)
from kalman_tracking.filters.kalman import kalman_update
from kalman_tracking.models.measurement import MeasurementModel
from kalman_tracking.models.motion import CoordinatedTurn
from kalman_tracking.simulation import Segment
from kalman_tracking.state import STATE_DIM
from kalman_tracking.types import FloatArray


def flown_motion(segments: Sequence[Segment], times: FloatArray) -> tuple[FloatArray, FloatArray]:
    """The exact motion of a track between its step times, from the legs it flies.

    Args:
        segments: the legs of the track, in time order, from t = 0.
        times: the step times, shape (n_steps,).

    Returns:
        F and Q1, each of shape (n_steps, 4, 4). Entry k moves the state from the time of
        step k - 1 (from t = 0 for k = 0) to that of step k. Inside an interval the legs are
        flown one after the other, and a piece of a leg of duration tau with turn rate w
        moves the state by the coordinated-turn transition of (tau, w) (the CV transition
        for w = 0), which is exact for a leg flown at constant speed. Q1 is the process
        noise for an acceleration std of 1 m/s^2: each piece adds the white-noise
        acceleration covariance of its own duration, carried to the end of the interval.
        The noise of an acceleration std s is s^2 Q1.
    """
    times = np.asarray(times, dtype=float)
    durations = [float(segment.duration_s) for segment in segments]
    ends = np.cumsum(durations)
    if len(segments) == 0 or ends[-1] < times[-1] - 1e-9:
        raise ValueError("the legs end before the last step of the track")
    if times.size and (times[0] <= 0.0 or np.any(np.diff(times) <= 0.0)):
        raise ValueError("step times must be positive and increasing")
    pieces: dict[tuple[float, float], tuple[FloatArray, FloatArray]] = {}

    def piece(duration_s: float, turn_rate_dps: float) -> tuple[FloatArray, FloatArray]:
        key = (round(duration_s, 9), turn_rate_dps)
        if key not in pieces:
            model = CoordinatedTurn(duration_s, turn_rate_dps, accel_std_mps2=1.0)
            pieces[key] = (model.transition_matrix, model.process_noise)
        return pieces[key]

    transitions = np.empty((times.size, STATE_DIM, STATE_DIM))
    noises = np.empty((times.size, STATE_DIM, STATE_DIM))
    last = len(segments) - 1
    leg, start = 0, 0.0
    for step, end in enumerate(times):
        transition, noise = np.eye(STATE_DIM), np.zeros((STATE_DIM, STATE_DIM))
        while start < end:
            stop = end if leg == last else min(end, float(ends[leg]))
            if stop > start:
                moved, added = piece(stop - start, float(segments[leg].turn_rate_dps))
                transition = moved @ transition
                noise = moved @ noise @ moved.T + added
                start = stop
            if start < end:
                leg += 1
        transitions[step], noises[step] = transition, noise
    return transitions, noises


class ScheduledKalmanFilter(GaussianEstimator, PerTrackEstimator):
    """Kalman filter with its own motion model for every track and step.

    Args:
        transitions: F, shape (n_tracks, n_steps, d, d); entry k moves the state of a track
            from step k - 1 to step k (from its start to step 0 for k = 0).
        process_noises: Q, the same shape.
        measurement: what the filter assumes about the sensor.

    The schedule covers whole tracks. A call with n measurements per track filters the last
    n steps of the schedule: a `Tracker` hands the filter the measurements after those its
    initializer used.
    """

    def __init__(
        self, transitions: FloatArray, process_noises: FloatArray, measurement: MeasurementModel
    ) -> None:
        transitions = np.asarray(transitions, dtype=float)
        process_noises = np.asarray(process_noises, dtype=float)
        if transitions.ndim != 4 or transitions.shape[-1] != transitions.shape[-2]:
            raise ValueError(
                f"transitions need the shape (n_tracks, n_steps, d, d), got {transitions.shape}"
            )
        if process_noises.shape != transitions.shape:
            raise ValueError(
                f"process noises of shape {process_noises.shape} do not match the transitions "
                f"of shape {transitions.shape}"
            )
        self._transitions = transitions
        self._process_noises = process_noises
        self._measurement = measurement

    @property
    def n_tracks(self) -> int:
        return int(self._transitions.shape[0])

    @property
    def n_steps(self) -> int:
        """How many steps the schedule covers."""
        return int(self._transitions.shape[1])

    def for_tracks(self, tracks: slice) -> "ScheduledKalmanFilter":
        return ScheduledKalmanFilter(
            self._transitions[tracks], self._process_noises[tracks], self._measurement
        )

    def estimate(self, measurements: FloatArray, initial: GaussianState) -> FloatArray:
        return self._run(measurements, initial, keep_covariances=False)[0]

    def estimate_gaussian(
        self, measurements: FloatArray, initial: GaussianState
    ) -> tuple[FloatArray, FloatArray]:
        means, covariances = self._run(measurements, initial, keep_covariances=True)
        assert covariances is not None
        return means, covariances

    def _run(
        self, measurements: FloatArray, initial: GaussianState, keep_covariances: bool
    ) -> tuple[FloatArray, FloatArray | None]:
        measurements = np.asarray(measurements, dtype=float)
        batch_shape = batch_shape_of(measurements, initial)
        if batch_shape != (self.n_tracks,):
            raise ValueError(
                f"the schedule covers {self.n_tracks} tracks; the measurements and the start "
                f"have the track shape {batch_shape}"
            )
        n_steps = measurements.shape[-2]
        if n_steps > self.n_steps:
            raise ValueError(f"{n_steps} steps to filter, but the schedule has {self.n_steps}")
        first = self.n_steps - n_steps
        state_dim = initial.mean.shape[-1]
        means = np.empty((self.n_tracks, n_steps, state_dim))
        covariances = (
            np.empty((self.n_tracks, n_steps, state_dim, state_dim)) if keep_covariances else None
        )
        state = initial
        for step in range(n_steps):
            transition = self._transitions[:, first + step]
            mean = np.broadcast_to(state.mean, (self.n_tracks, state_dim))
            predicted = GaussianState(
                np.einsum("tij,tj->ti", transition, mean),
                transition @ state.covariance @ transition.mT
                + self._process_noises[:, first + step],
            )
            state, _ = kalman_update(predicted, measurements[:, step], self._measurement)
            means[:, step] = state.mean
            if covariances is not None:
                covariances[:, step] = state.covariance
        return means, covariances


def known_maneuver_filter(
    legs: Sequence[Sequence[Segment]],
    times: FloatArray,
    accel_std_mps2: float,
    measurement: MeasurementModel,
) -> ScheduledKalmanFilter:
    """The upper-bound reference: a Kalman filter that knows the legs every track flies.

    Args:
        legs: the legs of every track, in time order, from t = 0.
        times: the step times of the tracks, shape (n_steps,).
        accel_std_mps2: the process noise, as the std of a white acceleration on each axis.
        measurement: what the filter assumes about the sensor.
    """
    if not (np.isfinite(accel_std_mps2) and accel_std_mps2 >= 0.0):
        raise ValueError(f"acceleration std must be non-negative, got {accel_std_mps2}")
    motion = [flown_motion(segments, times) for segments in legs]
    transitions = np.stack([transition for transition, _ in motion])
    noises = accel_std_mps2**2 * np.stack([noise for _, noise in motion])
    return ScheduledKalmanFilter(transitions, noises, measurement)
