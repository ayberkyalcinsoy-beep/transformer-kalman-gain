"""The range and bearing stage, classical side (PLAN.md, Faz 7): the measurement model, the
wrapping of the bearing, the start, the EKF and the range-scaled fixed gain."""

import math

import numpy as np
import pytest

from kalman_tracking.experiments.factory import build_trackers
from kalman_tracking.filters import (
    FixedGainFilter,
    GaussianState,
    KalmanFilter,
    RangeScaledGainFilter,
    TwoPointInitializer,
    alpha_beta_gains,
    range_scaled_gain,
    steady_state_gain,
)
from kalman_tracking.models import (
    ConstantVelocity,
    PositionMeasurement,
    RangeBearingMeasurement,
    wrap_angle,
)
from kalman_tracking.simulation import Radar

RANGE_STD, BEARING_STD_DEG, T = 100.0, 0.2, 2.0
MODEL = RangeBearingMeasurement(RANGE_STD, BEARING_STD_DEG)


def _straight(start: tuple[float, float], velocity: tuple[float, float], n_steps: int) -> np.ndarray:
    times = T * np.arange(1, n_steps + 1)[:, None]
    states = np.empty((n_steps, 4))
    states[:, :2] = np.asarray(start) + times * np.asarray(velocity)
    states[:, 2:] = velocity
    return states


def test_wrap_angle_takes_every_angle_to_minus_pi_to_pi():
    angles = np.array([0.0, math.pi, -math.pi, 3 * math.pi, -2.5 * math.pi, math.radians(358.0)])
    wrapped = wrap_angle(angles)
    assert np.all(wrapped >= -math.pi) and np.all(wrapped < math.pi)
    np.testing.assert_allclose(np.cos(wrapped), np.cos(angles), atol=1e-12)
    np.testing.assert_allclose(np.sin(wrapped), np.sin(angles), atol=1e-12)
    assert wrapped[-1] == pytest.approx(math.radians(-2.0))


def test_the_bearing_difference_across_180_degrees_is_small():
    # measured just above -180 deg, predicted just below +180 deg: 2 deg apart, not 358
    measured = np.array([50_000.0, math.radians(-179.0)])
    predicted = np.array([50_100.0, math.radians(179.0)])
    residual = MODEL.residual(measured, predicted)
    assert residual[0] == pytest.approx(-100.0)
    assert residual[1] == pytest.approx(math.radians(2.0))


def test_range_and_bearing_of_a_state():
    states = np.array([[30_000.0, 40_000.0, 1.0, 2.0], [-10_000.0, -10_000.0, 0.0, 0.0]])
    observed = MODEL.observe(states)
    np.testing.assert_allclose(observed[0], [50_000.0, math.atan2(4.0, 3.0)])
    np.testing.assert_allclose(observed[1], [math.hypot(1e4, 1e4), math.radians(-135.0)])
    np.testing.assert_allclose(np.diag(MODEL.noise_covariance), [100.0**2, math.radians(0.2) ** 2])


def test_the_jacobian_is_the_derivative_of_the_measurement():
    rng = np.random.default_rng(0)
    states = rng.uniform(-150_000.0, 150_000.0, size=(20, 4))
    jacobian = MODEL.jacobian(states)
    step = 1e-3
    for component in range(4):
        shifted = states.copy()
        shifted[:, component] += step
        numeric = MODEL.residual(MODEL.observe(shifted), MODEL.observe(states)) / step
        np.testing.assert_allclose(jacobian[:, :, component], numeric, rtol=1e-5, atol=1e-12)


def test_the_radar_reports_bearings_in_range_with_the_right_noise():
    states = np.tile(np.array([-60_000.0, 1.0, 0.0, 0.0]), (40_000, 1))  # bearing near 180 deg
    measured = Radar(MODEL).measure(states, np.random.default_rng(1))
    assert np.all(measured[:, 1] >= -math.pi) and np.all(measured[:, 1] < math.pi)
    errors = MODEL.residual(measured, MODEL.observe(states))
    np.testing.assert_allclose(errors.std(axis=0), [RANGE_STD, math.radians(0.2)], rtol=0.02)
    assert np.abs(errors.mean(axis=0) / errors.std(axis=0)).max() < 0.03


def test_a_position_radar_is_unchanged_by_the_normalization():
    position = PositionMeasurement(250.0)
    states = np.random.default_rng(2).normal(size=(5, 4)) * 1e5
    first = Radar(position).measure(states, np.random.default_rng(3))
    clean = position.observe(states)
    noise = np.random.default_rng(3).standard_normal(clean.shape) * 250.0
    np.testing.assert_array_equal(first, clean + noise)


def test_the_converted_position_and_its_covariance():
    states = np.array([[0.0, 80_000.0, 0.0, 0.0]])
    positions, covariances = MODEL.position_of(MODEL.observe(states))
    np.testing.assert_allclose(positions, states[:, :2], atol=1e-8)
    rng = np.random.default_rng(4)
    noisy = Radar(MODEL).measure(np.repeat(states, 50_000, axis=0), rng)
    sample = np.cov(MODEL.position_of(noisy)[0].T)
    np.testing.assert_allclose(sample, covariances[0], rtol=0.03, atol=0.03 * RANGE_STD**2)
    # at the north the range error is along y and the bearing error along x
    assert covariances[0, 1, 1] == pytest.approx(RANGE_STD**2)
    assert covariances[0, 0, 0] == pytest.approx((80_000.0 * math.radians(0.2)) ** 2)


def test_the_two_point_start_from_range_and_bearing():
    truth = _straight((50_000.0, -20_000.0), (-150.0, 80.0), 2)
    measurements = MODEL.observe(truth)[None]
    start = TwoPointInitializer(MODEL, T).initialize(measurements)
    np.testing.assert_allclose(start.state.mean[0], truth[1], atol=1e-6)
    first_cov = MODEL.position_of(measurements[0, 0])[1]
    second_cov = MODEL.position_of(measurements[0, 1])[1]
    covariance = start.state.covariance[0]
    np.testing.assert_allclose(covariance[:2, :2], second_cov)
    np.testing.assert_allclose(covariance[:2, 2:], second_cov / T)
    np.testing.assert_allclose(covariance[2:, 2:], (first_cov + second_cov) / T**2)
    with pytest.raises(ValueError, match="its own covariance"):
        TwoPointInitializer(MODEL, T).covariance


def test_the_ekf_follows_a_noiseless_track_exactly():
    truth = _straight((40_000.0, 30_000.0), (-120.0, 160.0), 60)
    kalman = KalmanFilter(ConstantVelocity(T, 1.0), MODEL)
    initial = GaussianState(truth[0], np.diag([1e4, 1e4, 1e2, 1e2]))
    estimates = kalman.estimate(MODEL.observe(truth[1:]), initial)
    np.testing.assert_allclose(estimates, truth[1:], atol=1e-6)


def test_the_ekf_does_not_jump_where_the_bearing_crosses_180_degrees():
    # southward along x = -50 km: the bearing goes from +170 deg through 180 to -170 deg
    truth = _straight((-50_000.0, 9_000.0), (0.0, -150.0), 120)
    measurements = Radar(MODEL).measure(truth, np.random.default_rng(5))
    tracker = build_trackers(
        {"EKF": {"type": "kalman", "motion": {"type": "constant_velocity", "accel_std_mps2": 1.0}}},
        {"type": "range_bearing", "range_std_m": RANGE_STD, "bearing_std_deg": BEARING_STD_DEG},
        {"type": "two_point"},
        T,
    )["EKF"]
    estimates = tracker.track(measurements)
    errors = np.linalg.norm(estimates[:, :2] - truth[:, :2], axis=-1)
    crossing = np.flatnonzero(np.diff(np.sign(truth[:, 1])))[0]
    assert 10 < crossing < 110
    assert errors[10:].max() < 4 * 50_000.0 * math.radians(0.2)


@pytest.mark.parametrize("noise_std", [5.0, 100.0, 250.0, 600.0])
@pytest.mark.parametrize("accel_std", [0.5, 11.6])
def test_the_alpha_beta_gains_are_the_settled_kalman_gain(noise_std, accel_std):
    model = ConstantVelocity(T, accel_std)
    settled = steady_state_gain(model, PositionMeasurement(noise_std))
    alpha, beta = alpha_beta_gains(accel_std * T**2 / noise_std)
    assert alpha == pytest.approx(settled[0, 0], rel=1e-9)
    assert beta / T == pytest.approx(settled[2, 0], rel=1e-9)


def test_the_alpha_beta_gains_at_the_limits():
    alpha, beta = alpha_beta_gains(np.array([1e-12, 1e12]))
    np.testing.assert_allclose(alpha, [math.sqrt(2e-12), 1.0], rtol=1e-5)
    np.testing.assert_allclose(beta, [0.0, 2.0], atol=1e-11, rtol=1e-5)


def test_the_range_scaled_gain_is_the_settled_gain_of_each_axis():
    distances = np.array([2_000.0, 60_000.0, 150_000.0])
    gain = range_scaled_gain(distances, 11.6, T, MODEL)
    model = ConstantVelocity(T, 11.6)
    radial = steady_state_gain(model, PositionMeasurement(RANGE_STD))
    for index, distance in enumerate(distances):
        cross = steady_state_gain(model, PositionMeasurement(distance * math.radians(0.2)))
        expected = np.zeros((4, 2))
        expected[[0, 2], 0] = radial[[0, 2], 0]
        expected[[1, 3], 1] = cross[[1, 3], 1]
        np.testing.assert_allclose(gain[index], expected, rtol=1e-9)
    assert np.all(np.isfinite(range_scaled_gain(np.array([0.0]), 11.6, T, MODEL)))


def test_the_range_scaled_filter_on_a_radial_track_is_the_fixed_gain_filter():
    # eastward on the x axis with exact bearings: the local frame is the Cartesian one, the
    # cross-range innovation is zero, and the radial axis has the fixed noise of the range
    truth = _straight((40_000.0, 0.0), (200.0, 0.0), 50)
    rng = np.random.default_rng(6)
    measurements = MODEL.observe(truth[1:])
    measurements[:, 0] += RANGE_STD * rng.standard_normal(len(measurements))
    initial = GaussianState(truth[0], np.eye(4))
    scaled = RangeScaledGainFilter(11.6, T, MODEL).estimate(measurements, initial)
    model = ConstantVelocity(T, 11.6)
    position = PositionMeasurement(RANGE_STD)
    fixed = FixedGainFilter(model, position, steady_state_gain(model, position))
    on_axis = np.stack([measurements[:, 0], np.zeros(len(measurements))], axis=-1)
    expected = fixed.estimate(on_axis, initial)
    np.testing.assert_allclose(scaled[:, [0, 2]], expected[:, [0, 2]], rtol=1e-9, atol=1e-6)
    np.testing.assert_allclose(scaled[:, [1, 3]], 0.0, atol=1e-6)


def test_the_range_scaled_filter_turns_with_the_track():
    truth = _straight((30_000.0, 50_000.0), (-150.0, -60.0), 40)
    rng = np.random.default_rng(7)
    measurements = Radar(MODEL).measure(truth[1:], rng)
    initial = GaussianState(truth[0], np.eye(4))
    filter_ = RangeScaledGainFilter(11.6, T, MODEL)
    estimates = filter_.estimate(measurements, initial)
    angle = math.radians(140.0)
    turn = np.array([[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]])
    turned_start = np.concatenate([turn @ truth[0, :2], turn @ truth[0, 2:]])
    turned_measurements = MODEL.normalize(measurements + np.array([0.0, angle]))
    turned = filter_.estimate(turned_measurements, GaussianState(turned_start, np.eye(4)))
    np.testing.assert_allclose(turned[:, :2], estimates[:, :2] @ turn.T, atol=1e-5)
    np.testing.assert_allclose(turned[:, 2:], estimates[:, 2:] @ turn.T, atol=1e-7)


def test_the_classical_methods_run_on_range_and_bearing_tracks():
    truth = np.stack([_straight((60_000.0, 20_000.0), (-100.0, 150.0), 80)] * 3)
    measurements = Radar(MODEL).measure(truth, np.random.default_rng(8))
    motion = {"type": "constant_velocity", "accel_std_mps2": 2.0}
    trackers = build_trackers(
        {
            "EKF": {"type": "kalman", "motion": motion},
            "EKF-IMM": {
                "type": "imm",
                "modes": [motion, {"type": "coordinated_turn", "turn_rate_dps": 3.0, "accel_std_mps2": 2.0}],
                "sojourn_s": [100.0, 20.0],
            },
            "K0": {"type": "range_scaled_gain", "motion": motion},
        },
        {"type": "range_bearing", "range_std_m": RANGE_STD, "bearing_std_deg": BEARING_STD_DEG},
        {"type": "two_point"},
        T,
    )
    def rmse(positions: np.ndarray) -> float:
        return float(np.sqrt(np.mean(np.sum((positions[:, 10:] - truth[:, 10:, :2]) ** 2, -1))))

    raw = rmse(MODEL.position_of(measurements)[0])  # the measurements turned into positions
    for name, tracker in trackers.items():
        assert rmse(tracker.track(measurements)[..., :2]) < 0.8 * raw, name
