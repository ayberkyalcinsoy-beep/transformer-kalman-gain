"""The committed experiment configs: they build, and the tuned settings are the ones the
tuning run selected."""

import pytest

from kalman_tracking.experiments.config import load_yaml
from kalman_tracking.experiments.evaluate import EvaluationSettings
from kalman_tracking.experiments.factory import build_trackers
from kalman_tracking.experiments.tuning import grid_values, imm_grid, start_params


@pytest.fixture(scope="module")
def baselines(repo_root):
    return load_yaml(repo_root / "configs" / "baselines.yaml")


@pytest.fixture(scope="module")
def evaluation(repo_root):
    return load_yaml(repo_root / "configs" / "evaluation.yaml")


@pytest.mark.parametrize("dt_s", [2.0, 4.0])
def test_every_baseline_builds(baselines, evaluation, dt_s):
    settings = EvaluationSettings.from_config(evaluation)
    trackers = build_trackers(baselines["methods"], settings.filter_measurement_model,
                              settings.initialization, dt_s)
    assert list(trackers) == list(baselines["methods"])
    reference = build_trackers({"reference": settings.reference},
                               settings.filter_measurement_model, settings.initialization, dt_s)
    assert reference["reference"].reports_covariance


def test_tuned_settings_are_those_of_the_tuning_run(repo_root, baselines, evaluation):
    selected = load_yaml(repo_root / baselines["tuned_in"])
    for name, spec in selected.items():
        assert baselines["methods"][name] == spec, name
    reference = evaluation["fixed_scenario"]["recovery"]["reference"]
    assert reference == selected["KF, best q"]
    assert set(baselines["sets"]) <= {"validation", "test_e"}  # Phase 2 never scores test sets


def test_tuning_starts_are_on_the_grid(repo_root):
    tuning = load_yaml(repo_root / "configs" / "tuning.yaml")
    assert len(grid_values(tuning["kalman"]["accel_std_mps2"])) > 1
    for bank in tuning["imm"]["banks"].values():
        grid = imm_grid(tuning["imm"]["grid"], bank["turn_rates"])
        for start in bank["starts"]:
            params = start_params(start, bank["turn_rates"])
            assert set(params) == set(grid)
            assert all(params[name] in grid[name] for name in grid)
