"""What the learned filter runs on: tracks or pieces of tracks, started and in local frames."""

from dataclasses import dataclass

import numpy as np
import torch
from torch import Tensor

from kalman_tracking.filters.initialization import Initializer
from kalman_tracking.learned.frame import shift_positions, track_origins
from kalman_tracking.state import POSITION
from kalman_tracking.types import BoolArray, FloatArray


@dataclass(frozen=True)
class FilterTensors:
    """`FilterData` as tensors on one device."""

    measurements: Tensor
    initial: Tensor
    positions: Tensor
    scored: Tensor

    def __len__(self) -> int:
        return int(self.measurements.shape[0])


@dataclass(frozen=True)
class FilterData:
    """The input of the learned filter and the true positions that score it.

    Every row is a track or a piece of one, started by the initializer and moved to its
    local frame (see `frame`).

    Attributes:
        measurements: the measurements after the start, (n, n_steps, measurement_dim).
        initial: the starting estimates, (n, state_dim).
        positions: the true positions at the same steps, (n, n_steps, 2).
        scored: the steps that count in the loss or in the validation RMSE, (n_steps,).
    """

    measurements: FloatArray
    initial: FloatArray
    positions: FloatArray
    scored: BoolArray

    def __len__(self) -> int:
        return int(self.measurements.shape[0])

    def to(self, device: torch.device | str, dtype: torch.dtype) -> FilterTensors:
        def tensor(values: FloatArray) -> Tensor:
            return torch.as_tensor(values, dtype=dtype, device=device)

        return FilterTensors(
            measurements=tensor(self.measurements),
            initial=tensor(self.initial),
            positions=tensor(self.positions),
            scored=torch.as_tensor(self.scored, device=device),
        )


def filter_data(
    measurements: FloatArray,
    states: FloatArray,
    initializer: Initializer,
    piece_steps: int | None = None,
    scored: BoolArray | None = None,
    local_frame: bool = True,
) -> FilterData:
    """Start every track, or every piece of a track, with the initializer.

    Args:
        measurements: (n_tracks, n_steps, measurement_dim).
        states: the true states, (n_tracks, n_steps, state_dim).
        initializer: the start of every method (two-point differencing).
        piece_steps: cut every track into consecutive pieces of this many steps; the steps
            at the end of a track that do not fill a piece are left out. None keeps whole
            tracks.
        scored: which steps of a piece count, (piece_steps,); all of them when None.
        local_frame: move every piece to its local frame (position measurements); False
            keeps the positions where they are (range and bearing, Phase 7).
    """
    measurements = np.asarray(measurements, dtype=float)
    states = np.asarray(states, dtype=float)
    if measurements.ndim != 3 or states.ndim != 3 or states.shape[:2] != measurements.shape[:2]:
        raise ValueError(
            f"expected (tracks, steps, m) measurements and states, "
            f"got {measurements.shape} and {states.shape}"
        )
    n_tracks, n_steps, measurement_dim = measurements.shape
    steps = n_steps if piece_steps is None else int(piece_steps)
    first = initializer.n_measurements
    if not first < steps <= n_steps:
        raise ValueError(f"a piece needs {first + 1} to {n_steps} steps, got {steps}")
    mask = np.ones(steps, dtype=bool) if scored is None else np.asarray(scored, dtype=bool)
    if mask.shape != (steps,):
        raise ValueError(f"scored must have shape ({steps},), got {mask.shape}")
    per_track = n_steps // steps
    used = per_track * steps
    pieces = measurements[:, :used].reshape(n_tracks * per_track, steps, measurement_dim)
    truth = states[:, :used].reshape(n_tracks * per_track, steps, states.shape[-1])
    starts = initializer.initialize(pieces).state.mean
    origins = track_origins(starts, local_frame)
    return FilterData(
        measurements=shift_positions(pieces[:, first:], origins, -1.0),
        initial=shift_positions(starts, origins, -1.0),
        positions=shift_positions(truth[:, first:, POSITION], origins, -1.0),
        scored=mask[first:].copy(),
    )
