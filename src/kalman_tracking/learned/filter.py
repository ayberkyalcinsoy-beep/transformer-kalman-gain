"""The filter shared by all learned gains: a Kalman filter whose gain comes from a network.

    prediction   x-_k = F x_{k-1}
    gain         K_k  = K0 + dK_k,  dK_k from the network, given the features of step k
    update       x_k  = x-_k + K_k (z_k - H x-_k)

K0 is a fixed Kalman gain: the settled gain of the Kalman filter with the best q on the
validation set (PLAN.md, decision 12). The network's last layer starts at zero, so before
training this filter is the Kalman filter with the fixed gain K0 (`FixedGainFilter`). For
the ablation of PLAN.md, Faz 5, K0 is zero and the network learns the whole gain
(`gain: direct` in the model config).

The velocity rows of dK are the network's outputs divided by T. Position gains have no unit
and velocity gains are per second; the division keeps all outputs of the network of one size.
"""

import math
from dataclasses import dataclass

import numpy as np
import torch
from torch import Tensor, nn

from kalman_tracking.learned.features import KalmanNetFeatures
from kalman_tracking.learned.networks import GainNetwork
from kalman_tracking.state import VELOCITY
from kalman_tracking.types import FloatArray


@dataclass(frozen=True)
class FilterOutput:
    """Estimates (batch, n_steps, state_dim) and, if kept, the gain of every step,
    (batch, n_steps, state_dim, measurement_dim)."""

    estimates: Tensor
    gains: Tensor | None = None


class LearnedGainFilter(nn.Module):
    """A Kalman filter with the gain K0 + dK, where dK comes from a `GainNetwork`.

    Args:
        transition: F of the motion model, (state_dim, state_dim).
        measurement_matrix: H of the linear measurement model, (measurement_dim, state_dim).
        base_gain: K0, (state_dim, measurement_dim).
        dt_s: sampling interval T.
        features: turns the filter's differences into the network's input.
        network: gives dK from the features; it needs `state_dim * measurement_dim` outputs.

    F, H, K0 and T are not saved with the weights: they are rebuilt from the configuration,
    so a trained network can run at another sampling interval (Test-D) with the K0 of that
    interval (PLAN.md, Faz 5).
    """

    local_frame = True  # every track is filtered relative to its start (see `frame`)

    def __init__(
        self,
        transition: FloatArray,
        measurement_matrix: FloatArray,
        base_gain: FloatArray,
        dt_s: float,
        features: KalmanNetFeatures,
        network: GainNetwork,
    ) -> None:
        super().__init__()
        transition = np.asarray(transition, dtype=float)
        observation = np.asarray(measurement_matrix, dtype=float)
        gain = np.asarray(base_gain, dtype=float)
        state_dim = transition.shape[0]
        if (
            transition.shape != (state_dim, state_dim)
            or observation.ndim != 2
            or observation.shape[1] != state_dim
            or gain.shape != (state_dim, observation.shape[0])
        ):
            raise ValueError(
                f"F {transition.shape}, H {observation.shape} and K0 {gain.shape} do not fit"
            )
        if not (math.isfinite(dt_s) and dt_s > 0.0):
            raise ValueError(f"sampling interval must be positive, got {dt_s}")
        row_scale = np.ones(state_dim)
        row_scale[VELOCITY] = 1.0 / dt_s
        dtype = torch.get_default_dtype()
        self.transition: Tensor
        self.measurement_matrix: Tensor
        self.base_gain: Tensor
        self.row_scale: Tensor
        for name, value in (
            ("transition", transition),
            ("measurement_matrix", observation),
            ("base_gain", gain),
            ("row_scale", row_scale),
        ):
            self.register_buffer(name, torch.tensor(value, dtype=dtype), persistent=False)
        self.dt_s = float(dt_s)
        self.features = features
        self.network = network

    @property
    def dtype(self) -> torch.dtype:
        return self.base_gain.dtype

    def with_network(self, network: GainNetwork) -> "LearnedGainFilter":
        """This filter with another gain network, e.g. one that records what the trained
        network computes. F, H, K0, T and the features are shared, not copied."""
        twin = LearnedGainFilter(
            self.transition.detach().cpu().numpy(),
            self.measurement_matrix.detach().cpu().numpy(),
            self.base_gain.detach().cpu().numpy(),
            self.dt_s,
            self.features,
            network,
        )
        for name, buffer in self.named_buffers(recurse=False):
            twin.register_buffer(name, buffer, persistent=False)
        return twin.train(self.training)

    def forward(
        self, measurements: Tensor, initial: Tensor, keep_gains: bool = False
    ) -> FilterOutput:
        """Filter measurements (batch, n_steps, measurement_dim) from the estimates `initial`
        (batch, state_dim) of the step before the first measurement.

        At the first step the previous measurement is taken as H times the initial estimate
        (with the two-point start, the measurement before), and the two state differences
        as zero.
        """
        if (
            measurements.ndim != 3
            or initial.ndim != 2
            or initial.shape[0] != measurements.shape[0]
        ):
            raise ValueError(
                f"expected measurements (batch, n_steps, m) and initial (batch, d), "
                f"got {tuple(measurements.shape)} and {tuple(initial.shape)}"
            )
        batch, n_steps, _ = measurements.shape
        state_dim, measurement_dim = self.base_gain.shape
        transition_t = self.transition.T
        observation_t = self.measurement_matrix.T
        memory = self.network.start(batch, measurements)
        estimate = initial
        previous_measurement = initial @ observation_t
        estimate_difference = torch.zeros_like(initial)
        update = torch.zeros_like(initial)
        estimates: list[Tensor] = []
        gains: list[Tensor] = []
        for step in range(n_steps):
            measurement = measurements[:, step]
            prior = estimate @ transition_t
            innovation = measurement - prior @ observation_t
            features = self.features(
                measurement - previous_measurement, innovation, estimate_difference, update
            )
            correction, memory = self.network.step(features, memory)
            gain = self.base_gain + correction.reshape(batch, state_dim, measurement_dim) * (
                self.row_scale[:, None]
            )
            update = (gain @ innovation.unsqueeze(-1)).squeeze(-1)
            posterior = prior + update
            estimate_difference = posterior - estimate
            previous_measurement = measurement
            estimate = posterior
            estimates.append(posterior)
            if keep_gains:
                gains.append(gain)
        if not estimates:
            empty = measurements.new_zeros((batch, 0, state_dim))
            no_gains = measurements.new_zeros((batch, 0, state_dim, measurement_dim))
            return FilterOutput(empty, no_gains if keep_gains else None)
        return FilterOutput(
            torch.stack(estimates, dim=1), torch.stack(gains, dim=1) if keep_gains else None
        )


def parameter_count(module: nn.Module) -> int:
    """Number of trained parameters."""
    return sum(parameter.numel() for parameter in module.parameters() if parameter.requires_grad)
