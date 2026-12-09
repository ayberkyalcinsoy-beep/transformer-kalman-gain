"""Local frames: positions taken relative to the start of each track.

The learned filter is linear in the positions and none of its features holds an absolute
position, so moving a track moves its estimates by the same amount. Working relative to
the starting position keeps the numbers small for the float32 network; the shift itself
is done in float64.
"""

import numpy as np

from kalman_tracking.state import POSITION
from kalman_tracking.types import FloatArray


def track_origins(initial_means: FloatArray, local: bool = True) -> FloatArray:
    """The starting position of every track, (n, 2), from its starting estimate (n, state_dim).

    With `local` False the origins are zero, so nothing moves: a range and a bearing are
    measured from the radar and cannot move with the track (Phase 7, `learned.range_bearing`).
    """
    origins = np.array(np.asarray(initial_means, dtype=float)[:, POSITION])
    return origins if local else np.zeros_like(origins)


def shift_positions(values: FloatArray, origins: FloatArray, sign: float) -> FloatArray:
    """A copy of `values` (n, ..., k) with the origins (n, 2) added to (sign 1) or removed
    from (sign -1) the positions. Measurements (k = 2) are positions; states (k = 4) start
    with the position."""
    values = np.array(values, dtype=float)
    origins = np.asarray(origins, dtype=float)
    values[..., POSITION] += sign * origins.reshape(origins.shape[0], *([1] * (values.ndim - 2)), 2)
    return values
