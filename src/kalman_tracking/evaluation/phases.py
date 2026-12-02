"""Step masks that split a track into flight phases."""

import math

from kalman_tracking.types import BoolArray, FloatArray

BEFORE_TURN = "before_turn"
IN_TURN = "in_turn"
AFTER_TURN = "after_turn"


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
