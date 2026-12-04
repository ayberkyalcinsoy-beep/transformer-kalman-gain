"""The random-maneuver generators of data v1 and v2: ranges, the lateral-acceleration limit,
shares, the timing of the turns, determinism."""

import math

import numpy as np
import pytest

from kalman_tracking.simulation import MemorylessManeuverGenerator, RandomManeuverGenerator
from kalman_tracking.simulation.maneuvers import STANDARD_GRAVITY_MPS2

SETTINGS = {
    "duration_s": 300.0,
    "dt_s": 2.0,
    "speed_mps": (100.0, 250.0),
    "turn_rate_dps": (1.0, 5.0),
    "turn_duration_s": (10.0, 60.0),
    "first_leg_s": (30.0, 60.0),
    "straight_leg_s": (20.0, 80.0),
    "straight_only_probability": 0.1,
    "max_lateral_accel_g": 2.0,
    "initial_range_m": (20000.0, 150000.0),
}


def make(**changes):
    return RandomManeuverGenerator(**{**SETTINGS, **changes})


def draw(generator, count, seed=0):
    rng = np.random.default_rng(seed)
    return [generator.generate(rng) for _ in range(count)]


def test_tracks_stay_within_the_configured_ranges():
    for trajectory in draw(make(), 400):
        assert 100.0 <= trajectory.speed_mps <= 250.0
        assert 20000.0 <= np.linalg.norm(trajectory.states[0, :2]) <= 150000.0
        assert 0.0 <= trajectory.initial_heading_deg < 360.0
        assert len(trajectory.times) == 151 and trajectory.times[-1] == 300.0
        legs = trajectory.segments
        assert sum(leg.duration_s for leg in legs) == pytest.approx(300.0, abs=1e-9)
        if len(legs) == 1:
            assert legs[0].turn_rate_dps == 0.0
            continue
        assert 30.0 <= legs[0].duration_s <= 60.0  # the first turn starts 30-60 s in
        for index, leg in enumerate(legs[1:], start=1):
            turning = index % 2 == 1
            assert (leg.turn_rate_dps != 0.0) == turning  # straight legs and turns alternate
            low, high = (10.0, 60.0) if turning else (20.0, 80.0)
            assert leg.duration_s <= high
            if index < len(legs) - 1:  # only the last leg may be cut short by the track end
                assert leg.duration_s >= low
            if turning:
                assert 1.0 <= abs(leg.turn_rate_dps) <= 5.0


def test_initial_velocity_points_along_the_initial_heading():
    for trajectory in draw(make(), 20):
        heading = math.radians(trajectory.initial_heading_deg)
        expected = trajectory.speed_mps * np.array([math.cos(heading), math.sin(heading)])
        np.testing.assert_allclose(trajectory.states[0, 2:], expected, rtol=1e-12)


def test_turn_rate_limit_follows_the_lateral_acceleration_limit():
    generator = make()
    assert generator.max_lateral_accel_mps2 == pytest.approx(2.0 * STANDARD_GRAVITY_MPS2)
    assert generator.max_turn_rate_dps(100.0) == 5.0  # the configured maximum binds
    assert generator.max_turn_rate_dps(250.0) == pytest.approx(4.495, abs=1e-3)
    # 5 deg/s is possible up to about 225 m/s (PLAN.md, Faz 1)
    assert generator.max_turn_rate_dps(224.7) == 5.0
    assert generator.max_turn_rate_dps(224.8) < 5.0


def test_lateral_acceleration_never_exceeds_the_limit_but_reaches_it():
    generator = make(speed_mps=(240.0, 250.0))
    worst = max(
        trajectory.speed_mps * math.radians(abs(leg.turn_rate_dps))
        for trajectory in draw(generator, 300)
        for leg in trajectory.segments
    )
    limit = 2.0 * STANDARD_GRAVITY_MPS2
    assert worst <= limit * (1.0 + 1e-12)
    assert worst > 0.97 * limit


def test_turn_rates_are_uniform_up_to_the_limit():
    generator = make(speed_mps=(250.0, 250.0))
    rates = np.array(
        [abs(leg.turn_rate_dps) for t in draw(generator, 1000) for leg in t.segments[1::2]]
    )
    top = generator.max_turn_rate_dps(250.0)
    assert rates.min() >= 1.0 and rates.max() <= top
    # uniform on [1, top]: mean (1 + top) / 2, standard error (top - 1) / sqrt(12 n)
    assert abs(rates.mean() - 0.5 * (1.0 + top)) <= 4 * (top - 1.0) / math.sqrt(12 * len(rates))


@pytest.mark.parametrize("probability", [0.0, 0.3, 1.0])
def test_share_of_tracks_without_a_turn(probability):
    count = 2000
    straight = sum(
        len(t.segments) == 1 for t in draw(make(straight_only_probability=probability), count)
    )
    allowed = 4 * math.sqrt(count * probability * (1.0 - probability))
    assert abs(straight - probability * count) <= allowed


def test_left_and_right_turns_are_equally_likely():
    rates = [leg.turn_rate_dps for t in draw(make(), 1000) for leg in t.segments[1::2]]
    left = np.mean(np.array(rates) > 0.0)
    assert abs(left - 0.5) <= 4 * math.sqrt(0.25 / len(rates))


def test_same_seed_gives_the_same_track():
    generator = make()
    first, again = (generator.generate(np.random.default_rng(5)) for _ in range(2))
    other = generator.generate(np.random.default_rng(6))
    np.testing.assert_array_equal(first.states, again.states)
    assert first.segments == again.segments
    assert not np.array_equal(first.states, other.states)


def test_other_sampling_interval_and_a_start_at_the_radar():
    trajectory = make(dt_s=4.0, initial_range_m=(0.0, 0.0)).generate(np.random.default_rng(1))
    assert len(trajectory.times) == 76 and trajectory.sampling_interval_s == 4.0
    np.testing.assert_array_equal(trajectory.states[0, :2], [0.0, 0.0])


def test_faster_turns_need_a_higher_limit():
    with pytest.raises(ValueError, match="allows at most 4.495 deg/s"):
        make(turn_rate_dps=(5.0, 8.0))  # 2 g allows only 4.5 deg/s at 250 m/s
    assert make(turn_rate_dps=(5.0, 8.0), max_lateral_accel_g=3.0).max_turn_rate_dps(250.0) > 6.7


@pytest.mark.parametrize(
    "changes",
    [
        {"dt_s": 0.0},
        {"dt_s": float("nan")},
        {"duration_s": 301.0},  # not a whole number of steps
        {"duration_s": 2.0},  # a single step
        {"straight_only_probability": 1.5},
        {"max_lateral_accel_g": 0.0},
        {"speed_mps": (250.0, 100.0)},  # low above high
        {"speed_mps": (0.0, 100.0)},  # speeds must be positive
        {"turn_rate_dps": (1.0, 5.0, 6.0)},  # not [low, high]
        {"turn_duration_s": (float("nan"), 60.0)},
        {"initial_range_m": (-1.0, 10.0)},
    ],
)
def test_invalid_settings_are_rejected(changes):
    with pytest.raises(ValueError):
        make(**changes)


MEMORYLESS = {
    "duration_s": 300.0,
    "dt_s": 2.0,
    "speed_mps": (100.0, 250.0),
    "turn_rate_dps": (1.0, 5.0),
    "mean_straight_s": 65.0,
    "mean_turn_s": 35.0,
    "max_lateral_accel_g": 2.0,
    "initial_range_m": (20000.0, 150000.0),
}


def make_memoryless(**changes):
    return MemorylessManeuverGenerator(**{**MEMORYLESS, **changes})


def test_memoryless_tracks_stay_within_the_configured_ranges():
    generator = make_memoryless()
    starts_in_turn = 0
    for trajectory in draw(generator, 400):
        assert 100.0 <= trajectory.speed_mps <= 250.0
        assert 20000.0 <= np.linalg.norm(trajectory.states[0, :2]) <= 150000.0
        assert 0.0 <= trajectory.initial_heading_deg < 360.0
        assert len(trajectory.times) == 151 and trajectory.times[-1] == 300.0
        legs = trajectory.segments
        assert sum(leg.duration_s for leg in legs) == pytest.approx(300.0, abs=1e-9)
        turning = [leg.turn_rate_dps != 0.0 for leg in legs]
        assert all(a != b for a, b in zip(turning, turning[1:], strict=False))  # they alternate
        starts_in_turn += turning[0]
        top = generator.max_turn_rate_dps(trajectory.speed_mps)
        assert all(1.0 <= abs(leg.turn_rate_dps) <= top for leg in legs if leg.turn_rate_dps)
    assert 0 < starts_in_turn < 400  # tracks start straight and in a turn


def test_a_memoryless_track_starts_in_a_turn_with_the_long_run_turn_share():
    generator = make_memoryless()
    assert generator.turn_share == pytest.approx(0.35)
    assert (generator.mean_straight_s, generator.mean_turn_s) == (65.0, 35.0)
    count = 4000
    in_turn = sum(t.segments[0].turn_rate_dps != 0.0 for t in draw(generator, count, seed=1))
    p = generator.turn_share
    assert abs(in_turn - p * count) <= 4 * math.sqrt(count * p * (1.0 - p))


def test_memoryless_track_has_no_turn_with_the_predicted_chance():
    generator = make_memoryless(duration_s=60.0)  # short, so that tracks without a turn are many
    p = generator.no_turn_probability
    assert p == pytest.approx(0.65 * math.exp(-60.0 / 65.0))
    count = 3000
    none = sum(len(t.segments) == 1 and not t.segments[0].turn_rate_dps
               for t in draw(generator, count, seed=2))
    assert abs(none - p * count) <= 4 * math.sqrt(count * p * (1.0 - p))


def _legs_of_one_long_flight(seed=3):
    """One flight of 200,000 s: thousands of legs, and only its first and last are cut."""
    trajectory = make_memoryless(duration_s=200000.0).generate(np.random.default_rng(seed))
    legs = trajectory.segments
    return {turning: np.array([leg.duration_s for leg in legs[1:-1]
                               if (leg.turn_rate_dps != 0.0) == turning])
            for turning in (False, True)}


@pytest.mark.parametrize(("turning", "mean"), [(False, 65.0), (True, 35.0)])
def test_memoryless_legs_last_exponential_times_of_the_configured_means(turning, mean):
    durations = _legs_of_one_long_flight()[turning]
    count = len(durations)
    assert count > 1500
    assert abs(durations.mean() / mean - 1.0) <= 4 / math.sqrt(count)
    # an exponential time outlasts its mean with chance exp(-1) ...
    share = np.mean(durations > mean)
    q = math.exp(-1.0)
    assert abs(share - q) <= 4 * math.sqrt(q * (1.0 - q) / count)
    # ... and without memory: a leg that has lasted 30 s outlasts 30 s more than its mean with
    # the same chance; the uniform durations of v1 fail this
    old = durations[durations > 30.0]
    share = np.mean(old > 30.0 + mean)
    assert abs(share - q) <= 4 * math.sqrt(q * (1.0 - q) / len(old))


class _FirstExponentialIsZero:
    """A random generator whose first exponential draw is exactly zero."""

    def __init__(self, seed):
        self._rng = np.random.default_rng(seed)
        self._zero = True

    def exponential(self, scale):
        if self._zero:
            self._zero = False
            return 0.0
        return self._rng.exponential(scale)

    def __getattr__(self, name):
        return getattr(self._rng, name)


def test_a_zero_duration_draw_still_gives_a_leg_with_a_duration():
    trajectory = make_memoryless().generate(_FirstExponentialIsZero(4))
    assert 0.0 < trajectory.segments[0].duration_s <= 1e-9
    assert sum(leg.duration_s for leg in trajectory.segments) == pytest.approx(300.0, abs=1e-9)


def test_memoryless_same_seed_gives_the_same_track():
    generator = make_memoryless()
    first, again = (generator.generate(np.random.default_rng(5)) for _ in range(2))
    other = generator.generate(np.random.default_rng(6))
    np.testing.assert_array_equal(first.states, again.states)
    assert first.segments == again.segments
    assert not np.array_equal(first.states, other.states)


@pytest.mark.parametrize(
    "changes",
    [
        {"mean_straight_s": 0.0},
        {"mean_straight_s": -65.0},
        {"mean_turn_s": float("nan")},
        {"mean_turn_s": float("inf")},
        {"dt_s": 0.0},
        {"turn_rate_dps": (5.0, 8.0)},  # 2 g allows only 4.5 deg/s at 250 m/s
    ],
)
def test_invalid_memoryless_settings_are_rejected(changes):
    with pytest.raises(ValueError):
        make_memoryless(**changes)

