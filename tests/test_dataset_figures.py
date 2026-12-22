"""Helpers of the data card figures (visualization/datasets.py)."""

import dataclasses

import numpy as np
import pytest
from PIL import Image

from kalman_tracking.datasets import simulate_track_set
from kalman_tracking.experiments.factory import build_dataset_specs
from kalman_tracking.visualization.datasets import TRACK_ROW_LABELS, plot_track_rows, whole_step_bins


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


LABELS = {"straight": "straight", "turn": "turn", "start": "start", "one_turn": "1 turn",
          "turns": "{n} turns"}


@pytest.fixture(scope="module")
def small_set(datasets_v2_config):
    spec = build_dataset_specs(datasets_v2_config)["train"]
    return simulate_track_set(dataclasses.replace(spec, n_tracks=4))


def test_the_track_rows_figure_is_written(small_set, tmp_path):
    """The data slide's picture: rows of tracks of two sets on one scale."""
    rows = [("Simulated", small_set, [0, 1, 2]), ("Again", small_set, [3])]
    path = plot_track_rows(rows, tmp_path / "rows.png", LABELS, size_in=(4.0, 3.0), dpi=50)
    with Image.open(path) as picture:
        assert picture.size == (200, 150)
    assert set(LABELS) == set(TRACK_ROW_LABELS)


def test_the_track_rows_figure_checks_its_input(small_set, tmp_path):
    path = tmp_path / "rows.png"
    with pytest.raises(ValueError, match="labels turns"):
        plot_track_rows([("A", small_set, [0])], path, {k: v for k, v in LABELS.items() if k != "turns"})
    with pytest.raises(ValueError, match="at least one track"):
        plot_track_rows([("A", small_set, [])], path, LABELS)
    with pytest.raises(ValueError, match=r"has no track \[4\]"):
        plot_track_rows([("A", small_set, [0, 4])], path, LABELS)
    assert not path.exists()
