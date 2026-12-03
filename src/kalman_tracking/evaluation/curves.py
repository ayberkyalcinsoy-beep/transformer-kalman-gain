"""Error curves aligned to the turns of random tracks."""

from dataclasses import dataclass

import numpy as np

from kalman_tracking.types import BoolArray, FloatArray, IntArray


@dataclass(frozen=True)
class AlignedCurve:
    """RMSE across turns at fixed offsets from an anchor step of each turn.

    Attributes:
        offsets: step offsets from the anchor, shape (n_offsets,).
        rmse: RMSE over the turns usable at each offset (NaN where none is), shape (n_offsets,).
        counts: number of turns used at each offset, shape (n_offsets,).
    """

    offsets: IntArray
    rmse: FloatArray
    counts: IntArray


def aligned_rmse(
    squared_errors: FloatArray,
    tracks: IntArray,
    anchors: IntArray,
    offsets: IntArray,
    scored: BoolArray,
) -> AlignedCurve:
    """RMSE of the steps at `anchors + offset` across turns, for every offset.

    Args:
        squared_errors: squared position errors, shape (n_tracks, n_steps).
        tracks: track of each turn, shape (n_turns,).
        anchors: anchor step of each turn (e.g. its first step), shape (n_turns,).
        offsets: offsets from the anchor, shape (n_offsets,).
        scored: steps that may enter the curve (those after the burn-in), shape (n_steps,).

    A step outside the track or outside `scored` is left out of its offset.
    """
    squared_errors = np.asarray(squared_errors, dtype=float)
    n_steps = squared_errors.shape[1]
    offsets = np.asarray(offsets, dtype=np.int64)
    steps = np.asarray(anchors, dtype=np.int64)[:, None] + offsets[None, :]
    inside = (steps >= 0) & (steps < n_steps)
    clipped = np.clip(steps, 0, n_steps - 1)
    usable = inside & np.asarray(scored, dtype=bool)[clipped]
    values = squared_errors[np.asarray(tracks, dtype=np.int64)[:, None], clipped]
    counts = usable.sum(axis=0)
    totals = np.where(usable, values, 0.0).sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        rmse = np.where(counts > 0, np.sqrt(totals / np.maximum(counts, 1)), np.nan)
    return AlignedCurve(offsets=offsets, rmse=rmse, counts=counts)
