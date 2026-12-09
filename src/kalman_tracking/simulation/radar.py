"""Simulated radar: turns true states into noisy measurements."""

import numpy as np

from kalman_tracking.models.measurement import MeasurementModel
from kalman_tracking.types import FloatArray


class Radar:
    """Sensor simulator z[k] = h(x[k]) + v[k], with v[k] ~ N(0, R).

    The noise is independent between time steps and between tracks. The measurement model
    passed here describes the true sensor; a filter may assume a different one.
    """

    def __init__(self, model: MeasurementModel) -> None:
        self._model = model
        self._noise_factor = np.linalg.cholesky(model.noise_covariance)

    def measure(self, states: FloatArray, rng: np.random.Generator) -> FloatArray:
        """Noisy measurements for states of shape (..., state_dim), as the sensor reports
        them (`MeasurementModel.normalize`: a bearing stays in [-pi, pi))."""
        clean = self._model.observe(states)
        noise = rng.standard_normal(clean.shape) @ self._noise_factor.T
        return self._model.normalize(clean + noise)
