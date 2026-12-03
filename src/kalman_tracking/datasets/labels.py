"""Flight-phase labels stored with every step of a synthetic track."""

from collections.abc import Sequence

import numpy as np

from kalman_tracking.evaluation.phases import window_mask
from kalman_tracking.simulation import Turn
from kalman_tracking.types import FloatArray, LabelArray

STRAIGHT = 0
TURN = 1
POST_TURN = 2
PHASE_NAMES = {STRAIGHT: "straight", TURN: "turn", POST_TURN: "post_turn"}


def label_phases(
    times: FloatArray, turns: Sequence[Turn], post_turn_window_s: float
) -> LabelArray:
    """Phase of every step: TURN while turning, POST_TURN during the first
    `post_turn_window_s` seconds after a turn, STRAIGHT otherwise.

    A step belongs to the flight in the interval that ends at that step: the step at the
    start time of a turn is still STRAIGHT and the step at its end time is TURN. A turn that
    starts within the post-turn window of the previous turn takes precedence.
    """
    if not post_turn_window_s >= 0.0:
        raise ValueError(f"post-turn window must be non-negative, got {post_turn_window_s}")
    labels = np.full(np.shape(times), STRAIGHT, dtype=np.int8)
    for turn in turns:
        labels[window_mask(times, turn.end_s, turn.end_s + post_turn_window_s)] = POST_TURN
    for turn in turns:
        labels[window_mask(times, turn.start_s, turn.end_s)] = TURN
    return labels
