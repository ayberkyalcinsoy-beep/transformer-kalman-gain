"""The turn-start sweep (PLAN.md, Faz 4, step 5): the fixed scenario with its turn moved."""

import csv
import json
from datetime import date

import numpy as np
import pytest
import torch
import yaml

from kalman_tracking.evaluation import IN_TURN
from kalman_tracking.experiments.config import ConfigError
from kalman_tracking.experiments.factory import build_learned_filter
from kalman_tracking.experiments.turn_sweep import (
    PEAK,
    SpreadCriterion,
    SweepSettings,
    moved_turn,
    run_turn_sweep,
    spread_of,
    sweep_track_sets,
)
from kalman_tracking.learned import save_checkpoint
from kalman_tracking.models import PositionMeasurement
from kalman_tracking.visualization.evaluation import plot_turn_sweep

DAY = date(2026, 12, 4)
KF_BEST_Q = {"type": "kalman", "motion": {"type": "constant_velocity", "accel_std_mps2": 11.6}}


def _config(**changes):
    config = {
        "name": "sweep_test",
        "description": "turn-start sweep of the tests",
        "datasets": "configs/datasets_v2.yaml",
        "evaluation": "configs/evaluation.yaml",
        "sweep": {"start_times_s": [40, 140], "seed": 4242, "runs": 300},
        "criterion": {"max_spread": 0.05, "methods": ["KF, best q"]},
        "figure": {"marker": {"at_s": 120, "label": "Test-E"}},
        "methods": {"KF, best q": KF_BEST_Q},
    }
    config.update(changes)
    return config


def test_moved_turn_keeps_the_turn_and_the_length(datasets_v2_config):
    generator = datasets_v2_config["sets"]["test_e"]["generator"]
    moved = moved_turn(generator, 40.0)
    assert moved["segments"] == [
        {"duration_s": 40.0, "turn_rate_dps": 0.0},
        {"duration_s": 60.0, "turn_rate_dps": 3.0},
        {"duration_s": 170.0, "turn_rate_dps": 0.0},
    ]
    assert {key: value for key, value in moved.items() if key != "segments"} == {
        key: value for key, value in generator.items() if key != "segments"
    }


@pytest.mark.parametrize("start_s", [0.0, 210.0, 250.0])
def test_the_moved_turn_must_end_inside_the_track(datasets_v2_config, start_s):
    with pytest.raises(ConfigError, match="does not end inside"):
        moved_turn(datasets_v2_config["sets"]["test_e"]["generator"], start_s)


@pytest.mark.parametrize(
    "segments",
    [
        [{"duration_s": 100.0, "turn_rate_dps": 0.0}],
        [{"duration_s": 50.0, "turn_rate_dps": 3.0}, {"duration_s": 50.0, "turn_rate_dps": -3.0}],
    ],
)
def test_the_scenario_must_fly_exactly_one_turn(segments):
    with pytest.raises(ConfigError, match="exactly one turn"):
        moved_turn({"type": "fixed", "speed_mps": 110.0, "segments": segments}, 10.0)


def test_the_sets_differ_only_in_when_the_turn_comes(datasets_v2_config):
    sweep = SweepSettings(start_times_s=(40.0, 140.0), seed=4242, runs=3)
    sets = sweep_track_sets(datasets_v2_config, "test_e", sweep)
    early, late = sets[40.0], sets[140.0]
    assert early.n_steps == late.n_steps == 135
    assert early.turns.start_s.tolist() == [40.0] * 3
    assert late.turns.start_s.tolist() == [140.0] * 3
    # the same noise at every start time, and the same flight up to the earlier turn
    np.testing.assert_allclose(
        early.measurements - early.states[..., :2], late.measurements - late.states[..., :2],
        atol=1e-6,
    )
    before = early.times <= 40.0
    np.testing.assert_allclose(early.states[:, before], late.states[:, before], atol=1e-6)
    assert not np.allclose(early.states[:, ~before], late.states[:, ~before])


@pytest.mark.parametrize("starts", [[], [60, 40], [40, 40]])
def test_the_start_times_must_increase(starts):
    config = _config(sweep={"start_times_s": starts, "seed": 1, "runs": 10})
    with pytest.raises(ConfigError, match="increasing"):
        SweepSettings.from_config(config)


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"sweep": {"start_times_s": [40], "seed": 1, "runs": 0}}, "runs must be at least 1"),
        ({"criterion": {"max_spread": -0.01, "methods": ["KF, best q"]}}, "max_spread of 0"),
        ({"criterion": {"max_spread": 0.05, "methods": []}}, "max_spread of 0"),
    ],
)
def test_the_sweep_settings_are_checked(changes, message):
    with pytest.raises(ConfigError, match=message):
        SweepSettings.from_config(_config(**changes))


def test_the_scenario_is_a_set_of_the_datasets_config(datasets_v2_config):
    sweep = SweepSettings(start_times_s=(40.0,), seed=1, runs=1)
    with pytest.raises(ConfigError, match="no set 'test_z'"):
        sweep_track_sets(datasets_v2_config, "test_z", sweep)


def test_the_criterion_and_the_figure_name_methods_of_the_sweep():
    config = _config(criterion={"max_spread": 0.05, "methods": ["GRU, seed 1"]})
    with pytest.raises(ConfigError, match="GRU, seed 1"):
        SweepSettings.from_config(config).check_methods(["KF, best q"])
    config = _config(figure={"dashed": ["GRU, seed 1"]})
    with pytest.raises(ConfigError, match="GRU, seed 1"):
        SweepSettings.from_config(config).check_methods(["KF, best q"])


def test_the_figure_settings_are_read():
    config = _config(
        figure={
            "band": {"from_s": 30, "to_s": 60, "label": "first turns"},
            "marker": {"at_s": 120, "label": "Test-E"},
            "dashed": ["KF, best q"],
        }
    )
    settings = SweepSettings.from_config(config)
    assert settings.band == (30.0, 60.0, "first turns")
    assert settings.marker == (120.0, "Test-E")
    assert settings.dashed == ("KF, best q",)
    assert SweepSettings.from_config(_config(criterion=None, figure=None)).criterion is None


def test_the_spread_is_the_worst_rmse_over_the_best():
    spread = spread_of({40.0: 100.0, 80.0: 105.0, 120.0: 102.0})
    assert (spread.best_s, spread.best_m, spread.worst_s, spread.worst_m) == (
        40.0, 100.0, 80.0, 105.0
    )
    assert spread.excess == pytest.approx(0.05)
    assert spread.within(0.05)  # "at most 5 % above the best" includes 5 % itself
    assert not spread.within(0.049)
    criterion = SpreadCriterion(0.05, ("a",))
    assert criterion.verdicts({"a": spread, "b": spread_of({40.0: 1.0, 80.0: 9.0})}) == {"a": True}
    with pytest.raises(ValueError):
        spread_of({})


def test_the_turn_must_leave_a_step_after_the_burn_in(repo_root, tmp_path):
    config = _config(sweep={"start_times_s": [20, 140], "seed": 4242, "runs": 2})
    with pytest.raises(ConfigError, match="no step before it"):
        run_turn_sweep(config, repo_root, tmp_path, DAY, log=False)


def test_the_sweep_repeats_the_record_of_phase_3(repo_root, tmp_path):
    """The scores of "KF, best q" with the turn at 40 and 140 s are those of the Phase 3 sweep
    (results/runs/2026-12-04_gru_turn_start_sweep/sweep.json), which a script outside the
    package computed with the v1 datasets config: the scenario of the sweep is the same in v1
    and v2."""
    run_dir, sweep = run_turn_sweep(_config(), repo_root, tmp_path, DAY)
    early, late = sweep.results[40.0], sweep.results[140.0]
    kf_early, kf_late = early.scores["KF, best q"], late.scores["KF, best q"]
    recorded = {
        (kf_early.rmse[IN_TURN].value, 229.96278140087355),
        (kf_early.rmse[IN_TURN].low, 225.98133206051415),
        (kf_early.rmse[IN_TURN].high, 234.13253925565778),
        (kf_early.peak.value, 253.9647135176694),
        (kf_late.rmse[IN_TURN].value, 231.9673074227391),
        (kf_late.peak.value, 251.16804451622428),
        (early.details["recovery_threshold_m"], 330.1072778396781),
    }
    for found, expected in recorded:
        assert found == pytest.approx(expected, rel=1e-9)
    assert early.details["burn_in_s"] == 20.0  # that of the random sets, not Test-E's 60 s
    assert (early.details["turn_start_s"], early.details["turn_end_s"]) == (40.0, 100.0)

    spread = sweep.spreads["KF, best q"]
    assert (spread.best_s, spread.worst_s) == (40.0, 140.0)
    assert sweep.verdicts == {"KF, best q": True}
    assert sweep.values(PEAK)["KF, best q"] == [kf_early.peak.value, kf_late.peak.value]

    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["scenario"] == {
        "set": "test_e", "speed_mps": 110.0, "turn_s": 60.0, "turn_rate_dps": 3.0,
        "total_s": 270.0, "start_times_s": [40.0, 140.0], "seed": 4242, "runs": 300,
        "burn_in_s": 20.0,
    }
    assert metrics["criterion"]["met"] is True
    assert set(metrics["sets"]) == {"turn_at_40s", "turn_at_140s"}
    assert metrics["spreads"]["KF, best q"]["spread"] == pytest.approx(spread.excess)
    with open(run_dir / "tables" / "spreads.csv", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert [row["method"] for row in rows] == ["KF, best q"]
    for name in ("config.yaml", "summary.md", "figures/turn_sweep.png",
                 "tables/turn_sweep.csv", "tables/turn_at_40s_scores.csv"):
        assert (run_dir / name).exists(), name
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert "'test_e' (110 m/s, a turn of 60 s at 3 °/s, 270 s in all)" in summary
    assert "is at most +5 %: met." in summary
    log = (tmp_path / "LOG.md").read_text(encoding="utf-8")
    assert "criterion (at most +5 %): met" in log


@pytest.mark.parametrize("log", [False, True])
def test_a_sweep_without_criterion_reports_the_spreads(repo_root, tmp_path, log):
    """As configs/sweep_transformer_v2.yaml: a learned gain and no criterion; here also no
    figure settings."""
    spec = {
        "base": {"type": "constant_velocity", "accel_std_mps2": 11.6},
        "features": {"position_scale_m": 250.0, "velocity_scale_mps": 125.0},
        "network": {"type": "gru", "hidden_size": 8},
    }
    checkpoint = tmp_path / "checkpoints" / "gru" / "model.pt"
    torch.manual_seed(0)
    save_checkpoint(checkpoint, build_learned_filter(spec, 2.0, PositionMeasurement(250.0)), spec,
                    {"seed": 0})
    methods = {"KF, best q": KF_BEST_Q, "GRU": {"type": "learned_gain",
                                                "checkpoint": str(checkpoint)}}
    config = _config(sweep={"start_times_s": [40, 140], "seed": 4242, "runs": 3},
                     criterion=None, figure=None, methods=methods)
    run_dir, sweep = run_turn_sweep(config, repo_root, tmp_path, DAY, log=log)
    assert set(sweep.spreads) == {"KF, best q", "GRU"} and sweep.verdicts == {}
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["criterion"] is None
    assert set(metrics["spreads"]) == {"KF, best q", "GRU"}
    record = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8"))
    assert len(record["data"]["checkpoints"]) == 1  # the model, by its path
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert "| Method | Best (m) | at (s) | Worst (m) | at (s) | Spread |\n" in summary
    assert "Criterion:" not in summary
    assert (run_dir / "figures" / "turn_sweep.png").stat().st_size > 0
    if log:
        line = (tmp_path / "LOG.md").read_text(encoding="utf-8")
        assert "spread of the RMSE in the turn over the start times: KF, best q +" in line
        assert "criterion" not in line
    else:
        assert not (tmp_path / "LOG.md").exists()


def test_the_sweep_figure_is_drawn(tmp_path):
    path = plot_turn_sweep(
        [40.0, 80.0],
        {"RMSE (m)": {"a": [1.0, 2.0], "b": [2.0, 1.0]}, "Peak (m)": {"a": [3.0, 4.0],
                                                                      "b": [4.0, 3.0]}},
        tmp_path / "figures" / "sweep.png",
        {"a": "#257de0", "b": "#f47230"},
        dashed=["b"],
        band=(30.0, 60.0, "band"),
        marker=(70.0, "marker"),
    )
    assert path.exists() and path.stat().st_size > 0
