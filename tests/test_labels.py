"""Phase labels: straight, turn and the first seconds after a turn."""

import numpy as np
import pytest

from kalman_tracking.datasets import PHASE_NAMES, POST_TURN, STRAIGHT, TURN, label_phases
from kalman_tracking.simulation import Turn

TIMES = 2.0 * np.arange(1, 151)  # steps at 2, 4, ..., 300 s


def labels_at(labels, *times):
    return [int(labels[int(round(t / 2.0)) - 1]) for t in times]


def test_labels_follow_the_turn_window():
    labels = label_phases(TIMES, [Turn(40.0, 60.0, 3.0)], 30.0)
    assert labels.dtype == np.int8
    # The step at the start time is still straight; the step at the end time is in the turn.
    assert labels_at(labels, 38, 40) == [STRAIGHT, STRAIGHT]
    assert labels_at(labels, 42, 60) == [TURN, TURN]
    assert labels_at(labels, 62, 90) == [POST_TURN, POST_TURN]
    assert labels_at(labels, 92, 300) == [STRAIGHT, STRAIGHT]
    assert np.count_nonzero(labels == TURN) == 10 and np.count_nonzero(labels == POST_TURN) == 15


def test_turn_times_off_the_sampling_grid():
    labels = label_phases(TIMES, [Turn(41.3, 59.1, -2.0)], 30.0)
    assert labels_at(labels, 40, 42, 58, 60, 88, 90) == [
        STRAIGHT, TURN, TURN, POST_TURN, POST_TURN, STRAIGHT,
    ]


def test_a_turn_inside_the_post_turn_window_of_the_previous_turn_takes_precedence():
    labels = label_phases(TIMES, [Turn(40.0, 60.0, 3.0), Turn(70.0, 80.0, -2.0)], 30.0)
    assert labels_at(labels, 62, 70) == [POST_TURN, POST_TURN]
    assert labels_at(labels, 72, 80) == [TURN, TURN]
    assert labels_at(labels, 82, 110, 112) == [POST_TURN, POST_TURN, STRAIGHT]


def test_without_turns_or_without_a_window():
    assert np.all(label_phases(TIMES, [], 30.0) == STRAIGHT)
    assert not np.any(label_phases(TIMES, [Turn(40.0, 60.0, 3.0)], 0.0) == POST_TURN)


def test_negative_window_is_rejected():
    with pytest.raises(ValueError):
        label_phases(TIMES, [], -1.0)


def test_phase_names():
    assert PHASE_NAMES == {STRAIGHT: "straight", TURN: "turn", POST_TURN: "post_turn"}
