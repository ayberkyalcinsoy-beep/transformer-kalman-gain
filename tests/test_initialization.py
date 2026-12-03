"""Two-point initialization and the Tracker that runs an estimator from it."""

import numpy as np
import pytest

from kalman_tracking.filters import (
    GaussianState,
    KalmanFilter,
    StateEstimator,
    Tracker,
    TwoPointInitializer,
)
from kalman_tracking.models import ConstantVelocity, PositionMeasurement

SIGMA = 250.0
T = 2.0


def test_estimates_of_the_first_two_steps():
    initializer = TwoPointInitializer(PositionMeasurement(SIGMA), T)
    measurements = np.array([[[100.0, 200.0], [340.0, 160.0], [9e9, 9e9]]])
    start = initializer.initialize(measurements)
    np.testing.assert_array_equal(start.means[0, 0], [100.0, 200.0, 0.0, 0.0])
    np.testing.assert_array_equal(start.means[0, 1], [340.0, 160.0, 120.0, -20.0])
    np.testing.assert_array_equal(start.state.mean, start.means[:, 1])
    assert initializer.n_measurements == 2


def test_covariance_has_the_two_point_blocks():
    covariance = TwoPointInitializer(PositionMeasurement(SIGMA), T).covariance
    variance = SIGMA**2
    expected = np.array(
        [
            [variance, 0, variance / T, 0],
            [0, variance, 0, variance / T],
            [variance / T, 0, 2 * variance / T**2, 0],
            [0, variance / T, 0, 2 * variance / T**2],
        ]
    )
    np.testing.assert_allclose(covariance, expected)


def test_covariance_matches_the_actual_error():
    """On straight flight the error of the start is the measurement noise only."""
    rng = np.random.default_rng(5)
    truth = np.array([[0.0, 0.0], [300.0, -100.0]])  # positions at steps 0 and 1
    noisy = truth + rng.normal(0.0, SIGMA, (200_000, 2, 2))
    initializer = TwoPointInitializer(PositionMeasurement(SIGMA), T)
    errors = initializer.initialize(noisy).state.mean - [300.0, -100.0, 150.0, -50.0]
    sample = errors.T @ errors / len(errors)
    np.testing.assert_allclose(sample, initializer.covariance, rtol=0.02, atol=0.02 * SIGMA**2 / T)


def test_first_step_has_no_velocity_information():
    start = TwoPointInitializer(PositionMeasurement(SIGMA), T).initialize(np.zeros((2, 2)))
    first = start.covariances[0]
    assert np.all(np.isinf(np.diag(first)[2:]))
    np.testing.assert_array_equal(np.diag(first)[:2], [SIGMA**2, SIGMA**2])


def test_batches_of_tracks():
    measurements = np.random.default_rng(1).normal(size=(3, 5, 6, 2))
    start = TwoPointInitializer(PositionMeasurement(SIGMA), T).initialize(measurements)
    assert start.means.shape == (3, 5, 2, 4)
    assert start.covariances.shape == (3, 5, 2, 4, 4)
    assert start.state.mean.shape == (3, 5, 4)


def test_needs_a_position_measurement_and_two_measurements():
    class Other(PositionMeasurement):
        pass

    TwoPointInitializer(Other(SIGMA), T)  # a subclass still reports the position
    with pytest.raises(TypeError):
        TwoPointInitializer(object(), T)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        TwoPointInitializer(PositionMeasurement(SIGMA), 0.0)
    with pytest.raises(ValueError):
        TwoPointInitializer(PositionMeasurement(SIGMA), T).initialize(np.zeros((1, 1, 2)))


@pytest.fixture
def measurements():
    rng = np.random.default_rng(3)
    positions = np.cumsum(rng.normal(150.0, 30.0, (4, 40, 2)), axis=1)
    return positions + rng.normal(0.0, SIGMA, positions.shape)


def test_tracker_filters_from_the_start(measurements):
    initializer = TwoPointInitializer(PositionMeasurement(SIGMA), T)
    kalman = KalmanFilter(ConstantVelocity(T, 2.0), PositionMeasurement(SIGMA))
    tracker = Tracker(kalman, initializer)
    estimates = tracker.track(measurements)
    start = initializer.initialize(measurements)
    np.testing.assert_array_equal(estimates[:, :2], start.means)
    np.testing.assert_array_equal(
        estimates[:, 2:], kalman.estimate(measurements[:, 2:], start.state)
    )
    means, covariances = tracker.track_gaussian(measurements)
    np.testing.assert_allclose(means, estimates, rtol=0, atol=1e-9)
    assert covariances.shape == (4, 40, 4, 4)
    np.testing.assert_array_equal(
        covariances[:, 1], np.broadcast_to(initializer.covariance, (4, 4, 4))
    )
    assert tracker.reports_covariance


def test_tracker_without_covariance(measurements):
    class MeanOnly(StateEstimator):
        def estimate(self, measurements, initial: GaussianState):
            steps = np.asarray(measurements).shape[-2]
            return np.broadcast_to(initial.mean[..., None, :], (*initial.mean.shape[:-1], steps, 4))

    tracker = Tracker(MeanOnly(), TwoPointInitializer(PositionMeasurement(SIGMA), T))
    assert tracker.track(measurements).shape == (4, 40, 4)
    assert not tracker.reports_covariance
    with pytest.raises(TypeError):
        tracker.track_gaussian(measurements)
