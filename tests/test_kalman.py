"""Kalman filter: checked against theory, independently of the original script."""

import numpy as np
import pytest
from scipy.linalg import solve_discrete_are
from scipy.stats import multivariate_normal

from kalman_tracking.filters import GaussianState, KalmanFilter
from kalman_tracking.models import ConstantVelocity, PositionMeasurement

DT_S = 2.0
ACCEL_STD = 1.5
NOISE_STD = 250.0
INITIAL_MEAN = np.array([0.0, 0.0, 150.0, 50.0])
INITIAL_COVARIANCE = np.diag([250.0**2, 250.0**2, 20.0**2, 20.0**2])


@pytest.fixture
def models():
    return ConstantVelocity(DT_S, ACCEL_STD), PositionMeasurement(NOISE_STD)


@pytest.fixture
def kalman(models):
    return KalmanFilter(*models)


def test_covariance_converges_to_the_riccati_solution(kalman, models):
    motion, measurement = models
    transition, process_noise = motion.transition_matrix, motion.process_noise
    jacobian, noise = measurement.jacobian(INITIAL_MEAN), measurement.noise_covariance

    state = GaussianState(INITIAL_MEAN, INITIAL_COVARIANCE)
    for _ in range(500):
        predicted = kalman.predict(state)
        state, _ = kalman.update(predicted, np.zeros(2))

    steady_predicted = solve_discrete_are(transition.T, jacobian.T, process_noise, noise)
    innovation_covariance = jacobian @ steady_predicted @ jacobian.T + noise
    gain = steady_predicted @ jacobian.T @ np.linalg.inv(innovation_covariance)
    steady_updated = (np.eye(4) - gain @ jacobian) @ steady_predicted
    np.testing.assert_allclose(predicted.covariance, steady_predicted, rtol=1e-6)
    np.testing.assert_allclose(state.covariance, steady_updated, rtol=1e-6)


def test_log_likelihood_is_the_gaussian_density_of_the_measurement(kalman, models):
    _, measurement = models
    predicted = GaussianState(np.array([100.0, -50.0, 10.0, 5.0]), INITIAL_COVARIANCE)
    observed = np.array([400.0, 120.0])
    _, log_likelihood = kalman.update(predicted, observed)
    innovation_covariance = INITIAL_COVARIANCE[:2, :2] + measurement.noise_covariance
    expected = multivariate_normal(mean=[100.0, -50.0], cov=innovation_covariance).logpdf(observed)
    assert float(log_likelihood) == pytest.approx(expected, rel=1e-12)


def test_batch_estimate_equals_track_by_track(kalman):
    measurements = np.random.default_rng(0).normal(0.0, 300.0, (6, 40, 2))
    initial = GaussianState(INITIAL_MEAN, INITIAL_COVARIANCE)
    batch = kalman.estimate(measurements, initial)
    assert batch.shape == (6, 40, 4)
    for track in range(6):
        np.testing.assert_allclose(
            batch[track], kalman.estimate(measurements[track], initial), rtol=0, atol=1e-8
        )


def test_filter_is_consistent_on_data_from_its_own_model(kalman, models):
    """Matched-model test: on data drawn from the filter's own model the Kalman filter is
    optimal, so its actual errors must agree with the covariance it computes."""
    motion, _ = models
    n_tracks, n_steps = 4000, 60
    rng = np.random.default_rng(2026)
    noise_gain = np.array([[DT_S**2 / 2, 0], [0, DT_S**2 / 2], [DT_S, 0], [0, DT_S]])

    state = INITIAL_MEAN + rng.standard_normal((n_tracks, 4)) * np.sqrt(np.diag(INITIAL_COVARIANCE))
    truth = []
    for _ in range(n_steps):
        acceleration = ACCEL_STD * rng.standard_normal((n_tracks, 2))
        state = state @ motion.transition_matrix.T + acceleration @ noise_gain.T
        truth.append(state)
    truth = np.stack(truth, axis=1)
    measurements = truth[..., :2] + NOISE_STD * rng.standard_normal((n_tracks, n_steps, 2))

    estimate = GaussianState(INITIAL_MEAN, INITIAL_COVARIANCE)
    nees = []  # normalised estimation error squared, per step and track
    for step in range(n_steps):
        estimate, _ = kalman.update(kalman.predict(estimate), measurements[:, step])
        error = estimate.mean - truth[:, step]
        nees.append(np.einsum("ni,ij,nj->n", error, np.linalg.inv(estimate.covariance), error))
    nees = np.array(nees)

    # A consistent filter has an average NEES equal to the state dimension (4).
    assert nees.mean() == pytest.approx(4.0, rel=0.02)
    np.testing.assert_allclose(nees.mean(axis=1), 4.0, rtol=0.1)
    # The position RMSE it actually achieves matches the one its covariance promises.
    measured = np.sqrt(np.mean(np.sum(error[:, :2] ** 2, axis=1)))
    promised = np.sqrt(estimate.covariance[0, 0] + estimate.covariance[1, 1])
    assert measured == pytest.approx(promised, rel=0.05)
