"""The quality checks of a track set: they pass on simulated data and catch deliberate errors."""

import dataclasses
from types import SimpleNamespace

import numpy as np
import pytest

from kalman_tracking.datasets import (
    STRAIGHT,
    TURN,
    DatasetSpec,
    TurnTable,
    simulate_track_set,
)
from kalman_tracking.datasets.tables import SegmentTable
from kalman_tracking.datasets.checks import (
    check_distinct,
    check_extensions,
    check_generator_limits,
    check_geometry,
    check_labels,
    check_measurement_noise,
    check_noise,
    check_same_tracks,
    check_trajectory_reference,
    check_turn_share,
    check_turn_timing,
    summarize,
)
from kalman_tracking.experiments.factory import TRAJECTORY_GENERATORS, build_dataset_specs
from kalman_tracking.models import RangeBearingMeasurement
from kalman_tracking.simulation import FixedScenarioGenerator, Radar, Segment


@pytest.fixture(scope="module")
def spec(datasets_config) -> DatasetSpec:
    return dataclasses.replace(build_dataset_specs(datasets_config)["validation"], n_tracks=120)


@pytest.fixture(scope="module")
def track_set(spec):
    return simulate_track_set(spec)


@pytest.fixture(scope="module")
def generator_settings(spec):
    return spec.metadata["spec"]["generator"]


def changed(track_set, **fields):
    return dataclasses.replace(track_set, **fields)


def test_every_check_passes_on_simulated_data(track_set, generator_settings):
    results = [
        check_trajectory_reference(track_set),
        check_geometry(track_set),
        check_labels(track_set),
        check_noise(track_set, 250.0),
        check_generator_limits(track_set, generator_settings),
        check_turn_share(track_set, 0.1),
    ]
    for result in results:
        assert result.passed, (result.name, result.details)
    assert results[0].details["max_gap_m"] < 0.001
    assert results[1].details["turns_checked"] > 300


def test_reference_check_catches_a_displaced_position(track_set):
    states = track_set.states.copy()
    states[3, 70, 0] += 0.05  # 5 cm
    result = check_trajectory_reference(changed(track_set, states=states))
    assert not result.passed and result.details["worst_track"] == 3


def test_geometry_check_catches_speed_and_direction_errors(track_set):
    states = track_set.states.copy()
    states[0, 10, 2:] *= 1.0 + 1e-9
    assert not check_geometry(changed(track_set, states=states)).passed
    mirrored = dataclasses.replace(track_set.turns, turn_rate_dps=-track_set.turns.turn_rate_dps)
    result = check_geometry(changed(track_set, turns=mirrored))
    assert not result.passed and result.details["steps_turning_the_wrong_way"] > 0


def test_limit_check_catches_violations(track_set, generator_settings):
    stricter = {**generator_settings, "max_lateral_accel_g": 1.0}
    violations = check_generator_limits(track_set, stricter).details["violations"]
    assert violations["lateral_acceleration"] > 0

    speeds = track_set.speeds_mps.copy()
    speeds[0] = 99.0
    result = check_generator_limits(changed(track_set, speeds_mps=speeds), generator_settings)
    assert result.details["violations"]["speed"] == 1

    segments = track_set.segments
    track = next(t for t in range(track_set.n_tracks) if len(segments.of_track(t)) > 1)
    durations = segments.durations_s.copy()
    durations[segments.offsets[track]] = 20.0  # first turn earlier than 30 s
    shorter = dataclasses.replace(segments, durations_s=durations)
    violations = check_generator_limits(changed(track_set, segments=shorter), generator_settings)
    assert violations.details["violations"]["first_leg"] == 1
    assert violations.details["violations"]["total_duration"] == 1


def test_turn_share_check_compares_with_the_planned_shares(track_set):
    assert not check_turn_share(track_set, straight_only_probability=0.5).passed
    assert not check_turn_share(track_set, 0.1, share_range=(0.5, 0.6)).passed


def test_noise_check_catches_wrong_level_bias_and_correlation(track_set):
    truth = track_set.states[..., :2]
    errors = track_set.measurements - truth
    assert not check_noise(track_set, 200.0).passed
    biased = changed(track_set, measurements=track_set.measurements + np.array([30.0, 0.0]))
    assert not check_noise(biased, 250.0).passed

    mixed = np.stack([errors[..., 0], 0.6 * errors[..., 0] + 0.8 * errors[..., 1]], axis=-1)
    result = check_noise(changed(track_set, measurements=truth + mixed), 250.0)
    assert not result.passed and result.details["axis_correlation"] > 0.5

    smoothed = errors.copy()
    smoothed[:, 1:] = (errors[:, 1:] + errors[:, :-1]) / np.sqrt(2.0)
    result = check_noise(changed(track_set, measurements=truth + smoothed), 250.0)
    assert not result.passed and min(result.details["lag1_correlation"]) > 0.4


RANGE_BEARING = RangeBearingMeasurement(100.0, 0.2)


@pytest.fixture(scope="module")
def range_bearing_set(spec):
    return simulate_track_set(dataclasses.replace(spec, radar=Radar(RANGE_BEARING)))


def test_the_range_and_bearing_noise_check(range_bearing_set):
    result = check_measurement_noise(range_bearing_set, RANGE_BEARING)
    assert result.passed, result.details
    # the tracks fly in every direction: some bearings are near +-180 deg, where a
    # difference that is not wrapped would be off by 360 deg
    assert np.any(np.abs(range_bearing_set.measurements[..., 1]) > np.radians(179.0))
    assert not check_measurement_noise(range_bearing_set, RangeBearingMeasurement(100.0, 0.15)).passed
    assert not check_measurement_noise(range_bearing_set, RangeBearingMeasurement(80.0, 0.2)).passed
    biased = changed(range_bearing_set, measurements=range_bearing_set.measurements + [5.0, 0.0])
    assert not check_measurement_noise(biased, RANGE_BEARING).passed


def test_the_same_tracks_under_another_radar(track_set, range_bearing_set):
    result = check_same_tracks({"rb": range_bearing_set}, {"rb": track_set})
    assert result.passed, result.details
    assert not np.array_equal(range_bearing_set.measurements, track_set.measurements)
    states = track_set.states.copy()
    states[5, 40, 1] += 1e-6
    moved = check_same_tracks({"rb": range_bearing_set}, {"rb": changed(track_set, states=states)})
    assert not moved.passed and moved.details["pairs"]["rb"]["differing_arrays"] == ["states"]
    fewer = check_same_tracks({"rb": range_bearing_set}, {"rb": track_set.head(100)})
    assert not fewer.passed
    assert not check_same_tracks({"other": range_bearing_set}, {"rb": track_set}).passed


def test_label_check_catches_inconsistencies(track_set):
    track, step = np.argwhere(track_set.phases == TURN)[0]
    phases = track_set.phases.copy()
    phases[track, step] = STRAIGHT
    mismatches = check_labels(changed(track_set, phases=phases)).details["mismatches"]
    assert mismatches["phase"] == 1 and mismatches["turn_label_vs_rate"] == 1

    rates = track_set.turn_rates_dps.copy()
    rates[track, step] += 0.5
    mismatches = check_labels(changed(track_set, turn_rates_dps=rates)).details["mismatches"]
    assert mismatches["turn_rate"] == 1

    phases = track_set.phases.copy()
    phases[0, 0] = 7
    mismatches = check_labels(changed(track_set, phases=phases)).details["mismatches"]
    assert mismatches["unknown_label"] == 1

    turns = dataclasses.replace(track_set.turns, last_step=track_set.turns.last_step + 1)
    assert check_labels(changed(track_set, turns=turns)).details["mismatches"]["turn_rows"] > 0

    keep = track_set.turns.track != track
    names = [column.name for column in dataclasses.fields(TurnTable)]
    columns = {name: getattr(track_set.turns, name)[keep] for name in names}
    missing = check_labels(changed(track_set, turns=TurnTable(**columns))).details["mismatches"]
    assert missing["turn_rows"] == 1

    columns = {name: getattr(track_set.turns, name) for name in names}
    columns["track"] = columns["track"].copy()
    columns["track"][-1] = track_set.n_tracks  # a row that belongs to no track
    extra = check_labels(changed(track_set, turns=TurnTable(**columns))).details["mismatches"]
    assert extra["table_rows"] == 1


def test_distinct_check(spec, track_set):
    other = simulate_track_set(dataclasses.replace(spec, seed=spec.seed + 1, n_tracks=30))
    assert check_distinct({"a": track_set, "b": other}).passed

    twice = check_distinct({"a": track_set, "b": track_set})
    assert not twice.passed
    assert twice.details["shared_seeds"] == {str(spec.seed): ["a", "b"]}
    assert twice.details["tracks_shared_between_sets"] == {"a & b": track_set.n_tracks}

    n = track_set.n_tracks
    repeated = changed(
        track_set,
        initial_states=np.repeat(track_set.initial_states[:1], n, axis=0),
        speeds_mps=np.full(n, track_set.speeds_mps[0]),
    )
    result = check_distinct({"a": repeated})
    assert not result.passed and result.details["repeated_tracks_inside_sets"] == {"a": n - 1}
    fixed_spec = {"generator": {"type": "fixed"}}
    fixed = changed(repeated, metadata={**repeated.metadata, "spec": fixed_spec})
    assert check_distinct({"a": fixed}).passed  # the fixed scenario repeats its track on purpose


def test_extended_sets(spec, track_set):
    """A larger set with the same seed starts with the smaller one; the checks accept that
    only for a declared extension, and catch a larger set that does not start the same."""
    larger = simulate_track_set(dataclasses.replace(spec, n_tracks=track_set.n_tracks + 30))
    sets = {"small": track_set, "big": larger}
    extends = {"big": "small"}
    assert check_distinct(sets, extends).passed
    result = check_extensions(sets, extends)
    assert result.passed
    pair = result.details["pairs"]["big"]
    assert (pair["tracks"], pair["tracks_of_extended_set"]) == (150, 120)
    assert pair["differing_arrays"] == [] and result.details["not_compared"] == {}

    undeclared = check_distinct(sets)
    assert not undeclared.passed
    assert undeclared.details["shared_seeds"] == {str(spec.seed): ["small", "big"]}
    assert undeclared.details["tracks_shared_between_sets"] == {"small & big": 120}
    stranger = simulate_track_set(dataclasses.replace(spec, n_tracks=10))  # same seed, undeclared
    shared = check_distinct({**sets, "stranger": stranger}, extends)
    assert not shared.passed
    assert shared.details["shared_seeds"] == {str(spec.seed): ["small", "big", "stranger"]}
    pairs = set(shared.details["tracks_shared_between_sets"])
    assert pairs == {"small & stranger", "big & stranger"}

    def extension(big):
        return check_extensions({"small": track_set, "big": big}, extends)

    measurements = larger.measurements.copy()
    measurements[5, 7, 0] += 1.0  # one measurement of the shared tracks differs
    tampered = extension(changed(larger, measurements=measurements))
    assert not tampered.passed
    assert tampered.details["pairs"]["big"]["differing_arrays"] == ["measurements"]
    extra = larger.measurements.copy()
    extra[-1, 0, 0] += 1.0  # a track the smaller set does not have may be anything
    assert extension(changed(larger, measurements=extra)).passed
    assert not extension(track_set).passed  # not more tracks
    alone = check_extensions({"big": larger}, extends)
    assert alone.passed
    assert alone.details == {"pairs": {}, "same_parent": {}, "not_compared": {"big": "small"}}
    without = check_extensions({"small": track_set}, extends)  # the larger set is not loaded
    assert without.passed
    assert without.details == {"pairs": {}, "same_parent": {}, "not_compared": {}}


def test_sets_that_extend_the_same_set_start_with_each_other(spec, track_set):
    """As train_30k and train_60k, which both extend train: the larger starts with the smaller."""
    middle = simulate_track_set(dataclasses.replace(spec, n_tracks=track_set.n_tracks + 10))
    larger = simulate_track_set(dataclasses.replace(spec, n_tracks=track_set.n_tracks + 30))
    extends = {"big": "small", "middle": "small"}
    sets = {"small": track_set, "middle": middle, "big": larger}
    result = check_extensions(sets, extends)
    assert result.passed and set(result.details["pairs"]) == {"big", "middle"}
    pair = result.details["same_parent"]["big / middle"]
    assert (pair["extends"], pair["tracks"], pair["tracks_of_extended_set"]) == ("small", 150, 130)
    # only the larger two loaded: they are still compared with each other
    assert check_extensions({"middle": middle, "big": larger}, extends).details["same_parent"]
    measurements = larger.measurements.copy()
    measurements[125, 3, 1] += 1.0  # a track of the middle set, not of the small one
    sets["big"] = changed(larger, measurements=measurements)
    tampered = check_extensions(sets, extends)
    assert not tampered.passed and tampered.details["pairs"]["big"]["passed"]
    assert tampered.details["same_parent"]["big / middle"]["differing_arrays"] == ["measurements"]


def test_summary_describes_the_set(track_set):
    summary = summarize(track_set)
    assert (summary["tracks"], summary["steps"], summary["duration_s"]) == (120, 150, 300.0)
    assert summary["sampling_interval_s"] == 2.0 and summary["noise_std_m"] == 250.0
    assert 100.0 <= summary["speed_mps"]["min"] <= summary["speed_mps"]["max"] <= 250.0
    assert summary["turns"] == len(track_set.turns)
    assert sum(summary["step_share"].values()) == pytest.approx(1.0)
    assert summary["lateral_accel_g"]["max"] <= 2.0
    assert summary["first_turn_start_s"]["min"] >= 30.0
    assert 20.0 <= summary["initial_range_km"]["min"] <= summary["initial_range_km"]["max"] <= 150.0
    counts = summary["tracks_by_turn_count"]
    assert sum(counts) == 120 and np.dot(np.arange(len(counts)), counts) == summary["turns"]
    # v1: every turn lasts 10-60 s at 1-5 deg/s, so it spans steps and turns 10-300 deg
    assert summary["turns_between_two_steps"] == 0 and summary["turns_over_full_circle"] == 0
    assert 10.0 <= summary["heading_change_deg"]["min"] <= summary["heading_change_deg"]["max"]
    assert summary["heading_change_deg"]["max"] <= 300.0


def test_set_without_turns(spec):
    generator = FixedScenarioGenerator([Segment(20.0)], 100.0, 2.0)
    straight = simulate_track_set(
        DatasetSpec("straight", generator, spec.radar, 2, 5, 30.0, rng_mode="sequential")
    )
    summary = summarize(straight)
    assert summary["turns"] == 0 and summary["turn_rate_dps"] == {}
    assert summary["left_turn_share"] is None and summary["straight_only_share"] == 1.0
    assert summary["tracks_by_turn_count"] == [2] and summary["heading_change_deg"] == {}
    assert summary["turns_between_two_steps"] == summary["turns_over_full_circle"] == 0
    assert check_geometry(straight).details["turns_checked"] == 0
    assert check_turn_share(straight, 1.0, share_range=(0.0, 0.0)).passed


@pytest.fixture(scope="module")
def v2_spec(datasets_v2_config) -> DatasetSpec:
    return dataclasses.replace(build_dataset_specs(datasets_v2_config)["validation"], n_tracks=300)


@pytest.fixture(scope="module")
def v2_set(v2_spec):
    return simulate_track_set(v2_spec)


@pytest.fixture(scope="module")
def v2_generator(v2_spec):
    return v2_spec.metadata["spec"]["generator"]


def _timing(track_set, mean_straight_s=65.0, mean_turn_s=35.0):
    return check_turn_timing(track_set, mean_straight_s, mean_turn_s, bin_s=20.0,
                             longest_bin_s=120.0)


def test_every_check_passes_on_simulated_v2_data(v2_set, v2_generator):
    flights = TRAJECTORY_GENERATORS.build(v2_generator, sampling_interval_s=2.0)
    results = [
        check_trajectory_reference(v2_set),
        check_geometry(v2_set),
        check_labels(v2_set),
        check_noise(v2_set, 250.0),
        check_generator_limits(v2_set, v2_generator),
        check_turn_share(v2_set, flights.no_turn_probability),
        _timing(v2_set),
    ]
    for result in results:
        assert result.passed, (result.name, result.details)
    assert "first_leg" not in results[4].details["violations"]  # v2 has no leg ranges
    timing = results[-1].details
    assert 0.25 < timing["starts_in_turn_share"] < 0.45
    for kind in ("straight", "turn"):
        on_legs, on_track = timing[kind]["leg"], timing[kind]["track"]
        assert sum(on_legs["tested"]) >= 5 and sum(on_track["tested"]) >= 12
        assert on_legs["last_edge_s"] is None and on_track["last_edge_s"] == 300.0


def test_turn_timing_check_catches_the_timing_of_v1(track_set):
    result = _timing(track_set)  # v1: the first turn at 30-60 s, straight legs of 20-80 s
    assert not result.passed
    assert result.details["starts_in_turn_share"] == 0.0
    assert result.details["straight"]["leg"]["max_abs_z_tested"] > 10.0
    assert result.details["straight"]["track"]["max_abs_z_tested"] > 10.0


def test_turn_timing_check_catches_wrong_means(v2_set):
    straight = _timing(v2_set, mean_straight_s=45.0)
    assert not straight.passed
    assert abs(straight.details["straight"]["mean_s"] - 65.0) < 8.0
    assert not _timing(v2_set, mean_turn_s=25.0).passed


MEAN_LEG_S = {False: 65.0, True: 35.0}  # straight, turn


def _drawn_legs(start_share, draw, n_tracks=400, duration_s=1500.0, seed=5):
    """A stand-in for a track set with what the timing check reads: the legs of `n_tracks`
    tracks of `duration_s`, the first a turn with chance `start_share`, the durations drawn
    by `draw(rng, turning)` with the means of v2. Long tracks, so that the cut by their end
    does not matter for durations that are not exponential."""
    rng = np.random.default_rng(seed)
    tracks = []
    for _ in range(n_tracks):
        turning, elapsed, legs = bool(rng.random() < start_share), 0.0, []
        while elapsed < duration_s:
            leg = min(float(draw(rng, turning)), duration_s - elapsed)
            legs.append(Segment(leg, 2.0 if turning else 0.0))
            elapsed += leg
            turning = not turning
        tracks.append(legs)
    times = np.arange(2.0, duration_s + 1.0, 2.0)
    segments = SegmentTable.from_tracks(tracks)
    return SimpleNamespace(segments=segments, n_tracks=n_tracks, times=times)


def _exponential(rng, turning):
    return rng.exponential(MEAN_LEG_S[turning])


def _uniform(rng, turning):  # the mean of v2, but a leg ends only after half of it
    return rng.uniform(0.5, 1.5) * MEAN_LEG_S[turning]


def _parts(result):
    """Which parts of the timing check pass: the start share, the means, the hazards."""
    details = result.details
    share = abs(details["starts_in_turn_share"] - details["starts_in_turn_expected"]) <= details[
        "starts_in_turn_allowed_deviation"]
    kinds = [details[kind] for kind in ("straight", "turn")]
    means = all(abs(k["mean_s"] - k["expected_mean_s"]) <= k["allowed_deviation_s"] for k in kinds)
    hazards = all(k[clock]["max_abs_z_tested"] <= details["sigmas"] for k in kinds
                  for clock in ("leg", "track"))
    return share, means, hazards


def test_turn_timing_check_passes_on_memoryless_legs():
    result = _timing(_drawn_legs(0.35, _exponential))
    assert result.passed and _parts(result) == (True, True, True)


def test_turn_timing_check_tests_each_part_alone():
    # memoryless legs, but every track starts straight
    straight_start = _timing(_drawn_legs(0.0, _exponential))
    assert not straight_start.passed and _parts(straight_start) == (False, True, True)
    # the share and the means of v2, but the chance that a leg ends grows with its age
    aging = _timing(_drawn_legs(0.35, _uniform))
    assert not aging.passed and _parts(aging) == (True, True, False)
    assert aging.details["straight"]["leg"]["ends"][0] == 0  # none ends in its first 20 s


def test_v2_limits_allow_a_start_in_a_turn_but_not_two_turns_in_a_row(
    v2_set, v2_generator, track_set, generator_settings
):
    segments = v2_set.segments
    starts = segments.turn_rates_dps[segments.offsets[:-1]] != 0.0
    assert starts.any() and not starts.all()
    track = next(t for t in range(v2_set.n_tracks) if len(segments.of_track(t)) > 2)
    rates = segments.turn_rates_dps.copy()
    leg = segments.offsets[track] + int(rates[segments.offsets[track]] != 0.0)  # a straight leg
    rates[leg] = 2.0
    twice = changed(v2_set, segments=dataclasses.replace(segments, turn_rates_dps=rates))
    violations = check_generator_limits(twice, v2_generator).details["violations"]
    assert violations["legs_do_not_alternate"] >= 1

    # in v1 a track must start straight
    old = track_set.segments
    rates = old.turn_rates_dps.copy()
    track = next(t for t in range(track_set.n_tracks) if len(old.of_track(t)) > 2)
    rates[old.offsets[track]] = 2.0
    bent = changed(track_set, segments=dataclasses.replace(old, turn_rates_dps=rates))
    assert check_generator_limits(bent, generator_settings).details["violations"][
        "legs_do_not_alternate"] >= 1


def test_summary_of_v2_leaves_out_what_the_tracks_do_not_show(v2_set):
    summary = summarize(v2_set)
    turns = v2_set.turns
    in_turn = turns.start_s == 0.0
    assert summary["starts_in_turn_share"] == pytest.approx(
        len(np.unique(turns.track[in_turn])) / v2_set.n_tracks)
    assert summary["first_turn_start_s"]["min"] > 0.0
    whole = turns.seen_whole
    assert not whole[in_turn].any() and not whole[~turns.complete].any()
    durations = (turns.end_s - turns.start_s)[whole]
    assert summary["complete_turn_duration_s"]["mean"] == pytest.approx(durations.mean())
    heading = np.abs(turns.turn_rate_dps[whole]) * durations
    assert summary["heading_change_deg"]["max"] == pytest.approx(heading.max())
    assert summary["turns_over_full_circle"] == np.count_nonzero(heading > 360.0) > 0
    # short turns: some start and end between two steps, so no step time is in the turn
    times = v2_set.times
    between = [not np.any((times > a) & (times <= b)) for a, b in zip(turns.start_s, turns.end_s)]
    assert summary["turns_between_two_steps"] == sum(between) > 0

