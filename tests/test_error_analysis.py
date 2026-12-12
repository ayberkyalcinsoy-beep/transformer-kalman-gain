"""The tags of the error analysis and the choice of its tracks, on hand-made tracks."""

from types import SimpleNamespace

import numpy as np
import pytest

from kalman_tracking.experiments.error_analysis import (
    TagThresholds,
    middle_member,
    overlaps,
    same_scoring,
    tag_rates,
    track_tags,
    worst_tracks,
)

THRESHOLDS = TagThresholds(fast_turn_dps=4.0, high_acceleration_g=1.5, consecutive_gap_s=20.0,
                           short_turn_s=10.0, early_turn_s=40.0)
# track, start, end, rate (deg/s), complete; the rows of a track need not be in time order
TURNS = [
    (0, 50.0, 80.0, 4.0, True),     # fast, 0.7 g at 100 m/s
    (1, 100.0, 140.0, -3.5, True),  # 1.56 g at 250 m/s, not fast
    (2, 60.0, 90.0, 2.0, True),
    (2, 105.0, 130.0, 2.0, True),   # 15 s after the first: consecutive
    (3, 115.0, 130.0, 2.0, True),   # 25 s after the other one: not consecutive
    (3, 60.0, 90.0, -2.0, True),
    (4, 0.0, 8.0, 2.0, True),       # under way at the start: near the start, not short
    (5, 200.0, 208.0, 2.0, True),   # short
    (5, 290.0, 296.0, 2.0, False),  # cut by the end of the track: not short
    (6, 40.0, 70.0, 1.0, True),     # starts at the threshold: near the start
]                                   # track 7 flies straight
SPEEDS = [100.0, 250.0, 150.0, 150.0, 150.0, 150.0, 150.0, 150.0]


def _track_set():
    track, start, end, rate, complete = (np.array(column) for column in zip(*TURNS, strict=True))
    turns = SimpleNamespace(track=track, start_s=start, end_s=end, turn_rate_dps=rate,
                            complete=complete)
    return SimpleNamespace(turns=turns, speeds_mps=np.array(SPEEDS), n_tracks=len(SPEEDS))


def test_every_tag_follows_its_threshold():
    tags = track_tags(_track_set(), THRESHOLDS)
    found = {tag: np.flatnonzero(mask).tolist() for tag, mask in tags.items()}
    assert found == {
        "fast_turn": [0],
        "high_acceleration": [1],
        "consecutive_turns": [2],
        "short_turn": [5],
        "track_start": [4, 6],
    }
    assert TagThresholds.from_config(vars(THRESHOLDS)) == THRESHOLDS


def test_worst_tracks_rates_and_overlaps():
    assert worst_tracks(np.array([5.0, 9.0, 1.0, 9.0, 7.0]), 3).tolist() == [1, 3, 4]
    tags = {"fast_turn": np.array([True, False, True, False])}
    worst = {"A": np.array([0, 2]), "B": np.array([2, 1])}
    assert tag_rates(tags, worst) == {"all tracks": {"fast_turn": 0.5}, "A": {"fast_turn": 1.0},
                                      "B": {"fast_turn": 0.5}}
    assert overlaps(worst) == {"A & B": 1}


@pytest.mark.parametrize(
    ("rmse", "expected"),
    [({"s1": 170.0, "s2": 168.0, "s3": 169.0}, "s3"),
     ({"s1": 170.0, "s2": 168.0}, "s1"),  # the upper middle
     ({"s1": 169.0, "s2": 169.0, "s3": 169.0}, "s2")],  # ties: by name
)
def test_the_middle_seed(rmse, expected):
    assert middle_member(list(rmse), rmse) == expected


def test_locking_more_sets_keeps_the_scoring_but_other_changes_do_not():
    recorded = {"burn_in_s": 20.0, "locked_sets": ["test_a", "test_b"]}
    assert same_scoring({"burn_in_s": 20.0, "locked_sets": ["test_a", "test_b", "real_test"]}, recorded)
    assert not same_scoring({"burn_in_s": 30.0, "locked_sets": ["test_a", "test_b"]}, recorded)
    assert not same_scoring({"burn_in_s": 20.0, "locked_sets": ["test_a"]}, recorded)
