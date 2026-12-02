"""Simulated radar noise."""

import numpy as np

from kalman_tracking.models import PositionMeasurement
from kalman_tracking.simulation import Radar

NOISE_STD_M = 250.0


def _measure(seed: int, shape: tuple[int, ...]) -> np.ndarray:
    radar = Radar(PositionMeasurement(NOISE_STD_M))
    return radar.measure(np.zeros((*shape, 4)), np.random.default_rng(seed))


def test_noise_has_zero_mean_and_the_requested_standard_deviation():
    measurements = _measure(seed=1, shape=(2000, 50))
    assert measurements.shape == (2000, 50, 2)
    np.testing.assert_allclose(measurements.mean(axis=(0, 1)), 0.0, atol=3.0)
    np.testing.assert_allclose(measurements.std(axis=(0, 1)), NOISE_STD_M, rtol=0.01)


def test_noise_is_uncorrelated_between_axes_and_between_steps():
    measurements = _measure(seed=2, shape=(2000, 50))
    east, north = measurements[..., 0], measurements[..., 1]
    between_axes = np.corrcoef(east.ravel(), north.ravel())[0, 1]
    between_steps = np.corrcoef(east[:, :-1].ravel(), east[:, 1:].ravel())[0, 1]
    assert abs(between_axes) < 0.015
    assert abs(between_steps) < 0.015


def test_measurements_are_centred_on_the_true_position():
    radar = Radar(PositionMeasurement(NOISE_STD_M))
    states = np.tile([1000.0, -2000.0, 50.0, 60.0], (20000, 1))
    measurements = radar.measure(states, np.random.default_rng(3))
    np.testing.assert_allclose(measurements.mean(axis=0), [1000.0, -2000.0], atol=8.0)


def test_same_seed_gives_the_same_measurements():
    np.testing.assert_array_equal(_measure(seed=4, shape=(3, 10)), _measure(seed=4, shape=(3, 10)))


def test_batched_draw_equals_the_run_by_run_draws_of_the_original_script():
    truth = np.random.default_rng(5).normal(0.0, 1e4, (135, 4))
    radar = Radar(PositionMeasurement(NOISE_STD_M))
    batched = radar.measure(np.broadcast_to(truth, (5, 135, 4)), np.random.default_rng(42))
    rng = np.random.default_rng(42)
    run_by_run = np.stack([truth[:, :2] + rng.normal(0, NOISE_STD_M, (135, 2)) for _ in range(5)])
    np.testing.assert_array_equal(batched, run_by_run)
