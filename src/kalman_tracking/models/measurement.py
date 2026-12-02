"""Measurement models: what the sensor reports about the target state."""

import math
from abc import ABC, abstractmethod

import numpy as np

from kalman_tracking.state import POSITION, STATE_DIM
from kalman_tracking.types import FloatArray


class MeasurementModel(ABC):
    """Measurement model z[k] = h(x[k]) + v[k], with v[k] ~ N(0, R)."""

    @property
    @abstractmethod
    def noise_covariance(self) -> FloatArray:
        """Measurement noise covariance R, shape (measurement_dim, measurement_dim)."""

    @abstractmethod
    def observe(self, states: FloatArray) -> FloatArray:
        """Noise-free measurement h(x) for states of shape (..., state_dim)."""

    @abstractmethod
    def jacobian(self, states: FloatArray) -> FloatArray:
        """Jacobian H = dh/dx at the given states.

        Shape (..., measurement_dim, state_dim), or (measurement_dim, state_dim) when H
        does not depend on the state.
        """

    def residual(self, measurements: FloatArray, predicted: FloatArray) -> FloatArray:
        """Innovation z - h(x). Models with angles override this to wrap the difference."""
        return measurements - predicted

    @property
    def measurement_dim(self) -> int:
        """Number of measurement components."""
        return int(self.noise_covariance.shape[0])


class PositionMeasurement(MeasurementModel):
    """The sensor reports the Cartesian position with independent noise on each axis."""

    def __init__(self, noise_std_m: float) -> None:
        if not (math.isfinite(noise_std_m) and noise_std_m > 0.0):
            raise ValueError(f"measurement noise std must be positive, got {noise_std_m}")
        self._jacobian = np.zeros((2, STATE_DIM))
        self._jacobian[0, 0] = self._jacobian[1, 1] = 1.0
        self._noise_covariance = noise_std_m**2 * np.eye(2)
        self._jacobian.setflags(write=False)
        self._noise_covariance.setflags(write=False)

    @property
    def noise_covariance(self) -> FloatArray:
        return self._noise_covariance

    def observe(self, states: FloatArray) -> FloatArray:
        return np.asarray(states, dtype=float)[..., POSITION]

    def jacobian(self, states: FloatArray) -> FloatArray:
        return self._jacobian
