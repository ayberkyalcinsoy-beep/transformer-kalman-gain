"""Training end to end, on small versions of the real sets in a temporary folder, the
learning checks, and the evaluation of the trained model with the same code as every other
method."""

import copy
import csv
import dataclasses
import json
import shutil
from datetime import date
from types import SimpleNamespace

import numpy as np
import pytest
import torch
import yaml

from kalman_tracking.evaluation.metrics import rmse, squared_position_error
from kalman_tracking.experiments import training as training_pipeline
from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import generate_datasets
from kalman_tracking.experiments.error_analysis import (
    TagThresholds,
    run_error_analysis,
    track_tags,
)
from kalman_tracking.experiments.factory import build_trackers
from kalman_tracking.experiments.learning_checks import (
    Tracks,
    check_memorize,
    no_turns_name,
    run_learning_checks,
    without_turns,
)
from kalman_tracking.experiments.pipeline import Experiment, resolve_checkpoints, run_evaluation
from kalman_tracking.experiments.search import run_search, search_pools
from kalman_tracking.experiments.training import (
    load_training_config,
    run_training,
    training_seeds,
    training_settings,
    training_stages,
    use_deterministic_torch,
)
from kalman_tracking.learned import (
    EpochRecord,
    LearningRateDecay,
    Stage,
    TrainingResult,
    TrainingSettings,
    read_checkpoint,
)
from kalman_tracking.visualization.training import plot_training_curve

DAY = date(2026, 12, 4)
SETS = {"train": 12, "validation": 12}


@pytest.fixture(scope="module")
def workspace(tmp_path_factory, repo_root):
    root = tmp_path_factory.mktemp("training")
    datasets = copy.deepcopy(load_yaml(repo_root / "configs" / "datasets.yaml"))
    datasets["output_dir"] = str(root / "synthetic")
    datasets["manifest"] = str(root / "manifest.json")
    # More tracks fly no turn than in the real sets, so that the small sets have some for
    # check 3.
    datasets["defaults"]["generator"]["straight_only_probability"] = 0.3
    for name, tracks in SETS.items():
        datasets["sets"][name]["tracks"] = tracks
    generate_datasets(datasets, root, "small.yaml", names=[*SETS, "test_e"])
    (root / "datasets.yaml").write_text(yaml.safe_dump(datasets), encoding="utf-8")
    evaluation = load_yaml(repo_root / "configs" / "evaluation.yaml")
    evaluation["bootstrap"]["resamples"] = 200
    evaluation["runtime"].update(warmup=1, repeats=2)
    (root / "evaluation.yaml").write_text(yaml.safe_dump(evaluation), encoding="utf-8")
    return root


def _config(workspace, repo_root, **changes):
    config = load_yaml(repo_root / "configs" / "train_gru.yaml")
    config.update(
        datasets=str(workspace / "datasets.yaml"),
        evaluation=str(workspace / "evaluation.yaml"),
        train_set="train",  # the small workspace has no train_30k
        train_tracks=8,
        device="cpu",
    )
    config["model"]["network"]["hidden_size"] = 8
    config["training"].update(
        batch_size=4,
        validation_batch_size=4,
        stages=[
            {"piece_steps": 50, "epochs": 1},
            {"piece_steps": None, "epochs": 2, "patience": 1},
        ],
    )
    config.update(changes)
    return config


def _train(workspace, config, seed=1):
    return run_training(
        config, workspace, workspace / "results", workspace / "checkpoints", DAY, seed=seed
    )


def test_training_run_writes_its_record_and_checkpoint(workspace, repo_root):
    epochs = []
    run_dir, result = run_training(
        _config(workspace, repo_root),
        workspace,
        workspace / "results",
        workspace / "checkpoints",
        DAY,
        seed=1,
        progress=epochs.append,
    )
    assert run_dir.name == "2026-12-04_gru_30k_seed1"
    assert [record.stage for record in result.history][:1] == [1] and len(epochs) >= 2
    checkpoint = workspace / "checkpoints" / run_dir.name / "model.pt"
    content = read_checkpoint(checkpoint)
    assert content["seed"] == 1 and content["run"] == run_dir.name
    assert content["best_epoch"] == result.best_epoch

    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["parameters"] > 0 and metrics["epochs"] == len(result.history)
    assert metrics["best_validation_rmse_m"] == pytest.approx(result.best_validation_rmse_m)
    assert metrics["checkpoint"]["file"].endswith(f"{run_dir.name}/model.pt")
    assert len(metrics["base_gain"]) == 4 and metrics["provenance"]["torch_version"]
    config = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8"))
    assert config["data"]["sets"]["train"]["tracks"] == 8
    assert config["data"]["sets"]["validation"]["tracks"] == SETS["validation"]
    assert config["seeds"] == dict(zip(["weights", "order"], training_seeds(1), strict=True))
    assert config["threads"] == 3 == metrics["threads"] == torch.get_num_threads()
    stored = yaml.safe_load((checkpoint.parent / "config.yaml").read_text(encoding="utf-8"))
    assert stored == config  # the model folder holds its config and seed too (PLAN.md)
    with open(run_dir / "tables" / "history.csv", encoding="utf-8") as stream:
        assert len(list(csv.DictReader(stream))) == len(result.history)
    assert (run_dir / "figures" / "training_curve.png").stat().st_size > 0
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert "Best validation RMSE" in summary and "before training (K0)" in summary
    log = (workspace / "results" / "LOG.md").read_text(encoding="utf-8")
    assert "Phase 3: KalmanNet-style GRU gain, K = K0 + dK, 30,000 training tracks, seed 1" in log


def test_a_config_with_a_base_changes_only_its_entries(tmp_path, workspace, repo_root):
    base = _config(workspace, repo_root)
    (tmp_path / "base.yaml").write_text(yaml.safe_dump(base), encoding="utf-8")
    child = {"base": "base.yaml", "name": "fewer", "train_tracks": 4,
             "model": {"network": {"hidden_size": 6}}}
    (tmp_path / "child.yaml").write_text(yaml.safe_dump(child), encoding="utf-8")
    expected = copy.deepcopy(base)
    expected.update(base="base.yaml", name="fewer", train_tracks=4)
    expected["model"]["network"]["hidden_size"] = 6
    assert load_training_config(tmp_path / "child.yaml", tmp_path) == expected
    assert load_training_config(tmp_path / "base.yaml", tmp_path) == base
    (tmp_path / "grandchild.yaml").write_text("base: child.yaml\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="has a base itself"):
        load_training_config(tmp_path / "grandchild.yaml", tmp_path)


def test_a_direct_gain_trains_from_a_zero_gain(workspace, repo_root):
    """The ablation of PLAN.md, Faz 5 (K = dK): before training the filter only predicts, so
    it starts far worse than with K0; the record and the checkpoint keep K0 = 0."""
    config = _config(workspace, repo_root, name="direct")
    config["model"]["gain"] = "direct"
    run_dir, result = _train(workspace, config)
    _, with_k0 = _train(workspace, _config(workspace, repo_root, name="with_k0"))
    assert result.initial_validation_rmse_m > 10 * with_k0.initial_validation_rmse_m
    assert result.best_validation_rmse_m < result.initial_validation_rmse_m
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert not np.any(metrics["base_gain"])
    content = read_checkpoint(workspace / "checkpoints" / run_dir.name / "model.pt")
    assert content["model"]["gain"] == "direct"


def test_a_fine_tuning_starts_from_the_model_of_its_seed(workspace, repo_root):
    """start_from names a checkpoint per seed; the run starts from its weights, records the
    file, and a model of another config is refused (docs/analiz_plani_faz6.md)."""
    for seed in (1, 2):
        _train(workspace, _config(workspace, repo_root, name="start"), seed=seed)
    template = str(workspace / "checkpoints" / "2026-12-04_start_seed{seed}" / "model.pt")
    config = _config(workspace, repo_root, name="tuned", start_from=template)
    config["training"].update(
        learning_rate=1e-9, stages=[{"piece_steps": None, "epochs": 1}]
    )
    run_dir, result = _train(workspace, config, seed=2)
    start = read_checkpoint(template.format(seed=2))
    assert result.initial_validation_rmse_m == pytest.approx(start["best_validation_rmse_m"])
    assert result.best_epoch in (0, 1)
    tuned = read_checkpoint(workspace / "checkpoints" / run_dir.name / "model.pt")
    assert tuned["start_from"].endswith("2026-12-04_start_seed2/model.pt")
    for name, value in start["state_dict"].items():
        assert torch.allclose(tuned["state_dict"][name], value, atol=1e-6), name
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["start"]["file"].endswith("2026-12-04_start_seed2/model.pt")
    assert len(metrics["start"]["sha256"]) == 64
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert "of the start model" in summary and "before training (K0)" not in summary

    other = _config(workspace, repo_root, name="other", start_from=template)
    other["model"]["network"]["hidden_size"] = 6
    with pytest.raises(ConfigError, match="differs from the model"):
        _train(workspace, other, seed=1)
    missing = _config(workspace, repo_root, name="missing", start_from=template)
    with pytest.raises(ConfigError, match="does not exist"):
        _train(workspace, missing, seed=3)


def test_training_run_measures_memorization(workspace, repo_root):
    """The training tracks are scored like the validation tracks, before training (the
    fixed gain K0) and with the kept weights; the numbers are those of the evaluation path."""
    config = _config(workspace, repo_root, name="memorization")
    run_dir, result = _train(workspace, config)
    recorded = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    recorded = recorded["generalization"]
    errors = recorded["rmse_after_burn_in_m"]
    assert errors["validation"] == {
        "before": pytest.approx(result.initial_validation_rmse_m),
        "after": pytest.approx(result.best_validation_rmse_m),
    }

    experiment = Experiment.load(config, workspace)
    data = training_pipeline.load_training_data(experiment, config)
    checkpoint = workspace / "checkpoints" / run_dir.name / "model.pt"
    methods = {
        "K0": {"type": "fixed_gain_kalman", "motion": config["model"]["base"]},
        "trained": {"type": "learned_gain", "checkpoint": str(checkpoint)},
    }
    settings = experiment.settings
    trackers = build_trackers(
        methods, settings.filter_measurement_model, settings.initialization, data.dt_s
    )
    scored = data.train.times > data.burn_in_s
    found = {
        name: rmse(
            squared_position_error(tracker.track(data.train.measurements), data.train.states),
            scored,
        )
        for name, tracker in trackers.items()
    }
    assert errors["train"]["before"] == pytest.approx(found["K0"], abs=0.05)
    assert errors["train"]["after"] == pytest.approx(found["trained"], rel=1e-5)
    assert errors["train"]["after"] != pytest.approx(errors["train"]["before"])

    gap = recorded["gap_m"]
    validation, train = errors["validation"], errors["train"]
    assert gap["before"] == pytest.approx(validation["before"] - train["before"])
    assert gap["after"] == pytest.approx(validation["after"] - train["after"])
    assert recorded["memorization_m"] == pytest.approx(gap["after"] - gap["before"])
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert f"| Memorization | {recorded['memorization_m']:.1f} m: validation minus" in summary
    log = (workspace / "results" / "LOG.md").read_text(encoding="utf-8")
    assert f"memorization {recorded['memorization_m']:.1f} m" in log


def test_one_seed_gives_one_model(workspace, repo_root):
    config = _config(workspace, repo_root, name="repeat")
    first_dir, first = _train(workspace, config, seed=7)
    log = workspace / "results" / "LOG.md"
    lines = log.read_text(encoding="utf-8").count("\n")
    second_dir, second = run_training(
        config, workspace, workspace / "results", workspace / "checkpoints", DAY, seed=7,
        log=False,
    )
    assert log.read_text(encoding="utf-8").count("\n") == lines
    assert second_dir.name == first_dir.name + "_2"
    assert first.best_validation_rmse_m == second.best_validation_rmse_m
    weights = [
        read_checkpoint(workspace / "checkpoints" / run.name / "model.pt")["state_dict"]
        for run in (first_dir, second_dir)
    ]
    assert all(torch.equal(weights[0][name], weights[1][name]) for name in weights[0])
    assert training_seeds(7) != training_seeds(8)


def test_trained_model_is_scored_like_every_method(workspace, repo_root):
    run_dir, _ = _train(workspace, _config(workspace, repo_root, name="scored", train_tracks=None))
    recorded = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8"))
    assert recorded["data"]["sets"]["train"]["tracks"] == SETS["train"]  # all of them
    checkpoint = f"checkpoints/{run_dir.name}/model.pt"  # relative to the project root
    config = {
        "name": "learned",
        "datasets": str(workspace / "datasets.yaml"),
        "evaluation": str(workspace / "evaluation.yaml"),
        "sets": ["validation", "test_e"],
        "methods": {
            "KF, fixed gain K0": {
                "type": "fixed_gain_kalman",
                "motion": {"type": "constant_velocity", "accel_std_mps2": 11.6},
            },
            "GRU": {"type": "learned_gain", "checkpoint": checkpoint},
        },
        "comparisons": [["GRU", "KF, fixed gain K0"]],
    }
    evaluation_dir, results = run_evaluation(config, workspace, workspace / "results", DAY)
    validation, fixed = results
    assert validation.scores["GRU"].nees is None  # it reports no covariance
    assert validation.scores["GRU"].rmse["overall"].value > 0
    assert fixed.scores["GRU"].peak is not None
    recorded = yaml.safe_load((evaluation_dir / "config.yaml").read_text(encoding="utf-8"))
    assert list(recorded["data"]["checkpoints"]) == [checkpoint]
    assert recorded["experiment"]["methods"]["GRU"]["checkpoint"] == checkpoint

    missing = {"GRU": {"type": "learned_gain", "checkpoint": "checkpoints/none/model.pt"}}
    with pytest.raises(FileNotFoundError, match="train it first"):
        resolve_checkpoints(missing, workspace)
    plain = {"KF": {"type": "kalman"}}
    assert resolve_checkpoints(plain, workspace) == (plain, {})


def test_training_errors(workspace, repo_root, monkeypatch):
    with pytest.raises(ConfigError, match="test sets"):
        _train(workspace, _config(workspace, repo_root, validation_set="test_a"))
    broken = _config(workspace, repo_root)
    broken["training"]["stages"] = [{"piece_steps": 50, "epochs": 0}]
    with pytest.raises(ConfigError, match="training: a stage needs at least one epoch"):
        _train(workspace, broken)
    taken = workspace / "checkpoints" / "2026-12-04_taken_seed1" / "model.pt"
    taken.parent.mkdir(parents=True)
    taken.write_bytes(b"")
    with pytest.raises(FileExistsError, match="not overwritten"):
        _train(workspace, _config(workspace, repo_root, name="taken"))
    intervals = iter([2.0, 4.0])
    monkeypatch.setattr(training_pipeline, "sampling_interval", lambda track_set: next(intervals))
    with pytest.raises(ConfigError, match="different sampling intervals"):
        _train(workspace, _config(workspace, repo_root))


def test_training_settings_from_config():
    settings = training_settings(
        {
            "training": {
                "batch_size": 64,
                "learning_rate": 1e-3,
                "grad_clip_norm": 1.0,
                "validation_batch_size": 500,
                "stages": [{"piece_steps": 50, "epochs": 10}, {"epochs": 5, "patience": 2}],
            }
        }
    )
    assert [(s.piece_steps, s.epochs, s.patience) for s in settings.stages] == [
        (50, 10, None),
        (None, 5, 2),
    ]
    assert settings.lr_decay is None and settings.min_improvement_m == 0.0
    decaying = {
        "training": {
            "batch_size": 64,
            "learning_rate": 1e-3,
            "lr_decay": {"factor": 0.5, "patience": 5},
            "grad_clip_norm": 1.0,
            "validation_batch_size": 500,
            "stages": [{"epochs": 1}],
        }
    }
    assert training_settings(decaying).lr_decay == LearningRateDecay(0.5, 5, 0.0)
    decaying["training"]["lr_decay"]["minimum"] = 1e-5
    assert training_settings(decaying).lr_decay == LearningRateDecay(0.5, 5, 1e-5)
    decaying["training"]["min_improvement_m"] = 0.1
    assert training_settings(decaying).min_improvement_m == 0.1
    decaying["training"]["min_improvement_m"] = -1.0
    with pytest.raises(ConfigError, match="training: the smallest improvement must not be"):
        training_settings(decaying)
    decaying["training"]["min_improvement_m"] = 0.0
    decaying["training"]["lr_decay"]["factor"] = 2.0
    with pytest.raises(ConfigError, match="training: the decay factor must be between 0 and 1"):
        training_settings(decaying)
    decaying["training"]["lr_decay"] = {"factor": 0.5}
    with pytest.raises(ConfigError, match="missing 'patience' in training.lr_decay"):
        training_settings(decaying)
    with pytest.raises(ConfigError, match="missing 'batch_size'"):
        training_settings({"training": {"stages": []}})
    with pytest.raises(ConfigError, match="checks.straight: patience must be at least 1"):
        training_stages([{"epochs": 2, "patience": 0}], "checks.straight")
    with pytest.raises(ConfigError, match="training: batch sizes must be at least 1"):
        training_settings(
            {
                "training": {
                    "batch_size": 0,
                    "learning_rate": 1e-3,
                    "grad_clip_norm": 1.0,
                    "validation_batch_size": 500,
                    "stages": [{"epochs": 1}],
                }
            }
        )
    with pytest.raises(ConfigError, match="threads must be at least 1"):
        use_deterministic_torch(0)
    assert use_deterministic_torch() == torch.get_num_threads()  # None keeps the threads


def _checks_config(workspace, repo_root):
    training = _config(workspace, repo_root)
    (workspace / "train_small.yaml").write_text(yaml.safe_dump(training), encoding="utf-8")
    config = load_yaml(repo_root / "configs" / "learning_checks.yaml")
    config["training_config"] = str(workspace / "train_small.yaml")
    config["checks"]["memorize"].update(tracks=4, epochs=3)
    config["checks"]["straight"]["stages"] = [
        {"piece_steps": 50, "epochs": 1},
        {"piece_steps": None, "epochs": 1},
    ]
    config["checks"]["repeat"]["tracks"] = 6
    config["training_changes"]["train_tracks"] = 10  # the workspace's train set has 12
    return config


def test_learning_checks_record_every_check(workspace, repo_root):
    seen = []
    run_dir, outcomes = run_learning_checks(
        _checks_config(workspace, repo_root),
        workspace,
        workspace / "results",
        DAY,
        progress=lambda name, record: seen.append(name),
    )
    assert run_dir.name == "2026-12-04_learning_checks"
    assert [outcome.number for outcome in outcomes] == [1, 2, 3, 6]
    fixed, memorized, straight, repeated = outcomes
    # Checks 1 and 6 hold on any data; 2 and 3 need the real training.
    assert fixed.passed and fixed.details["largest_position_difference_m"] < 0.01
    assert repeated.passed and repeated.details["seeds"] == [1, 1, 2]
    assert len(repeated.details["curves"][0]) == 2
    assert memorized.details["tracks"] == 4 and memorized.details["epochs"] == 3
    assert memorized.passed == (memorized.details["ratio"] <= 0.5)
    errors = straight.details["rmse_after_burn_in_m"]
    assert set(errors) == {"GRU, trained without turns", "KF, low q", "KF, fixed gain K0"}
    trained, low_q, fixed_gain = (
        errors[name] for name in ("GRU, trained without turns", "KF, low q", "KF, fixed gain K0")
    )
    # the share of the gap from the fixed-gain filter to the low-q filter that training closes
    assert straight.details["gap_closed"] == pytest.approx(
        (fixed_gain - trained) / (fixed_gain - low_q)
    )
    assert straight.passed == (straight.details["gap_closed"] >= 0.8)
    assert seen.count("check 2") == 3 and seen.count("check 3") == 2
    assert seen.count("check 6, run 1 (seed 1)") == 2

    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert [check["number"] for check in metrics["checks"]] == [1, 2, 3, 6]
    assert len(metrics["histories"]["check2"]) == 3
    assert len(metrics["check3_step_rmse_m"]["KF, low q"]) == 150
    config = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8"))
    assert config["threads"] == 3 and config["training"]["name"] == "gru_30k"
    assert config["training"]["train_tracks"] == 10  # the training changes of the checks
    assert config["data"]["sets"]["train"]["tracks"] == 10
    for name in ("check2_learning_curve", "check3_learning_curve", "check3_step_rmse"):
        assert (run_dir / "figures" / f"{name}.png").stat().st_size > 0
    with open(run_dir / "tables" / "checks.csv", encoding="utf-8") as stream:
        assert [row["check"] for row in csv.DictReader(stream)] == ["1", "2", "3", "6"]
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert "| 1 | With dK = 0" in summary and "Checks 4 and 5 are unit tests" in summary
    log = (workspace / "results" / "LOG.md").read_text(encoding="utf-8")
    assert "Phase 3: learning checks 1, 2, 3 and 6 on the real data" in log
    assert "passed: 1, " in log

    again, _ = run_learning_checks(
        _checks_config(workspace, repo_root), workspace, workspace / "results", DAY, log=False
    )
    assert again.name == run_dir.name + "_2"
    assert json.loads((again / "metrics.json").read_text(encoding="utf-8"))["checks"][1:3] == (
        metrics["checks"][1:3]
    )


def test_check_2_trains_with_a_constant_learning_rate():
    """The training config may lower the learning rate; check 2 keeps it constant and takes
    all its tracks in one batch."""
    seen = []

    def train(name, train, validation, settings, seed):
        seen.append(settings)
        record = EpochRecord(1, 1, 3, 100.0, 40.0, 1.0, 1.0, 1.0, 1e-3, 1.0)
        return None, TrainingResult((record,), 1, 40.0, 100.0)

    decaying = TrainingSettings(batch_size=64, learning_rate=1e-3, grad_clip_norm=1.0,
                                stages=(Stage(50, 10),), validation_batch_size=500,
                                lr_decay=LearningRateDecay(0.5, 5))
    setup = SimpleNamespace(training=decaying, seed=1, train=train)
    tracks = Tracks(np.zeros((3, 10, 2)), np.zeros((3, 10, 4)))
    outcome, _ = check_memorize(setup, tracks, epochs=7, pass_ratio=0.5)
    (settings,) = seen
    assert settings.lr_decay is None and settings.learning_rate == 1e-3
    assert settings.batch_size == settings.validation_batch_size == 3
    assert settings.stages == (Stage(None, 7),)
    assert outcome.passed and outcome.details["ratio"] == pytest.approx(0.4)


def test_check_3_names_the_filter_after_its_network(repo_root):
    """The records of Phase 3 name it "GRU, ..."; the transformer's must not."""
    for config, name in (("train_gru.yaml", "GRU"), ("train_gru_v2.yaml", "GRU"),
                         ("train_transformer_v2.yaml", "Transformer")):
        model = load_yaml(repo_root / "configs" / config)["model"]
        assert no_turns_name(model) == f"{name}, trained without turns", config
    assert no_turns_name({"network": {"type": "cnn"}}) == "cnn, trained without turns"
    with pytest.raises(ConfigError, match="missing 'type'"):
        no_turns_name({"network": {}})


def test_tracks_without_turns(workspace):
    experiment = Experiment.load({"evaluation": "evaluation.yaml",
                                  "datasets": "datasets.yaml"}, workspace)
    track_set, _ = experiment.load_set("validation")
    straight = np.all(track_set.turn_rates_dps == 0.0, axis=1)
    assert 0 < straight.sum() < track_set.n_tracks
    tracks = without_turns(track_set)
    assert np.array_equal(tracks.measurements, track_set.measurements[straight])
    assert np.array_equal(tracks.states, track_set.states[straight])
    turning = dataclasses.replace(track_set, turn_rates_dps=np.ones_like(track_set.turn_rates_dps))
    with pytest.raises(ValueError, match="'validation' has no track without turns"):
        without_turns(turning)


def _search_config(workspace, repo_root, parallel, **changes):
    base = _config(workspace, repo_root)
    (workspace / "train_base.yaml").write_text(yaml.safe_dump(base), encoding="utf-8")
    config = {
        "name": f"search_p{parallel}",
        "description": "a small search",
        "base": str(workspace / "train_base.yaml"),
        "seed": 3,
        "max_settings": 8,
        "parallel": parallel,
        "settings": {
            "h4": {"model": {"network": {"hidden_size": 4}}},
            "h8_fast": {
                "model": {"network": {"hidden_size": 8}},
                "training": {"learning_rate": 3e-3},
            },
        },
    }
    config.update(changes)
    return config


def test_search_trains_every_setting_and_keeps_the_best(workspace, repo_root, capsys):
    run_dir, selected = run_search(
        _search_config(workspace, repo_root, 1),
        workspace,
        workspace / "results",
        workspace / "checkpoints",
        DAY,
        show_progress=True,
    )
    assert run_dir.name == "2026-12-04_search_p1"
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    settings = metrics["settings"]
    assert [setting["key"] for setting in settings] == ["h4", "h8_fast"]
    best = min(settings, key=lambda setting: setting["best_validation_rmse_m"])
    assert selected.key == best["key"] == metrics["selected"]
    for setting, hidden, rate in zip(settings, (4, 8), (1e-3, 3e-3), strict=True):
        assert setting["run"] == f"2026-12-04_gru_30k_{setting['key']}_seed3"
        recorded = yaml.safe_load(
            (workspace / "results" / "runs" / setting["run"] / "config.yaml").read_text(
                encoding="utf-8"
            )
        )
        assert recorded["training"]["model"]["network"] == {
            "type": "gru", "hidden_size": hidden, "layers": 1
        }
        assert recorded["training"]["training"]["learning_rate"] == rate
        assert recorded["seed"] == 3
        trained = json.loads(
            (workspace / "results" / "runs" / setting["run"] / "metrics.json").read_text(
                encoding="utf-8"
            )
        )["generalization"]
        assert setting["memorization_m"] == trained["memorization_m"]
        assert setting["train_rmse_m"] == trained["rmse_after_burn_in_m"]["train"]["after"]
    kept = yaml.safe_load((run_dir / "selected.yaml").read_text(encoding="utf-8"))
    assert kept == {"setting": selected.key, **_search_config(workspace, repo_root, 1)[
        "settings"][selected.key]}
    with open(run_dir / "tables" / "search.csv", encoding="utf-8") as stream:
        assert [row["key"] for row in csv.DictReader(stream)] == ["h4", "h8_fast"]
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert f"[{selected.key}](../{selected.run}/summary.md) (selected)" in summary
    assert "| Training tracks RMSE (m) | Memorization (m) |" in summary
    assert "| Minutes | Device |" in summary
    assert [setting["device"] for setting in settings] == ["cpu", "cpu"]
    assert "h4: epoch   1" in capsys.readouterr().out
    log = (workspace / "results" / "LOG.md").read_text(encoding="utf-8")
    assert f"selected: {selected.key}" in log


def test_search_in_parallel_gives_the_same_trainings(workspace, repo_root):
    """In one process, two at once, and two at once in a pool per device."""
    runs = [
        run_search(
            _search_config(workspace, repo_root, parallel, name=name),
            workspace, workspace / "results", workspace / "checkpoints", DAY, log=False,
        )[0]
        for name, parallel in (("search_once", 1), ("search_two", 2),
                               ("search_per_device", {"cpu": 2, "cuda": 4}))
    ]
    found = [
        [
            (setting["key"], setting["best_validation_rmse_m"], setting["best_epoch"])
            for setting in json.loads((run / "metrics.json").read_text(encoding="utf-8"))[
                "settings"
            ]
        ]
        for run in runs
    ]
    assert found[0] == found[1] == found[2]


def test_search_pools():
    configs = {"a": {"device": "cuda"}, "b": {}, "c": {"device": "cpu"}}
    assert search_pools(2, configs) == ({"all": 2}, {"a": "all", "b": "all", "c": "all"})
    assert search_pools({"cpu": 3, "cuda": 4}, configs) == (
        {"cpu": 3, "cuda": 4}, {"a": "cuda", "b": "cpu", "c": "cpu"}
    )
    with pytest.raises(ConfigError, match=r"no number of trainings at once on \['cuda'\]"):
        search_pools({"cpu": 3}, configs)
    with pytest.raises(ConfigError, match="parallel must be at least 1, got 0"):
        search_pools({"cpu": 3, "cuda": 0}, configs)


def test_search_errors(workspace, repo_root):
    too_many = _search_config(workspace, repo_root, 1, max_settings=1)
    with pytest.raises(ConfigError, match="a search has 1 to 1 settings, got 2"):
        run_search(too_many, workspace, workspace / "results", workspace / "checkpoints", DAY)
    with pytest.raises(ConfigError, match="parallel must be at least 1"):
        run_search(
            _search_config(workspace, repo_root, 0),
            workspace, workspace / "results", workspace / "checkpoints", DAY,
        )


def test_training_curve_marks_every_lower_learning_rate(tmp_path):
    def record(epoch, stage, rate):
        return EpochRecord(epoch=epoch, stage=stage, pieces=10, train_rmse_m=200.0 - epoch,
                           validation_rmse_m=190.0 - epoch, grad_norm_median=1.0,
                           grad_norm_max=2.0, clipped_share=1.0, learning_rate=rate,
                           seconds=1.0)

    history = (record(1, 1, 1e-3), record(2, 2, 1e-3), record(3, 2, 5e-4), record(4, 2, 2.5e-4))
    result = TrainingResult(history, best_epoch=4, best_validation_rmse_m=186.0,
                            initial_validation_rmse_m=234.0)
    path = plot_training_curve(result, tmp_path / "curve.png", "a curve")
    assert path.stat().st_size > 0


def test_data_need_run_reports_every_size(workspace, repo_root):
    """RQ3 (docs/analiz_plani.md): the seeds of every size are one group, scored against a
    reference; the table takes the memorization and the training time from the training
    records, whose folders have the names of the checkpoints' folders."""
    members: dict[int, list[str]] = {}
    methods = {"KF, best q": {"type": "kalman", "motion": {
        "type": "constant_velocity", "accel_std_mps2": 11.6}}}
    for tracks in (4, 8):
        for seed in (1, 2):
            run_dir, _ = _train(workspace, _config(workspace, repo_root, name=f"rq3_{tracks}",
                                                   train_tracks=tracks), seed=seed)
            name = f"GRU {tracks} s{seed}"
            methods[name] = {"type": "learned_gain",
                             "checkpoint": f"checkpoints/{run_dir.name}/model.pt"}
            members.setdefault(tracks, []).append(name)
    groups = {f"GRU {tracks}": names for tracks, names in members.items()}
    config = {
        "name": "rq3",
        "datasets": str(workspace / "datasets.yaml"),
        "evaluation": str(workspace / "evaluation.yaml"),
        "sets": ["validation"],
        "methods": methods,
        "groups": groups,
        "figures": {"methods": False},
        "rq3": {"methods": {"GRU": {4: "GRU 4", 8: "GRU 8"}}, "references": ["KF, best q"],
                "against": "KF, best q", "answer_set": "validation"},
    }
    run_dir, (validation,) = run_evaluation(config, workspace, workspace / "results", DAY,
                                            log=False)
    rq3 = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))["rq3"]
    assert [(row["tracks"], row["set"]) for row in rq3["rows"]] == [(4, "validation"),
                                                                    (8, "validation")]
    for row in rq3["rows"]:
        names = groups[f"GRU {row['tracks']}"]
        values = [validation.scores[name].rmse["overall"].value for name in names]
        assert row["rmse_m"]["overall"] == pytest.approx([np.mean(values), min(values),
                                                          max(values)])
        recorded = [json.loads((workspace / "results" / "runs" / methods[name]["checkpoint"]
                                .split("/")[1] / "metrics.json").read_text(encoding="utf-8"))
                    for name in names]
        memorization = [record["generalization"]["memorization_m"] for record in recorded]
        assert row["memorization_m"][0] == pytest.approx(np.mean(memorization))
        verdict = validation.verdicts[f"GRU {row['tracks']} vs KF, best q"]["overall"]
        assert row["verdict"]["overall"] == verdict.outcome
        assert len(verdict.pairs) == 2
    better = [row["tracks"] for row in rq3["rows"] if row["verdict"]["overall"] == "better"]
    assert rq3["fewest_tracks"] == {"GRU": min(better) if better else None}
    with open(run_dir / "tables" / "rq3.csv", encoding="utf-8") as stream:
        assert len(list(csv.DictReader(stream))) == 2 * 5  # 2 RMSE and 3 training measures
    figures = sorted(path.name for path in (run_dir / "figures").iterdir())
    assert figures == ["rq3_memorization.png", "rq3_rmse.png"]  # no figure of every method
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert "## RQ3: training tracks" in summary and "| GRU | 8 | validation |" in summary

    def fails(match, **changes):
        changed = copy.deepcopy(config)
        changed["rq3"].update(changes.pop("rq3", {}))
        changed.update(changes)
        with pytest.raises((ConfigError, FileNotFoundError), match=match):
            run_evaluation(changed, workspace, workspace / "results", DAY, log=False)

    fails("does not define: GRU 2", rq3={"methods": {"GRU": {2: "GRU 2"}}})
    fails("unknown method", rq3={"against": "IMM"})
    fails("answer_set 'test_e' is not a set", rq3={"answer_set": "test_e"})
    fails("already has", verdicts={"GRU 4 vs KF, best q": [["GRU 4 s1", "KF, best q"]]})
    fails("they need methods: true", figures={"methods": False, "turn_rate_sets": ["validation"]})
    fails("'KF, best q' has no checkpoint",
          groups={**groups, "KF": ["KF, best q"]}, rq3={"methods": {"GRU": {4: "KF"}}})
    moved = copy.deepcopy(config)
    moved["methods"]["GRU 4 s1"]["checkpoint"] = "checkpoints/elsewhere/model.pt"
    (workspace / "checkpoints" / "elsewhere").mkdir(exist_ok=True)
    (workspace / "checkpoints" / "elsewhere" / "model.pt").write_bytes(
        (workspace / methods["GRU 4 s1"]["checkpoint"]).read_bytes())
    with pytest.raises(FileNotFoundError, match="training record of"):
        run_evaluation(moved, workspace, workspace / "results", DAY, log=False)


ERROR_TAGS = {"fast_turn_dps": 4.0, "high_acceleration_g": 1.5, "consecutive_gap_s": 20.0,
              "short_turn_s": 10.0, "early_turn_s": 40.0}


def test_error_analysis_of_a_main_run(workspace, repo_root):
    """The worst tracks come from the main run's table; the methods run again on them give
    the same RMSE; of two seeds the upper middle on validation is analysed."""
    methods = {"KF, best q": {"type": "kalman", "motion": {
        "type": "constant_velocity", "accel_std_mps2": 11.6}}}
    for seed in (1, 2):
        run_dir, _ = _train(workspace, _config(workspace, repo_root, name="errors"), seed=seed)
        methods[f"GRU s{seed}"] = {"type": "learned_gain",
                                   "checkpoint": f"checkpoints/{run_dir.name}/model.pt"}
    main = {"name": "main", "datasets": str(workspace / "datasets.yaml"),
            "evaluation": str(workspace / "evaluation.yaml"), "sets": ["validation", "test_e"],
            "methods": methods}
    main_dir, (validation, _) = run_evaluation(main, workspace, workspace / "results", DAY,
                                               log=False)
    seeds = {name: validation.scores[name].rmse["overall"].value for name in ("GRU s1", "GRU s2")}
    middle = max(seeds, key=lambda name: (seeds[name], name))
    config = {"name": "errors", "description": "worst tracks", "run": str(main_dir),
              "selection_run": str(main_dir), "set": "validation", "worst": 3,
              "methods": ["KF, best q"], "seeds": {"GRU": ["GRU s1", "GRU s2"]},
              "tags": ERROR_TAGS}
    run_dir, content = run_error_analysis(config, workspace, workspace / "results", DAY)
    assert content["methods"] == {"KF, best q": "KF, best q", "GRU": middle}
    for name, source in content["methods"].items():
        values = validation.scores[source].track_rmse
        expected = np.argsort(-np.round(values, 2), kind="stable")[:3].tolist()
        assert [entry["track"] for entry in content["worst"][name]] == expected
        assert content["worst"][name][0]["rmse_m"][name] == pytest.approx(values[expected[0]],
                                                                          abs=0.006)
    assert content["check"]["largest_difference_m"] <= 0.05
    track_set = Experiment.load(main, workspace).load_set("validation")[0]
    tags = track_tags(track_set, TagThresholds.from_config(ERROR_TAGS))
    assert content["tag_rates"]["all tracks"] == {tag: pytest.approx(np.mean(mask))
                                                  for tag, mask in tags.items()}
    assert list(content["overlaps"]) == ["KF, best q & GRU"]
    with open(main_dir / "tables" / "validation_tracks.csv", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == SETS["validation"] and list(rows[0]) == ["track", *methods]
    assert not (main_dir / "tables" / "test_e_tracks.csv").exists()  # a fixed scenario
    assert sorted(path.name for path in (run_dir / "figures").iterdir()) == ["worst_1.png",
                                                                             "worst_2.png"]
    with open(run_dir / "tables" / "worst_tracks.csv", encoding="utf-8") as stream:
        assert len(list(csv.DictReader(stream))) == 2 * 3
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert "## Worst 3 tracks of each method on validation" in summary
    assert f"GRU ({middle})" in summary and "| fast turn |" in summary
    log = (workspace / "results" / "LOG.md").read_text(encoding="utf-8")
    assert "validation, worst 3 tracks; fast turns: all tracks" in log
    again, repeated = run_error_analysis(config, workspace, workspace / "results", DAY,
                                         log=False)
    assert again.name == run_dir.name + "_2" and repeated["worst"] == content["worst"]
    assert (workspace / "results" / "LOG.md").read_text(encoding="utf-8") == log

    def fails(error, match, **changes):
        with pytest.raises(error, match=match):
            run_error_analysis({**config, **changes}, workspace, workspace / "results", DAY,
                               log=False)

    fails(ConfigError, "no method", methods=[], seeds={})
    fails(ConfigError, "has no method", methods=["IMM"])
    fails(ConfigError, "pass --final", set="test_a")
    fails(ConfigError, "did not score train", set="train", seeds={})
    fails(FileNotFoundError, "no RMSE per track", set="test_e", seeds={})
    fails(FileNotFoundError, "a run", run=str(workspace))
    kalman_only = run_evaluation({**main, "name": "kalman", "sets": ["validation"],
                                  "methods": {"KF, best q": methods["KF, best q"]}},
                                 workspace, workspace / "results", DAY, log=False)[0]
    fails(ConfigError, "did not score GRU s1", selection_run=str(kalman_only))
    fixed_only = run_evaluation({**main, "name": "fixed", "sets": ["test_e"]}, workspace,
                                workspace / "results", DAY, log=False)[0]
    fails(ConfigError, "did not score the validation set", selection_run=str(fixed_only))

    def altered(name, change):
        copy_dir = workspace / "altered" / name
        shutil.copytree(main_dir, copy_dir)
        recorded = yaml.safe_load((copy_dir / "config.yaml").read_text(encoding="utf-8"))
        change(recorded, copy_dir)
        (copy_dir / "config.yaml").write_text(yaml.safe_dump(recorded), encoding="utf-8")
        return str(copy_dir)

    def burn_in(recorded, _):
        recorded["evaluation"]["burn_in_s"] = 30.0

    def digest(recorded, _):
        recorded["data"]["sets"]["validation"]["sha256"] = "0" * 64

    def model(recorded, _):
        first = next(iter(recorded["data"]["checkpoints"]))
        recorded["data"]["checkpoints"][first] = "0" * 64

    def table(_, copy_dir):
        path = copy_dir / "tables" / "validation_tracks.csv"
        lines = path.read_text(encoding="utf-8").splitlines()
        lines[1:] = [",".join([cells[0], "9999.0", *cells[2:]])
                     for cells in (line.split(",") for line in lines[1:])]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    fails(ConfigError, "scoring settings changed", run=altered("burn_in", burn_in))
    fails(ValueError, "is not the set", run=altered("digest", digest))
    fails(ValueError, "differ from those", run=altered("model", model))
    fails(ValueError, "run again differ", run=altered("table", table), seeds={})
