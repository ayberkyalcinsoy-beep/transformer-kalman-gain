"""The learned-gain filter: features, gain network, the filter, its numpy adapter, checkpoints.

Checks 1, 4 and 5 of PLAN.md (Faz 3, "Önce küçük kontroller") are here: with the network's
output at zero the filter is the fixed-gain Kalman filter; gradients flow through the
whole chain; a batch gives the same estimates as the tracks one by one. They run with every
gain network (the `spec` fixture): only the network changes (PLAN.md, Faz 4).
"""

import numpy as np
import pytest
import torch

from kalman_tracking.experiments.config import ConfigError
from kalman_tracking.experiments.factory import ESTIMATORS, NETWORKS, build_learned_filter
from kalman_tracking.filters import (
    FixedGainFilter,
    GaussianState,
    Tracker,
    TwoPointInitializer,
    steady_state_gain,
)
from kalman_tracking.learned import (
    FeatureScales,
    GRUGainNetwork,
    KalmanNetFeatures,
    LearnedGainEstimator,
    LearnedGainFilter,
    parameter_count,
    read_checkpoint,
    save_checkpoint,
    shift_positions,
    track_origins,
)
from kalman_tracking.models import ConstantVelocity, PositionMeasurement

DT_S = 2.0
MEASUREMENT = PositionMeasurement(250.0)
SPEC = {
    "base": {"type": "constant_velocity", "accel_std_mps2": 11.6},
    "features": {"position_scale_m": 250.0, "velocity_scale_mps": 125.0},
    "network": {"type": "gru", "hidden_size": 16},
}
SPECS = {  # a window shorter than the tracks, so that it fills and slides
    "gru": SPEC,
    "transformer": {
        **SPEC,
        "network": {"type": "transformer", "d_model": 16, "layers": 2, "heads": 2, "window": 4},
    },
}


@pytest.fixture(params=sorted(SPECS))
def spec(request):
    """The model configuration with each gain network."""
    return SPECS[request.param]


def _tracks(n_tracks=6, n_steps=40, seed=0):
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


def _model(spec=SPEC, seed=0, dt_s=DT_S):
    torch.manual_seed(seed)
    return build_learned_filter(spec, dt_s, MEASUREMENT)


def _randomize_last_layer(model, seed=1, scale=0.05):
    generator = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for parameter in model.network.decoder[-1].parameters():
            parameter.copy_(scale * torch.randn(parameter.shape, generator=generator))
    return model


def test_feature_values_and_order():
    features = KalmanNetFeatures(FeatureScales(position_m=250.0, velocity_mps=125.0))
    values = features(
        torch.tensor([[500.0, -250.0]]),
        torch.tensor([[250.0, 0.0]]),
        torch.tensor([[250.0, 500.0, 125.0, -250.0]]),
        torch.tensor([[-250.0, 0.0, 62.5, 0.0]]),
    )
    expected = [2.0, -1.0, 1.0, 0.0, 1.0, 2.0, 1.0, -2.0, -1.0, 0.0, 0.5, 0.0]
    np.testing.assert_allclose(values.numpy(), [expected])
    assert features.n_features == len(expected)
    assert features.scales.velocity_mps == 125.0
    for bad in (0.0, -1.0, float("inf")):
        with pytest.raises(ValueError, match="feature scale"):
            FeatureScales(position_m=bad, velocity_mps=1.0)


def test_the_network_gets_the_four_kalmannet_features_at_every_step():
    """At step k the network gets F1 = z_k - z_(k-1), F2 = z_k - H F x_(k-1) (the innovation),
    F3 = x_(k-1) - x_(k-2) (the change of the estimate) and F4 = x_(k-1) - F x_(k-2) (the last
    update), scaled. At the first step the measurement before is H x_0, and F3 = F4 = 0."""
    model = _model().double()
    seen = []
    step = model.network.step

    def recording(features, memory):
        seen.append(features)
        return step(features, memory)

    model.network.step = recording
    measurements, states = _tracks(n_tracks=3, n_steps=6)
    z = torch.as_tensor(measurements - states[:, :1, :2])
    start = torch.as_tensor(np.concatenate([np.zeros((3, 2)), states[:, 0, 2:]], axis=-1))
    with torch.no_grad():
        estimates = model(z, start).estimates
    x = torch.cat([start[:, None], estimates], dim=1)  # x[:, k]: the estimate after k steps
    f, h = model.transition, model.measurement_matrix
    zero = torch.zeros_like(start)
    assert len(seen) == 6
    for k in range(6):
        before = z[:, k - 1] if k else x[:, 0] @ h.T
        change = x[:, k] - x[:, k - 1] if k else zero
        update = x[:, k] - x[:, k - 1] @ f.T if k else zero
        expected = model.features(z[:, k] - before, z[:, k] - x[:, k] @ f.T @ h.T, change, update)
        torch.testing.assert_close(seen[k], expected, rtol=0, atol=1e-9)


def test_gru_network_starts_at_zero_and_keeps_a_memory():
    network = GRUGainNetwork(n_features=12, n_outputs=8, hidden_size=16, layers=2)
    features = torch.randn(5, 12)
    memory = network.start(5, features)
    assert memory.shape == (2, 5, 16) and not memory.any()
    output, memory = network.step(features, memory)
    assert output.shape == (5, 8) and not output.any()
    assert memory.shape == (2, 5, 16) and memory.any()
    with pytest.raises(ValueError, match="hidden_size"):
        GRUGainNetwork(n_features=12, n_outputs=8, hidden_size=0)
    with pytest.raises(ConfigError, match="unknown gain network"):
        NETWORKS.build({"type": "lstm"}, n_features=12, n_outputs=8)


def test_parameter_count_of_the_gru():
    # input layer 12*64 + 64, GRU cell 3 * (64*64 + 64*64 + 2*64), output 64*64 + 64 + 64*8 + 8
    assert parameter_count(_model({**SPEC, "network": {"type": "gru", "hidden_size": 64}})) == (
        832 + 24960 + 4160 + 520
    )


def test_check_1_without_correction_it_is_the_fixed_gain_kalman_filter(spec):
    measurements, _ = _tracks()
    initializer = TwoPointInitializer(MEASUREMENT, DT_S)
    motion = ConstantVelocity(DT_S, 11.6)
    fixed = Tracker(FixedGainFilter(motion, MEASUREMENT, steady_state_gain(motion, MEASUREMENT)),
                    initializer)
    learned = Tracker(LearnedGainEstimator(_model(spec)), initializer)
    np.testing.assert_allclose(
        learned.track(measurements), fixed.track(measurements), rtol=0, atol=0.02
    )


def test_gains_are_k0_plus_the_correction_with_velocity_rows_per_second(spec):
    model = _randomize_last_layer(_model(spec, dt_s=4.0)).double()
    measurements, states = _tracks(n_tracks=3, n_steps=12)
    data = torch.as_tensor(measurements - states[:, :1, :2])
    output = model(data, torch.zeros(3, 4, dtype=torch.float64), keep_gains=True)
    assert output.gains.shape == (3, 12, 4, 2)
    k0 = steady_state_gain(ConstantVelocity(4.0, 11.6), MEASUREMENT)
    np.testing.assert_allclose(model.base_gain.numpy(), k0)
    np.testing.assert_allclose(model.row_scale.numpy(), [1.0, 1.0, 0.25, 0.25])
    assert not torch.allclose(output.gains[:, 0], torch.as_tensor(k0))
    assert model(data, torch.zeros(3, 4, dtype=torch.float64)).gains is None


def test_check_4_gradients_flow_through_the_whole_chain(spec):
    """The error of the last estimate depends on the first measurement through the whole
    recursion, and every layer of a trained (non-zero) network receives a gradient."""
    model = _randomize_last_layer(_model(spec))
    measurements, states = _tracks(n_tracks=4, n_steps=30)
    origins = states[:, 0, :2]
    inputs = torch.tensor(shift_positions(measurements, origins, -1.0), dtype=torch.float32,
                          requires_grad=True)
    targets = torch.tensor(shift_positions(states, origins, -1.0), dtype=torch.float32)
    estimates = model(inputs, targets[:, 0]).estimates
    loss = (estimates[:, -1, :2] - targets[:, -1, :2]).square().sum()
    loss.backward()
    assert torch.all(inputs.grad[:, 0].abs().sum(dim=-1) > 0)
    for name, parameter in model.named_parameters():
        assert torch.isfinite(parameter.grad).all(), name
        assert parameter.grad.abs().sum() > 0, name


def test_a_new_network_first_trains_its_last_layer(spec):
    """With the last layer at zero, only that layer gets a gradient; after one optimizer step
    the gradient reaches every layer (the start K = K0 of PLAN.md, Faz 3)."""
    model = _model(spec)
    measurements, states = _tracks(n_tracks=4, n_steps=20)
    inputs = torch.tensor(measurements - states[:, :1, :2], dtype=torch.float32)
    targets = torch.tensor(states[..., :2] - states[:, :1, :2], dtype=torch.float32)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)

    def gradients():
        optimizer.zero_grad()
        estimates = model(inputs, torch.zeros(4, 4)).estimates
        (estimates[..., :2] - targets).square().mean().backward()
        return {name: float(p.grad.abs().sum()) for name, p in model.named_parameters()}

    first = gradients()
    last = {"network.decoder.2.weight", "network.decoder.2.bias"}
    assert all(first[name] > 0 for name in last)
    assert all(value == 0 for name, value in first.items() if name not in last)
    optimizer.step()
    assert all(value > 0 for value in gradients().values())


def test_check_5_a_batch_gives_the_same_estimates_as_the_tracks_one_by_one(spec):
    model = _randomize_last_layer(_model(spec)).double()
    measurements, states = _tracks(n_tracks=5, n_steps=25)
    inputs = torch.as_tensor(measurements - states[:, :1, :2])
    starts = torch.as_tensor(np.concatenate([np.zeros((5, 2)), states[:, 0, 2:]], axis=-1))
    with torch.no_grad():
        batch = model(inputs, starts).estimates
        for track in range(5):
            single = model(inputs[track : track + 1], starts[track : track + 1]).estimates
            torch.testing.assert_close(batch[track : track + 1], single, rtol=0, atol=1e-9)


def test_moving_a_track_moves_its_estimates(spec):
    model = _randomize_last_layer(_model(spec)).double()
    measurements, states = _tracks(n_tracks=3, n_steps=20)
    shift = np.array([3.0e4, -1.2e4])
    start = torch.as_tensor(states[:, 0])
    moved_start = start.clone()
    moved_start[:, :2] += torch.as_tensor(shift)
    with torch.no_grad():
        original = model(torch.as_tensor(measurements), start).estimates.numpy()
        moved = model(torch.as_tensor(measurements + shift), moved_start).estimates.numpy()
    np.testing.assert_allclose(moved[..., :2], original[..., :2] + shift, rtol=0, atol=1e-6)
    np.testing.assert_allclose(moved[..., 2:], original[..., 2:], rtol=0, atol=1e-9)


def test_local_frames():
    starts = np.array([[100.0, 200.0, 5.0, 6.0], [-1.0, -2.0, 7.0, 8.0]])
    origins = track_origins(starts)
    np.testing.assert_allclose(origins, [[100.0, 200.0], [-1.0, -2.0]])
    local = shift_positions(starts, origins, -1.0)
    np.testing.assert_allclose(local, [[0.0, 0.0, 5.0, 6.0], [0.0, 0.0, 7.0, 8.0]])
    tracks = np.ones((2, 3, 2))
    moved = shift_positions(tracks, origins, 1.0)
    np.testing.assert_allclose(moved[1], [[0.0, -1.0]] * 3)
    assert tracks.sum() == 12.0  # the input is not changed


def test_estimator_keeps_batch_shapes_and_float64_positions(spec):
    model = _randomize_last_layer(_model(spec))
    estimator = LearnedGainEstimator(model)
    measurements, states = _tracks(n_tracks=4, n_steps=15)
    start = GaussianState(states[:, 0].reshape(2, 2, 4), np.eye(4))
    estimates = estimator.estimate(measurements.reshape(2, 2, 15, 2), start)
    assert estimates.shape == (2, 2, 15, 4) and estimates.dtype == np.float64
    single = estimator.estimate(measurements[3], GaussianState(states[3, 0], np.eye(4)))
    np.testing.assert_allclose(estimates[1, 1], single, rtol=0, atol=1e-3)
    assert estimator.model is model and not model.training


def test_filter_errors_and_empty_input():
    model = _model()
    with pytest.raises(ValueError, match="expected measurements"):
        model(torch.zeros(3, 2), torch.zeros(3, 4))
    with pytest.raises(ValueError, match="expected measurements"):
        model(torch.zeros(2, 5, 2), torch.zeros(3, 4))
    empty = model(torch.zeros(2, 0, 2), torch.zeros(2, 4), keep_gains=True)
    assert empty.estimates.shape == (2, 0, 4) and empty.gains.shape == (2, 0, 4, 2)
    assert model(torch.zeros(2, 0, 2), torch.zeros(2, 4)).gains is None
    features, network = model.features, model.network
    with pytest.raises(ValueError, match="do not fit"):
        LearnedGainFilter(np.eye(4), np.eye(2, 4), np.zeros((2, 4)), DT_S, features, network)
    with pytest.raises(ValueError, match="sampling interval"):
        LearnedGainFilter(np.eye(4), np.eye(2, 4), np.zeros((4, 2)), 0.0, features, network)


def test_checkpoint_round_trip(tmp_path, spec):
    model = _randomize_last_layer(_model(spec))
    path = save_checkpoint(tmp_path / "run" / "model.pt", model, spec, {"seed": 3})
    assert sorted(p.name for p in path.parent.iterdir()) == ["model.pt"]
    content = read_checkpoint(path)
    assert content["seed"] == 3 and content["model"] == spec
    # F, H, K0 and T are rebuilt from the configuration, not saved.
    assert set(content["state_dict"]) == {name for name, _ in model.named_parameters()}

    measurements, states = _tracks(n_tracks=3, n_steps=20)
    initializer = TwoPointInitializer(MEASUREMENT, DT_S)
    loaded = ESTIMATORS.build(
        {"type": "learned_gain", "checkpoint": str(path)}, dt_s=DT_S, measurement=MEASUREMENT
    )
    np.testing.assert_array_equal(
        Tracker(loaded, initializer).track(measurements),
        Tracker(LearnedGainEstimator(model), initializer).track(measurements),
    )
    torch.save({"format_version": 0}, tmp_path / "old.pt")
    with pytest.raises(ValueError, match="format version"):
        read_checkpoint(tmp_path / "old.pt")


def test_a_checkpoint_runs_at_another_sampling_interval(tmp_path, spec):
    path = save_checkpoint(tmp_path / "model.pt", _model(spec), spec, {})
    loaded = ESTIMATORS.build(
        {"type": "learned_gain", "checkpoint": str(path)}, dt_s=4.0, measurement=MEASUREMENT
    )
    np.testing.assert_allclose(
        loaded.model.base_gain.numpy(),
        steady_state_gain(ConstantVelocity(4.0, 11.6), MEASUREMENT),
        rtol=1e-6,
    )
    assert loaded.model.dt_s == 4.0


@pytest.mark.parametrize("missing", ["base", "features", "network"])
def test_model_config_errors(missing):
    spec = {key: value for key, value in SPEC.items() if key != missing}
    with pytest.raises(ConfigError, match=missing):
        build_learned_filter(spec, DT_S, MEASUREMENT)
    with pytest.raises(ConfigError, match="model gain 'whole' unknown"):
        build_learned_filter({**SPEC, "gain": "whole"}, DT_S, MEASUREMENT)


def test_a_direct_gain_has_no_k0(tmp_path, spec):
    """The ablation of PLAN.md, Faz 5: K = dK. A new direct filter has a zero gain, so it only
    predicts; the same network with K0 + dK is the fixed-gain Kalman filter. A checkpoint
    keeps the form, at any sampling interval."""
    direct = {**spec, "gain": "direct"}
    model = _model(direct).double()
    assert not model.base_gain.any()
    corrected = _model({**spec, "gain": "correction"}).double()
    torch.testing.assert_close(corrected.base_gain, _model(spec).double().base_gain)
    assert corrected.base_gain.abs().sum() > 0
    measurements, states = _tracks(n_tracks=3, n_steps=8)
    z, x0 = torch.as_tensor(measurements), torch.as_tensor(states[:, 0])
    with torch.no_grad():
        estimates = model(z, x0).estimates
    transition = model.transition.T
    predicted = x0
    for step in range(8):
        predicted = predicted @ transition
        torch.testing.assert_close(estimates[:, step], predicted)
    path = save_checkpoint(tmp_path / "direct.pt", _model(direct), direct, {})
    loaded = ESTIMATORS.build(
        {"type": "learned_gain", "checkpoint": str(path)}, dt_s=4.0, measurement=MEASUREMENT
    )
    assert not loaded.model.base_gain.any() and loaded.model.dt_s == 4.0
