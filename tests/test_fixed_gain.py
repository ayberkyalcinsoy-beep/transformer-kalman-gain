"""Settled Kalman gain K0 and the Kalman filter with that fixed gain."""

import numpy as np
import pytest

from kalman_tracking.experiments.config import ConfigError
from kalman_tracking.experiments.factory import ESTIMATORS
from kalman_tracking.filters import (
    FixedGainFilter,
    GaussianState,
    KalmanFilter,
    measurement_matrix,
    steady_state_gain,
)
from kalman_tracking.models import ConstantVelocity, CoordinatedTurn, PositionMeasurement
from kalman_tracking.models.measurement import MeasurementModel

DT_S = 2.0
NOISE = PositionMeasurement(250.0)


class _RangeOnly(MeasurementModel):
    """A non-linear measurement model: H depends on the state."""

    @property
    def noise_covariance(self):
        return np.eye(1)

    def observe(self, states):
        return np.linalg.norm(states[..., :2], axis=-1, keepdims=True)

    def jacobian(self, states):
        return np.zeros((1, 4))


def _tracks(n_tracks=5, n_steps=30, seed=0):
    """Straight tracks with 250 m measurement noise."""
    rng = np.random.default_rng(seed)
    times = DT_S * np.arange(1, n_steps + 1)
    velocity = rng.uniform(-200.0, 200.0, (n_tracks, 1, 2))
    truth = rng.uniform(-5e4, 5e4, (n_tracks, 1, 2)) + velocity * times[None, :, None]
    return truth + rng.normal(0.0, 250.0, truth.shape)


@pytest.mark.parametrize("accel_std", [0.5, 6.0, 11.6])
def test_steady_state_gain_is_where_the_kalman_gain_converges(accel_std):
    motion = ConstantVelocity(DT_S, accel_std)
    kalman = KalmanFilter(motion, NOISE)
    state = GaussianState(np.zeros(4), np.diag([250.0**2, 250.0**2, 100.0**2, 100.0**2]))
    for _ in range(800):
        predicted = kalman.predict(state)
        state, _ = kalman.update(predicted, np.zeros(2))
    jacobian = measurement_matrix(NOISE, 4)
    innovation = jacobian @ predicted.covariance @ jacobian.T + NOISE.noise_covariance
    converged = predicted.covariance @ jacobian.T @ np.linalg.inv(innovation)
    np.testing.assert_allclose(steady_state_gain(motion, NOISE), converged, rtol=1e-6, atol=1e-12)


def test_alpha_beta_values_of_the_tuned_filter():
    """The gain of "KF, best q" is that of an alpha-beta filter with alpha = 0.455 and
    beta = 0.137 (Kalata's tracking index 11.6 * 2^2 / 250 = 0.186)."""
    gain = steady_state_gain(ConstantVelocity(DT_S, 11.6), NOISE)
    np.testing.assert_allclose(np.diag(gain[:2]), 0.4548, atol=5e-4)
    np.testing.assert_allclose(np.diag(gain[2:]) * DT_S, 0.1369, atol=5e-4)
    assert gain[0, 1] == gain[1, 0] == gain[2, 1] == gain[3, 0] == 0.0


def test_fixed_gain_filter_equals_a_kalman_filter_that_starts_settled():
    """A Kalman filter that starts with its settled covariance keeps the gain K0, so it gives
    the same estimates as the fixed-gain filter."""
    motion = ConstantVelocity(DT_S, 11.6)
    gain = steady_state_gain(motion, NOISE)
    kalman = KalmanFilter(motion, NOISE)
    settled = GaussianState(np.zeros(4), np.diag([1e8, 1e8, 1e6, 1e6]))
    for _ in range(800):
        settled, _ = kalman.update(kalman.predict(settled), np.zeros(2))
    measurements = _tracks()
    start = GaussianState(np.zeros((5, 4)), settled.covariance)
    start.mean[:, :2] = measurements[:, 0]
    np.testing.assert_allclose(
        FixedGainFilter(motion, NOISE, gain).estimate(measurements, start),
        kalman.estimate(measurements, start),
        rtol=0,
        atol=1e-6,
    )


def test_fixed_gain_filter_broadcasts_one_start_over_tracks():
    motion = ConstantVelocity(DT_S, 6.0)
    fixed = FixedGainFilter(motion, NOISE, steady_state_gain(motion, NOISE))
    measurements = _tracks(n_tracks=4).reshape(2, 2, 30, 2)
    start = GaussianState(np.array([0.0, 0.0, 100.0, 0.0]), np.eye(4))
    estimates = fixed.estimate(measurements, start)
    assert estimates.shape == (2, 2, 30, 4)
    np.testing.assert_allclose(estimates[1, 0], fixed.estimate(measurements[1, 0], start))
    assert not fixed.gain.flags.writeable


def test_errors():
    motion = ConstantVelocity(DT_S, 1.0)
    with pytest.raises(ValueError, match="does not settle"):
        steady_state_gain(ConstantVelocity(DT_S, 0.0), NOISE)
    with pytest.raises(TypeError, match="linear"):
        steady_state_gain(motion, _RangeOnly())
    with pytest.raises(ValueError, match="shape"):
        FixedGainFilter(motion, NOISE, np.zeros((2, 4)))


def test_registered_as_fixed_gain_kalman():
    spec = {"type": "fixed_gain_kalman", "motion": {"type": "coordinated_turn",
                                                    "turn_rate_dps": 2.0, "accel_std_mps2": 3.0}}
    built = ESTIMATORS.build(spec, dt_s=4.0, measurement=NOISE)
    assert isinstance(built, FixedGainFilter)
    expected = steady_state_gain(CoordinatedTurn(4.0, 2.0, 3.0), NOISE)
    np.testing.assert_allclose(built.gain, expected)
    with pytest.raises(ConfigError):
        ESTIMATORS.build({"type": "fixed_gain_kalman"}, dt_s=2.0, measurement=NOISE)
