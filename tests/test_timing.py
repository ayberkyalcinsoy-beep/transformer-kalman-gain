"""Leg tables and hazards of a track set (datasets/timing.py)."""

import numpy as np
import pytest

from kalman_tracking.datasets import DatasetSpec, simulate_track_set
from kalman_tracking.datasets.timing import Legs, bin_edges, hazard
from kalman_tracking.models import PositionMeasurement
from kalman_tracking.simulation import FixedScenarioGenerator, Radar, Segment

# straight [0, 30), turn [30, 80), straight [80, 180), turn [180, 300) cut by the track end
FLIGHT = [Segment(30.0), Segment(50.0, 2.0), Segment(100.0), Segment(120.0, -1.0)]


def _set(segments, tracks=1):
    generator = FixedScenarioGenerator(segments, 150.0, 2.0)
    radar = Radar(PositionMeasurement(noise_std_m=250.0))
    return simulate_track_set(
        DatasetSpec("hand-made", generator, radar, tracks, 1, 30.0, rng_mode="sequential")
    )


def test_legs_carry_their_times_and_whether_they_end():
    legs = Legs.of(_set(FLIGHT, tracks=2))
    np.testing.assert_array_equal(legs.track, [0, 0, 0, 0, 1, 1, 1, 1])
    np.testing.assert_array_equal(legs.start_s, [0.0, 30.0, 80.0, 180.0] * 2)
    np.testing.assert_array_equal(legs.duration_s, [30.0, 50.0, 100.0, 120.0] * 2)
    np.testing.assert_array_equal(legs.turning, [False, True, False, True] * 2)
    np.testing.assert_array_equal(legs.ended, [True, True, True, False] * 2)
    np.testing.assert_array_equal(legs.first, [True, False, False, False] * 2)


def test_hazard_counts_time_at_risk_and_ends_per_bin():
    legs = Legs.of(_set(FLIGHT))
    on_legs = bin_edges(20.0, 120.0, open_end=True)
    np.testing.assert_array_equal(on_legs, [0, 20, 40, 60, 80, 100, 120, np.inf])
    straight = hazard(legs, False, "leg", on_legs)
    np.testing.assert_array_equal(straight.bin_start_s, [0, 20, 40, 60, 80, 100, 120])
    assert straight.last_edge_s == np.inf
    np.testing.assert_allclose(straight.exposure_s, [40, 30, 20, 20, 20, 0, 0])
    np.testing.assert_array_equal(straight.ends, [0, 1, 0, 0, 1, 0, 0])  # 100 s ends in (80, 100]
    turns = hazard(legs, True, "leg", on_legs)
    np.testing.assert_allclose(turns.exposure_s, [40, 40, 30, 20, 20, 20, 0])
    np.testing.assert_array_equal(turns.ends, [0, 0, 1, 0, 0, 0, 0])  # the cut turn does not end
    rate = turns.rate_per_s
    assert rate[2] == pytest.approx(1 / 30) and rate[0] == 0.0 and np.isnan(rate[-1])

    on_track = bin_edges(20.0, 300.0)
    assert on_track[-1] == 300.0 and len(on_track) == 16
    straight = hazard(legs, False, "track", on_track)
    np.testing.assert_allclose(straight.exposure_s[:10], [20, 10, 0, 0, 20, 20, 20, 20, 20, 0])
    assert np.flatnonzero(straight.ends).tolist() == [1, 8]  # at 30 s and at 180 s
    turns = hazard(legs, True, "track", on_track)
    assert turns.exposure_s.sum() == pytest.approx(170.0)
    assert np.flatnonzero(turns.ends).tolist() == [3]  # at 80 s


def test_a_flight_that_starts_in_a_turn():
    legs = Legs.of(_set([Segment(40.0, 3.0), Segment(260.0)]))
    np.testing.assert_array_equal(legs.turning, [True, False])
    np.testing.assert_array_equal(legs.ended, [True, False])
    assert hazard(legs, True, "leg", bin_edges(20.0, 40.0)).ends.tolist() == [0, 1]


def test_hazard_rejects_bad_bins_and_clocks():
    legs = Legs.of(_set(FLIGHT))
    for edges in ([0.0], [5.0, 10.0], [0.0, 10.0, 10.0], [[0.0, 1.0]]):
        with pytest.raises(ValueError, match="edges must rise from 0"):
            hazard(legs, False, "leg", edges)
    with pytest.raises(ValueError, match="unknown clock 'wall'"):
        hazard(legs, False, "wall", [0.0, 10.0])
    for width, end in ((0.0, 100.0), (10.0, 0.0), (float("nan"), 100.0), (10.0, float("inf"))):
        with pytest.raises(ValueError, match="positive width and end"):
            bin_edges(width, end)
