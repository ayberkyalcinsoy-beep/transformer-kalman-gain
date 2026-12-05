"""Scoring and tuning end to end, on small versions of the real sets in a temporary folder."""

import copy
import csv
import dataclasses
import json
import math
from datetime import date

import numpy as np
import pytest
import yaml

from kalman_tracking.datasets import simulate_track_set
from kalman_tracking.evaluation import (
    AFTER_TURN,
    BEFORE_TURN,
    IN_TURN,
    OVERALL,
    Interval,
    aligned_rmse,
    squared_position_error,
)
from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import generate_datasets
from kalman_tracking.experiments.evaluate import (
    FIXED_SCENARIO,
    RANDOM,
    TURN_START,
    EvaluationSettings,
    sampling_interval,
    score_fixed_scenario,
    score_random_set,
)
from kalman_tracking.experiments.factory import build_dataset_specs, build_trackers
from kalman_tracking.experiments.pipeline import Experiment, run_evaluation
from kalman_tracking.experiments.reporting import set_summary
from kalman_tracking.experiments.runs import LOG_HEADER
from kalman_tracking.experiments.tuning import ValidationObjective, run_tuning
from kalman_tracking.filters import StateEstimator, Tracker

DAY = date(2026, 12, 3)
SETS = {"validation": 24, "test_a": 6, "test_d": 6}  # test_e keeps its 300 runs


def _kalman(accel_std_mps2):
    return {"type": "kalman", "motion": {"type": "constant_velocity",
                                         "accel_std_mps2": accel_std_mps2}}


IMM = {
    "type": "imm",
    "modes": [
        {"type": "constant_velocity", "accel_std_mps2": 0.1},
        {"type": "coordinated_turn", "turn_rate_dps": 3.0, "accel_std_mps2": 2.0},
        {"type": "coordinated_turn", "turn_rate_dps": -3.0, "accel_std_mps2": 2.0},
    ],
    "sojourn_s": [40.0, 20.0, 20.0],
    "exit_probabilities": [[0, 0.5, 0.5], [1, 0, 0], [1, 0, 0]],
}


@pytest.fixture(scope="module")
def workspace(tmp_path_factory, repo_root):
    """Small sets, written to a temporary folder, with configs that point at them."""
    root = tmp_path_factory.mktemp("evaluation")
    datasets = copy.deepcopy(load_yaml(repo_root / "configs" / "datasets.yaml"))
    datasets["output_dir"] = str(root / "synthetic")
    datasets["manifest"] = str(root / "manifest.json")
    for name, tracks in SETS.items():
        datasets["sets"][name]["tracks"] = tracks
    generate_datasets(datasets, root, "small.yaml", names=[*SETS, "test_e"])
    (root / "datasets.yaml").write_text(yaml.safe_dump(datasets), encoding="utf-8")

    evaluation = load_yaml(repo_root / "configs" / "evaluation.yaml")
    evaluation["fixed_scenario"]["recovery"]["reference"] = _kalman(6.0)
    evaluation["bootstrap"]["resamples"] = 300
    evaluation["runtime"].update(warmup=1, repeats=2)
    (root / "evaluation.yaml").write_text(yaml.safe_dump(evaluation), encoding="utf-8")
    return root


def _experiment(workspace, **changes):
    config = {
        "name": "baselines",
        "description": "small baselines",
        "datasets": str(workspace / "datasets.yaml"),
        "evaluation": str(workspace / "evaluation.yaml"),
        "sets": ["validation", "test_e"],
        "methods": {"KF, low q": _kalman(0.5), "KF, high q": _kalman(6.0), "IMM": IMM},
        "comparisons": [["IMM", "KF, high q"]],
    }
    config.update(changes)
    return config


def test_evaluation_run(workspace):
    results_dir = workspace / "results"
    run_dir, results = run_evaluation(_experiment(workspace), workspace, results_dir, DAY)
    validation, fixed = results
    assert (validation.kind, fixed.kind) == (RANDOM, FIXED_SCENARIO)
    assert validation.phases == (OVERALL, "straight", "turn", "post_turn")
    assert fixed.phases == (OVERALL, BEFORE_TURN, IN_TURN, AFTER_TURN)

    # Kalman filters and the IMM report a covariance, so all have a NEES.
    assert all(scores.nees is not None for scores in validation.scores.values())
    assert all(scores.peak is not None for scores in fixed.scores.values())
    # The recovery threshold comes from the reference filter, here the same as "KF, high q".
    high_q = fixed.scores["KF, high q"].rmse[BEFORE_TURN].value
    assert fixed.details["recovery_threshold_m"] == pytest.approx(1.5 * high_q)
    # The low-q filter of the proposal still shows its large error in the turn.
    low_q = fixed.scores["KF, low q"]
    assert low_q.rmse[IN_TURN].value > 3 * low_q.rmse[BEFORE_TURN].value
    assert low_q.peak.value > 1500.0
    # The peak is the largest step RMSE after the burn-in (60 s). For some methods the error
    # right after the start is larger, so leaving out the burn-in matters here.
    for name, scores in fixed.scores.items():
        curve = fixed.step_rmse[name]
        assert scores.peak.value == pytest.approx(curve[fixed.times > 60.0].max(), rel=1e-12)
    assert any(scores.peak.value < fixed.step_rmse[name].max()
               for name, scores in fixed.scores.items())

    for comparison in validation.comparisons:
        first = validation.scores[comparison.first].rmse[comparison.phase].value
        second = validation.scores[comparison.second].rmse[comparison.phase].value
        assert comparison.difference.value == pytest.approx(first - second)

    names = {path.name for path in run_dir.rglob("*") if path.is_file()}
    assert {"config.yaml", "metrics.json", "summary.md", "validation_scores.csv",
            "validation_comparisons.csv", "validation_aligned_curves.csv",
            "test_e_scores.csv", "test_e_step_rmse.csv", "test_e_step_rmse.png",
            "validation_aligned_rmse.png"} <= names
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert set(metrics["sets"]) == {"validation", "test_e"}
    assert metrics["provenance"]["package_version"]
    recorded = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8"))
    assert set(recorded["data"]["sets"]) == {"validation", "test_e"}
    log = (results_dir / "LOG.md").read_text(encoding="utf-8")
    assert log.startswith(LOG_HEADER) and "small baselines" in log
    with open(run_dir / "tables" / "test_e_scores.csv", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert {row["metric"] for row in rows} >= {"rmse_m", "peak_m", "recovery_s",
                                                "runtime_us_per_step"}


def test_tuning_scores_like_the_evaluation(workspace):
    """The tuning objective must give the same RMSE as the evaluation, phase by phase."""
    config = _experiment(workspace, sets=["validation"], comparisons=[])
    _, (result,) = run_evaluation(config, workspace, workspace / "same", DAY, log=False)
    experiment = Experiment.load(config, workspace)
    track_set, _ = experiment.load_set("validation")
    objective = ValidationObjective(track_set, experiment.settings)
    for name, spec in config["methods"].items():
        scores = objective(spec)
        assert list(scores) == list(result.phases)
        for phase, value in scores.items():
            assert value == pytest.approx(result.scores[name].rmse[phase].value, rel=1e-12)
    assert objective.calls == len(config["methods"])


def test_locked_sets_need_the_final_flag(workspace):
    config = _experiment(workspace, sets=["test_a"], comparisons=[])
    with pytest.raises(ConfigError, match="only Phase 5"):
        run_evaluation(config, workspace, workspace / "locked", DAY)
    _, (result,) = run_evaluation(config, workspace, workspace / "final", DAY, final=True,
                                  log=False)
    assert result.name == "test_a"
    assert not (workspace / "final" / "LOG.md").exists()


def test_sparse_set_uses_its_own_sampling_interval(workspace):
    experiment = Experiment.load(_experiment(workspace), workspace)
    track_set, _ = experiment.load_set("test_d")
    assert sampling_interval(track_set) == 4.0
    config = _experiment(workspace, sets=["test_d"], comparisons=[])
    _, (result,) = run_evaluation(config, workspace, workspace / "sparse", DAY, final=True,
                                  log=False)
    assert result.dt_s == 4.0
    # The filters run at T = 4 s, and the burn-in is time-based: the five steps up to 20 s
    # are left out.
    settings = experiment.settings
    tracker = build_trackers({"KF": _kalman(6.0)}, settings.filter_measurement_model,
                             settings.initialization, 4.0)["KF"]
    squared = squared_position_error(tracker.track(track_set.measurements), track_set.states)
    assert np.count_nonzero(track_set.times <= 20.0) == 5
    expected = math.sqrt(squared[:, 5:].mean())
    assert result.scores["KF, high q"].rmse[OVERALL].value == pytest.approx(expected, rel=1e-12)


def test_configuration_mistakes(workspace):
    with pytest.raises(ConfigError, match="unknown set"):
        run_evaluation(_experiment(workspace, sets=["holdout"]), workspace, workspace / "x", DAY)
    with pytest.raises(ConfigError, match="unknown method"):
        run_evaluation(_experiment(workspace, comparisons=[["IMM", "GRU"]]), workspace,
                       workspace / "x", DAY)
    with pytest.raises(ConfigError, match="names two methods"):
        run_evaluation(_experiment(workspace, comparisons=[["IMM", "KF, low q", "KF, high q"]]),
                       workspace, workspace / "x", DAY)
    with pytest.raises(ConfigError, match="group 'G' must list methods of the experiment; "
                       "unknown: GRU, members: 2"):
        run_evaluation(_experiment(workspace, groups={"G": ["IMM", "GRU"]}), workspace,
                       workspace / "x", DAY)
    with pytest.raises(ConfigError, match="unknown: none, members: 0"):
        run_evaluation(_experiment(workspace, groups={"G": []}), workspace, workspace / "x", DAY)
    assert not (workspace / "x").exists()  # nothing is written when the config is wrong
    settings = EvaluationSettings.from_config(load_yaml(workspace / "evaluation.yaml"))
    assert settings.locked_sets == ("test_a", "test_b", "test_c_sigma125", "test_c_sigma500",
                                    "test_d")


def test_data_files_are_checked(workspace):
    experiment = Experiment.load(_experiment(workspace), workspace)
    path = experiment.layout.file_of("validation")
    original = path.read_bytes()
    try:
        path.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        with pytest.raises(ValueError, match="does not match the data manifest"):
            experiment.load_set("validation")
        path.unlink()
        with pytest.raises(FileNotFoundError, match="generate_data.py"):
            experiment.load_set("validation")
    finally:
        path.write_bytes(original)
    irregular, _ = experiment.load_set("validation")
    times = irregular.times.copy()
    times[1] += 0.5
    with pytest.raises(ValueError, match="constant interval"):
        sampling_interval(dataclasses.replace(irregular, times=times))


def test_fixed_scenario_needs_one_turn_shared_by_all_runs(workspace):
    experiment = Experiment.load(_experiment(workspace), workspace)
    settings = experiment.settings
    trackers = build_trackers({"KF": _kalman(6.0)}, settings.filter_measurement_model,
                              settings.initialization, 2.0)
    random_set, _ = experiment.load_set("validation")
    with pytest.raises(ValueError, match="exactly one turn per run"):
        score_fixed_scenario(random_set, trackers, trackers["KF"], settings)
    fixed, _ = experiment.load_set("test_e")
    start = fixed.turns.start_s.copy()
    start[5] += 2.0
    moved = dataclasses.replace(fixed, turns=dataclasses.replace(fixed.turns, start_s=start))
    with pytest.raises(ValueError, match="do not share one turn"):
        score_fixed_scenario(moved, trackers, trackers["KF"], settings)


class _MeansOnly(StateEstimator):
    """Reports estimates but no covariance, as the learned filters will (Phase 3)."""

    def __init__(self, inner: StateEstimator) -> None:
        self._inner = inner

    def estimate(self, measurements, initial):
        return self._inner.estimate(measurements, initial)


def test_methods_without_a_covariance_are_scored_without_nees(workspace):
    experiment = Experiment.load(_experiment(workspace), workspace)
    settings = experiment.settings
    track_set, _ = experiment.load_set("validation")
    kalman = build_trackers({"KF": _kalman(6.0)}, settings.filter_measurement_model,
                            settings.initialization, 2.0)["KF"]
    means_only = Tracker(_MeansOnly(kalman.estimator), kalman.initializer)
    assert not means_only.reports_covariance
    result = score_random_set(track_set, {"KF": kalman, "means only": means_only}, settings,
                              [("means only", "KF")])
    assert result.scores["KF"].nees is not None and result.scores["means only"].nees is None
    assert result.scores["means only"].rmse == result.scores["KF"].rmse
    assert all(c.difference == Interval(0.0, 0.0, 0.0) for c in result.comparisons)
    nees_table = set_summary(result).split("Mean NEES")[1].split("Paired differences")[0]
    assert "| KF |" in nees_table and "means only" not in nees_table


def test_turn_start_curves_leave_out_turns_already_under_way(workspace, datasets_v2_config):
    """In data v2 a track may start in a turn. Its start is not seen, so the curve aligned
    to the first step of the turns leaves that turn out."""
    settings = Experiment.load(_experiment(workspace), workspace).settings
    spec = build_dataset_specs(datasets_v2_config)["validation"]
    track_set = simulate_track_set(dataclasses.replace(spec, n_tracks=30))
    turns = track_set.turns
    started = turns.start_s > 0.0
    assert 0 < np.count_nonzero(~started) < len(turns)
    kalman = build_trackers({"KF": _kalman(6.0)}, settings.filter_measurement_model,
                            settings.initialization, 2.0)["KF"]
    result = score_random_set(track_set, {"KF": kalman}, settings)
    assert result.details["turns_started_in_the_track"] == np.count_nonzero(started)
    squared = squared_position_error(kalman.track(track_set.measurements), track_set.states)
    offsets = np.arange(-settings.steps_before, settings.steps_after + 1)
    scored = track_set.times > settings.burn_in_s
    expected = aligned_rmse(squared, turns.track[started], turns.first_step[started], offsets,
                            scored)
    np.testing.assert_array_equal(result.aligned["KF"][TURN_START].counts, expected.counts)
    np.testing.assert_allclose(result.aligned["KF"][TURN_START].rmse, expected.rmse)


def test_tuning_run(workspace):
    config = {
        "name": "tuning",
        "description": "small tuning",
        "datasets": str(workspace / "datasets.yaml"),
        "evaluation": str(workspace / "evaluation.yaml"),
        "set": "validation",
        "kalman": {"accel_std_mps2": {"geomspace": [0.5, 20.0, 6]}},
        "imm": {
            "max_sweeps": 3,
            "grid": {
                "cv_accel_std_mps2": [0.1, 0.5],
                "ct_accel_std_mps2": [1.0, 3.0],
                "turn_rate_dps": [2.0, 3.0, 4.0],
                "straight_sojourn_s": [40.0],
                "turn_sojourn_s": [20.0],
                "turn_exit": ["to_straight", "uniform"],
            },
            "banks": {
                "IMM, 3 modes": {"turn_rates": 1, "starts": [
                    {"cv_accel_std_mps2": 0.1, "ct_accel_std_mps2": 1.0, "turn_rate_dps": [3.0],
                     "straight_sojourn_s": 40.0, "turn_sojourn_s": 20.0,
                     "turn_exit": "to_straight"}]},
            },
        },
    }
    run_dir, selected = run_tuning(config, workspace, workspace / "tuning", DAY)
    assert set(selected) == {"KF, best q", "IMM, 3 modes"}
    with open(run_dir / "tables" / "kalman_search.csv", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    best = min(rows, key=lambda row: float(row["rmse_overall_m"]))
    assert selected["KF, best q"]["motion"]["accel_std_mps2"] == float(best["accel_std_mps2"])
    assert yaml.safe_load((run_dir / "selected.yaml").read_text(encoding="utf-8")) == selected
    assert (run_dir / "figures" / "kalman_q_search.png").exists()
    assert "small tuning" in (workspace / "tuning" / "LOG.md").read_text(encoding="utf-8")
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    listed = [line.split(":")[0][2:] for line in summary.splitlines() if line.startswith("- ")]
    assert listed[-6:] == ["cv_accel_std_mps2", "ct_accel_std_mps2", "turn_rate_1_dps",
                           "straight_sojourn_s", "turn_sojourn_s", "turn_exit"]
    with pytest.raises(ConfigError, match="only Phase 5"):
        run_tuning({**config, "set": "test_a"}, workspace, workspace / "tuning", DAY)
    no_banks = {**config, "imm": {**config["imm"], "banks": {}}}
    with pytest.raises(ConfigError, match="at least one mode bank"):
        run_tuning(no_banks, workspace, workspace / "tuning", DAY)
    unknown_exit = copy.deepcopy(config)
    unknown_exit["imm"]["grid"]["turn_exit"] = ["to_straight", "sideways"]
    with pytest.raises(ConfigError, match="unknown turn_exit"):
        run_tuning(unknown_exit, workspace, workspace / "tuning", DAY)
    two_rates = copy.deepcopy(config)
    two_rates["imm"]["banks"]["IMM, 3 modes"]["starts"][0]["turn_rate_dps"] = [2.0, 3.0]
    with pytest.raises(ConfigError, match="lists 2"):
        run_tuning(two_rates, workspace, workspace / "tuning", DAY)
    assert len(list((workspace / "tuning" / "runs").iterdir())) == 1  # no run folder for these
    quick = copy.deepcopy(config)
    quick["kalman"]["accel_std_mps2"] = [2.0, 8.0]
    quick["imm"]["max_sweeps"] = 1
    run_dir, _ = run_tuning(quick, workspace, workspace / "quiet", DAY, log=False)
    assert run_dir.exists() and not (workspace / "quiet" / "LOG.md").exists()


def test_groups_of_methods(workspace):
    """A group, e.g. the seeds of a learned filter, gets the mean, smallest and largest score
    of its members."""
    groups = {"KF, both q": ["KF, low q", "KF, high q"], "IMM alone": ["IMM"]}
    run_dir, (validation, fixed) = run_evaluation(
        _experiment(workspace, groups=groups), workspace, workspace / "groups", DAY, log=False
    )
    for result in (validation, fixed):
        assert list(result.groups) == list(groups)
        both = result.groups["KF, both q"]
        assert both.members == ("KF, low q", "KF, high q")
        for phase in result.phases:
            values = [result.scores[member].rmse[phase].value for member in both.members]
            spread = both.rmse[phase]
            assert spread.value == pytest.approx(np.mean(values), rel=1e-12)
            assert (spread.low, spread.high) == (min(values), max(values))
    assert validation.groups["KF, both q"].peak is None
    assert validation.groups["KF, both q"].recovery_s is None
    peaks = [fixed.scores[name].peak.value for name in groups["KF, both q"]]
    assert fixed.groups["KF, both q"].peak.value == pytest.approx(np.mean(peaks), rel=1e-12)
    recovery = fixed.scores["IMM"].recovery_s.value
    assert fixed.groups["IMM alone"].recovery_s == Interval(recovery, recovery, recovery)

    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    recorded = metrics["sets"]["test_e"]["groups"]["KF, both q"]
    assert recorded["members"] == groups["KF, both q"] and recorded["peak_m"]["max"] == max(peaks)
    assert metrics["sets"]["validation"]["groups"]["IMM alone"]["peak_m"] is None
    with open(run_dir / "tables" / "test_e_groups.csv", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert {row["metric"] for row in rows} == {"rmse_m", "peak_m", "recovery_s"}
    assert rows[0]["members"] == "KF, low q; KF, high q"
    with open(run_dir / "tables" / "validation_groups.csv", encoding="utf-8") as stream:
        assert {row["metric"] for row in csv.DictReader(stream)} == {"rmse_m"}
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert summary.count("Groups of methods") == 2 and "| KF, both q | 2 |" in summary


UPPER_BOUND = {"type": "known_maneuvers", "accel_std_mps2": 0.0}


def test_the_upper_bound_is_built_for_every_set(workspace):
    config = _experiment(
        workspace,
        sets=["validation", "test_d", "test_e"],
        methods={"KF, high q": _kalman(6.0), "Upper bound": UPPER_BOUND},
        comparisons=[["Upper bound", "KF, high q"]],
    )
    _, results = run_evaluation(config, workspace, workspace / "bound", DAY, final=True,
                                log=False)
    for result in results:
        bound, kalman = result.scores["Upper bound"], result.scores["KF, high q"]
        # It knows every turn: far better than the Kalman filter everywhere, the turns most.
        phase = "turn" if result.kind == RANDOM else IN_TURN
        assert bound.rmse[OVERALL].value < 0.75 * kalman.rmse[OVERALL].value
        assert bound.rmse[phase].value < 0.6 * kalman.rmse[phase].value
        assert 0.0 < bound.runtime_s_per_step < math.inf  # timed on one track
        assert bound.nees is None or bound.nees[OVERALL] > 0.0
    assert [result.dt_s for result in results] == [2.0, 4.0, 2.0]


def test_the_upper_bound_knows_the_noise_of_its_set(workspace):
    experiment = Experiment.load(_experiment(workspace), workspace)
    settings = experiment.settings
    track_set, _ = experiment.load_set("validation")
    spec = track_set.metadata["spec"]
    quieter = dataclasses.replace(
        track_set, metadata={**track_set.metadata, "spec": {**spec, "radar": {
            "type": "position", "noise_std_m": 125.0}}}
    )
    methods = {"KF": _kalman(6.0), "Upper bound": UPPER_BOUND}
    trackers = build_trackers(methods, settings.filter_measurement_model,
                              settings.initialization, 2.0, quieter)
    assert trackers["KF"].initializer.covariance[0, 0] == 250.0**2  # what the filters assume
    assert trackers["Upper bound"].initializer.covariance[0, 0] == 125.0**2  # the set's truth
    assert trackers["Upper bound"].estimator.n_tracks == track_set.n_tracks
    with pytest.raises(ConfigError, match="method 'Upper bound': it knows the tracks of a set"):
        build_trackers(methods, settings.filter_measurement_model, settings.initialization, 2.0)
    unrecorded = dataclasses.replace(track_set, metadata={"spec": {}})
    with pytest.raises(ConfigError, match="does not record its radar"):
        build_trackers(methods, settings.filter_measurement_model, settings.initialization, 2.0,
                       unrecorded)
