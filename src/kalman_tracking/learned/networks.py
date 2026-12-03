"""Gain networks: from the features of each filter step to a correction of the Kalman gain."""

from abc import ABC, abstractmethod
from typing import Any

import torch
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
