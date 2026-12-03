"""Track sets: simulation, nested subsets, tables and the npz files."""

import dataclasses
import io
import json
import zipfile

import numpy as np
import pytest

from kalman_tracking.datasets import (
    TURN,
    DatasetSpec,
    load_track_set,
    save_track_set,
    simulate_track_set,
    track_generators,
)
from kalman_tracking.datasets.storage import FORMAT_VERSION, npz_bytes, track_set_arrays
from kalman_tracking.experiments.factory import build_dataset_specs
from kalman_tracking.models import PositionMeasurement
from kalman_tracking.simulation import (
    FixedScenarioGenerator,
    Radar,
    Segment,
    TrajectoryGenerator,
    simulate_segments,
)

ARRAYS = (
    "times",
    "initial_states",
    "states",
    "measurements",
    "turn_rates_dps",
    "phases",
    "speeds_mps",
    "initial_headings_deg",
)


@pytest.fixture(scope="module")
def spec(datasets_config) -> DatasetSpec:
    return dataclasses.replace(build_dataset_specs(datasets_config)["validation"], n_tracks=60)


@pytest.fixture(scope="module")
def track_set(spec):
    return simulate_track_set(spec)


def assert_same_sets(first, second):
    assert first.name == second.name
    for name in ARRAYS:
        np.testing.assert_array_equal(getattr(first, name), getattr(second, name))
        assert getattr(first, name).dtype == getattr(second, name).dtype
    for table in ("segments", "turns"):
        for column in dataclasses.fields(getattr(first, table)):
            np.testing.assert_array_equal(
                getattr(getattr(first, table), column.name),
                getattr(getattr(second, table), column.name),
            )


def test_shapes_and_step_times(track_set):
    assert (track_set.n_tracks, track_set.n_steps) == (60, 150)
    np.testing.assert_array_equal(track_set.times, 2.0 * np.arange(1, 151))
    assert track_set.initial_states.shape == (60, 4)
    assert track_set.states.shape == (60, 150, 4)
    assert track_set.measurements.shape == (60, 150, 2)
    assert track_set.turn_rates_dps.shape == track_set.phases.shape == (60, 150)
    assert track_set.phases.dtype == np.int8
    assert track_set.speeds_mps.shape == track_set.initial_headings_deg.shape == (60,)
    metadata = track_set.metadata
    assert (metadata["seed"], metadata["n_steps"]) == (102, 150)
    assert metadata["sampling_interval_s"] == 2.0
    assert metadata["rng_mode"] == "per_track" and metadata["post_turn_window_s"] == 30.0


def test_first_tracks_do_not_depend_on_the_number_of_tracks(spec, track_set):
    """The training subsets of 1,000 and 3,000 tracks are the first tracks of the full set."""
    small = simulate_track_set(dataclasses.replace(spec, n_tracks=25))
    head = track_set.head(25)
    assert_same_sets(small, head)
    assert head.metadata["n_tracks"] == 25


def test_head_rejects_impossible_sizes(track_set):
    for n_tracks in (0, 61):
        with pytest.raises(ValueError):
            track_set.head(n_tracks)


def test_every_track_has_its_own_random_streams():
    trajectory, noise = track_generators(7, 0)
    first = trajectory.random()
    assert first != noise.random()
    assert first != track_generators(7, 1)[0].random()
    assert first != track_generators(8, 0)[0].random()
    assert track_generators(7, 0)[0].random() == first


def test_segment_table_rebuilds_every_track(track_set):
    for track in range(track_set.n_tracks):
        rebuilt = simulate_segments(
            track_set.segments.of_track(track),
            float(track_set.speeds_mps[track]),
            2.0,
            tuple(track_set.initial_states[track, :2]),
            float(track_set.initial_headings_deg[track]),
        )
        np.testing.assert_array_equal(rebuilt.states[0], track_set.initial_states[track])
        np.testing.assert_array_equal(rebuilt.states[1:], track_set.states[track])
        np.testing.assert_array_equal(rebuilt.turn_rates_dps[1:], track_set.turn_rates_dps[track])


def test_turn_table_marks_the_steps_of_each_turn(track_set):
    turns = track_set.turns
    assert len(turns) > 100
    for row in range(len(turns)):
        track = turns.track[row]
        inside = (track_set.times > turns.start_s[row]) & (track_set.times <= turns.end_s[row])
        steps = np.flatnonzero(inside)
        assert (turns.first_step[row], turns.last_step[row]) == (steps[0], steps[-1])
        assert np.all(track_set.phases[track, steps] == TURN)
        assert np.all(track_set.turn_rates_dps[track, steps] == turns.turn_rate_dps[row])
        assert turns.complete[row] == (turns.end_s[row] < 300.0 - 1e-9)
    assert np.any(~turns.complete)


def test_save_and_load_round_trip(track_set, tmp_path):
    path = tmp_path / "set.npz"
    content = save_track_set(track_set, path)
    assert path.read_bytes() == content
    loaded = load_track_set(path)
    assert_same_sets(loaded, track_set)
    assert loaded.metadata == json.loads(json.dumps(track_set.metadata))
    assert_same_sets(load_track_set(path, n_tracks=10), track_set.head(10))


def test_same_seed_gives_byte_identical_files(spec, tmp_path):
    first = save_track_set(simulate_track_set(spec), tmp_path / "first.npz")
    second = save_track_set(simulate_track_set(spec), tmp_path / "second.npz")
    other = save_track_set(
        simulate_track_set(dataclasses.replace(spec, seed=spec.seed + 1000)), tmp_path / "other.npz"
    )
    assert first == second
    assert other != first


def test_file_layout(track_set, tmp_path):
    names = sorted(track_set_arrays(track_set))
    with zipfile.ZipFile(io.BytesIO(npz_bytes(track_set_arrays(track_set)))) as archive:
        infos = archive.infolist()
    assert [info.filename for info in infos] == [f"{name}.npy" for name in names]
    assert all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in infos)
    assert all(info.compress_type == zipfile.ZIP_STORED for info in infos)
    save_track_set(track_set, tmp_path / "folder" / "set.npz")
    assert [p.name for p in (tmp_path / "folder").iterdir()] == ["set.npz"]  # no temporary file
    with np.load(tmp_path / "folder" / "set.npz") as stored:
        assert sorted(stored.files) == names
        assert stored["metadata"].shape == ()  # stored as a 0-d string array


def test_unknown_format_version_is_rejected(track_set, tmp_path):
    arrays = track_set_arrays(track_set)
    metadata = json.loads(arrays["metadata"].item())
    metadata["format_version"] = FORMAT_VERSION + 1
    arrays["metadata"] = np.array(json.dumps(metadata))
    path = tmp_path / "future.npz"
    path.write_bytes(npz_bytes(arrays))
    with pytest.raises(ValueError, match="unsupported format version"):
        load_track_set(path)


def test_invalid_specs_are_rejected(spec):
    with pytest.raises(ValueError, match="at least one track"):
        simulate_track_set(dataclasses.replace(spec, n_tracks=0))
    with pytest.raises(ValueError, match="unknown rng mode"):
        simulate_track_set(dataclasses.replace(spec, rng_mode="global"))


def test_tracks_of_a_set_must_share_their_sample_times(spec):
    class TwoLengths(TrajectoryGenerator):
        def __init__(self):
            self.calls = 0

        def generate(self, rng):
            self.calls += 1
            return simulate_segments([Segment(20.0 * self.calls)], 100.0, 2.0)

    with pytest.raises(ValueError, match="same sample times"):
        simulate_track_set(dataclasses.replace(spec, generator=TwoLengths(), n_tracks=2))


def test_sequential_mode_repeats_the_noise_of_the_preliminary_simulation():
    """Drawn in track order from one generator, as the preliminary simulation draws its runs."""
    generator = FixedScenarioGenerator([Segment(10.0)], 100.0, 2.0)
    radar = Radar(PositionMeasurement(250.0))
    spec = DatasetSpec("fixed", generator, radar, 3, 42, 30.0, rng_mode="sequential")
    rng = np.random.default_rng(42)
    truth = generator.generate(rng).states[1:]
    expected = radar.measure(np.broadcast_to(truth, (3, *truth.shape)), rng)
    np.testing.assert_array_equal(simulate_track_set(spec).measurements, expected)
