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


class GaussianFilter(StateEstimator):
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
        measurements = np.asarray(measurements, dtype=float)
        n_steps = measurements.shape[-2]
        batch_shape = np.broadcast_shapes(
            measurements.shape[:-2], initial.mean.shape[:-1], initial.covariance.shape[:-2]
        )
        estimates = np.empty((*batch_shape, n_steps, initial.mean.shape[-1]))
        state = initial
        for step in range(n_steps):
            state, _ = self.update(self.predict(state), measurements[..., step, :])
            estimates[..., step, :] = state.mean
        return estimates
