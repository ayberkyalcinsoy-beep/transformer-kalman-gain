"""Training the learned-gain filter: track pieces, stages, early stopping, divergence.

Checks 2 and 6 of PLAN.md (Faz 3, "Önce küçük kontroller") have small versions here: the
network learns a tiny set by heart, and two trainings with the same seed are identical.
"""

import dataclasses
import math

import numpy as np
import pytest
import torch

from kalman_tracking.experiments.factory import build_learned_filter
from kalman_tracking.filters import TwoPointInitializer
from kalman_tracking.learned import (
    LearningRateDecay,
    Stage,
    TrainingDiverged,
    TrainingSettings,
    filter_data,
    fit,
    validation_rmse,
)
from kalman_tracking.learned import training as training_module
from kalman_tracking.models import PositionMeasurement

DT_S = 2.0
MEASUREMENT = PositionMeasurement(250.0)
INITIALIZER = TwoPointInitializer(MEASUREMENT, DT_S)
SPEC = {
    "base": {"type": "constant_velocity", "accel_std_mps2": 11.6},
    "features": {"position_scale_m": 250.0, "velocity_scale_mps": 125.0},
    "network": {"type": "gru", "hidden_size": 16},
}


def _tracks(n_tracks=16, n_steps=30, seed=0):
    """Turning tracks with 250 m measurement noise: (measurements, states)."""
    rng = np.random.default_rng(seed)
    times = DT_S * np.arange(1, n_steps + 1)[None, :]
    speed = rng.uniform(100.0, 250.0, (n_tracks, 1))
    rate = rng.choice([-0.06, 0.06], (n_tracks, 1)) * (times > 20.0)
    heading = rng.uniform(0.0, 2 * np.pi, (n_tracks, 1)) + np.cumsum(rate * DT_S, axis=1)
    velocity = np.stack([speed * np.cos(heading), speed * np.sin(heading)], axis=-1)
    position = rng.uniform(-8e4, 8e4, (n_tracks, 1, 2)) + np.cumsum(velocity * DT_S, axis=1)
    states = np.concatenate([position, velocity], axis=-1)
    return position + rng.normal(0.0, 250.0, position.shape), states


def _settings(*stages, batch_size=8, learning_rate=3e-3):
    return TrainingSettings(
        batch_size=batch_size,
        learning_rate=learning_rate,
        grad_clip_norm=1.0,
        stages=stages,
        validation_batch_size=5,
    )


def _train(measurements, states, settings, seed=0, progress=None, keep_start=False):
    torch.manual_seed(seed)
    model = build_learned_filter(SPEC, DT_S, MEASUREMENT)
    validation = filter_data(measurements, states, INITIALIZER)
    result = fit(
        model,
        lambda steps: filter_data(measurements, states, INITIALIZER, steps),
        validation,
        settings,
        np.random.default_rng(seed),
        progress=progress,
        keep_start=keep_start,
    )
    return model, result


def test_tracks_are_cut_into_started_pieces_in_local_frames():
    measurements, states = _tracks(n_tracks=3, n_steps=10)
    data = filter_data(measurements, states, INITIALIZER, piece_steps=4)
    # 2 pieces of 4 steps per track (the last 2 steps are left out); 2 steps start a piece.
    assert len(data) == 6 and data.measurements.shape == (6, 2, 2)
    second = measurements[0, 4:8]  # the second piece of the first track
    np.testing.assert_allclose(data.initial[1, :2], 0.0)
    np.testing.assert_allclose(data.initial[1, 2:], (second[1] - second[0]) / DT_S)
    np.testing.assert_allclose(data.measurements[1], second[2:] - second[1])
    np.testing.assert_allclose(data.positions[1], states[0, 6:8, :2] - second[1])
    assert data.scored.tolist() == [True, True]

    whole = filter_data(measurements, states, INITIALIZER, scored=np.arange(10) >= 4)
    assert len(whole) == 3 and whole.scored.tolist() == [False, False] + [True] * 6
    tensors = whole.to("cpu", torch.float32)
    assert len(tensors) == 3 and tensors.scored.dtype == torch.bool


def test_piece_errors():
    measurements, states = _tracks(n_tracks=2, n_steps=10)
    for steps in (2, 11):
        with pytest.raises(ValueError, match="a piece needs 3 to 10 steps"):
            filter_data(measurements, states, INITIALIZER, piece_steps=steps)
    with pytest.raises(ValueError, match="scored"):
        filter_data(measurements, states, INITIALIZER, scored=np.ones(5, dtype=bool))
    with pytest.raises(ValueError, match="expected"):
        filter_data(measurements[0], states[0], INITIALIZER)


def test_settings_errors():
    with pytest.raises(ValueError, match="epoch"):
        Stage(piece_steps=None, epochs=0)
    with pytest.raises(ValueError, match="patience"):
        Stage(piece_steps=None, epochs=1, patience=0)
    with pytest.raises(ValueError, match="batch"):
        _settings(Stage(None, 1), batch_size=0)
    with pytest.raises(ValueError, match="learning rate"):
        _settings(Stage(None, 1), learning_rate=0.0)
    with pytest.raises(ValueError, match="stage"):
        _settings()
    with pytest.raises(ValueError, match="smallest improvement must not be negative"):
        dataclasses.replace(_settings(Stage(None, 1)), min_improvement_m=-0.1)
    assert _settings(Stage(None, 1)).min_improvement_m == 0.0  # every gain counts


def test_check_2_the_network_learns_a_small_set_by_heart():
    measurements, states = _tracks()
    validation = filter_data(measurements, states, INITIALIZER).to("cpu", torch.float32)
    torch.manual_seed(0)
    start = validation_rmse(build_learned_filter(SPEC, DT_S, MEASUREMENT), validation, 16)
    model, result = _train(measurements, states, _settings(Stage(None, 60)), seed=0)
    assert result.best_validation_rmse_m < 0.8 * start
    assert result.history[-1].train_rmse_m < 0.8 * result.history[0].train_rmse_m
    assert validation_rmse(model, validation, 16) == pytest.approx(result.best_validation_rmse_m)


def test_check_6_the_same_seed_gives_the_same_training():
    measurements, states = _tracks(n_tracks=8, n_steps=20)
    settings = _settings(Stage(10, 2), Stage(None, 2), batch_size=4)
    first, result_1 = _train(measurements, states, settings, seed=5)
    second, result_2 = _train(measurements, states, settings, seed=5)

    def curve(result):  # everything but the durations
        return [
            (r.train_rmse_m, r.validation_rmse_m, r.grad_norm_median, r.grad_norm_max)
            for r in result.history
        ]

    assert len(result_1.history) == 4 and curve(result_1) == curve(result_2)
    for (name, value), (_, other) in zip(
        first.state_dict().items(), second.state_dict().items(), strict=True
    ):
        assert torch.equal(value, other), name
    _, other_seed = _train(measurements, states, settings, seed=6)
    assert curve(other_seed) != curve(result_1)


def test_every_epoch_takes_the_pieces_in_a_random_order():
    """The generator passed to `fit` decides the order of the pieces: the same first weights
    with another order give another training, with the same order the same one."""
    measurements, states = _tracks(n_tracks=8, n_steps=20)
    settings = _settings(Stage(None, 2), batch_size=2)

    def losses(order_seed):
        torch.manual_seed(5)
        model = build_learned_filter(SPEC, DT_S, MEASUREMENT)
        result = fit(
            model,
            lambda steps: filter_data(measurements, states, INITIALIZER, steps),
            filter_data(measurements, states, INITIALIZER),
            settings,
            np.random.default_rng(order_seed),
        )
        return [record.train_rmse_m for record in result.history]

    assert losses(1) == losses(1)
    assert losses(1) != losses(2)


def test_stages_patience_and_the_best_weights(monkeypatch):
    """Stage 1 (pieces) runs all its epochs; stage 2 stops after `patience` epochs without a
    better validation RMSE; the weights of the best epoch are kept. The first value is the
    validation RMSE before training."""
    scripted = iter([10.0, 9.0, 8.0, 7.0, 7.5, 6.0, 6.5, 6.4, 6.3, 1.0])
    kept = {}

    def fake_rmse(model, data, batch_size):
        value = next(scripted)
        kept[value] = {name: v.clone() for name, v in model.state_dict().items()}
        return value

    monkeypatch.setattr(training_module, "validation_rmse", fake_rmse)
    measurements, states = _tracks(n_tracks=4, n_steps=12)
    records = []
    model, result = _train(
        measurements,
        states,
        _settings(Stage(6, 3), Stage(None, 20, patience=3)),
        progress=records.append,
    )
    assert [r.stage for r in result.history] == [1, 1, 1, 2, 2, 2, 2, 2]
    assert [r.pieces for r in result.history] == [8, 8, 8, 4, 4, 4, 4, 4]
    assert result.best_epoch == 5 and result.best_validation_rmse_m == 6.0
    assert result.initial_validation_rmse_m == 10.0
    assert [r.validation_rmse_m for r in result.history] == [9.0, 8.0, 7.0, 7.5, 6.0, 6.5, 6.4, 6.3]
    assert records == list(result.history)
    for name, value in model.state_dict().items():
        assert torch.equal(value, kept[6.0][name]), name
    record = result.history[0]
    assert record.grad_norm_max >= record.grad_norm_median > 0
    assert 0.0 <= record.clipped_share <= 1.0 and record.seconds > 0


def test_a_fine_tuning_keeps_its_start_when_no_epoch_beats_it(monkeypatch):
    """With keep_start the weights the training starts from are epoch 0: kept when every
    epoch is worse, and the patience counts from their RMSE (docs/analiz_plani_faz6.md)."""
    scripted = iter([5.0, 6.0, 5.5, 5.2, 1.0])
    monkeypatch.setattr(training_module, "validation_rmse", lambda *args: next(scripted))
    measurements, states = _tracks(n_tracks=4, n_steps=12)
    torch.manual_seed(0)
    start = {
        name: value.clone()
        for name, value in build_learned_filter(SPEC, DT_S, MEASUREMENT).state_dict().items()
    }
    model, result = _train(
        measurements, states, _settings(Stage(None, 10, patience=3)), keep_start=True
    )
    assert len(result.history) == 3  # three epochs not below the start, then the stage stops
    assert result.best_epoch == 0 and result.best_validation_rmse_m == 5.0
    for name, value in model.state_dict().items():
        assert torch.equal(value, start[name]), name
    # an epoch below the start is kept as usual
    scripted = iter([5.0, 6.0, 4.0, 4.5, 4.4, 4.3, 1.0])
    _, result = _train(
        measurements, states, _settings(Stage(None, 10, patience=3)), keep_start=True
    )
    assert result.best_epoch == 2 and result.best_validation_rmse_m == 4.0


def test_a_diverging_training_stops_with_an_error(monkeypatch):
    measurements, states = _tracks(n_tracks=4, n_steps=12)
    broken = measurements.copy()
    broken[1, 5] = np.nan
    with pytest.raises(TrainingDiverged, match="not finite"):
        _train(broken, states, _settings(Stage(None, 1)))
    monkeypatch.setattr(training_module, "validation_rmse", lambda *args: math.nan)
    with pytest.raises(TrainingDiverged, match="no epoch"):
        _train(measurements, states, _settings(Stage(None, 2)))


def test_learning_rate_is_lowered_while_the_validation_stalls(monkeypatch):
    """After every 2 epochs without a better validation RMSE the rate halves, but not below
    the minimum; a better epoch restarts the count; the stage stops after 5."""
    scripted = iter([10.0, 9.0, 9.5, 9.5, 9.5, 9.5, 8.0, 8.5, 8.5, 8.5, 8.5, 8.5, 1.0])
    monkeypatch.setattr(training_module, "validation_rmse", lambda *args: next(scripted))
    measurements, states = _tracks(n_tracks=4, n_steps=12)
    settings = dataclasses.replace(
        _settings(Stage(None, 20, patience=5), learning_rate=1e-3),
        lr_decay=LearningRateDecay(factor=0.5, patience=2, minimum=3e-4),
    )
    _, result = _train(measurements, states, settings)
    rates = [record.learning_rate for record in result.history]
    assert rates == pytest.approx([1e-3, 1e-3, 1e-3, 5e-4, 5e-4, 3e-4, 3e-4, 3e-4, 3e-4, 3e-4,
                                   3e-4])
    assert result.best_epoch == 6 and len(result.history) == 11


def test_tiny_gains_do_not_count_as_improvements(monkeypatch):
    """With min_improvement_m = 0.1, an RMSE counts as better for the patience and the decay
    only 0.1 m below the last one that counted; small gains that add up to 0.1 m count. The
    weights of the lowest RMSE are kept all the same."""
    scripted = iter([10.0, 9.0, 8.95, 8.91, 8.85, 8.8, 8.79, 8.78, 8.77, 1.0])
    kept = {}

    def fake_rmse(model, data, batch_size):
        value = next(scripted)
        kept[value] = {name: v.clone() for name, v in model.state_dict().items()}
        return value

    monkeypatch.setattr(training_module, "validation_rmse", fake_rmse)
    measurements, states = _tracks(n_tracks=4, n_steps=12)
    settings = dataclasses.replace(
        _settings(Stage(None, 20, patience=4), learning_rate=1e-3),
        lr_decay=LearningRateDecay(factor=0.5, patience=2),
        min_improvement_m=0.1,
    )
    model, result = _train(measurements, states, settings)
    # 9.0 counts; 8.95 and 8.91 do not; 8.85 does (0.15 below 9.0); then four epochs that
    # do not end the stage, with two halvings of the rate on the way
    assert [r.validation_rmse_m for r in result.history] == [
        9.0, 8.95, 8.91, 8.85, 8.8, 8.79, 8.78, 8.77
    ]
    rates = [record.learning_rate for record in result.history]
    assert rates == pytest.approx([1e-3, 1e-3, 1e-3, 5e-4, 5e-4, 5e-4, 2.5e-4, 2.5e-4])
    assert result.best_epoch == 8 and result.best_validation_rmse_m == 8.77
    for name, value in model.state_dict().items():
        assert torch.equal(value, kept[8.77][name]), name


def test_learning_rate_decay_settings():
    with pytest.raises(ValueError, match="between 0 and 1"):
        LearningRateDecay(factor=1.0, patience=2)
    with pytest.raises(ValueError, match="decay patience must be at least 1"):
        LearningRateDecay(factor=0.5, patience=0)
    with pytest.raises(ValueError, match="must not be negative"):
        LearningRateDecay(factor=0.5, patience=2, minimum=-1e-5)
    assert LearningRateDecay(factor=0.5, patience=2).minimum == 0.0
