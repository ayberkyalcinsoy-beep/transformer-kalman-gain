"""The learned filter of the range and bearing stage (PLAN.md, Faz 7, design 4).

The checks of the first stage, for this filter: with the network's output at zero it is the
range-scaled fixed-gain filter; gradients flow through the whole chain; a batch gives the
same estimates as the tracks one by one. More: a track turned around the radar gives
turned estimates, so a bearing that crosses +-180 deg changes nothing; K0 is the
range-scaled gain; and dK fades out near the radar.
"""

import math

import numpy as np
import pytest
import torch

from kalman_tracking.experiments.factory import NETWORKS
from kalman_tracking.filters import GaussianState, RangeScaledGainFilter, range_scaled_gain
from kalman_tracking.learned import FeatureScales
from kalman_tracking.learned.range_bearing import (
    RangeBearingFeatures,
    RangeBearingGainFilter,
    RangeBearingScales,
    observe,
    residual,
    wrap,
)
from kalman_tracking.models import ConstantVelocity, PositionMeasurement, RangeBearingMeasurement
from kalman_tracking.simulation import Radar

DT_S, ACCEL, FADE_M = 2.0, 11.6, 5000.0
MEASUREMENT = RangeBearingMeasurement(100.0, 0.2)
NETWORK_SPECS = {
    "gru": {"type": "gru", "hidden_size": 16},
    "transformer": {"type": "transformer", "d_model": 16, "layers": 2, "heads": 2, "window": 4},
}


@pytest.fixture(params=sorted(NETWORK_SPECS))
def network_spec(request):
    return NETWORK_SPECS[request.param]


def _model(network_spec=NETWORK_SPECS["gru"], seed=0, dt_s=DT_S):
    torch.manual_seed(seed)
    features = RangeBearingFeatures(
        RangeBearingScales(
            state=FeatureScales(position_m=250.0, velocity_mps=125.0),
            distance_m=1e5,
        )
    )
    network = NETWORKS.build(network_spec, n_features=features.n_features, n_outputs=8)
    return RangeBearingGainFilter(
        ConstantVelocity(dt_s, ACCEL).transition_matrix,
        ACCEL,
        dt_s,
        MEASUREMENT.range_std_m,
        MEASUREMENT.bearing_std_rad,
        features,
        network,
        FADE_M,
    )


def _randomize_last_layer(model, seed=1, scale=0.05):
    generator = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for parameter in model.network.decoder[-1].parameters():
            parameter.copy_(scale * torch.randn(parameter.shape, generator=generator))
    return model


def _tracks(n_tracks=6, n_steps=40, seed=0, near=False):
    """Turning tracks in every direction around the radar, measured with range and bearing:
    (measurements, states). With `near`, they pass within a few km of the radar."""
    rng = np.random.default_rng(seed)
    times = DT_S * np.arange(1, n_steps + 1)[None, :]
    speed = rng.uniform(100.0, 250.0, (n_tracks, 1))
    rate = rng.uniform(-0.05, 0.05, (n_tracks, 1))
    heading = rng.uniform(0.0, 2 * np.pi, (n_tracks, 1)) + rate * times
    velocity = np.stack([speed * np.cos(heading), speed * np.sin(heading)], axis=-1)
    if near:
        start = -velocity[:, :1] * DT_S * n_steps / 2 + rng.uniform(-3e3, 3e3, (n_tracks, 1, 2))
    else:
        distance = rng.uniform(2e4, 1.5e5, (n_tracks, 1))
        bearing = rng.uniform(-np.pi, np.pi, (n_tracks, 1))
        start = np.stack([distance * np.cos(bearing), distance * np.sin(bearing)], axis=-1)
    position = start + np.cumsum(velocity * DT_S, axis=1)
    states = np.concatenate([position, velocity], axis=-1)
    return Radar(MEASUREMENT).measure(states, rng), states


def _run(model, measurements, initial):
    with torch.no_grad():
        output = model(torch.as_tensor(measurements), torch.as_tensor(initial))
    return output.estimates.numpy()


def test_the_feature_values_and_order():
    model = _model()
    # the bearings are turned to metres with the predicted distance, 50 km: 0.01 rad is 500 m
    values = model.features(
        torch.tensor([[250.0, 0.01]]),
        torch.tensor([[-125.0, -0.005]]),
        torch.tensor([[250.0, 500.0, 125.0, -250.0]]),
        torch.tensor([[-250.0, 0.0, 62.5, 0.0]]),
        torch.tensor([50_000.0]),
    )
    expected = [1.0, 2.0, -0.5, -1.0, 1.0, 2.0, 1.0, -2.0, -1.0, 0.0, 0.5, 0.0, 0.5]
    np.testing.assert_allclose(values.numpy()[0], expected, rtol=1e-6)
    assert values.shape[-1] == RangeBearingFeatures.n_features


def test_the_tensor_helpers_wrap_the_bearing():
    angles = torch.tensor([math.radians(181.0), math.radians(-181.0), 0.5], dtype=torch.float64)
    np.testing.assert_allclose(wrap(angles).numpy(), [math.radians(-179.0), math.radians(179.0), 0.5])
    states = torch.tensor([[-50_000.0, 10.0, 0.0, 0.0]], dtype=torch.float64)
    measured = torch.tensor([[50_000.0, math.radians(-179.9)]], dtype=torch.float64)
    difference = residual(measured, observe(states))
    assert abs(float(difference[0, 1])) < math.radians(0.2)


@pytest.mark.parametrize("distance", [0.0, 300.0, 20_000.0, 150_000.0])
def test_k0_is_the_range_scaled_gain(distance):
    model = _model().double()
    gain = model.base_gain(torch.tensor([distance], dtype=torch.float64)).numpy()[0]
    np.testing.assert_allclose(gain, range_scaled_gain(np.array(distance), ACCEL, DT_S, MEASUREMENT), rtol=1e-12)


@pytest.mark.parametrize("near", [False, True])
def test_with_a_zero_output_it_is_the_range_scaled_filter(network_spec, near):
    measurements, states = _tracks(near=near)
    initial = states[:, 0] + np.array([150.0, -100.0, 10.0, -5.0])
    model = _model(network_spec).double()
    estimates = _run(model, measurements[:, 1:], initial)
    expected = RangeScaledGainFilter(ACCEL, DT_S, MEASUREMENT).estimate(
        measurements[:, 1:], GaussianState(initial, np.eye(4))
    )
    np.testing.assert_allclose(estimates, expected, rtol=1e-10, atol=1e-6)


def test_gradients_reach_every_parameter(network_spec):
    measurements, states = _tracks(n_tracks=3, n_steps=20)
    model = _randomize_last_layer(_model(network_spec)).double()
    output = model(torch.as_tensor(measurements[:, 1:]), torch.as_tensor(states[:, 0]))
    loss = ((output.estimates[..., :2] - torch.as_tensor(states[:, 1:, :2])) ** 2).mean()
    loss.backward()
    for name, parameter in model.named_parameters():
        assert parameter.grad is not None and torch.isfinite(parameter.grad).all(), name
        assert parameter.grad.abs().sum() > 0.0, name


def test_a_batch_gives_the_estimates_of_the_tracks_one_by_one(network_spec):
    measurements, states = _tracks(n_tracks=4, n_steps=25)
    model = _randomize_last_layer(_model(network_spec)).double().eval()
    together = _run(model, measurements[:, 1:], states[:, 0])
    for track in range(4):
        alone = _run(model, measurements[track : track + 1, 1:], states[track : track + 1, 0])
        np.testing.assert_allclose(together[track], alone[0], rtol=1e-10, atol=1e-6)


def test_a_track_turned_around_the_radar_gives_turned_estimates(network_spec):
    # tracks west of the radar, whose bearings cross 180 deg, turned to the east
    rng = np.random.default_rng(3)
    n_tracks, n_steps = 4, 40
    start = np.stack([rng.uniform(-9e4, -4e4, n_tracks), rng.uniform(2e3, 6e3, n_tracks)], -1)
    velocity = np.stack([rng.uniform(-50, 50, n_tracks), rng.uniform(-200, -150, n_tracks)], -1)
    position = start[:, None] + DT_S * np.arange(n_steps)[None, :, None] * velocity[:, None]
    states = np.concatenate([position, np.repeat(velocity[:, None], n_steps, axis=1)], -1)
    measurements = Radar(MEASUREMENT).measure(states, rng)
    assert np.any(measurements[..., 1] > 3.0) and np.any(measurements[..., 1] < -3.0)
    angle = math.pi - 0.3
    turn = np.array([[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]])
    turned_states = np.concatenate([states[..., :2] @ turn.T, states[..., 2:] @ turn.T], -1)
    turned_measurements = MEASUREMENT.normalize(measurements + np.array([0.0, angle]))
    assert np.all(np.abs(turned_measurements[..., 1]) < 2.0)  # no crossing after the turn
    model = _randomize_last_layer(_model(network_spec)).double().eval()
    estimates = _run(model, measurements[:, 1:], states[:, 0])
    turned = _run(model, turned_measurements[:, 1:], turned_states[:, 0])
    np.testing.assert_allclose(turned[..., :2], estimates[..., :2] @ turn.T, atol=1e-5)
    np.testing.assert_allclose(turned[..., 2:], estimates[..., 2:] @ turn.T, atol=1e-6)


def test_the_correction_fades_out_near_the_radar():
    model = _model().double()
    distance = torch.tensor([0.0, FADE_M, 20_000.0, 50_000.0], dtype=torch.float64)
    np.testing.assert_allclose(model.fade(distance).numpy(), [0.0, 0.5, 16.0 / 17.0, 100.0 / 101.0])
    # with a fixed network output the kept dK is that output, rows of velocities / T, times g
    measurements, states = _tracks(n_tracks=3, n_steps=15, near=True)
    model.network = _Recorder()
    output = model(torch.as_tensor(measurements[:, 1:]), torch.as_tensor(states[:, 0]), keep_gains=True)
    before = torch.cat([torch.as_tensor(states[:, :1, :]), output.estimates[:, :-1]], dim=1)
    predicted = observe(before @ model.transition.T)[..., 0]
    assert float(predicted.min()) < 2 * FADE_M  # the tracks come near the radar
    rows = torch.tensor([1.0, 1.0, 1.0 / DT_S, 1.0 / DT_S], dtype=torch.float64)[:, None]
    expected = model.base_gain(predicted) + 1e-3 * rows * model.fade(predicted)[..., None, None]
    torch.testing.assert_close(output.gains, expected)


def test_the_gains_are_kept_on_request():
    measurements, states = _tracks(n_tracks=2, n_steps=10)
    model = _model().double()
    output = model(torch.as_tensor(measurements[:, 1:]), torch.as_tensor(states[:, 0]), keep_gains=True)
    assert output.gains.shape == (2, 9, 4, 2)
    # with a zero output the gain of every step is K0 at the distance of its prediction
    before = torch.cat([torch.as_tensor(states[:, :1, :]), output.estimates[:, :-1]], dim=1)
    distance = observe(before @ model.transition.T)[..., 0]
    torch.testing.assert_close(output.gains, model.base_gain(distance))
    with pytest.raises(ValueError, match="expected measurements"):
        model(torch.zeros(2, 5, 3, dtype=torch.float64), torch.zeros(2, 4, dtype=torch.float64))


def test_the_factory_builds_it_and_the_estimator_runs_it_where_the_tracks_are(network_spec):
    from kalman_tracking.experiments.factory import build_learned_filter, build_trackers
    from kalman_tracking.filters import Tracker, TwoPointInitializer
    from kalman_tracking.learned import LearnedGainEstimator, filter_data

    spec = {
        "base": {"type": "constant_velocity", "accel_std_mps2": ACCEL},
        "features": {"position_scale_m": 250.0, "velocity_scale_mps": 125.0, "distance_scale_m": 1e5},
        "network": network_spec,
        "fade_distance_m": FADE_M,
    }
    torch.manual_seed(0)
    model = build_learned_filter(spec, DT_S, MEASUREMENT)
    assert isinstance(model, RangeBearingGainFilter) and model.features.n_features == 13
    assert model.fade_distance_m == FADE_M
    measurements, states = _tracks(n_tracks=5, n_steps=30)
    initializer = TwoPointInitializer(MEASUREMENT, DT_S)
    learned = Tracker(LearnedGainEstimator(model), initializer).track(measurements)
    radar = {"type": "range_bearing", "range_std_m": 100.0, "bearing_std_deg": 0.2}
    fixed = build_trackers(
        {"K0": {"type": "range_scaled_gain", "motion": spec["base"]}}, radar, {"type": "two_point"}, DT_S
    )["K0"].track(measurements)
    # float32 network against the float64 filter, positions of up to 150 km
    assert np.abs(learned - fixed)[..., :2].max() < 0.1
    data = filter_data(measurements, states, initializer, local_frame=False)
    np.testing.assert_array_equal(data.measurements, measurements[:, 2:])
    np.testing.assert_array_equal(data.positions, states[:, 2:, :2])
    with pytest.raises(Exception, match=r"K = K0 \+ dK"):
        build_learned_filter({**spec, "gain": "direct"}, DT_S, MEASUREMENT)
    with pytest.raises(Exception, match="fade_distance_m"):
        build_learned_filter({key: value for key, value in spec.items() if key != "fade_distance_m"}, DT_S, MEASUREMENT)
    first_stage = {**spec, "features": {"position_scale_m": 250.0, "velocity_scale_mps": 125.0}}
    with pytest.raises(Exception, match="fade_distance_m is for the range and bearing"):
        build_learned_filter(first_stage, DT_S, PositionMeasurement(250.0))


class _Recorder(torch.nn.Module):
    """A network that keeps the features it gets and gives a small fixed correction."""

    def __init__(self, n_outputs=8):
        super().__init__()
        self.n_outputs, self.seen = n_outputs, []

    def start(self, batch, measurements):
        return None

    def step(self, features, memory):
        self.seen.append(features.clone())
        return features.new_full((features.shape[0], self.n_outputs), 1e-3), memory


def test_the_network_gets_the_features_of_the_docstring():
    """The loop computes the features with fewer operations; here they are rebuilt step by
    step with the numpy helpers of the fixed-gain filter."""
    from kalman_tracking.filters.range_scaled import to_local

    measurements, states = _tracks(n_tracks=3, n_steps=15, near=True)
    model = _model().double()
    model.network = _Recorder()
    z, initial = measurements[:, 1:], states[:, 0]
    estimates = model(torch.as_tensor(z), torch.as_tensor(initial)).estimates.numpy()
    # the buffer is made in float32 and widened by .double(), as K0 of the first stage
    scales = model.feature_scale.numpy()
    np.testing.assert_allclose(scales, model.features.inverse_scales(), rtol=1e-7)
    before, previous_z = np.concatenate([initial[:, None], estimates], axis=1), MEASUREMENT.observe(initial)
    change, update = np.zeros((3, 4)), np.zeros((3, 4))
    f = ConstantVelocity(DT_S, ACCEL).transition_matrix
    for step in range(z.shape[1]):
        prior = before[:, step] @ f.T
        distance, bearing = np.moveaxis(MEASUREMENT.observe(prior), -1, 0)
        cos, sin = np.cos(bearing), np.sin(bearing)
        local = [np.concatenate([to_local(s[:, :2], cos, sin), to_local(s[:, 2:], cos, sin)], -1)
                 for s in (change, update)]
        in_metres = np.array([1.0, 0.0])[None, :] + np.array([0.0, 1.0])[None, :] * distance[:, None]
        expected = np.concatenate([
            MEASUREMENT.residual(z[:, step], previous_z) * in_metres,
            MEASUREMENT.residual(z[:, step], MEASUREMENT.observe(prior)) * in_metres,
            *local, distance[:, None]], -1) * scales
        np.testing.assert_allclose(model.network.seen[step].numpy(), expected, rtol=1e-9, atol=1e-9)
        change, update = before[:, step + 1] - before[:, step], before[:, step + 1] - prior
        previous_z = z[:, step]
