"""The upper-bound reference: a Kalman filter that knows the legs every track flies."""

import numpy as np
import pytest

from kalman_tracking.filters import (
    GaussianState,
    KalmanFilter,
    ScheduledKalmanFilter,
    Tracker,
    TwoPointInitializer,
    flown_motion,
    known_maneuver_filter,
)
from kalman_tracking.models import ConstantVelocity, CoordinatedTurn, PositionMeasurement
from kalman_tracking.models.motion import white_noise_acceleration
from kalman_tracking.simulation import Segment, simulate_segments

DT_S = 2.0
MEASUREMENT = PositionMeasurement(250.0)
# Leg boundaries fall between the step times (3.3, 10.4, 15.4 s) and on one (18.0 s).
LEGS = (
    Segment(3.3, 0.0),
    Segment(7.1, 4.0),
    Segment(5.0, -2.5),
    Segment(2.6, 0.0),
    Segment(2.0, 3.0),
)


def _flight(legs=LEGS, speed_mps=180.0, heading_deg=30.0):
    trajectory = simulate_segments(legs, speed_mps, DT_S, (1000.0, -2000.0), heading_deg)
    return trajectory.times[1:], trajectory.states


def test_the_flown_motion_moves_the_true_state_exactly():
    times, states = _flight()
    transitions, _ = flown_motion(LEGS, times)
    moved = np.einsum("kij,kj->ki", transitions, states[:-1])
    np.testing.assert_allclose(moved, states[1:], rtol=0, atol=1e-8)


def test_a_step_inside_one_leg_is_that_legs_model():
    times, _ = _flight()
    transitions, noises = flown_motion(LEGS, times)
    turn = CoordinatedTurn(DT_S, 4.0, accel_std_mps2=1.0)  # step 3: (6, 8] s in the second leg
    np.testing.assert_allclose(transitions[3], turn.transition_matrix, rtol=0, atol=1e-12)
    np.testing.assert_allclose(noises[3], turn.process_noise, rtol=0, atol=1e-12)


def test_the_noise_of_a_split_step_is_carried_to_its_end():
    times, _ = _flight()
    _, noises = flown_motion(LEGS, times)
    straight = CoordinatedTurn(1.3, 0.0, accel_std_mps2=1.0)  # step 1: (2, 4] s, split at 3.3 s
    turn = CoordinatedTurn(0.7, 4.0, accel_std_mps2=1.0)
    expected = (
        turn.transition_matrix @ straight.process_noise @ turn.transition_matrix.T
        + turn.process_noise
    )
    np.testing.assert_allclose(noises[1], expected, rtol=1e-12, atol=1e-12)
    # Straight flight split in two pieces moves the state as the CV model of the whole step;
    # its noise is that of two independent accelerations, one per piece.
    split = (Segment(1.0, 0.0), Segment(1.0, 0.0), Segment(4.0, 0.0))
    transitions, noises = flown_motion(split, np.array([2.0, 4.0, 6.0]))
    half = ConstantVelocity(1.0, 1.0)
    np.testing.assert_allclose(transitions[0], ConstantVelocity(DT_S, 1.0).transition_matrix)
    np.testing.assert_allclose(
        noises[0],
        half.transition_matrix @ half.process_noise @ half.transition_matrix.T
        + half.process_noise,
        rtol=1e-12,
    )
    np.testing.assert_allclose(noises[1], white_noise_acceleration(DT_S, 1.0), rtol=1e-12)


def test_the_flown_motion_needs_legs_up_to_the_last_step():
    with pytest.raises(ValueError, match="legs end before"):
        flown_motion((Segment(5.0, 0.0),), np.array([2.0, 4.0, 6.0]))
    with pytest.raises(ValueError, match="legs end before"):
        flown_motion((), np.array([2.0]))
    with pytest.raises(ValueError, match="positive and increasing"):
        flown_motion(LEGS, np.array([2.0, 2.0]))
    with pytest.raises(ValueError, match="positive and increasing"):
        flown_motion(LEGS, np.array([0.0, 2.0]))


def _measurements(n_tracks, n_steps, seed=3):
    rng = np.random.default_rng(seed)
    return rng.normal(0.0, 300.0, (n_tracks, n_steps, 2)) + 50.0 * np.arange(n_steps)[:, None]


def test_a_cv_schedule_is_the_kalman_filter():
    model = ConstantVelocity(DT_S, 2.0)
    n_tracks, n_steps = 3, 12
    transitions = np.broadcast_to(model.transition_matrix, (n_tracks, n_steps, 4, 4))
    noises = np.broadcast_to(model.process_noise, (n_tracks, n_steps, 4, 4))
    scheduled = ScheduledKalmanFilter(transitions, noises, MEASUREMENT)
    kalman = KalmanFilter(model, MEASUREMENT)
    measurements = _measurements(n_tracks, n_steps)
    initial = GaussianState(np.array([0.0, 0.0, 20.0, 10.0]), np.diag([1e4, 1e4, 1e2, 1e2]))
    means, covariances = scheduled.estimate_gaussian(measurements, initial)
    expected_means, expected_covariances = kalman.estimate_gaussian(measurements, initial)
    np.testing.assert_allclose(means, expected_means, rtol=1e-12, atol=1e-9)
    np.testing.assert_allclose(covariances, expected_covariances, rtol=1e-12, atol=1e-9)
    np.testing.assert_array_equal(scheduled.estimate(measurements, initial), means)


def test_a_tracker_filters_the_tail_of_the_schedule():
    times, _ = _flight()
    filtered = known_maneuver_filter([LEGS, LEGS], times, 0.5, MEASUREMENT)
    measurements = _measurements(2, len(times))
    initializer = TwoPointInitializer(MEASUREMENT, DT_S)
    estimates = Tracker(filtered, initializer).track(measurements)
    transitions, noises = flown_motion(LEGS, times)
    state = initializer.initialize(measurements).state
    for step in range(2, len(times)):
        predicted = GaussianState(
            state.mean @ transitions[step].T,
            transitions[step] @ state.covariance @ transitions[step].T + 0.25 * noises[step],
        )
        state, _ = KalmanFilter(ConstantVelocity(DT_S, 0.0), MEASUREMENT).update(
            predicted, measurements[:, step]
        )
        np.testing.assert_allclose(estimates[:, step], state.mean, rtol=1e-12, atol=1e-9)


def test_each_track_has_its_own_schedule_and_a_slice_keeps_it():
    times, _ = _flight()
    other = (Segment(10.0, -5.0), Segment(10.0, 0.0))
    both = known_maneuver_filter([LEGS, other], times, 0.0, MEASUREMENT)
    tracker = Tracker(both, TwoPointInitializer(MEASUREMENT, DT_S))
    measurements = _measurements(2, len(times))
    estimates = tracker.track(measurements)
    for index, legs in enumerate([LEGS, other]):
        alone = known_maneuver_filter([legs], times, 0.0, MEASUREMENT)
        own = Tracker(alone, tracker.initializer).track(measurements[index : index + 1])
        sliced = tracker.for_tracks(slice(index, index + 1)).track(measurements[index : index + 1])
        np.testing.assert_array_equal(own, estimates[index : index + 1])
        np.testing.assert_array_equal(sliced, own)
    assert both.for_tracks(slice(1, 2)).n_tracks == 1 and both.n_steps == len(times)
    assert not np.allclose(estimates[0], estimates[1])


def test_a_tracker_of_any_other_estimator_stays_the_same_for_a_slice():
    tracker = Tracker(
        KalmanFilter(ConstantVelocity(DT_S, 1.0), MEASUREMENT),
        TwoPointInitializer(MEASUREMENT, DT_S),
    )
    assert tracker.for_tracks(slice(0, 1)) is tracker


def test_the_known_maneuvers_and_no_noise_beat_a_kalman_filter_in_a_turn():
    legs = (Segment(40.0, 0.0), Segment(60.0, 4.0), Segment(40.0, 0.0))
    times, states = _flight(legs)
    rng = np.random.default_rng(0)
    measurements = states[None, 1:, :2] + rng.normal(0.0, 250.0, (200, len(times), 2))
    initializer = TwoPointInitializer(MEASUREMENT, DT_S)
    known = Tracker(known_maneuver_filter([legs] * 200, times, 0.0, MEASUREMENT), initializer)
    kalman = Tracker(KalmanFilter(ConstantVelocity(DT_S, 11.6), MEASUREMENT), initializer)

    def rmse(tracker):
        errors = tracker.track(measurements)[:, 10:, :2] - states[None, 11:, :2]
        return float(np.sqrt(np.mean(np.sum(errors**2, axis=-1))))

    assert rmse(known) < 0.6 * rmse(kalman)


def test_schedule_errors():
    times, _ = _flight()
    with pytest.raises(ValueError, match="non-negative"):
        known_maneuver_filter([LEGS], times, -1.0, MEASUREMENT)
    with pytest.raises(ValueError, match="shape"):
        ScheduledKalmanFilter(np.zeros((2, 4, 4)), np.zeros((2, 4, 4)), MEASUREMENT)
    with pytest.raises(ValueError, match="do not match"):
        ScheduledKalmanFilter(np.zeros((2, 3, 4, 4)), np.zeros((2, 2, 4, 4)), MEASUREMENT)
    filtered = known_maneuver_filter([LEGS, LEGS], times, 1.0, MEASUREMENT)
    initial = GaussianState(np.zeros(4), np.eye(4))
    with pytest.raises(ValueError, match="covers 2 tracks"):
        filtered.estimate(_measurements(3, 4), initial)
    with pytest.raises(ValueError, match="covers 2 tracks"):
        filtered.estimate(_measurements(1, 4), initial)
    with pytest.raises(ValueError, match="schedule has 10"):
        filtered.estimate(_measurements(2, 11), initial)
