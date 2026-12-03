"""Coordinated-turn motion model: exact on a turning track, CV at zero rate."""

import math

import numpy as np
import pytest

from kalman_tracking.models import ConstantVelocity, CoordinatedTurn
from kalman_tracking.simulation import Segment
from kalman_tracking.simulation.trajectory import simulate_segments


def test_zero_rate_is_the_constant_velocity_model():
    turn, straight = CoordinatedTurn(2.0, 0.0, 1.5), ConstantVelocity(2.0, 1.5)
    np.testing.assert_array_equal(turn.transition_matrix, straight.transition_matrix)
    np.testing.assert_array_equal(turn.process_noise, straight.process_noise)


@pytest.mark.parametrize("rate_dps", [3.0, -3.0, 5.0, -1.2])
def test_transition_moves_a_turning_target_exactly(rate_dps):
    trajectory = simulate_segments(
        [Segment(60.0, rate_dps)], 180.0, 2.0, (1000.0, -2000.0), initial_heading_deg=35.0
    )
    model = CoordinatedTurn(2.0, rate_dps, 0.0)
    predicted = trajectory.states[:-1] @ model.transition_matrix.T
    np.testing.assert_allclose(predicted, trajectory.states[1:], rtol=0, atol=1e-6)


def test_positive_rate_turns_left():
    model = CoordinatedTurn(1.0, 90.0, 0.0)  # a quarter turn in one step
    velocity = (model.transition_matrix @ np.array([0.0, 0.0, 100.0, 0.0]))[2:]
    np.testing.assert_allclose(velocity, [0.0, 100.0], atol=1e-9)  # east turns to north


def test_speed_is_kept():
    state = np.array([0.0, 0.0, 120.0, -80.0])
    model = CoordinatedTurn(4.0, 4.5, 0.0)
    moved = np.linalg.matrix_power(model.transition_matrix, 7) @ state
    assert np.hypot(*moved[2:]) == pytest.approx(np.hypot(*state[2:]), rel=1e-12)


def test_small_rates_approach_the_constant_velocity_model():
    tiny = CoordinatedTurn(2.0, 1e-9, 0.0).transition_matrix
    np.testing.assert_allclose(tiny, ConstantVelocity(2.0, 0.0).transition_matrix, atol=1e-10)


def test_matrices_are_read_only():
    model = CoordinatedTurn(2.0, 3.0, 1.0)
    assert model.turn_rate_dps == 3.0
    with pytest.raises(ValueError):
        model.transition_matrix[0, 0] = 2.0
    with pytest.raises(ValueError):
        model.process_noise[0, 0] = 2.0


@pytest.mark.parametrize(
    "dt_s, rate_dps, accel", [(0.0, 3.0, 1.0), (2.0, math.nan, 1.0), (2.0, 3.0, -1.0)]
)
def test_invalid_settings_are_refused(dt_s, rate_dps, accel):
    with pytest.raises(ValueError):
        CoordinatedTurn(dt_s, rate_dps, accel)
