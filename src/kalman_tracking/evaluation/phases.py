"""Step masks that split a track into flight phases."""

import math
from collections.abc import Mapping

import numpy as np

from kalman_tracking.types import BoolArray, FloatArray, LabelArray

BEFORE_TURN = "before_turn"
IN_TURN = "in_turn"
AFTER_TURN = "after_turn"
OVERALL = "overall"


def label_masks(
    labels: LabelArray, names: Mapping[int, str], scored: BoolArray
) -> dict[str, BoolArray]:
    """Masks of the scored steps, all together and per phase label.

    Args:
        labels: phase label of every step, shape (n_tracks, n_steps).
        names: name of each label value, e.g. {0: "straight", 1: "turn", 2: "post_turn"}.
        scored: steps that enter the metrics (those after the burn-in), shape (n_steps,).

    Returns:
        A mask of shape (n_tracks, n_steps) for OVERALL and for every name in `names`.
    """
    labels = np.asarray(labels)
    scored = np.broadcast_to(np.asarray(scored, dtype=bool), labels.shape)
    masks = {OVERALL: scored}
    for value, name in names.items():
        masks[name] = (labels == value) & scored
    return masks


def window_mask(times: FloatArray, start_s: float, end_s: float = math.inf) -> BoolArray:
    """Steps whose time lies in the window (start_s, end_s]."""
    return (times > start_s) & (times <= end_s)


def single_turn_phases(
    times: FloatArray, turn_start_s: float, turn_end_s: float, burn_in_s: float = 0.0
) -> dict[str, BoolArray]:
    """Phase masks for a track with one turn: before, in and after the turn.

    Steps up to `burn_in_s` belong to no phase, so the filters can settle first. A step
    belongs to the phase flown during the interval that ends at that step.
    """
    if not burn_in_s <= turn_start_s < turn_end_s:
        raise ValueError(
            "expected burn-in <= turn start < turn end, "
            f"got {burn_in_s}, {turn_start_s}, {turn_end_s}"
        )
    return {
        BEFORE_TURN: window_mask(times, burn_in_s, turn_start_s),
        IN_TURN: window_mask(times, turn_start_s, turn_end_s),
        AFTER_TURN: window_mask(times, turn_end_s),
    }
