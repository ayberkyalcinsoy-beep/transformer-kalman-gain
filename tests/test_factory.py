"""Configuration loading, registries and the composition root."""

import dataclasses

import numpy as np
import pytest

from kalman_tracking.datasets import simulate_track_set
from kalman_tracking.experiments.config import ConfigError, load_yaml, merge_specs
from kalman_tracking.experiments.factory import (
    ESTIMATORS,
    INITIALIZERS,
    MEASUREMENT_MODELS,
    MOTION_MODELS,
    TRAJECTORY_GENERATORS,
    build_dataset_specs,
    build_preliminary_experiment,
    build_trackers,
)
from kalman_tracking.experiments.registry import Registry
from kalman_tracking.filters import (
    InteractingMultipleModel,
    KalmanFilter,
    Tracker,
    TwoPointInitializer,
)
from kalman_tracking.models import ConstantVelocity, CoordinatedTurn, PositionMeasurement
from kalman_tracking.datasets.storage import track_set_arrays
from kalman_tracking.simulation import MemorylessManeuverGenerator, RandomManeuverGenerator
from kalman_tracking.simulation.maneuvers import STANDARD_GRAVITY_MPS2


def test_registry_builds_the_named_type():
    model = MOTION_MODELS.build({"type": "constant_velocity", "accel_std_mps2": 0.5}, dt_s=2.0)
    assert isinstance(model, ConstantVelocity)
    assert "constant_velocity" in MOTION_MODELS.names


def test_registry_reports_configuration_mistakes():
    with pytest.raises(ConfigError, match="unknown motion model 'ballistic'"):
        MOTION_MODELS.build({"type": "ballistic"}, dt_s=2.0)
    with pytest.raises(ConfigError, match="needs a 'type' entry"):
        MOTION_MODELS.build({"accel_std_mps2": 0.5}, dt_s=2.0)
    with pytest.raises(ConfigError, match="invalid parameters"):
        MOTION_MODELS.build({"type": "constant_velocity", "sigma": 0.5}, dt_s=2.0)
    with pytest.raises(ConfigError, match="invalid parameters"):
        MEASUREMENT_MODELS.build({"type": "position"})


def test_registry_rejects_a_second_factory_with_the_same_name():
    registry: Registry[int] = Registry("thing")
    registry.register("one")(lambda: 1)
    assert registry.build({"type": "one"}) == 1
    with pytest.raises(ValueError, match="already registered"):
        registry.register("one")(lambda: 2)


def test_preliminary_experiment_is_built_from_its_config(preliminary_config):
    experiment = build_preliminary_experiment(preliminary_config)
    assert list(experiment.estimators) == ["KF, low q", "KF, high q", "IMM, 2 CV modes"]
    assert isinstance(experiment.estimators["KF, low q"], KalmanFilter)
    assert isinstance(experiment.estimators["IMM, 2 CV modes"], InteractingMultipleModel)
    np.testing.assert_array_equal(
        experiment.initial_covariance, np.diag([62500.0, 62500.0, 400.0, 400.0])
    )
    assert (experiment.seed, experiment.monte_carlo_runs) == (42, 300)
    assert (experiment.burn_in_s, experiment.recovery_threshold_factor) == (60.0, 1.5)
    assert experiment.reference_estimator == "KF, low q"


def test_missing_config_entries_are_named(preliminary_config):
    without_radar = {key: value for key, value in preliminary_config.items() if key != "radar"}
    with pytest.raises(ConfigError, match="missing 'radar'"):
        build_preliminary_experiment(without_radar)
    evaluation = {"burn_in_s": 60.0, "recovery": {"estimator": "KF, low q"}}
    with pytest.raises(ConfigError, match="missing 'threshold_factor' in evaluation.recovery"):
        build_preliminary_experiment(dict(preliminary_config, evaluation=evaluation))


def test_misspelled_segment_entry_is_reported(preliminary_config):
    scenario = dict(preliminary_config["scenario"], segments=[{"duration": 60.0}])
    with pytest.raises(ConfigError, match="invalid segment in the scenario"):
        build_preliminary_experiment(dict(preliminary_config, scenario=scenario))


def test_unknown_estimator_type_is_reported(preliminary_config):
    broken = dict(preliminary_config, estimators={"mystery": {"type": "particle"}})
    with pytest.raises(ConfigError, match="unknown estimator 'particle'"):
        build_preliminary_experiment(broken)
    assert set(ESTIMATORS.names) >= {"kalman", "imm"}


def test_experiment_rejects_an_unknown_reference_estimator(preliminary_config):
    recovery = {"estimator": "nobody", "threshold_factor": 1.5}
    evaluation = dict(preliminary_config["evaluation"], recovery=recovery)
    experiment = build_preliminary_experiment(dict(preliminary_config, evaluation=evaluation))
    with pytest.raises(ValueError, match="unknown reference estimator"):
        experiment.run()


def test_config_file_must_be_a_mapping(tmp_path):
    path = tmp_path / "list.yaml"
    path.write_text("- 1\n- 2\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="must be a mapping"):
        load_yaml(path)


def test_random_maneuver_generator_is_built_from_its_config(datasets_config):
    settings = datasets_config["defaults"]["generator"]
    generator = TRAJECTORY_GENERATORS.build(settings, sampling_interval_s=2.0)
    assert isinstance(generator, RandomManeuverGenerator)
    assert generator.max_lateral_accel_mps2 == pytest.approx(2.0 * STANDARD_GRAVITY_MPS2)


def test_memoryless_generator_is_built_from_the_v2_config(datasets_v2_config):
    settings = datasets_v2_config["defaults"]["generator"]
    generator = TRAJECTORY_GENERATORS.build(settings, sampling_interval_s=2.0)
    assert isinstance(generator, MemorylessManeuverGenerator)
    assert (generator.mean_straight_s, generator.mean_turn_s) == (65.0, 35.0)
    assert generator.turn_share == pytest.approx(0.35)  # v1: 34.8 % of the steps


TIMING = {"type", "turn_duration_s", "first_leg_s", "straight_leg_s", "straight_only_probability",
          "mean_straight_s", "mean_turn_s"}


def test_v2_changes_only_the_timing_of_the_turns_and_the_seeds(datasets_config,
                                                               datasets_v2_config):
    """PLAN.md, Faz 4, decision 17: the same sets, sizes, speeds, turn rates, limits, radar
    and sampling intervals as v1; new seeds; Test-E as in v1. Phase 5 adds train_60k
    (decision 19): train_30k with twice the tracks."""
    old, new = build_dataset_specs(datasets_config), build_dataset_specs(datasets_v2_config)
    assert [name for name in new if name != "train_60k"] == list(old)
    sixty, thirty = new["train_60k"], new["train_30k"]
    assert (sixty.seed, sixty.n_tracks, thirty.n_tracks) == (thirty.seed, 60000, 30000)
    assert {**sixty.metadata["spec"], "tracks": 30000} == thirty.metadata["spec"]
    seeds = {}
    for name in old:
        before, after = old[name].metadata["spec"], new[name].metadata["spec"]
        assert after["generator"]["type"] == (
            "fixed" if name == "test_e" else "memoryless_maneuver"), name
        assert {k: v for k, v in after.items() if k not in ("seed", "generator")} == {
            k: v for k, v in before.items() if k not in ("seed", "generator")}, name
        assert {k: v for k, v in after["generator"].items() if k not in TIMING} == {
            k: v for k, v in before["generator"].items() if k not in TIMING}, name
        seeds[name] = (old[name].seed, new[name].seed)
        assert new[name].metadata["version"] == "v2"
    assert seeds.pop("test_e") == (42, 42)
    assert seeds.pop("train_30k") == seeds["train"]
    assert sorted(new_seed for _, new_seed in seeds.values()) == list(range(201, 208))
    assert not {old_seed for old_seed, _ in seeds.values()} & {s for _, s in seeds.values()}
    # Test-E: the same arrays (only the version in its metadata differs)
    first, again = (track_set_arrays(simulate_track_set(dataclasses.replace(
        specs["test_e"], n_tracks=3))) for specs in (old, new))
    assert all(np.array_equal(first[key], again[key]) for key in first if key != "metadata")
    assert datasets_v2_config["results_dir"] == "results/data/v2"
    assert datasets_v2_config["output_dir"] == datasets_config["output_dir"]  # <dir>/v2/...
    checks = {k: v for k, v in datasets_v2_config["checks"].items() if k != "timing"}
    assert checks == datasets_config["checks"]


def test_dataset_specs_follow_the_plan(datasets_config):
    specs = build_dataset_specs(datasets_config)
    sizes = {name: spec.n_tracks for name, spec in specs.items()}
    assert sizes == {
        "train": 10000,
        "train_30k": 30000,
        "validation": 1000,
        "test_a": 1000,
        "test_b": 1000,
        "test_c_sigma125": 500,
        "test_c_sigma500": 500,
        "test_d": 500,
        "test_e": 300,
    }
    # every set has its own seed, except train_30k: it extends train (the same tracks first)
    assert len({spec.seed for spec in specs.values()}) == len(specs) - 1
    assert specs["train_30k"].seed == specs["train"].seed
    merged = {name: spec.metadata["spec"] for name, spec in specs.items()}
    assert merged["train_30k"] == {**merged["train"], "tracks": 30000, "extends": "train"}
    larger = simulate_track_set(dataclasses.replace(specs["train_30k"], n_tracks=5))
    smaller = simulate_track_set(dataclasses.replace(specs["train"], n_tracks=3))
    assert np.array_equal(larger.head(3).measurements, smaller.measurements)
    assert all(spec.metadata["version"] == "v1" for spec in specs.values())
    assert merged["test_b"]["generator"]["turn_rate_dps"] == [5.0, 8.0]
    assert merged["test_b"]["generator"]["max_lateral_accel_g"] == 3.0
    assert merged["test_b"]["generator"]["speed_mps"] == [100.0, 250.0]  # from the defaults
    assert merged["test_c_sigma125"]["radar"] == {"type": "position", "noise_std_m": 125.0}
    assert merged["test_c_sigma500"]["radar"]["noise_std_m"] == 500.0
    assert merged["test_e"]["generator"]["type"] == "fixed"
    assert "duration_s" not in merged["test_e"]["generator"]  # a new type replaces the section
    assert specs["test_e"].rng_mode == "sequential" and specs["train"].rng_mode == "per_track"
    steps = {
        name: simulate_track_set(dataclasses.replace(specs[name], n_tracks=2)).n_steps
        for name in ("train", "test_d", "test_e")
    }
    assert steps == {"train": 150, "test_d": 75, "test_e": 135}


def test_merge_specs_merges_sections_and_replaces_a_changed_type():
    base = {
        "tracks": 1000,
        "generator": {"type": "random", "a": 1, "b": {"c": 2}},
        "radar": {"type": "position", "noise_std_m": 250.0},
    }
    override = {"tracks": 5, "generator": {"b": {"d": 3}}, "radar": {"noise_std_m": 125.0}}
    assert merge_specs(base, override) == {
        "tracks": 5,
        "generator": {"type": "random", "a": 1, "b": {"c": 2, "d": 3}},
        "radar": {"type": "position", "noise_std_m": 125.0},
    }
    replaced = merge_specs(base, {"generator": {"type": "fixed", "speed_mps": 110.0}})
    assert replaced["generator"] == {"type": "fixed", "speed_mps": 110.0}
    assert base["generator"]["b"] == {"c": 2}  # the inputs are not modified


def test_dataset_config_mistakes_are_reported(datasets_config):
    def build(sets):
        return build_dataset_specs({**datasets_config, "sets": sets})

    with pytest.raises(ConfigError, match="use the same seed 1"):
        build({"a": {"seed": 1}, "b": {"seed": 1}})
    with pytest.raises(ConfigError, match="missing 'seed' in set 'a'"):
        build({"a": None})
    with pytest.raises(ConfigError, match="set 'a': .*deg/s"):
        build({"a": {"seed": 1, "generator": {"turn_rate_dps": [5.0, 8.0]}}})
    with pytest.raises(ConfigError, match="unknown trajectory generator 'teleport'"):
        build({"a": {"seed": 1, "generator": {"type": "teleport"}}})
    with pytest.raises(ConfigError, match="set 'b' must have more tracks than the set it"):
        build({"a": {"seed": 1}, "b": {"extends": "a", "tracks": 1000}})  # 1000 by default
    with pytest.raises(ConfigError, match="set 'b' extends 'c', which is not another set"):
        build({"a": {"seed": 1}, "b": {"extends": "c", "tracks": 2000}})
    with pytest.raises(ConfigError, match="set 'b' extends 'b', which is not another set"):
        build({"b": {"extends": "b", "tracks": 2000}})
    with pytest.raises(ConfigError, match="may change only 'tracks', not seed"):
        build({"a": {"seed": 1}, "b": {"extends": "a", "tracks": 2000, "seed": 3}})
    with pytest.raises(ConfigError, match="set 'c' extends 'b', which extends another set"):
        chain = {"extends": "b", "tracks": 3000}
        build({"a": {"seed": 1}, "b": {"extends": "a", "tracks": 2000}, "c": chain})
    with pytest.raises(ConfigError, match="sets 'a' and 'c' use the same seed 1"):
        build({"a": {"seed": 1}, "b": {"extends": "a", "tracks": 2000}, "c": {"seed": 1}})
    extended = build({"b": {"extends": "a", "tracks": 2000}, "a": {"seed": 1}})  # any order
    assert (extended["b"].seed, extended["b"].n_tracks, extended["a"].n_tracks) == (1, 2000, 1000)
    without_version = {k: v for k, v in datasets_config.items() if k != "version"}
    with pytest.raises(ConfigError, match="missing 'version'"):
        build_dataset_specs(without_version)


def test_coordinated_turn_and_two_point_start_are_registered():
    turn = MOTION_MODELS.build(
        {"type": "coordinated_turn", "turn_rate_dps": -3.0, "accel_std_mps2": 1.0}, dt_s=2.0
    )
    assert isinstance(turn, CoordinatedTurn) and turn.turn_rate_dps == -3.0
    start = INITIALIZERS.build(
        {"type": "two_point"}, measurement=PositionMeasurement(250.0), dt_s=4.0
    )
    assert isinstance(start, TwoPointInitializer)
    assert start.covariance[2, 2] == pytest.approx(2 * 250.0**2 / 16.0)


IMM_MODES = [
    {"type": "constant_velocity", "accel_std_mps2": 0.1},
    {"type": "coordinated_turn", "turn_rate_dps": 3.0, "accel_std_mps2": 1.0},
    {"type": "coordinated_turn", "turn_rate_dps": -3.0, "accel_std_mps2": 1.0},
]


def test_imm_from_sojourn_times_follows_the_sampling_interval():
    spec = {"type": "imm", "modes": IMM_MODES, "sojourn_s": [40.0, 20.0, 20.0],
            "exit_probabilities": [[0, 0.5, 0.5], [1, 0, 0], [1, 0, 0]]}
    measurement = PositionMeasurement(250.0)
    two = ESTIMATORS.build(spec, dt_s=2.0, measurement=measurement).transition_matrix
    four = ESTIMATORS.build(spec, dt_s=4.0, measurement=measurement)
    np.testing.assert_allclose(four.transition_matrix, two @ two, atol=1e-12)
    # Without initial probabilities the chain starts from its stationary distribution.
    np.testing.assert_allclose(four.initial_mode_probabilities, [2 / 3, 1 / 6, 1 / 6])


@pytest.mark.parametrize(
    "extra",
    [
        {},  # neither a matrix nor sojourn times
        {"transition_matrix": np.eye(3).tolist(), "sojourn_s": [40.0, 20.0, 20.0]},
        {"transition_matrix": np.eye(3).tolist(), "exit_probabilities": np.eye(3).tolist()},
    ],
)
def test_imm_needs_one_way_of_switching(extra):
    with pytest.raises(ConfigError):
        ESTIMATORS.build({"type": "imm", "modes": IMM_MODES, **extra}, dt_s=2.0,
                         measurement=PositionMeasurement(250.0))


def test_build_trackers_names_the_failing_method():
    measurement = {"type": "position", "noise_std_m": 250.0}
    trackers = build_trackers(
        {"KF": {"type": "kalman", "motion": {"type": "constant_velocity", "accel_std_mps2": 2.0}}},
        measurement,
        {"type": "two_point"},
        2.0,
    )
    assert isinstance(trackers["KF"], Tracker)
    with pytest.raises(ConfigError, match="method 'broken'"):
        build_trackers(
            {"broken": {"type": "kalman", "motion": {"type": "constant_velocity",
                                                      "accel_std_mps2": -1.0}}},
            measurement,
            {"type": "two_point"},
            2.0,
        )
