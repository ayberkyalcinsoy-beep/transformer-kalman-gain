"""Configuration loading, registries and the composition root."""

import numpy as np
import pytest

from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.factory import (
    ESTIMATORS,
    MEASUREMENT_MODELS,
    MOTION_MODELS,
    build_preliminary_experiment,
)
from kalman_tracking.experiments.registry import Registry
from kalman_tracking.filters import InteractingMultipleModel, KalmanFilter
from kalman_tracking.models import ConstantVelocity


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
