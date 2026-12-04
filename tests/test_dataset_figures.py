"""Helpers of the data card figures (visualization/datasets.py)."""

import numpy as np
import pytest

from kalman_tracking.visualization.datasets import whole_step_bins


@pytest.mark.parametrize("n_steps", [75, 135, 150])
def test_every_share_bin_holds_the_same_number_of_whole_step_counts(n_steps):
    """A track of n steps has a turn share k / n; every bin but the last holds the same
    number of counts k, so the histogram of the shares has no saw-tooth pattern."""
    edges = whole_step_bins(n_steps)
    shares = np.arange(n_steps + 1) / n_steps
    assert edges[0] < 0.0 and edges[-1] > 1.0
    assert not np.isin(shares, edges).any()  # no share on an edge
    per_bin = np.bincount(np.searchsorted(edges, shares) - 1)
    assert len(per_bin) == len(edges) - 1 and len(set(per_bin[:-1])) == 1
    assert 1 <= per_bin[-1] <= per_bin[0]
    assert 30 <= len(per_bin) <= 50


def test_a_short_track_gets_one_count_per_bin():
    edges = whole_step_bins(10)
    assert np.allclose(edges * 10, np.arange(-0.5, 11.0, 1.0))
