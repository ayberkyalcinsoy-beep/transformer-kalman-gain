"""Gain networks: from the features of each filter step to a correction of the Kalman gain."""

import math
from abc import ABC, abstractmethod
from typing import Any

import torch
import torch.nn.functional as F
from torch import Tensor, nn


class GainNetwork(nn.Module, ABC):
    """Maps the features of one filter step to `n_outputs` numbers, with a memory of the steps
    before (PLAN.md, `GainNetwork`).

    The filter calls `start` once for a batch of tracks and then `step` at every measurement,
    in time order. A new network outputs zeros (its last layer starts at zero), so the learned
    filter starts as the Kalman filter with the fixed gain K0.
    """

    @abstractmethod
    def start(self, batch_size: int, like: Tensor) -> Any:
        """The memory before the first step; `like` gives the device and the dtype."""

    @abstractmethod
    def step(self, features: Tensor, memory: Any) -> tuple[Tensor, Any]:
        """Outputs (batch, n_outputs) for features (batch, n_features), and the new memory."""


def zero_last_layer(layer: nn.Linear) -> None:
    """Start a network's output layer at zero, so that it outputs zeros before training."""
    nn.init.zeros_(layer.weight)
    nn.init.zeros_(layer.bias)


class GRUGainNetwork(GainNetwork):
    """KalmanNet-style GRU (architecture 1 of Revach et al., 2022).

    A fully connected input layer, `layers` stacked GRU cells of `hidden_size` units, and a
    fully connected output with one hidden layer. The memory is the hidden state of every
    cell, shape (layers, batch, hidden_size).
    """

    def __init__(self, n_features: int, n_outputs: int, hidden_size: int, layers: int = 1) -> None:
        super().__init__()
        for name, value in (
            ("n_features", n_features),
            ("n_outputs", n_outputs),
            ("hidden_size", hidden_size),
            ("layers", layers),
        ):
            if value < 1:
                raise ValueError(f"{name} must be at least 1, got {value}")
        self.hidden_size = hidden_size
        self.layers = layers
        self.encoder = nn.Sequential(nn.Linear(n_features, hidden_size), nn.ReLU())
        self.cells = nn.ModuleList(nn.GRUCell(hidden_size, hidden_size) for _ in range(layers))
        self.decoder = nn.Sequential(
            nn.Linear(hidden_size, hidden_size), nn.ReLU(), nn.Linear(hidden_size, n_outputs)
        )
        zero_last_layer(self.decoder[-1])

    def start(self, batch_size: int, like: Tensor) -> Tensor:
        return like.new_zeros((self.layers, batch_size, self.hidden_size))

    def step(self, features: Tensor, memory: Tensor) -> tuple[Tensor, Tensor]:
        hidden = self.encoder(features)
        states = []
        for cell, state in zip(self.cells, memory, strict=True):
            hidden = cell(hidden, state)
            states.append(hidden)
        return self.decoder(hidden), torch.stack(states)


def age_encoding(window: int, d_model: int) -> Tensor:
    """Sinusoidal encoding (Vaswani et al., 2017) of the age of every entry of a window,
    (window, d_model): the oldest entry first, the newest (age 0) last."""
    ages = torch.arange(window - 1, -1, -1, dtype=torch.float64)[:, None]
    frequencies = torch.exp(
        torch.arange(0, d_model, 2, dtype=torch.float64) * (-math.log(10000.0) / d_model)
    )
    encoding = torch.zeros((window, d_model), dtype=torch.float64)
    encoding[:, 0::2] = torch.sin(ages * frequencies)
    encoding[:, 1::2] = torch.cos(ages * frequencies[: d_model // 2])
    return encoding.to(torch.get_default_dtype())


class EncoderLayer(nn.Module):
    """A transformer encoder layer with the layer norm first (Xiong et al., 2020): multi-head
    self-attention, then a feed-forward network, each added to its input.

    Written out rather than taken from torch.nn, whose fast path for inference would run the
    validation on other code than the training (PLAN.md, Faz 4). The attention runs in torch's
    fused kernel (scaled_dot_product_attention), 15-30 % faster here; to read the attention
    weights, `keep_weights` computes the same attention written out (tests check that the
    two agree).
    """

    def __init__(self, d_model: int, heads: int, feedforward: int) -> None:
        super().__init__()
        if d_model % heads != 0:
            raise ValueError(f"d_model {d_model} is not a multiple of the {heads} heads")
        self.heads = heads
        self.scale = 1.0 / math.sqrt(d_model // heads)
        self.attention_norm = nn.LayerNorm(d_model)
        self.query_key_value = nn.Linear(d_model, 3 * d_model)
        self.attention_output = nn.Linear(d_model, d_model)
        self.feedforward_norm = nn.LayerNorm(d_model)
        self.feedforward = nn.Sequential(
            nn.Linear(d_model, feedforward), nn.ReLU(), nn.Linear(feedforward, d_model)
        )

    def forward(
        self, tokens: Tensor, newest_only: bool = False, keep_weights: bool = False
    ) -> tuple[Tensor, Tensor | None]:
        """Tokens (batch, n, d_model), each attending to all n. Returns the new tokens and,
        with `keep_weights`, the attention weights (batch, heads, queries, n), else None.
        With `newest_only`, only the last token is computed (queries = 1): the layer is the
        last one and only that token is read."""
        batch, n, d_model = tokens.shape
        query, key, value = (
            self.query_key_value(self.attention_norm(tokens))
            .reshape(batch, n, 3, self.heads, d_model // self.heads)
            .permute(2, 0, 3, 1, 4)
        )
        if newest_only:
            tokens, query = tokens[:, -1:], query[:, :, -1:]
        weights = None
        if keep_weights:
            weights = torch.softmax((query @ key.transpose(-2, -1)) * self.scale, dim=-1)
            mixed = weights @ value
        else:
            mixed = F.scaled_dot_product_attention(query, key, value, scale=self.scale)
        tokens = tokens + self.attention_output(mixed.transpose(1, 2).reshape(batch, -1, d_model))
        return tokens + self.feedforward(self.feedforward_norm(tokens)), weights


class TransformerGainNetwork(GainNetwork):
    """A small transformer encoder over the features of the last `window` steps (PLAN.md,
    Faz 4; KalmanFormer, Shen et al., 2025).

    The memory is the window: the embedded features of the last `window` steps, oldest first,
    (batch, entries, d_model). At every step the step's features are embedded by a fully
    connected layer and join the window as its newest entry; once the window is full, the
    oldest leaves. At the start of a track the window holds fewer entries: as many as steps so
    far, which is the same as masking the missing ones. A sinusoidal encoding of every entry's
    age (0 for this step) is added, `layers` encoder layers run over the window, and the newest
    entry, normalized, goes through a fully connected output with one hidden layer, as in the
    GRU. The window holds only past steps, so the network is causal; it sees nothing older
    than `window` steps.
    """

    def __init__(
        self,
        n_features: int,
        n_outputs: int,
        d_model: int,
        layers: int,
        heads: int,
        window: int,
        feedforward: int | None = None,
    ) -> None:
        super().__init__()
        feedforward = 4 * d_model if feedforward is None else feedforward
        for name, value in (
            ("n_features", n_features),
            ("n_outputs", n_outputs),
            ("d_model", d_model),
            ("layers", layers),
            ("heads", heads),
            ("window", window),
            ("feedforward", feedforward),
        ):
            if value < 1:
                raise ValueError(f"{name} must be at least 1, got {value}")
        if d_model % 2 != 0:
            raise ValueError(f"d_model must be even for the age encoding, got {d_model}")
        self.d_model = d_model
        self.window = window
        self.embedding = nn.Linear(n_features, d_model)
        self.ages: Tensor
        self.register_buffer("ages", age_encoding(window, d_model), persistent=False)
        self.layers = nn.ModuleList(
            EncoderLayer(d_model, heads, feedforward) for _ in range(layers)
        )
        self.output_norm = nn.LayerNorm(d_model)
        self.decoder = nn.Sequential(
            nn.Linear(d_model, d_model), nn.ReLU(), nn.Linear(d_model, n_outputs)
        )
        zero_last_layer(self.decoder[-1])

    def start(self, batch_size: int, like: Tensor) -> Tensor:
        return like.new_zeros((batch_size, 0, self.d_model))

    def step(self, features: Tensor, memory: Tensor) -> tuple[Tensor, Tensor]:
        output, entries, _ = self._step(features, memory, keep_weights=False)
        return output, entries

    def step_with_attention(
        self, features: Tensor, memory: Tensor
    ) -> tuple[Tensor, Tensor, list[Tensor]]:
        """As `step`, and the attention weights of every layer, (batch, heads, entries,
        entries) and for the last layer (batch, heads, 1, entries): how much each entry of
        the window, oldest first, counts. For the analysis (PLAN.md, Faz 4, "Analiz")."""
        output, entries, weights = self._step(features, memory, keep_weights=True)
        return output, entries, [w for w in weights if w is not None]

    def _step(
        self, features: Tensor, memory: Tensor, keep_weights: bool
    ) -> tuple[Tensor, Tensor, list[Tensor | None]]:
        entries = torch.cat([memory, self.embedding(features)[:, None]], dim=1)
        entries = entries[:, -self.window :]
        tokens = entries + self.ages[-entries.shape[1] :]
        last = len(self.layers) - 1
        weights = []
        for index, layer in enumerate(self.layers):
            tokens, layer_weights = layer(
                tokens, newest_only=index == last, keep_weights=keep_weights
            )
            weights.append(layer_weights)
        return self.decoder(self.output_norm(tokens[:, -1])), entries, weights
