"""The gain analysis (PLAN.md, Faz 4, "Analiz"): the gain of every step, its parts in the frame
of the target, the attention of the transformer gain, and the record of a run."""

import copy
import csv
import json
import re
from datetime import date

import numpy as np
import pytest
import torch
import yaml

from kalman_tracking.evaluation import AFTER_TURN, BEFORE_TURN, IN_TURN
from kalman_tracking.experiments.config import ConfigError, load_yaml
from kalman_tracking.experiments.data_pipeline import generate_datasets
from kalman_tracking.experiments.factory import build_learned_filter, build_trackers
from kalman_tracking.experiments.gain_analysis import (
    BASE,
    PARTS,
    analyse_set,
    attention_summary,
    entities_of,
    gain_parts,
    lines_of,
    run_gain_analysis,
    trace,
    track_frame,
)
from kalman_tracking.experiments.pipeline import Experiment
from kalman_tracking.filters import GaussianState, Tracker, TwoPointInitializer
from kalman_tracking.learned import (
    AttentionRecorder,
    LearnedGainEstimator,
    save_checkpoint,
)
from kalman_tracking.models import PositionMeasurement
from kalman_tracking.visualization.gains import (
    Line,
    plot_attention,
    plot_gain_by_turn_start,
    plot_gain_parts,
)

DAY = date(2026, 12, 4)
DT_S = 2.0
MEASUREMENT = PositionMeasurement(250.0)
SPEC = {
    "base": {"type": "constant_velocity", "accel_std_mps2": 11.6},
    "features": {"position_scale_m": 250.0, "velocity_scale_mps": 125.0},
    "network": {"type": "gru", "hidden_size": 8},
}
SPECS = {  # a window shorter than the tracks, so that it fills and slides
    "gru": SPEC,
    "transformer": {
        **SPEC,
        "network": {"type": "transformer", "d_model": 8, "layers": 2, "heads": 2, "window": 4},
    },
}


def _rotation(angle):
    return np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])


def _tracks(n_tracks=5, n_steps=30, seed=0):
    """Tracks that turn at a constant rate, with 250 m measurement noise: (measurements, states)."""
    rng = np.random.default_rng(seed)
    times = DT_S * np.arange(1, n_steps + 1)[None, :]
    speed = rng.uniform(100.0, 250.0, (n_tracks, 1))
    rate = rng.uniform(-0.05, 0.05, (n_tracks, 1))
    heading = rng.uniform(0.0, 2 * np.pi, (n_tracks, 1)) + rate * times
    velocity = np.stack([speed * np.cos(heading), speed * np.sin(heading)], axis=-1)
    position = rng.uniform(-8e4, 8e4, (n_tracks, 1, 2)) + np.cumsum(velocity * DT_S, axis=1)
    states = np.concatenate([position, velocity], axis=-1)
    return position + rng.normal(0.0, 250.0, position.shape), states


def _model(spec, seed=0, scale=0.05):
    """A model with a random last layer, so that dK is not zero; scale 0 keeps it at zero."""
    torch.manual_seed(seed)
    model = build_learned_filter(spec, DT_S, MEASUREMENT)
    generator = torch.Generator().manual_seed(seed + 100)
    with torch.no_grad():
        for parameter in model.network.decoder[-1].parameters():
            parameter.copy_(scale * torch.randn(parameter.shape, generator=generator))
    return model


def _tracker(model):
    return Tracker(
        LearnedGainEstimator(model), TwoPointInitializer(measurement=MEASUREMENT, dt_s=DT_S)
    )


@pytest.mark.parametrize("angle", [0.0, 0.7, -2.4, np.pi])
def test_the_parts_are_the_gain_in_the_frame_of_the_target(angle):
    rotation = _rotation(angle)
    local = np.array([[0.6, 0.05], [-0.02, 0.4]])  # along, coupling / coupling, cross
    velocity = 150.0 * rotation[:, 0]
    block = rotation @ local @ rotation.T  # the block in the frame of the radar
    np.testing.assert_allclose(track_frame(block, velocity), local, atol=1e-12)
    gains = np.concatenate([block, 0.1 * block])  # position rows, velocity rows
    parts = gain_parts(gains, velocity)
    assert list(parts) == list(PARTS)
    expected = {"along": 0.6, "cross": 0.4, "along_from_cross": 0.05, "cross_from_along": -0.02}
    for component, value in expected.items():
        assert parts[f"position_{component}"] == pytest.approx(value, abs=1e-12)
        assert parts[f"velocity_{component}"] == pytest.approx(0.1 * value, abs=1e-12)
    # a gain that is the same in every direction does not change with the heading
    np.testing.assert_allclose(track_frame(0.3 * np.eye(2), velocity), 0.3 * np.eye(2), atol=1e-12)


@pytest.mark.parametrize("name", sorted(SPECS))
def test_the_gains_are_those_that_made_the_estimates(name):
    """The gain of every step, run in a Kalman recursion with F and H, gives the estimates."""
    model = _model(SPECS[name])
    measurements, states = _tracks()
    estimator = LearnedGainEstimator(model)
    initial = GaussianState(states[:, 0], np.broadcast_to(np.eye(4), (5, 4, 4)))
    estimates, gains = estimator.estimate_with_gains(measurements[:, 1:], initial)
    np.testing.assert_array_equal(estimates, estimator.estimate(measurements[:, 1:], initial))
    assert gains.shape == (5, 29, 4, 2)
    transition = model.transition.double().numpy()
    observation = model.measurement_matrix.double().numpy()
    estimate = states[:, 0]
    for step in range(29):
        prior = estimate @ transition.T
        innovation = measurements[:, step + 1] - prior @ observation.T
        estimate = prior + np.einsum("tij,tj->ti", gains[:, step], innovation)
        np.testing.assert_allclose(estimate, estimates[:, step], atol=0.05)
    base = model.base_gain.double().numpy()
    assert not np.allclose(gains, base)  # the random last layer moves the gain off K0
    untrained = LearnedGainEstimator(_model(SPECS[name], scale=0.0))
    _, still = untrained.estimate_with_gains(measurements[:, 1:], initial)
    np.testing.assert_allclose(still, np.broadcast_to(base, still.shape), rtol=1e-6)


def test_the_gains_keep_the_batch_shape_of_the_estimator():
    measurements, states = _tracks(n_tracks=1)
    estimator = LearnedGainEstimator(_model(SPEC))
    estimates, gains = estimator.estimate_with_gains(
        measurements[0], GaussianState(states[0, 0], np.eye(4))
    )
    assert estimates.shape == (30, 4) and gains.shape == (30, 4, 2)


def test_with_network_shares_all_but_the_network():
    model = _model(SPECS["transformer"]).double().eval()
    twin = model.with_network(model.network)
    for name in ("transition", "measurement_matrix", "base_gain", "row_scale"):
        assert getattr(twin, name) is getattr(model, name)
    assert twin.features is model.features and twin.dt_s == model.dt_s
    assert not twin.training and not model.training
    assert set(twin.state_dict()) == set(model.state_dict())  # F, H and K0 stay unsaved
    measurements, states = _tracks(n_tracks=2)
    z, x0 = torch.as_tensor(measurements[:, 1:]), torch.as_tensor(states[:, 0])
    with torch.no_grad():
        torch.testing.assert_close(twin(z, x0).estimates, model(z, x0).estimates)


def test_the_recorder_gives_the_outputs_and_the_weights_by_age():
    model = _model(SPECS["transformer"]).double().eval()
    recorder = AttentionRecorder(model.network)
    with pytest.raises(ValueError, match="no steps"):
        recorder.by_age()
    measurements, states = _tracks(n_tracks=3, n_steps=9)
    z, x0 = torch.as_tensor(measurements[:, 1:]), torch.as_tensor(states[:, 0])
    with torch.no_grad():
        plain = model(z, x0, keep_gains=True)
        recorded = model.with_network(recorder)(z, x0, keep_gains=True)
    torch.testing.assert_close(recorded.estimates, plain.estimates, rtol=0.0, atol=1e-9)
    torch.testing.assert_close(recorded.gains, plain.gains, rtol=0.0, atol=1e-12)
    weights = recorder.by_age()
    assert weights.shape == (2, 3, 8, 2, 4)  # layers, tracks, steps, heads, window
    for step in range(8):
        seen = min(step + 1, 4)  # the window fills over the first four steps
        assert np.isnan(weights[:, :, step, :, seen:]).all()
        np.testing.assert_allclose(weights[:, :, step, :, :seen].sum(axis=-1), 1.0, atol=1e-12)
    # age 0 is the newest entry of the window, the step itself
    features = torch.ones((3, model.features.n_features), dtype=torch.float64)
    with torch.no_grad():
        _, memory, first = model.network.step_with_attention(features, model.network.start(3, z))
        _, _, second = model.network.step_with_attention(features, memory)
        recorder.start(3, z)
        recorder.step(features, model.network.start(3, z))
        recorder.step(features, memory)
    np.testing.assert_allclose(recorder.by_age()[1, :, 1, :, 0], second[1][:, :, -1, -1].numpy())
    np.testing.assert_allclose(recorder.by_age()[1, :, 1, :, 1], second[1][:, :, -1, 0].numpy())
    assert first[1].shape == (3, 2, 1, 1)
    # every entry is a query of the first layer; the recorder keeps the newest one, which a
    # network of that layer alone computes as its last layer
    alone = copy.deepcopy(model.network)
    alone.layers = alone.layers[:1]
    with torch.no_grad():
        _, _, only = alone.step_with_attention(features, memory)
    assert second[0].shape == (3, 2, 2, 2) and only[0].shape == (3, 2, 1, 2)
    np.testing.assert_allclose(
        recorder.by_age()[0, :, 1, :, :2], only[0][:, :, 0].flip(-1).numpy(), rtol=0, atol=1e-12
    )


def test_the_trace_marks_the_steps_of_the_initializer():
    measurements, _ = _tracks(n_tracks=3, n_steps=12)
    found = trace(_tracker(_model(SPECS["transformer"])), measurements)
    assert found.gains.shape == (3, 12, 4, 2) and found.attention.shape == (2, 3, 12, 2, 4)
    assert np.isnan(found.gains[:, :2]).all() and np.isfinite(found.gains[:, 2:]).all()
    assert np.isnan(found.attention[:, :, :2]).all()
    quick = trace(_tracker(_model(SPECS["transformer"])), measurements, attention=False)
    assert quick.attention is None
    assert trace(_tracker(_model(SPEC)), measurements).attention is None
    with pytest.raises(ValueError, match="n_tracks"):
        trace(_tracker(_model(SPEC)), measurements[0])
    kalman = build_trackers(
        {"KF": {"type": "kalman", "motion": {"type": "constant_velocity", "accel_std_mps2": 11.6}}},
        {"type": "position", "noise_std_m": 250.0},
        {"type": "two_point"},
        DT_S,
    )["KF"]
    with pytest.raises(ConfigError, match="no learned gain"):
        trace(kalman, measurements)


def test_groups_are_drawn_before_the_methods_in_no_group():
    groups = {"G": ["a", "c"]}
    assert entities_of(["a", "b", "c"], groups) == ["G", "b"]
    lines = lines_of({"a": np.array([1.0, 4.0]), "b": np.array([0.0, 0.0]),
                      "c": np.array([3.0, 2.0])}, groups)
    assert list(lines) == ["G", "b"]
    np.testing.assert_allclose(lines["G"].values, [2.0, 3.0])
    np.testing.assert_allclose(lines["G"].low, [1.0, 2.0])
    np.testing.assert_allclose(lines["G"].high, [3.0, 4.0])
    assert lines["b"].low is None


def test_the_attention_summary_gives_the_mean_age_read():
    weights = np.full((1, 4, 3), np.nan)
    weights[0, 0, :1] = [1.0]  # the first step: only the step itself
    weights[0, 1, :2] = [0.5, 0.5]
    weights[0, 2] = [0.2, 0.3, 0.5]
    weights[0, 3] = [0.0, 0.0, 1.0]
    windows = {"early": np.array([True, True, False, False]),
               "late": np.array([False, False, True, True])}
    summary = attention_summary(weights, windows)
    np.testing.assert_allclose(summary["early"]["mean_age_steps"], [0.25])
    np.testing.assert_allclose(summary["late"]["mean_age_steps"], [(1.3 + 2.0) / 2])
    np.testing.assert_allclose(summary["late"]["weights_by_age"], [[0.1, 0.15, 0.75]])
    np.testing.assert_allclose(summary["early"]["weights_by_age"], [[0.75, 0.5, np.nan]])


@pytest.fixture(scope="module")
def workspace(tmp_path_factory, repo_root):
    """Test-E with 12 runs, and two GRU and one transformer models with random last layers."""
    root = tmp_path_factory.mktemp("gain_analysis")
    datasets = copy.deepcopy(load_yaml(repo_root / "configs" / "datasets_v2.yaml"))
    datasets["output_dir"] = str(root / "synthetic")
    datasets["manifest"] = str(root / "manifest.json")
    datasets["sets"]["test_e"]["tracks"] = 12
    generate_datasets(datasets, root, "small.yaml", names=["test_e"])
    (root / "datasets.yaml").write_text(yaml.safe_dump(datasets), encoding="utf-8")
    evaluation = load_yaml(repo_root / "configs" / "evaluation.yaml")
    (root / "evaluation.yaml").write_text(yaml.safe_dump(evaluation), encoding="utf-8")
    for name, seed in (("gru", 1), ("gru", 2), ("transformer", 1)):
        save_checkpoint(root / "checkpoints" / f"{name}_seed{seed}" / "model.pt",
                        _model(SPECS[name], seed=seed), SPECS[name], {"seed": seed})
    return root


def _config(workspace, **changes):
    def checkpoint(name):
        path = workspace / "checkpoints" / name / "model.pt"
        return {"type": "learned_gain", "checkpoint": str(path)}

    config = {
        "name": "gain_analysis_test",
        "description": "gain analysis of the tests",
        "datasets": str(workspace / "datasets.yaml"),
        "evaluation": str(workspace / "evaluation.yaml"),
        "sweep": {"start_times_s": [40, 100], "seed": 4242, "runs": 4},
        "figure": {"dashed": ["GRU (2 seeds)"]},
        "methods": {
            "GRU, seed 1": checkpoint("gru_seed1"),
            "GRU, seed 2": checkpoint("gru_seed2"),
            "Transformer, seed 1": checkpoint("transformer_seed1"),
        },
        "groups": {"GRU (2 seeds)": ["GRU, seed 1", "GRU, seed 2"]},
    }
    config.update(changes)
    return config


def test_the_set_analysis_averages_over_the_runs(workspace):
    experiment = Experiment.load(_config(workspace), workspace)
    track_set, _ = experiment.load_set("test_e")
    untrained = _model(SPECS["transformer"], scale=0.0)
    trackers = {"untrained": _tracker(untrained), "trained": _tracker(_model(SPECS["transformer"]))}
    analysis = analyse_set(track_set, trackers, 60.0)
    assert analysis.turn == (120.0, 180.0) and analysis.n_tracks == 12
    assert [analysis.times[mask][[0, -1]].tolist() for mask in analysis.windows.values()] == [
        [62.0, 120.0], [122.0, 180.0], [182.0, 270.0]
    ]
    base = untrained.base_gain.double().numpy()
    # K0 is the same in every direction: its couplings are zero at every heading
    for block, row in (("position", 0), ("velocity", 2)):
        np.testing.assert_allclose(analysis.base[f"{block}_along"], base[row, 0], rtol=1e-12)
        np.testing.assert_allclose(analysis.base[f"{block}_cross"], base[row, 0], rtol=1e-12)
        np.testing.assert_allclose(analysis.base[f"{block}_cross_from_along"], 0.0, atol=1e-12)
        np.testing.assert_allclose(analysis.means["untrained"][f"{block}_along"][2:],
                                   base[row, 0], rtol=1e-6)
    assert np.isnan(analysis.means["trained"]["velocity_cross"][:2]).all()
    assert analysis.attention["trained"].shape == (2, 135, 4)
    gains = trace(trackers["trained"], track_set.measurements).gains
    parts = gain_parts(gains, track_set.states[..., 2:])
    np.testing.assert_allclose(analysis.means["trained"]["velocity_cross"][2:],
                               parts["velocity_cross"][:, 2:].mean(axis=0), rtol=1e-6)
    other = _model({**SPECS["gru"], "base": {"type": "constant_velocity", "accel_std_mps2": 3.0}})
    with pytest.raises(ConfigError, match="different K0"):
        analyse_set(track_set, {"a": trackers["trained"], "b": _tracker(other)}, 60.0)


def test_the_analysis_run_writes_its_record(workspace):
    results = workspace / "results"
    run_dir, analysis = run_gain_analysis(_config(workspace), workspace, results, DAY)
    assert run_dir.name == "2026-12-04_gain_analysis_test"
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["set"] == {"name": "test_e", "runs": 12, "dt_s": 2.0, "turn_start_s": 120.0,
                              "turn_end_s": 180.0, "burn_in_s": 60.0}
    assert set(metrics["windows"]) == {BASE, "GRU, seed 1", "GRU, seed 2", "Transformer, seed 1",
                                       "GRU (2 seeds)"}
    assert set(metrics["windows"][BASE]) == {BEFORE_TURN, IN_TURN, AFTER_TURN}
    group = metrics["windows"]["GRU (2 seeds)"][IN_TURN]["velocity_cross"]
    seeds = [metrics["windows"][f"GRU, seed {s}"][IN_TURN]["velocity_cross"] for s in (1, 2)]
    assert group == pytest.approx(np.mean(seeds))
    assert list(metrics["attention"]) == ["Transformer, seed 1"]
    summary = metrics["attention"]["Transformer, seed 1"][IN_TURN]
    assert len(summary["mean_age_steps"]) == 2 and len(summary["weights_by_age"][0]) == 4
    assert sum(summary["weights_by_age"][-1]) == pytest.approx(1.0)
    assert set(metrics["sweep"]["sets"]) == {"40", "100"}
    assert metrics["sweep"]["sets"]["40"]["turn_s"] == [40.0, 100.0]
    assert metrics["sweep"]["burn_in_s"] == 20.0
    assert len(metrics["base_gain"]) == 4
    for name in ("config.yaml", "summary.md", "figures/gain_over_time.png",
                 "figures/gain_couplings.png", "figures/attention.png",
                 "figures/gain_by_turn_start.png", "tables/attention_windows.csv"):
        assert (run_dir / name).stat().st_size > 0, name
    with open(run_dir / "tables" / "gains.csv", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert {row["method"] for row in rows} == {BASE, "GRU, seed 1", "GRU, seed 2",
                                               "Transformer, seed 1"}
    assert len(rows) == len(PARTS) * (135 + 3 * 133)  # K0 at every step, the methods after two
    with open(run_dir / "tables" / "gain_by_turn_start.csv", encoding="utf-8") as stream:
        swept = list(csv.DictReader(stream))
    assert {row["method"] for row in swept} == {"GRU (2 seeds)", "Transformer, seed 1"}
    assert {row["turn_start_s"] for row in swept} == {"40", "100"}
    with open(run_dir / "tables" / "attention.csv", encoding="utf-8") as stream:
        attention = list(csv.DictReader(stream))
    assert len(attention) == 2 * (1 + 2 + 3 + 4 * 130)  # two layers; the window fills in 4 steps
    summary_text = (run_dir / "summary.md").read_text(encoding="utf-8")
    for text in ("Position gain, mean over each window:", "| K0 |", "| GRU (2 seeds) |",
                 "Mean age read", "turn at 100 s"):
        assert text in summary_text, text
    assert summary_text.isascii()  # the script prints it; a Windows console may lack "→"
    log = (results / "LOG.md").read_text(encoding="utf-8")
    assert "velocity gain across the track, mean before -> in the turn" in log
    # four decimals, as the tables
    assert re.search(r"K0 \d\.\d{4} -> \d\.\d{4}, GRU \(2 seeds\) \d\.\d{4} -> ", log)
    config = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8"))
    assert len(config["data"]["checkpoints"]) == 3
    assert analysis.means.keys() == {"GRU, seed 1", "GRU, seed 2", "Transformer, seed 1"}


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"figure": {"dashed": ["GRU, seed 1"]}}, "figure.dashed"),
        ({"groups": {"G": ["nobody"]}}, "group 'G'"),
        ({"sweep": {"start_times_s": [20], "seed": 1, "runs": 2}}, "no step before it"),
    ],
)
def test_the_analysis_checks_its_config(workspace, tmp_path, changes, message):
    with pytest.raises(ConfigError, match=message):
        run_gain_analysis(_config(workspace, **changes), workspace, tmp_path, DAY, log=False)


def test_only_learned_gains_can_be_analysed(workspace, tmp_path):
    methods = {"KF": {"type": "kalman", "motion": {"type": "constant_velocity",
                                                   "accel_std_mps2": 11.6}}}
    with pytest.raises(ConfigError, match="no learned gain"):
        run_gain_analysis(_config(workspace, methods=methods, groups={}, figure={}, sweep=None),
                          workspace, tmp_path, DAY, log=False)


def test_the_set_analysis_needs_a_method(workspace):
    track_set, _ = Experiment.load(_config(workspace), workspace).load_set("test_e")
    with pytest.raises(ConfigError, match="at least one method"):
        analyse_set(track_set, {}, 60.0)


def test_an_analysis_without_transformer_and_sweep(workspace, tmp_path):
    """GRUs only, no sweep section and no log line: the gain figures and tables alone."""
    methods = {name: spec for name, spec in _config(workspace)["methods"].items()
               if name.startswith("GRU")}
    config = _config(workspace, methods=methods, sweep=None)
    run_dir, analysis = run_gain_analysis(config, workspace, tmp_path, DAY, log=False)
    assert analysis.attention == {}
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["attention"] == {} and metrics["sweep"] is None
    assert (run_dir / "figures" / "gain_over_time.png").stat().st_size > 0
    for name in ("figures/attention.png", "figures/gain_by_turn_start.png",
                 "tables/attention.csv", "tables/gain_by_turn_start.csv"):
        assert not (run_dir / name).exists(), name
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert "Mean age read" not in summary and "turn at" not in summary
    assert not (tmp_path / "LOG.md").exists()


def test_the_gain_figures_draw_without_their_options(tmp_path):
    """No burn-in, no title, no K0 in a panel or in the sweep, and an odd number of panels."""
    times = DT_S * np.arange(1, 31, dtype=float)
    line = Line(np.linspace(0.5, 0.1, 30))
    windows = {window: np.full(4, 0.25) for window in (BEFORE_TURN, IN_TURN, AFTER_TURN)}
    paths = [
        plot_gain_parts(times, {"a": {"m": line}, "b": {"m": line}, "c": {"m": line}},
                        {"a": np.full(30, 0.4)}, (20.0, 40.0), tmp_path / "parts.png",
                        {"m": "#257de0"}),
        plot_attention(times, {"m": np.full((30, 4), 0.25)}, {"m": windows}, (20.0, 40.0),
                       tmp_path / "attention.png"),
        plot_gain_by_turn_start({"part": {"m": {40.0: (np.arange(5.0), np.ones(5))}}}, 2.0,
                                tmp_path / "sweep.png"),
    ]
    for path in paths:
        assert path.stat().st_size > 0, path
