"""Kalman filter."""

import numpy as np

from kalman_tracking.filters.base import GaussianFilter, GaussianState
from kalman_tracking.models.measurement import MeasurementModel
from kalman_tracking.models.motion import MotionModel
from kalman_tracking.types import FloatArray


def gaussian_log_density(
    residual: FloatArray, covariance: FloatArray, covariance_inverse: FloatArray
) -> FloatArray:
    """Log-density of a zero-mean Gaussian at the given residual, shape (...)."""
    mahalanobis = np.einsum("...i,...ij,...j->...", residual, covariance_inverse, residual)
    _, log_determinant = np.linalg.slogdet(2.0 * np.pi * covariance)
    return -0.5 * (mahalanobis + log_determinant)


def kalman_update(
    predicted: GaussianState, measurement: FloatArray, model: MeasurementModel
) -> tuple[GaussianState, FloatArray]:
    """Correct a predicted estimate with a measurement of shape (..., measurement_dim).

    The measurement model is linearised around the predicted state: the Kalman update for a
    linear model, the EKF update otherwise. Returns the updated estimate and the
    log-likelihood of the measurement, shape (...).
    """
    jacobian = model.jacobian(predicted.mean)
    innovation = model.residual(measurement, model.observe(predicted.mean))
    cross_covariance = predicted.covariance @ jacobian.mT
    innovation_covariance = jacobian @ cross_covariance + model.noise_covariance
    innovation_inverse = np.linalg.inv(innovation_covariance)
    gain = cross_covariance @ innovation_inverse
    mean = predicted.mean + (gain @ innovation[..., None])[..., 0]
    identity = np.eye(predicted.covariance.shape[-1])
    covariance = (identity - gain @ jacobian) @ predicted.covariance
    log_likelihood = gaussian_log_density(innovation, innovation_covariance, innovation_inverse)
    return GaussianState(mean, covariance), log_likelihood


class KalmanFilter(GaussianFilter):
    """Kalman filter for a linear motion model.

    The update linearises the measurement model around the predicted state. With a linear
    measurement model this is the standard Kalman filter; with a non-linear one it is the
    extended Kalman filter (EKF).
    """

    def __init__(self, motion: MotionModel, measurement: MeasurementModel) -> None:
        self._motion = motion
        self._measurement = measurement

    def predict(self, state: GaussianState) -> GaussianState:
        transition = self._motion.transition_matrix
        mean = state.mean @ transition.T
        covariance = transition @ state.covariance @ transition.T + self._motion.process_noise
        return GaussianState(mean, covariance)

    def update(
        self, predicted: GaussianState, measurement: FloatArray
    ) -> tuple[GaussianState, FloatArray]:
        return kalman_update(predicted, measurement, self._measurement)
