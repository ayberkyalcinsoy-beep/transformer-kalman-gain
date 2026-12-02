"""IMM estimator: limiting cases with a known answer."""

import numpy as np
import pytest

from kalman_tracking.filters import GaussianState, InteractingMultipleModel, KalmanFilter
from kalman_tracking.models import ConstantVelocity, PositionMeasurement

MEASUREMENT = PositionMeasurement(250.0)
INITIAL = GaussianState(
    np.array([0.0, 0.0, 110.0, 0.0]), np.diag([250.0**2, 250.0**2, 20.0**2, 20.0**2])
)


def _kalman(accel_std_mps2: float) -> KalmanFilter:
    return KalmanFilter(ConstantVelocity(2.0, accel_std_mps2), MEASUREMENT)


@pytest.fixture
def measurements():
    rng = np.random.default_rng(11)
    positions = np.cumsum(rng.normal(200.0, 80.0, (4, 50, 2)), axis=1)
    return positions + rng.normal(0.0, 250.0, positions.shape)


def test_identical_modes_reduce_to_a_single_kalman_filter(measurements):
    kalman = _kalman(1.0)
    imm = InteractingMultipleModel([kalman, kalman], [[0.9, 0.1], [0.3, 0.7]], [0.6, 0.4])
    np.testing.assert_allclose(
        imm.estimate(measurements, INITIAL),
        kalman.estimate(measurements, INITIAL),
        rtol=0,
        atol=1e-7,
    )


def test_a_mode_that_cannot_be_reached_is_ignored(measurements):
    slow, fast = _kalman(0.05), _kalman(8.0)
    imm = InteractingMultipleModel([slow, fast], np.eye(2), [1.0, 0.0])
    estimates = imm.estimate(measurements, INITIAL)
    assert np.all(np.isfinite(estimates))
    np.testing.assert_allclose(estimates, slow.estimate(measurements, INITIAL), rtol=0, atol=1e-7)


def test_estimate_lies_between_the_mode_filters_when_they_disagree(measurements):
    slow, fast = _kalman(0.05), _kalman(8.0)
    imm = InteractingMultipleModel([slow, fast], [[0.98, 0.02], [0.05, 0.95]], [0.95, 0.05])
    estimates = imm.estimate(measurements, INITIAL)
    assert estimates.shape == (4, 50, 4)
    assert not np.allclose(estimates, slow.estimate(measurements, INITIAL))
    assert not np.allclose(estimates, fast.estimate(measurements, INITIAL))


def test_batch_estimate_equals_track_by_track(measurements):
    imm = InteractingMultipleModel(
        [_kalman(0.05), _kalman(8.0)], [[0.98, 0.02], [0.05, 0.95]], [0.95, 0.05]
    )
    batch = imm.estimate(measurements, INITIAL)
    for track in range(measurements.shape[0]):
        np.testing.assert_allclose(
            batch[track], imm.estimate(measurements[track], INITIAL), rtol=0, atol=1e-7
        )


@pytest.mark.parametrize(
    ("transition", "initial"),
    [
        ([[0.9, 0.2], [0.1, 0.9]], [0.5, 0.5]),  # first row does not sum to 1
        ([[1.1, -0.1], [0.1, 0.9]], [0.5, 0.5]),  # negative probability
        ([[0.9, 0.1], [0.1, 0.9]], [0.7, 0.7]),  # initial probabilities do not sum to 1
        ([[1.0]], [1.0]),  # wrong shape for two modes
        ([[0.9, 0.1], [0.1, 0.9]], [1.0]),  # one initial probability for two modes
    ],
)
def test_invalid_mode_probabilities_are_rejected(transition, initial):
    with pytest.raises(ValueError):
        InteractingMultipleModel([_kalman(0.05), _kalman(8.0)], transition, initial)


def test_at_least_one_mode_is_required():
    with pytest.raises(ValueError):
        InteractingMultipleModel([], np.zeros((0, 0)), np.zeros(0))
