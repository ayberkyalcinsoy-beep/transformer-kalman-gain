"""Interfaces shared by all state estimators."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np

from kalman_tracking.types import FloatArray


@dataclass(frozen=True)
class GaussianState:
    """Mean and covariance of a state estimate.

    Both may carry leading batch dimensions: mean (..., state_dim) and covariance
    (..., state_dim, state_dim). An unbatched array is shared by all tracks.
    """

    mean: FloatArray
    covariance: FloatArray


class StateEstimator(ABC):
    """Turns measurement sequences into state estimates.

    Every estimator, classical or learned, implements this interface, so the evaluation
    code never needs to know which one it is measuring.
    """

    @abstractmethod
    def estimate(self, measurements: FloatArray, initial: GaussianState) -> FloatArray:
        """Filter one or more measurement sequences.

        Args:
            measurements: shape (..., n_steps, measurement_dim); the leading dimensions
                index independent tracks.
            initial: the state estimate before the first measurement.

        Returns:
            Filtered estimates, shape (..., n_steps, state_dim). Entry k uses the
            measurements 0..k only.
        """


class GaussianEstimator(StateEstimator):
    """An estimator that also reports the covariance of its estimates."""

    @abstractmethod
    def estimate_gaussian(
        self, measurements: FloatArray, initial: GaussianState
    ) -> tuple[FloatArray, FloatArray]:
        """Like `estimate`, but returns the means (..., n_steps, state_dim) together with
        their covariances (..., n_steps, state_dim, state_dim)."""


class PerTrackEstimator(StateEstimator):
    """An estimator built for the tracks of one set, e.g. from what it knows about each of
    them. It filters exactly those tracks, in their order: the measurements it gets have the
    leading shape (n_tracks,)."""

    @property
    @abstractmethod
    def n_tracks(self) -> int:
        """How many tracks the estimator is built for."""

    @abstractmethod
    def for_tracks(self, tracks: slice) -> "PerTrackEstimator":
        """The same estimator for a slice of its tracks, e.g. one track to time it."""


def batch_shape_of(measurements: FloatArray, initial: GaussianState) -> tuple[int, ...]:
    """Leading (track) dimensions shared by the measurements and the initial estimate."""
    return np.broadcast_shapes(
        measurements.shape[:-2], initial.mean.shape[:-1], initial.covariance.shape[:-2]
    )


class GaussianFilter(GaussianEstimator):
    """A recursive filter that carries a Gaussian estimate through predict and update steps."""

    @abstractmethod
    def predict(self, state: GaussianState) -> GaussianState:
        """Propagate the estimate by one sampling interval."""

    @abstractmethod
    def update(
        self, predicted: GaussianState, measurement: FloatArray
    ) -> tuple[GaussianState, FloatArray]:
        """Correct a predicted estimate with a measurement of shape (..., measurement_dim).

        Returns the updated estimate and the log-likelihood of the measurement, shape (...).
        """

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
        n_steps = measurements.shape[-2]
        batch_shape = batch_shape_of(measurements, initial)
        state_dim = initial.mean.shape[-1]
        means = np.empty((*batch_shape, n_steps, state_dim))
        covariances = (
            np.empty((*batch_shape, n_steps, state_dim, state_dim)) if keep_covariances else None
        )
        state = initial
        for step in range(n_steps):
            state, _ = self.update(self.predict(state), measurements[..., step, :])
            means[..., step, :] = state.mean
            if covariances is not None:
                covariances[..., step, :, :] = state.covariance
        return means, covariances
