"""Bootstrap intervals, aligned curves, run time, NEES and phase masks."""

import math

import numpy as np
import pytest

from kalman_tracking.evaluation import (
    OVERALL,
    Bootstrap,
    Interval,
    TrackSums,
    aligned_rmse,
    label_masks,
    nees,
    stepwise_rmse,
    time_per_step,
)


@pytest.fixture
def squared_errors():
    return np.random.default_rng(4).gamma(2.0, 100.0, (50, 30))


def test_track_sums_give_the_pooled_rmse(squared_errors):
    mask = np.random.default_rng(0).random(squared_errors.shape) < 0.4
    sums = TrackSums.from_errors(squared_errors, mask)
    assert sums.rmse == pytest.approx(math.sqrt(squared_errors[mask].mean()), rel=1e-12)
    every_step = TrackSums.from_errors(squared_errors, np.ones(30, dtype=bool))
    assert every_step.rmse == pytest.approx(math.sqrt(squared_errors.mean()), rel=1e-12)
    with pytest.raises(ValueError):
        _ = TrackSums.from_errors(squared_errors, np.zeros(30, dtype=bool)).rmse


def test_bootstrap_resamples_tracks(squared_errors):
    bootstrap = Bootstrap(50, 400, 0.95, seed=1)
    np.testing.assert_array_equal(bootstrap.weights.sum(axis=1), 50)
    np.testing.assert_array_equal(bootstrap.weights, Bootstrap(50, 400, 0.95, seed=1).weights)
    sums = TrackSums.from_errors(squared_errors, np.ones(30, dtype=bool))
    interval = bootstrap.rmse(sums)
    assert interval.low < interval.value < interval.high
    assert interval.value == sums.rmse


def test_identical_tracks_have_no_spread():
    sums = TrackSums.from_errors(np.full((20, 10), 4.0), np.ones(10, dtype=bool))
    interval = Bootstrap(20, 100, 0.95, seed=2).rmse(sums)
    assert interval.low == interval.value == interval.high == 2.0


def test_paired_difference(squared_errors):
    bootstrap = Bootstrap(50, 400, 0.95, seed=3)
    mask = np.ones(30, dtype=bool)
    first = TrackSums.from_errors(squared_errors, mask)
    same = bootstrap.rmse_difference(first, first)
    assert same == Interval(0.0, 0.0, 0.0)
    worse = TrackSums.from_errors(squared_errors * 1.21, mask)  # RMSE 10 % higher everywhere
    difference = bootstrap.rmse_difference(worse, first)
    assert difference.value == pytest.approx(0.1 * first.rmse)
    assert difference.excludes(0.0)
    # Paired: much narrower than the spread of either RMSE.
    single = bootstrap.rmse(first)
    assert difference.high - difference.low < 0.2 * (single.high - single.low)


def test_interval_allows_infinite_samples():
    bootstrap = Bootstrap(5, 40, 0.9, seed=0)
    samples = np.array([10.0] * 30 + [math.inf] * 10)
    interval = bootstrap.interval(12.0, samples)
    assert interval.low == 10.0 and interval.high == math.inf


def test_step_rmse_samples(squared_errors):
    bootstrap = Bootstrap(50, 10, 0.95, seed=5)
    bootstrap.weights = np.ones((1, 50))  # one resample that keeps every track once
    np.testing.assert_allclose(bootstrap.step_rmse_samples(squared_errors)[0],
                               stepwise_rmse(squared_errors))
    value, samples = bootstrap.statistic(squared_errors, lambda curve: float(curve.max()))
    assert value == pytest.approx(stepwise_rmse(squared_errors).max())
    assert samples.shape == (1,)


@pytest.mark.parametrize("arguments", [(0, 10, 0.95, 0), (10, 0, 0.95, 0), (10, 10, 1.0, 0)])
def test_invalid_bootstrap(arguments):
    with pytest.raises(ValueError):
        Bootstrap(*arguments)


def test_bootstrap_checks_the_number_of_tracks(squared_errors):
    every_step = np.ones(30, dtype=bool)
    with pytest.raises(ValueError, match="n_tracks, n_steps"):
        TrackSums.from_errors(squared_errors[0], every_step)
    bootstrap = Bootstrap(50, 10, 0.95, seed=0)
    with pytest.raises(ValueError, match="expected 50 tracks"):
        bootstrap.step_rmse_samples(squared_errors[:40])
    with pytest.raises(ValueError, match="expected sums for 50 tracks"):
        bootstrap.rmse(TrackSums.from_errors(squared_errors[:40], every_step))


def test_aligned_rmse():
    squared = np.arange(40, dtype=float).reshape(2, 20) ** 2  # error = step number + 20 * track
    scored = np.arange(20) >= 3
    tracks, anchors = np.array([0, 1, 1]), np.array([5, 4, 17])
    curve = aligned_rmse(squared, tracks, anchors, np.arange(-2, 4), scored)
    np.testing.assert_array_equal(curve.offsets, np.arange(-2, 4))
    # offset -2: steps 3 (track 0), 2 (track 1, not scored), 15 (track 1)
    assert curve.counts[0] == 2
    assert curve.rmse[0] == pytest.approx(math.sqrt((3.0**2 + 35.0**2) / 2))
    # offset +3: steps 8, 7 and 20 (outside the track)
    assert curve.counts[-1] == 2
    assert curve.rmse[-1] == pytest.approx(math.sqrt((8.0**2 + 27.0**2) / 2))
    empty = aligned_rmse(squared, np.array([0]), np.array([0]), np.array([-1, 0]), scored)
    assert empty.counts.tolist() == [0, 0] and np.all(np.isnan(empty.rmse))


def test_time_per_step_takes_the_median_after_warm_up():
    calls = []
    ticks = iter([0.0, 1.0, 10.0, 16.0, 20.0, 22.0])  # durations 1, 6, 2: median 2, mean 3

    time_value = time_per_step(lambda: calls.append(1), 10, warmup=2, repeats=3,
                               clock=lambda: next(ticks))
    assert len(calls) == 5
    assert time_value == pytest.approx(0.2)
    with pytest.raises(ValueError):
        time_per_step(lambda: None, 0, 1, 1)


def test_nees_of_matched_errors_has_the_state_dimension():
    rng = np.random.default_rng(9)
    covariance = np.array([[4.0, 1.0, 0, 0], [1.0, 3.0, 0, 0], [0, 0, 2.0, 0.5], [0, 0, 0.5, 1.0]])
    errors = rng.multivariate_normal(np.zeros(4), covariance, size=(400, 50))
    truth = rng.normal(size=(400, 50, 4))
    values = nees(truth + errors, np.broadcast_to(covariance, (400, 50, 4, 4)), truth,
                  np.arange(50) >= 10)
    assert values.shape == (400 * 40,)
    assert values.mean() == pytest.approx(4.0, rel=0.02)


def test_label_masks():
    labels = np.array([[0, 0, 1, 1, 2], [2, 1, 0, 0, 0]], dtype=np.int8)
    scored = np.array([False, True, True, True, True])
    masks = label_masks(labels, {0: "straight", 1: "turn", 2: "post_turn"}, scored)
    assert list(masks) == [OVERALL, "straight", "turn", "post_turn"]
    np.testing.assert_array_equal(masks[OVERALL], np.broadcast_to(scored, (2, 5)))
    np.testing.assert_array_equal(masks["turn"], [[0, 0, 1, 1, 0], [0, 1, 0, 0, 0]])
    np.testing.assert_array_equal(masks["post_turn"], [[0, 0, 0, 0, 1], [0, 0, 0, 0, 0]])
