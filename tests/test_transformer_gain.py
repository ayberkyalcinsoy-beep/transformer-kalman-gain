"""The transformer gain network (PLAN.md, Faz 4): its window, its causality, the masking of the
missing steps at the start of a track, and the two ways it computes the attention.

The checks that hold for every gain network inside the filter (checks 1, 4 and 5 of Faz 3,
checkpoints) run with the transformer too, in tests/test_learned_filter.py.
"""

import pytest
import torch

from kalman_tracking.experiments.config import ConfigError
from kalman_tracking.experiments.factory import NETWORKS
from kalman_tracking.learned import (
    EncoderLayer,
    TransformerGainNetwork,
    age_encoding,
    parameter_count,
)

N_FEATURES, N_OUTPUTS = 12, 8


def _network(window=4, layers=2, d_model=16, heads=2, seed=0):
    torch.manual_seed(seed)
    return TransformerGainNetwork(
        n_features=N_FEATURES,
        n_outputs=N_OUTPUTS,
        d_model=d_model,
        layers=layers,
        heads=heads,
        window=window,
    )


def _trained(network, seed=1, scale=0.05):
    """The network with a non-zero last layer, as after training, in float64."""
    generator = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for parameter in network.decoder[-1].parameters():
            parameter.copy_(scale * torch.randn(parameter.shape, generator=generator))
    return network.double()


def _features(n_tracks=3, n_steps=12, seed=2):
    generator = torch.Generator().manual_seed(seed)
    return torch.randn(n_tracks, n_steps, N_FEATURES, generator=generator, dtype=torch.float64)


def _outputs(network, features):
    """The network's outputs at every step of `features` (tracks, steps, n_features)."""
    memory = network.start(features.shape[0], features)
    outputs = []
    for k in range(features.shape[1]):
        output, memory = network.step(features[:, k], memory)
        outputs.append(output)
    return torch.stack(outputs, dim=1)


def _masked_layer(layer: EncoderLayer, tokens, mask):
    """The encoder layer written out again, with an additive mask over the keys."""
    batch, n, d_model = tokens.shape
    query, key, value = (
        layer.query_key_value(layer.attention_norm(tokens))
        .reshape(batch, n, 3, layer.heads, d_model // layer.heads)
        .permute(2, 0, 3, 1, 4)
    )
    weights = torch.softmax((query @ key.transpose(-2, -1)) * layer.scale + mask, dim=-1)
    mixed = (weights @ value).transpose(1, 2).reshape(batch, n, d_model)
    tokens = tokens + layer.attention_output(mixed)
    return tokens + layer.feedforward(layer.feedforward_norm(tokens))


def _masked_reference(network, features):
    """The outputs with a full window at every step: the steps before the start of the track
    are padded with zeros and masked out of the attention in every layer."""
    n_tracks, n_steps, _ = features.shape
    window = network.window
    embedded = network.embedding(features)
    padding = embedded.new_zeros((n_tracks, window - 1, network.d_model))
    padded = torch.cat([padding, embedded], dim=1)
    outputs = []
    for k in range(n_steps):
        tokens = padded[:, k : k + window] + network.ages  # every age, oldest first
        real = torch.arange(window) >= window - 1 - k
        mask = torch.zeros(window, dtype=features.dtype).masked_fill(~real, float("-inf"))
        for layer in network.layers:
            tokens = _masked_layer(layer, tokens, mask)
        outputs.append(network.decoder(network.output_norm(tokens[:, -1])))
    return torch.stack(outputs, dim=1)


def test_a_new_transformer_outputs_zeros_and_keeps_a_window_of_the_last_steps():
    network = _network(window=4)
    features = torch.randn(5, 7, N_FEATURES)
    memory = network.start(5, features)
    assert memory.shape == (5, 0, 16)
    for k in range(7):
        output, memory = network.step(features[:, k], memory)
        assert output.shape == (5, N_OUTPUTS) and not output.any()
        assert memory.shape == (5, min(k + 1, 4), 16)
    # the window: the embedded features of the last 4 steps, oldest first
    torch.testing.assert_close(memory, network.embedding(features[:, 3:]))


def test_the_window_at_the_start_of_a_track_is_the_same_as_masking_the_missing_steps():
    """PLAN.md, Faz 4: "izin başında eksik adımlar maskelenir". The window holds only the
    steps so far; that is the same as a full window with the missing steps masked."""
    for layers in (1, 2):
        network = _trained(_network(window=5, layers=layers))
        features = _features(n_steps=9)
        with torch.no_grad():
            torch.testing.assert_close(
                _outputs(network, features), _masked_reference(network, features),
                rtol=0, atol=1e-12,
            )


def test_the_network_sees_only_the_last_window_steps():
    """Causal, and with a memory of `window` steps: changing the features of step 5 changes
    the outputs of steps 5 to 8 with a window of 4, and no other."""
    network = _trained(_network(window=4))
    features = _features(n_steps=12)
    changed = features.clone()
    changed[:, 5] += 1.0
    with torch.no_grad():
        before, after = _outputs(network, features), _outputs(network, changed)
    assert torch.equal(after[:, :5], before[:, :5])
    assert torch.all((after[:, 5:9] - before[:, 5:9]).abs().amax(dim=-1) > 0)
    assert torch.equal(after[:, 9:], before[:, 9:])


def test_a_longer_window_changes_nothing_until_the_shorter_one_is_full():
    short, long = _trained(_network(window=3)), _trained(_network(window=6))
    long.load_state_dict(short.state_dict())
    features = _features(n_steps=8)
    with torch.no_grad():
        a, b = _outputs(short, features), _outputs(long, features)
    torch.testing.assert_close(a[:, :3], b[:, :3], rtol=0, atol=1e-12)
    assert torch.all((a[:, 3:] - b[:, 3:]).abs().amax(dim=-1) > 0)


def test_the_fused_attention_and_the_written_out_one_agree():
    network = _trained(_network(window=4, layers=2))
    features = _features(n_steps=6)
    fused_memory = written_memory = network.start(3, features)
    with torch.no_grad():
        for k in range(6):
            fused, fused_memory = network.step(features[:, k], fused_memory)
            written, written_memory, weights = network.step_with_attention(
                features[:, k], written_memory
            )
            torch.testing.assert_close(written, fused, rtol=0, atol=1e-12)
            torch.testing.assert_close(written_memory, fused_memory, rtol=0, atol=0)
            n = min(k + 1, 4)
            assert [tuple(w.shape) for w in weights] == [(3, 2, n, n), (3, 2, 1, n)]
            for w in weights:
                assert torch.all(w >= 0)
                torch.testing.assert_close(w.sum(dim=-1), torch.ones_like(w.sum(dim=-1)))
    # in float32, as in training, they agree to the rounding
    network = network.float()
    features = features.float()
    memory = network.start(3, features)
    with torch.no_grad():
        fused, _ = network.step(features[:, 0], memory)
        written, _, _ = network.step_with_attention(features[:, 0], memory)
    torch.testing.assert_close(written, fused, rtol=1e-5, atol=1e-6)


def test_the_attention_is_that_of_torch_multi_head_attention():
    """An encoder layer against torch's own multi-head attention with the same weights: the
    scale 1/sqrt(d_head) and the split into heads, in both ways of computing it."""
    torch.manual_seed(3)
    d_model, heads = 16, 4
    layer = EncoderLayer(d_model, heads, feedforward=32).double()
    reference = torch.nn.MultiheadAttention(d_model, heads, batch_first=True).double()
    with torch.no_grad():
        reference.in_proj_weight.copy_(layer.query_key_value.weight)
        reference.in_proj_bias.copy_(layer.query_key_value.bias)
        reference.out_proj.weight.copy_(layer.attention_output.weight)
        reference.out_proj.bias.copy_(layer.attention_output.bias)
        tokens = torch.randn(3, 5, d_model, dtype=torch.float64)
        normed = layer.attention_norm(tokens)
        attended, expected_weights = reference(
            normed, normed, normed, need_weights=True, average_attn_weights=False
        )
        expected = tokens + attended
        expected = expected + layer.feedforward(layer.feedforward_norm(expected))
        fused, _ = layer(tokens)
        written, weights = layer(tokens, keep_weights=True)
    torch.testing.assert_close(fused, expected, rtol=0, atol=1e-12)
    torch.testing.assert_close(written, expected, rtol=0, atol=1e-12)
    torch.testing.assert_close(weights, expected_weights, rtol=0, atol=1e-12)


def test_age_encoding_starts_with_the_oldest_entry():
    encoding = age_encoding(5, 8)
    assert encoding.shape == (5, 8) and encoding.dtype == torch.get_default_dtype()
    torch.testing.assert_close(encoding[-1], torch.tensor([0.0, 1.0] * 4))  # age 0
    ages = torch.arange(4.0, -1.0, -1.0)
    torch.testing.assert_close(encoding[:, 0], torch.sin(ages))  # the first pair turns once
    torch.testing.assert_close(encoding[:, 1], torch.cos(ages))  # per step of age


def test_parameter_count_of_the_transformer():
    # embedding 12*16 + 16; per layer: two norms 2 * 32, query/key/value 16*48 + 48, output
    # 16*16 + 16, feed-forward 16*64 + 64 + 64*16 + 16; output norm 32; decoder 16*16 + 16
    # + 16*8 + 8
    one_layer = 208 + 64 + 816 + 272 + 2128 + 32 + 408
    assert parameter_count(_network(layers=1)) == one_layer
    assert parameter_count(_network(layers=2)) == one_layer + 3280
    # the d = 64, 2-layer network of the search: near the 118,280 of the GRU of Phase 3
    assert parameter_count(_network(layers=2, d_model=64, heads=4, window=16)) == 105_608


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"d_model": 16, "heads": 3}, "not a multiple"),
        ({"d_model": 9, "heads": 3}, "even"),
        ({"window": 0}, "window"),
        ({"layers": 0}, "layers"),
        ({"heads": 0}, "heads"),
    ],
)
def test_transformer_settings_are_checked(changes, message):
    settings = {"window": 4, "layers": 2, "d_model": 16, "heads": 2, **changes}
    with pytest.raises(ValueError, match=message):
        _network(**settings)


def test_the_factory_builds_the_transformer():
    spec = {"type": "transformer", "d_model": 32, "layers": 1, "heads": 2, "window": 8}
    network = NETWORKS.build(spec, n_features=N_FEATURES, n_outputs=N_OUTPUTS)
    assert isinstance(network, TransformerGainNetwork)
    assert network.window == 8 and network.d_model == 32 and len(network.layers) == 1
    built = NETWORKS.build({**spec, "feedforward": 40}, n_features=12, n_outputs=8)
    assert built.layers[0].feedforward[0].out_features == 40
    with pytest.raises(ConfigError, match="invalid parameters"):
        NETWORKS.build({"type": "transformer", "d_model": 32, "layers": 1, "heads": 2},
                       n_features=N_FEATURES, n_outputs=N_OUTPUTS)
