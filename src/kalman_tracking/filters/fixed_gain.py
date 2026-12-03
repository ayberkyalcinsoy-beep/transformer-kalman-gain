"""Kalman filter with a fixed gain: the gain the Kalman filter settles to.

This gain, K0, is where the learned filters start (PLAN.md, decision 12): they use
K = K0 + dK, and with the correction dK switched off a learned filter is this filter.
"""

import numpy as np
from scipy.linalg import LinAlgError, solve_discrete_are

from kalman_tracking.filters.base import GaussianState, StateEstimator, batch_shape_of
from kalman_tracking.models.measurement import MeasurementModel, PositionMeasurement
from kalman_tracking.models.motion import MotionModel
from kalman_tracking.types import FloatArray


def measurement_matrix(measurement: MeasurementModel, state_dim: int) -> FloatArray:
    """The matrix H of a linear measurement model, shape (measurement_dim, state_dim).

    Only the position measurement is linear; a model whose H depends on the state (range
    and bearing, Phase 7) has no fixed H.
    """
    if not isinstance(measurement, PositionMeasurement):
        raise TypeError(f"needs a linear (position) measurement model, got {type(measurement)}")
    return np.array(measurement.jacobian(np.zeros(state_dim)), dtype=float)


def steady_state_gain(motion: MotionModel, measurement: MeasurementModel) -> FloatArray:
    """The gain K0 the Kalman filter converges to, shape (state_dim, measurement_dim).

    The predicted covariance P of the settled filter solves the Riccati equation
    P = F P F^T - F P H^T (H P H^T + R)^-1 H P F^T + Q, and K0 = P H^T (H P H^T + R)^-1.
    """
    transition, process_noise = motion.transition_matrix, motion.process_noise
    jacobian = measurement_matrix(measurement, motion.state_dim)
    noise = measurement.noise_covariance
    try:
        predicted = solve_discrete_are(transition.T, jacobian.T, process_noise, noise)
    except (LinAlgError, ValueError) as error:
        raise ValueError(f"this Kalman filter does not settle to a fixed gain: {error}") from error
    innovation_covariance = jacobian @ predicted @ jacobian.T + noise
    return predicted @ jacobian.T @ np.linalg.inv(innovation_covariance)


class FixedGainFilter(StateEstimator):
    """Kalman filter whose gain never changes: x_k = F x_{k-1} + K (z_k - h(F x_{k-1})).

    With the settled gain of the same motion model (`steady_state_gain`), it gives the
    Kalman filter's estimates once that filter has settled, but it starts with that gain
    from the first step. It does not track a covariance; the covariance of `initial` is
    not used.
    """

    def __init__(
        self, motion: MotionModel, measurement: MeasurementModel, gain: FloatArray
    ) -> None:
        gain = np.array(gain, dtype=float)
        expected = (motion.state_dim, measurement.measurement_dim)
        if gain.shape != expected:
            raise ValueError(f"gain must have shape {expected}, got {gain.shape}")
        gain.setflags(write=False)
        self._motion = motion
        self._measurement = measurement
        self._gain = gain

    @property
    def gain(self) -> FloatArray:
        """The fixed gain K, shape (state_dim, measurement_dim)."""
        return self._gain

    def estimate(self, measurements: FloatArray, initial: GaussianState) -> FloatArray:
        measurements = np.asarray(measurements, dtype=float)
        n_steps = measurements.shape[-2]
        batch_shape = batch_shape_of(measurements, initial)
        transition = self._motion.transition_matrix
        model = self._measurement
        state_dim = transition.shape[0]
        means = np.empty((*batch_shape, n_steps, state_dim))
        mean = np.broadcast_to(np.asarray(initial.mean, dtype=float), (*batch_shape, state_dim))
        for step in range(n_steps):
            predicted = mean @ transition.T
            innovation = model.residual(measurements[..., step, :], model.observe(predicted))
            mean = predicted + innovation @ self._gain.T
            means[..., step, :] = mean
        return means
