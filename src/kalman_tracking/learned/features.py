"""Input features of the gain networks (KalmanNet; Revach et al., 2022, Section IV-B).

At step k, before its gain is known, the filter has four differences:

    z_k - z_{k-1}          measurement difference                   (KalmanNet feature F1)
    z_k - H x-_k           innovation                               (F2)
    x_{k-1} - x_{k-2}      difference of the last two estimates     (F3)
    x_{k-1} - x-_{k-1}     last update: estimate minus prediction   (F4)

Positions are divided by `position_m` and velocities by `velocity_mps`, so the features have
no units. None of them holds an absolute position (PLAN.md, Faz 3).
"""

import math
from dataclasses import dataclass

import torch
from torch import Tensor

from kalman_tracking.state import POSITION, VELOCITY


@dataclass(frozen=True)
class FeatureScales:
    """What a position and a velocity are divided by (PLAN.md: the training sigma, 250 m)."""

    position_m: float
    velocity_mps: float

    def __post_init__(self) -> None:
        for name, value in (("position_m", self.position_m), ("velocity_mps", self.velocity_mps)):
            if not (math.isfinite(value) and value > 0.0):
                raise ValueError(f"feature scale '{name}' must be positive, got {value}")


class KalmanNetFeatures:
    """The four features of a step, scaled and joined: 2 + 2 + 4 + 4 = 12 numbers for a
    position measurement and the state [px, py, vx, vy]."""

    n_features = 12

    def __init__(self, scales: FeatureScales) -> None:
        self._scales = scales

    @property
    def scales(self) -> FeatureScales:
        return self._scales

    def _state(self, difference: Tensor) -> Tensor:
        return torch.cat(
            [
                difference[..., POSITION] / self._scales.position_m,
                difference[..., VELOCITY] / self._scales.velocity_mps,
            ],
            dim=-1,
        )

    def __call__(
        self,
        measurement_difference: Tensor,
        innovation: Tensor,
        estimate_difference: Tensor,
        update: Tensor,
    ) -> Tensor:
        """Features (..., 12) from the four differences of shapes (..., 2) and (..., 4)."""
        scale = self._scales.position_m
        return torch.cat(
            [
                measurement_difference / scale,
                innovation / scale,
                self._state(estimate_difference),
                self._state(update),
            ],
            dim=-1,
        )
