"""A state estimator together with the rule that starts it."""

from dataclasses import dataclass

import numpy as np

from kalman_tracking.filters.base import GaussianEstimator, PerTrackEstimator, StateEstimator
from kalman_tracking.filters.initialization import Initializer
from kalman_tracking.types import FloatArray


@dataclass(frozen=True)
class Tracker:
    """Maps the measurements of whole tracks to state estimates.

    The estimates of the first `initializer.n_measurements` steps come from the initializer;
    the estimator filters the remaining measurements, starting from the state the
    initializer provides. Every method in the experiments is run as a Tracker, so all of
    them start in the same way.
    """

    estimator: StateEstimator
    initializer: Initializer

    @property
    def reports_covariance(self) -> bool:
        """Whether `track_gaussian` is available."""
        return isinstance(self.estimator, GaussianEstimator)

    def for_tracks(self, tracks: slice) -> "Tracker":
        """The tracker for a slice of the tracks of a set. Only an estimator built for the
        tracks of one set (a `PerTrackEstimator`) changes; any other filters every track."""
        if isinstance(self.estimator, PerTrackEstimator):
            return Tracker(self.estimator.for_tracks(tracks), self.initializer)
        return self

    def track(self, measurements: FloatArray) -> FloatArray:
        """Estimates for measurements of shape (..., n_steps, measurement_dim).

        Returns an array of shape (..., n_steps, state_dim); entry k uses the measurements
        0..k only.
        """
        measurements = np.asarray(measurements, dtype=float)
        start = self.initializer.initialize(measurements)
        used = self.initializer.n_measurements
        rest = self.estimator.estimate(measurements[..., used:, :], start.state)
        return np.concatenate([start.means, rest], axis=-2)

    def track_gaussian(self, measurements: FloatArray) -> tuple[FloatArray, FloatArray]:
        """Like `track`, but also returns the covariances, shape (..., n_steps, d, d)."""
        if not isinstance(self.estimator, GaussianEstimator):
            raise TypeError(f"{type(self.estimator).__name__} does not report a covariance")
        measurements = np.asarray(measurements, dtype=float)
        start = self.initializer.initialize(measurements)
        used = self.initializer.n_measurements
        means, covariances = self.estimator.estimate_gaussian(
            measurements[..., used:, :], start.state
        )
        return (
            np.concatenate([start.means, means], axis=-2),
            np.concatenate([start.covariances, covariances], axis=-3),
        )
