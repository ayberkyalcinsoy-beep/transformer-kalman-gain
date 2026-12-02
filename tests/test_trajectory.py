"""The closed-form trajectory against geometry and an independent numerical integration."""

import numpy as np
import pytest

from kalman_tracking.simulation import FixedScenarioGenerator, Segment, Turn, simulate_segments
from kalman_tracking.state import POSITION, VELOCITY

PRELIMINARY = [Segment(60.0), Segment(60.0), Segment(60.0, 3.0), Segment(90.0)]
SEVERAL_TURNS = [
    Segment(20.0),
    Segment(40.0, 4.5),
    Segment(30.0),
    Segment(60.0, -4.5),
    Segment(10.0),
    Segment(40.0, 2.0),
]


def integrate_midpoint(segments, speed_mps, dt_s, substep_s=0.01):
    """Independent reference: small steps, each flown along the heading at its midpoint."""
    bounds = np.cumsum([segment.duration_s for segment in segments])
    rates = np.deg2rad([segment.turn_rate_dps for segment in segments])
    per_sample = int(round(dt_s / substep_s))
    x = y = heading = t = 0.0
    positions = [(x, y)]
    for _ in range(int(round(bounds[-1] / dt_s))):
        for _ in range(per_sample):
            middle_time = t + 0.5 * substep_s
            index = min(int(np.searchsorted(bounds, middle_time, side="right")), len(segments) - 1)
            middle_heading = heading + 0.5 * rates[index] * substep_s
            x += speed_mps * np.cos(middle_heading) * substep_s
            y += speed_mps * np.sin(middle_heading) * substep_s
            heading += rates[index] * substep_s
            t += substep_s
        positions.append((x, y))
    return np.array(positions)


@pytest.mark.parametrize(
    ("segments", "speed_mps"),
    [
        (PRELIMINARY, 110.0),
        (SEVERAL_TURNS, 250.0),
        # 5 s straight, then a 7 s turn: neither boundary falls on the 2 s sampling grid.
        ([Segment(5.0), Segment(7.0, 4.0)], 150.0),
    ],
)
def test_matches_independent_numerical_integration(segments, speed_mps):
    trajectory = simulate_segments(segments, speed_mps, dt_s=2.0)
    reference = integrate_midpoint(segments, speed_mps, dt_s=2.0)
    gap = np.linalg.norm(trajectory.states[:, POSITION] - reference, axis=1)
    assert gap.max() < 0.01  # 1 cm; the radar noise is 250 m


def test_straight_flight_is_a_line():
    trajectory = simulate_segments(
        [Segment(20.0)], 100.0, 2.0, initial_position_m=(5.0, -3.0), initial_heading_deg=90.0
    )
    np.testing.assert_allclose(trajectory.states[:, 0], 5.0, atol=1e-9)
    np.testing.assert_allclose(trajectory.states[:, 1], -3.0 + 100.0 * trajectory.times, atol=1e-9)
    velocity = np.tile([0.0, 100.0], (11, 1))
    np.testing.assert_allclose(trajectory.states[:, VELOCITY], velocity, atol=1e-9)


def test_speed_is_constant_also_in_turns():
    trajectory = simulate_segments(SEVERAL_TURNS, 250.0, 2.0)
    speed = np.linalg.norm(trajectory.states[:, VELOCITY], axis=1)
    np.testing.assert_allclose(speed, 250.0, rtol=1e-12)


def test_turn_follows_a_circle_of_radius_speed_over_rate():
    speed_mps, rate_dps = 110.0, 3.0
    trajectory = simulate_segments([Segment(60.0, rate_dps)], speed_mps, 2.0)
    radius = speed_mps / np.deg2rad(rate_dps)
    centre = np.array([0.0, radius])  # left turn from heading east: the centre is to the north
    distance = np.linalg.norm(trajectory.states[:, POSITION] - centre, axis=1)
    np.testing.assert_allclose(distance, radius, rtol=1e-12)


def test_heading_change_equals_rate_times_duration():
    trajectory = simulate_segments([Segment(60.0, 3.0)], 110.0, 2.0)
    np.testing.assert_allclose(trajectory.states[-1, VELOCITY], [-110.0, 0.0], atol=1e-9)


def test_full_circle_returns_to_the_start():
    trajectory = simulate_segments([Segment(120.0, 3.0)], 110.0, 2.0)
    np.testing.assert_allclose(trajectory.states[-1], trajectory.states[0], atol=1e-8)


@pytest.mark.parametrize(("rate_dps", "side"), [(3.0, 1.0), (-3.0, -1.0)])
def test_positive_rate_turns_left(rate_dps, side):
    trajectory = simulate_segments([Segment(30.0, rate_dps)], 110.0, 2.0)
    assert np.all(side * trajectory.states[1:, 1] > 0.0)  # heading east: left is north (+y)


def test_turn_rate_labels_and_turn_windows():
    trajectory = simulate_segments(PRELIMINARY, 110.0, 2.0)
    assert trajectory.sampling_interval_s == 2.0
    assert trajectory.turns == (Turn(120.0, 180.0, 3.0),)
    in_turn = (trajectory.times > 120.0) & (trajectory.times <= 180.0)
    np.testing.assert_array_equal(trajectory.turn_rates_dps != 0.0, in_turn)


def test_trajectory_arrays_are_read_only():
    trajectory = simulate_segments(PRELIMINARY, 110.0, 2.0)
    with pytest.raises(ValueError):
        trajectory.states[0, 0] = 1.0
    with pytest.raises(ValueError):
        trajectory.times[0] = 1.0


def test_invalid_scenarios_are_rejected():
    with pytest.raises(ValueError):
        Segment(0.0)
    with pytest.raises(ValueError):
        simulate_segments([], 110.0, 2.0)
    with pytest.raises(ValueError):
        simulate_segments([Segment(5.0)], 110.0, 2.0)  # 5 s is not a multiple of 2 s
    with pytest.raises(ValueError):
        simulate_segments([Segment(4.0)], -1.0, 2.0)
    with pytest.raises(ValueError):
        simulate_segments([Segment(4.0)], 110.0, 0.0)  # no sampling interval
    with pytest.raises(ValueError):
        Segment(10.0, float("nan"))


def test_fixed_scenario_is_deterministic_and_draws_no_random_numbers():
    generator = FixedScenarioGenerator(PRELIMINARY, 110.0, 2.0)
    rng = np.random.default_rng(0)
    first = generator.generate(rng)
    second = generator.generate(rng)
    np.testing.assert_array_equal(first.states, second.states)
    assert rng.standard_normal() == np.random.default_rng(0).standard_normal()
