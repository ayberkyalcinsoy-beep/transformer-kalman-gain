"""Tests of the ADS-B pipeline of Phase 6 (kalman_tracking.realdata)."""

import math

import numpy as np
import pytest

from kalman_tracking.datasets import TURN, load_track_set, save_track_set
from kalman_tracking.experiments.factory import MEASUREMENT_MODELS
from kalman_tracking.realdata.cleaning import clean_points, continuous_runs
from kalman_tracking.realdata.geodesy import WGS84_A_M, WGS84_E2, geodetic_to_east_north
from kalman_tracking.realdata.pipeline import (
    FASTER,
    IN_RANGE,
    SLOWER,
    PipelineSettings,
    check_day_split,
    real_track_set,
    segments_of_flight,
    select_segments,
)
from kalman_tracking.realdata.raw import (
    FlightPoints,
    RawFlights,
    load_raw_flights,
    raw_flight_arrays,
    save_raw_flights,
)
from kalman_tracking.realdata.segments import (
    find_turns,
    interval_turn_rates_dps,
    legs_of,
    window_starts,
)
from kalman_tracking.realdata.smoothing import Smoothing, heading_rate_dps, path_residuals
from kalman_tracking.files import npz_bytes
from kalman_tracking.simulation import Radar, turn_windows

LAT0, LON0 = 48.7, 2.5
DAY_START_S = 1633564800.0  # 2021-10-07 00:00:00 UTC


def settings(**changes):
    values = dict(
        ground_speed_mps=25.0,
        max_gap_s=5.0,
        smoothing=Smoothing(step_s=1.0, window_s=15.0, polyorder=3),
        segment_s=300.0,
        sampling_interval_s=2.0,
        turn_threshold_dps=0.5,
        post_turn_window_s=30.0,
        speed_range_mps=(100.0, 250.0),
        max_across_m=100.0,
        burn_in_s=20.0,
    )
    values.update(changes)
    return PipelineSettings(**values)


def to_geodetic(east_m, north_m, lat0=LAT0, lon0=LON0):
    """Offsets back to latitude and longitude with the radii of curvature (good to well under
    a metre over the tens of kilometres of a test flight that stays near one latitude)."""
    phi0 = math.radians(lat0)
    meridian = WGS84_A_M * (1 - WGS84_E2) / (1 - WGS84_E2 * math.sin(phi0) ** 2) ** 1.5
    lat = lat0 + np.degrees(np.asarray(north_m) / meridian)
    phi = np.radians(lat)
    normal = WGS84_A_M / np.sqrt(1 - WGS84_E2 * np.sin(phi) ** 2)
    return lat, lon0 + np.degrees(np.asarray(east_m) / (normal * np.cos(phi)))


def flight(time_s, lat, lon, groundspeed=None, onground=None, name="f#0"):
    n = len(time_s)
    return FlightPoints(
        flight_id=name,
        source="test/source",
        icao24="abc123",
        callsign="TEST1",
        time_s=np.asarray(time_s, dtype=float),
        latitude_deg=np.asarray(lat, dtype=float),
        longitude_deg=np.asarray(lon, dtype=float),
        altitude_ft=np.full(n, 10000.0),
        groundspeed_mps=np.full(n, 150.0) if groundspeed is None else np.asarray(groundspeed),
        track_deg=np.full(n, 90.0),
        onground=np.zeros(n, dtype=bool) if onground is None else np.asarray(onground),
    )


def turning_path(times, speed=150.0, straight_s=120.0, rate_dps=3.0, turn_s=60.0):
    """East-north positions and velocities: east, a left turn of rate_dps, straight again."""
    rate = math.radians(rate_dps)
    t = np.asarray(times, dtype=float)
    heading = np.where(t < straight_s, 0.0, np.minimum(t - straight_s, turn_s) * rate)
    e, n = np.zeros_like(t), np.zeros_like(t)
    for i in range(1, len(t)):  # fine integration of the heading
        sub = np.linspace(t[i - 1], t[i], 41)
        h = np.where(sub < straight_s, 0.0, np.minimum(sub - straight_s, turn_s) * rate)
        e[i] = e[i - 1] + np.trapezoid(speed * np.cos(h), sub)
        n[i] = n[i - 1] + np.trapezoid(speed * np.sin(h), sub)
    return np.column_stack([e, n]), speed * np.column_stack([np.cos(heading), np.sin(heading)])


def test_east_north_offsets_match_the_radii_of_the_ellipsoid():
    assert np.allclose(geodetic_to_east_north(LAT0, LON0, LAT0, LON0), 0.0)
    # 0.01 degree at the equator: 1105.74 m along the meridian, 1113.19 m along the equator.
    assert np.allclose(geodetic_to_east_north(0.01, 0.0, 0.0, 0.0), [0.0, 1105.74], atol=0.05)
    assert np.allclose(geodetic_to_east_north(0.0, 0.01, 0.0, 0.0), [1113.19, 0.0], atol=0.05)
    # Reference: PROJ 9.8.1 through pyproj 3.8.0 (in .venv-real), the pipeline
    # "+proj=cart +ellps=WGS84" then "+proj=topocentric +ellps=WGS84 +lat_0=48.7 +lon_0=2.5".
    points = [(48.9, 2.5), (48.7, 3.0), (48.385, 2.772), (49.2, 1.8)]
    expected = [(0.0, 22241.127), (36804.654, 120.647), (20146.535, -34992.170),
                (-51013.590, 55837.793)]
    lat, lon = np.array(points).T
    assert np.allclose(geodetic_to_east_north(lat, lon, LAT0, LON0), expected, atol=0.01)


def test_cleaning_drops_missing_ground_repeated_and_same_time_points():
    time = [5.0, 0.0, 1.0, 2.0, 2.0, 3.0, 4.0, 6.0, 7.0]
    lat = [48.05, 48.0, np.nan, 48.02, 48.03, 48.02, 48.04, 48.06, 48.07]
    lon = [2.05, 2.0, 2.01, 2.02, 2.03, 2.02, 2.04, 2.06, 2.07]
    speed = [150.0] * 8 + [10.0]       # the last point taxis
    ground = [False] * 7 + [True, False]  # the point at 6 s is flagged on the ground
    clean = clean_points(flight(time, lat, lon, speed, ground), ground_speed_mps=25.0)
    # sorted; 1 s has no position; the second point at 2 s is dropped; 3 s repeats 2 s
    assert clean.time_s.tolist() == [0.0, 2.0, 4.0, 5.0]
    assert clean.latitude_deg.tolist() == [48.0, 48.02, 48.04, 48.05]
    assert (clean.dropped_missing, clean.dropped_ground) == (1, 2)
    assert (clean.dropped_same_time, clean.dropped_repeated_position) == (1, 1)
    empty = clean_points(flight([0.0], [np.nan], [2.0]), ground_speed_mps=25.0)
    assert len(empty.time_s) == 0


def test_a_gap_longer_than_the_limit_ends_a_stretch():
    times = np.array([0.0, 1.0, 2.0, 7.5, 8.0, 13.0, 18.1])
    assert continuous_runs(times, 5.0) == [(0, 3), (3, 6), (6, 7)]
    assert continuous_runs(np.array([]), 5.0) == []


def test_smoothing_keeps_a_turn_and_recovers_the_velocity():
    times = np.arange(0.0, 241.0)
    positions, velocities = turning_path(times)
    smoothing = Smoothing(step_s=1.0, window_s=15.0, polyorder=3)
    grid = np.arange(10.0, 231.0)
    smoothed, speed = smoothing.apply(times, positions, grid)
    error = np.linalg.norm(smoothed - positions[10:231], axis=1)
    # The turn rate jumps at 120 s and 180 s; real aircraft roll in over seconds.
    away = (np.abs(grid - 120.0) > 8.0) & (np.abs(grid - 180.0) > 8.0)
    assert np.max(error) < 6.0 and np.max(error[away]) < 0.5
    assert np.max(np.linalg.norm(speed - velocities[10:231], axis=1)[away]) < 0.5
    rate = heading_rate_dps(speed, 1.0)
    assert abs(np.median(rate[(grid > 135) & (grid < 165)]) - 3.0) < 0.05
    assert np.max(np.abs(rate[grid < 100])) < 0.01
    along, across = path_residuals(times[20:220], positions[20:220], grid, smoothed, speed)
    assert np.max(np.abs(across)) < 6.0 and np.max(np.abs(along)) < 2.0
    assert np.max(np.abs(across[away[10:210]])) < 0.5
    assert smoothing.margin_s == 7.0
    # Away from the ends of the grid, orders 2 and 3 give the same positions (the reason the
    # config can take order 3 for its better velocity); order 2 loses speed in the turn.
    quadratic, slower = Smoothing(step_s=1.0, window_s=15.0, polyorder=2).apply(times, positions, grid)
    assert np.allclose(quadratic[7:-7], smoothed[7:-7], atol=1e-6)
    in_turn = (grid > 135) & (grid < 165)
    assert np.all(np.linalg.norm(slower[in_turn], axis=1) < 148.0)
    assert np.allclose(np.linalg.norm(speed[in_turn], axis=1), 150.0, atol=0.05)
    with pytest.raises(ValueError, match="odd number"):
        Smoothing(step_s=1.0, window_s=14.0, polyorder=3)
    with pytest.raises(ValueError, match="inside the time span"):
        smoothing.apply(times, positions, np.arange(-1.0, 30.0))


def test_back_to_back_windows_keep_a_margin_from_both_ends():
    assert window_starts(0.3, 1000.0, 300.0, 7.0, 1.0) == [8.0, 308.0, 608.0]
    assert window_starts(0.0, 313.0, 300.0, 7.0, 1.0) == []
    assert window_starts(0.0, 314.0, 300.0, 7.0, 1.0) == [7.0]


def test_turns_are_runs_of_fast_steps_of_one_sign():
    times = 2.0 * np.arange(1, 11)
    rates = np.array([0.0, 0.6, 1.0, 0.4, -0.7, -0.8, 0.9, 0.0, 0.0, 2.0])
    turns = find_turns(times, rates, 0.5)
    assert [(t.start_s, t.end_s) for t in turns] == [(2.0, 6.0), (8.0, 12.0), (12.0, 14.0),
                                                     (18.0, 20.0)]
    assert turns[0].turn_rate_dps == pytest.approx(0.8)
    assert turns[1].turn_rate_dps == pytest.approx(-0.75)
    legs = legs_of(turns, 20.0)
    assert sum(leg.duration_s for leg in legs) == pytest.approx(20.0)
    assert turn_windows(legs) == turns
    # A turn from the first step starts at t = 0.
    assert find_turns(times, np.r_[1.0, rates[1:]], 0.5)[0].start_s == 0.0
    # Interval rates: a quarter turn left over 3 intervals of 2 s is 15 degrees per second.
    angles = np.radians([0.0, 30.0, 60.0, 90.0])
    velocity = np.column_stack([np.cos(angles), np.sin(angles)])
    assert np.allclose(interval_turn_rates_dps(velocity, 2.0), 15.0)


def _flight_with_a_turn(start_s=DAY_START_S + 3600.0, glitch=False, speed=150.0, name="f#0"):
    times = start_s + np.arange(0.0, 400.0)
    positions, _ = turning_path(times - start_s, speed=speed)
    if glitch:
        positions[200, 1] += 400.0
    lat, lon = to_geodetic(positions[:, 0], positions[:, 1])
    return flight(times, lat, lon, groundspeed=np.full(len(times), speed), name=name)


def test_a_flight_becomes_a_labelled_segment_and_a_track_set(tmp_path):
    config = settings()
    segments = segments_of_flight(_flight_with_a_turn(), config)
    assert len(segments) == 1
    segment = segments[0]
    assert segment.day == "2021-10-07"
    assert segment.start_utc_s == DAY_START_S + 3600.0 + 7.0
    assert segment.states.shape == (151, 4)
    assert np.allclose(segment.speeds_mps, 150.0, atol=1.0)
    assert segment.speed_class(config.speed_range_mps) == IN_RANGE
    (turn,) = segment.turns
    # The turn flies from 113 s to 173 s of the segment; the smoothing blurs its ends.
    assert abs(turn.start_s - 113.0) <= 8.0 and abs(turn.end_s - 173.0) <= 8.0
    assert turn.turn_rate_dps == pytest.approx(3.0, abs=0.3)
    assert segment.usable(config)
    assert segment.residuals.across_max < 5.0

    radar = Radar(MEASUREMENT_MODELS.build({"type": "position", "noise_std_m": 250.0}))
    track_set = real_track_set("real_x", segments * 3, config, radar, seed=7,
                               metadata={"spec": {"radar": {"type": "position"}}})
    assert track_set.states.shape == (3, 150, 4) and track_set.measurements.shape == (3, 150, 2)
    assert np.allclose(track_set.times, 2.0 * np.arange(1, 151))
    turn_steps = track_set.phases[0] == TURN
    assert np.all(np.abs(segment.turn_rates_dps[turn_steps]) > 0.5)
    assert np.all((track_set.turn_rates_dps[0] != 0.0) == turn_steps)
    assert len(track_set.turns) == 3 and np.all(track_set.turns.complete)
    # Every segment has its own noise stream: equal segments, different noise.
    assert not np.allclose(track_set.measurements[0], track_set.measurements[1])
    noise = track_set.measurements - track_set.states[..., :2]
    assert 200.0 < noise.std() < 300.0
    again = real_track_set("real_x", segments * 3, config, radar, seed=7)
    assert np.array_equal(again.measurements, track_set.measurements)
    path = tmp_path / "real_x.npz"
    save_track_set(track_set, path)
    loaded = load_track_set(path)
    assert np.array_equal(loaded.states, track_set.states)
    assert loaded.metadata["segments"][0]["flight_id"] == "f#0"


def test_glitches_slow_flights_and_straight_segments_are_kept_apart():
    config = settings()
    glitch = segments_of_flight(_flight_with_a_turn(glitch=True), config)[0]
    assert glitch.residuals.across_max > 100.0 and not glitch.usable(config)
    slow = segments_of_flight(_flight_with_a_turn(speed=90.0, name="f#1"), config)[0]
    fast = segments_of_flight(_flight_with_a_turn(speed=260.0, name="f#2"), config)[0]
    assert slow.speed_class(config.speed_range_mps) == SLOWER
    assert fast.speed_class(config.speed_range_mps) == FASTER
    good = segments_of_flight(_flight_with_a_turn(name="f#3"), config)[0]
    late = settings(burn_in_s=200.0)
    assert not good.usable(late)  # the turn ends before the burn-in does
    chosen = select_segments([glitch, slow, fast, good], config, ["2021-10-07"], IN_RANGE)
    assert chosen == [good]
    assert select_segments([slow], config, ["2021-10-07"], SLOWER) == [slow]
    assert select_segments([good], config, ["2021-10-08"], IN_RANGE) == []
    with pytest.raises(ValueError, match="unknown speed class"):
        select_segments([good], config, ["2021-10-07"], "any")


def test_a_gap_cuts_the_flight():
    config = settings()
    whole = _flight_with_a_turn()
    keep = np.ones(len(whole.time_s), dtype=bool)
    keep[150:157] = False  # a 7 s gap in the middle
    cut = flight(whole.time_s[keep], whole.latitude_deg[keep], whole.longitude_deg[keep])
    assert segments_of_flight(cut, config) == []


def test_a_day_belongs_to_one_part():
    check_day_split({"train": ["2021-01-01"], "test": ["2021-01-02"]})
    with pytest.raises(ValueError, match="2021-01-02"):
        check_day_split({"train": ["2021-01-02"], "test": ["2021-01-02"]})


def test_raw_flights_round_trip_byte_for_byte(tmp_path):
    flights = [_flight_with_a_turn(name="a#0"), flight([0.0, 1.0], [48.0, 48.1], [2.0, 2.1],
                                                       name="b#0")]
    raw = RawFlights.from_flights(flights, {"source": "test"})
    path = tmp_path / "raw.npz"
    content = save_raw_flights(raw, path)
    assert content == npz_bytes(raw_flight_arrays(raw))
    loaded = load_raw_flights(path)
    assert loaded.n_flights == 2 and loaded.metadata == {"source": "test"}
    assert loaded.flight(1).flight_id == "b#0"
    assert np.array_equal(loaded.flight(0).time_s, flights[0].time_s)
    with pytest.raises(ValueError, match="flights, expected"):
        RawFlights(**{**{k: getattr(raw, k) for k in ("offsets", "time_s", "latitude_deg",
                    "longitude_deg", "altitude_ft", "groundspeed_mps", "track_deg", "onground",
                    "source", "icao24", "callsign")}, "flight_id": raw.flight_id[:1]})


def test_settings_check_their_numbers():
    with pytest.raises(ValueError, match="whole number"):
        settings(segment_s=301.0)
    with pytest.raises(ValueError, match="speed range"):
        settings(speed_range_mps=(250.0, 100.0))
    assert settings().n_steps == 150 and settings().stride == 2


def test_speed_change_bins_and_correlation():
    """The post-hoc analysis of Phase 6: equal-count bins of the speed change, the RMSE over
    the tracks of a bin from their RMSEs, seeds averaged, and the correlation with the excess
    over the reference."""
    from kalman_tracking.experiments.speed_change import pooled, speed_change_report

    changes = np.array([30.0, 10.0, 20.0, 60.0, 50.0, 40.0])
    reference = np.full(6, 100.0)
    worse = 100.0 + changes  # grows with the change
    report = speed_change_report(
        changes,
        {"ref": reference, "a1": worse, "a2": worse + 2.0},
        {"ref": ["ref"], "a": ["a1", "a2"]},
        "ref",
        bins=3,
    )
    assert [(b["from_mps"], b["to_mps"], b["tracks"]) for b in report["bins"]] == [
        (10.0, 20.0, 2), (30.0, 40.0, 2), (50.0, 60.0, 2)]
    first = report["bins"][0]["rmse_m"]
    assert first["ref"] == pytest.approx(100.0)
    assert first["a"] == pytest.approx((pooled(np.array([110.0, 120.0]))
                                        + pooled(np.array([112.0, 122.0]))) / 2)
    corr = report["correlation_with_excess_over_reference"]
    assert corr["ref"] is None and corr["a"] == pytest.approx(1.0)
    assert pooled(np.array([3.0, 4.0])) == pytest.approx(np.sqrt(12.5))


def test_tracks_binned_by_their_closest_approach_to_the_radar():
    """Phase 7 (docs/analiz_plani_faz7.md): the same analysis by the closest approach."""
    from types import SimpleNamespace

    from kalman_tracking.experiments.speed_change import (
        PROPERTIES,
        _summary_lines,
        closest_approach_km,
        speed_change_report,
    )

    states = np.zeros((2, 3, 4))
    states[0, :, 0] = [30_000.0, 5_000.0, 40_000.0]
    states[1, :, 1] = [-80_000.0, -70_000.0, -75_000.0]
    np.testing.assert_allclose(closest_approach_km(SimpleNamespace(states=states)), [5.0, 70.0])
    prop = PROPERTIES["closest_approach"]
    distances = np.array([5.0, 70.0, 30.0, 120.0])
    report = speed_change_report(
        distances, {"ref": np.full(4, 100.0), "a": 200.0 - distances}, {"a": ["a"]}, "ref", 2, prop
    )
    assert [(b["from_km"], b["to_km"]) for b in report["bins"]] == [(5.0, 30.0), (70.0, 120.0)]
    assert report["closest_approach_km"]["median"] == pytest.approx(50.0)
    assert report["correlation_with_excess_over_reference"]["a"] == pytest.approx(-1.0)
    lines = _summary_lines("test_a", report, prop)
    assert lines[4].startswith("| Closest approach to the radar (km) | Tracks |")
