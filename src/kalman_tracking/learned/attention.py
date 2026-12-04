"""Reading the attention of a transformer gain while it filters (PLAN.md, Faz 4, "Analiz": which
past steps does the network look at during a turn?)."""

import numpy as np
from torch import Tensor

from kalman_tracking.learned.networks import GainNetwork, TransformerGainNetwork
from kalman_tracking.types import FloatArray


class AttentionRecorder(GainNetwork):
    """Runs a `TransformerGainNetwork` and keeps, at every step, the attention weights with
    which the newest entry of the window reads the window, in every layer.

    It gives the outputs of the network it runs, computed with the attention written out
    (`TransformerGainNetwork.step_with_attention`; tests check that it agrees with the fused
    attention of `step`). Run it inside a filter with `LearnedGainFilter.with_network`.
    """

    def __init__(self, network: TransformerGainNetwork) -> None:
        super().__init__()
        self.network = network
        self.steps: list[list[Tensor]] = []

    def start(self, batch_size: int, like: Tensor) -> Tensor:
        self.steps = []
        return self.network.start(batch_size, like)

    def step(self, features: Tensor, memory: Tensor) -> tuple[Tensor, Tensor]:
        output, entries, weights = self.network.step_with_attention(features, memory)
        self.steps.append([layer[:, :, -1].detach().cpu() for layer in weights])
        return output, entries

    def by_age(self) -> FloatArray:
        """The weights of the steps run since `start`, (layers, batch, n_steps, heads, window):
        index a holds the weight of the entry of age a (0 for the step itself, 1 for the step
        before, ...). NaN where the window does not reach back that far yet, at the start of
        a track. At every step the weights of a layer and a head sum to 1."""
        if not self.steps:
            raise ValueError("no steps recorded: run the filter first")
        layers = len(self.steps[0])
        batch, heads = self.steps[0][0].shape[:2]
        window = self.network.window
        weights = np.full((layers, batch, len(self.steps), heads, window), np.nan)
        for step, recorded in enumerate(self.steps):
            for layer, values in enumerate(recorded):
                newest_first = values.flip(-1).double().numpy()
                weights[layer, :, step, :, : newest_first.shape[-1]] = newest_first
        return weights
