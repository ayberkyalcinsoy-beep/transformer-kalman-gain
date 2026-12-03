"""Kalman filter: checked against theory, independently of the original script."""

import numpy as np
import pytest
from scipy.linalg import solve_discrete_are
from scipy.stats import multivariate_normal

from kalman_tracking.datasets import checks
from kalman_tracking.datasets.checks import check_matched_model
from kalman_tracking.filters import GaussianState, KalmanFilter
from kalman_tracking.models import ConstantVelocity, PositionMeasurement
from kalman_tracking.simulation import Radar
from kalman_tracking.simulation.stochastic import covariance_root, simulate_linear_gaussian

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


def test_filter_is_consistent_and_best_on_data_from_its_own_model(models):
    """Matched-model test (PLAN.md, Faz 1): on tracks drawn from the filter's own model and
    measured by the simulated radar, the Kalman filter is the optimal estimator. Its actual
    errors must agree with the covariance it computes, and filters that assume a different
    process noise must do worse."""
    motion, measurement = models
    result = check_matched_model(
        motion,
        measurement,
        GaussianState(INITIAL_MEAN, INITIAL_COVARIANCE),
        n_tracks=4000,
        n_steps=60,
        rng=np.random.default_rng(2026),
        alternatives={
            "less process noise": ConstantVelocity(DT_S, ACCEL_STD / 2),
            "more process noise": ConstantVelocity(DT_S, ACCEL_STD * 2),
        },
    )
    assert result.passed, result.details
    # A consistent filter has an average NEES equal to the state dimension (4).
    assert result.details["nees_mean"] == pytest.approx(4.0, rel=0.02)
    low, high = result.details["nees_step_mean_range"]
    assert 4.0 * 0.9 <= low <= high <= 4.0 * 1.1
    # The position RMSE it achieves matches the one its covariance promises.
    measured = result.details["last_step_rmse_measured_m"]
    assert measured == pytest.approx(result.details["last_step_rmse_promised_m"], rel=0.05)
    rmse_m = result.details["rmse_m"]
    assert rmse_m["matched"] < min(rmse_m["less process noise"], rmse_m["more process noise"])


def test_matched_model_check_fails_when_the_radar_is_noisier_than_assumed(models, monkeypatch):
    motion, measurement = models
    noisier = Radar(PositionMeasurement(2 * NOISE_STD))
    monkeypatch.setattr(checks, "Radar", lambda model: noisier)
    result = check_matched_model(
        motion,
        measurement,
        GaussianState(INITIAL_MEAN, INITIAL_COVARIANCE),
        n_tracks=500,
        n_steps=30,
        rng=np.random.default_rng(1),
    )
    assert not result.passed and result.details["nees_mean"] > 8.0


def test_covariance_root_handles_singular_covariances():
    process_noise = ConstantVelocity(DT_S, ACCEL_STD).process_noise
    root = covariance_root(process_noise)
    np.testing.assert_allclose(root @ root.T, process_noise, atol=1e-12)
    with pytest.raises(ValueError, match="positive semi-definite"):
        covariance_root(np.diag([1.0, -1.0]))


def test_simulated_tracks_follow_the_model_statistics(models):
    motion, _ = models
    n_tracks = 20000
    states = simulate_linear_gaussian(
        motion, INITIAL_MEAN, INITIAL_COVARIANCE, n_tracks, 2, np.random.default_rng(3)
    )
    transition = motion.transition_matrix
    mean = transition @ INITIAL_MEAN
    covariance = transition @ INITIAL_COVARIANCE @ transition.T + motion.process_noise
    standard_error = np.sqrt(np.diag(covariance) / n_tracks)
    assert np.all(np.abs(states[:, 0].mean(axis=0) - mean) <= 4 * standard_error)
    # Standard error of a sample covariance entry: sqrt((S_ii S_jj + S_ij^2) / n).
    variances = np.diag(covariance)
    entry_error = np.sqrt((np.outer(variances, variances) + covariance**2) / n_tracks)
    assert np.all(np.abs(np.cov(states[:, 0].T) - covariance) <= 4 * entry_error)
