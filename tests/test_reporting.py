"""Reports of the evaluation: summary tables, CSV files and figures, on hand-made results."""

import csv
import math

import numpy as np
import pytest
from matplotlib.image import imread

from kalman_tracking.evaluation import OVERALL, AlignedCurve, Interval
from kalman_tracking.experiments.evaluate import (
    FIXED_SCENARIO,
    RANDOM,
    TURN_END,
    TURN_START,
    MethodScores,
    SetResult,
)
from kalman_tracking.experiments.reporting import set_summary, write_set_tables
from kalman_tracking.visualization import evaluation as evaluation_figures
from kalman_tracking.visualization.evaluation import (
    method_colors,
    plot_aligned_curves,
    plot_condition,
    plot_q_search,
    plot_step_rmse,
    plot_turn_rate,
    zoom_limit,
)
from kalman_tracking.visualization.style import CATEGORICAL

TIMES = np.arange(1, 136) * 2.0
RMSE = Interval(100.0, 90.0, 110.0)


def _fixed(curves: dict[str, np.ndarray], recovery_s: dict[str, float] | None = None) -> SetResult:
    recovery_s = recovery_s or {}
    scores = {
        name: MethodScores(
            rmse={OVERALL: RMSE},
            runtime_s_per_step=2e-5,
            peak=Interval(300.0, 280.0, 320.0),
            peak_time_after_turn_start_s=58.0,
            recovery_s=Interval(recovery_s.get(name, 10.0), 8.0, math.inf),
        )
        for name in curves
    }
    details = {
        "burn_in_s": 60.0,
        "turn_start_s": 120.0,
        "turn_end_s": 180.0,
        "recovery_threshold_m": 290.0,
        "reference_rmse_before_turn_m": 193.3,
        "threshold_factor": 1.5,
        "consecutive_steps": 3,
    }
    return SetResult(name="test_e", kind=FIXED_SCENARIO, n_tracks=300, n_steps=135, dt_s=2.0,
                     phases=(OVERALL,), scores=scores, times=TIMES, step_rmse=curves,
                     details=details)


def _random(levels: dict[str, float]) -> SetResult:
    offsets = np.arange(-10, 31)
    aligned = {
        name: {
            anchor: AlignedCurve(offsets, np.full(offsets.size, level), np.full(offsets.size, 40))
            for anchor in (TURN_START, TURN_END)
        }
        for name, level in levels.items()
    }
    return SetResult(name="validation", kind=RANDOM, n_tracks=1000, n_steps=150, dt_s=2.0,
                     phases=(OVERALL,), aligned=aligned)


def test_a_method_that_never_recovers(tmp_path):
    result = _fixed({"A": np.full(135, 200.0), "B": np.full(135, 900.0)}, {"B": math.inf})
    summary = set_summary(result)
    assert "| A | 100 [90, 110] | 20 | 300 [280, 320] | 58 | 10 [8, ∞] |" in summary
    assert "| B | 100 [90, 110] | 20 | 300 [280, 320] | 58 | not recovered |" in summary
    write_set_tables(result, tmp_path)
    with open(tmp_path / "test_e_scores.csv", encoding="utf-8") as stream:
        recovery = {row["method"]: row for row in csv.DictReader(stream)
                    if row["metric"] == "recovery_s"}
    assert (recovery["A"]["value"], recovery["A"]["ci_high"]) == ("10.0", "")
    assert recovery["B"]["value"] == ""  # empty cell: never recovered


def test_method_colors_follow_the_order_of_the_methods():
    assert list(method_colors(["second", "first"]).values()) == list(CATEGORICAL[:2])
    with pytest.raises(ValueError):
        method_colors([str(index) for index in range(len(CATEGORICAL) + 1)])


def test_zoom_limit():
    assert zoom_limit([100.0, 120.0]) is None  # close together: no zoom needed
    assert zoom_limit([100.0, 120.0, 900.0]) == pytest.approx(1.1 * 120.0)
    assert zoom_limit([math.nan, math.inf]) is None


def test_figures_add_a_zoom_only_when_one_method_is_far_above(tmp_path):
    close = {"A": np.full(135, 200.0), "B": np.full(135, 250.0)}
    far = {**close, "C": np.full(135, 2000.0)}
    colors = method_colors(list(far))
    one = imread(plot_step_rmse(_fixed(close), tmp_path / "step_close.png", colors))
    two = imread(plot_step_rmse(_fixed(far), tmp_path / "step_far.png", colors))
    assert two.shape[0] > one.shape[0]  # a second panel makes the figure taller
    levels = {"A": 200.0, "B": 250.0}
    one = imread(plot_aligned_curves(_random(levels), tmp_path / "aligned_close.png", colors))
    two = imread(plot_aligned_curves(_random({**levels, "C": 2000.0}),
                                     tmp_path / "aligned_far.png", colors))
    assert two.shape[0] > one.shape[0]


def _laid_out(monkeypatch, plot, *args):
    """The figure that a plot function draws, laid out but not written to a file."""
    figures = []
    monkeypatch.setattr(evaluation_figures, "save", lambda figure, path: figures.append(figure))
    plot(*args)
    [figure] = figures
    figure.draw_without_rendering()
    return figure


def test_figures_have_one_legend_under_the_panels(tmp_path, monkeypatch):
    names = [f"IMM, CV + CT ({modes} modes)" for modes in range(1, 8)]  # as long as real names
    colors = method_colors(names)
    levels = {name: 200.0 + 300.0 * index for index, name in enumerate(names)}
    curves = {name: np.full(135, level) for name, level in levels.items()}
    step = _laid_out(monkeypatch, plot_step_rmse, _fixed(curves), tmp_path / "s.png", colors)
    aligned = _laid_out(monkeypatch, plot_aligned_curves, _random(levels), tmp_path / "a.png",
                        colors)
    for figure in (step, aligned):
        assert len(figure.legends) == 1
        assert all(ax.get_legend() is None for ax in figure.axes)
        assert [text.get_text() for text in figure.legends[0].get_texts()] == names
    # A legend inside the left column, wider than the column, once widened it: the two
    # columns stood far apart (a gap of 0.39 of the figure width).
    left, right = (ax.get_position() for ax in aligned.axes[:2])
    assert right.x0 - left.x1 < 0.05
    assert left.width == pytest.approx(right.width)


def test_figures_need_the_right_kind_of_set(tmp_path):
    colors = method_colors(["A"])
    with pytest.raises(ValueError, match="not a fixed scenario"):
        plot_step_rmse(_random({"A": 100.0}), tmp_path / "step.png", colors)
    with pytest.raises(ValueError, match="not a random set"):
        plot_aligned_curves(_fixed({"A": np.ones(135)}), tmp_path / "aligned.png", colors)


def test_q_search_figure_with_the_overall_rmse_only(tmp_path):
    path = plot_q_search([0.5, 1.0, 2.0, 4.0], {"overall": [900.0, 400.0, 250.0, 300.0]}, 2.0,
                         tmp_path / "q.png")
    assert imread(path).shape[0] > 0


def test_turn_rate_figure_shades_the_rates_beyond_training(tmp_path, monkeypatch):
    spans = []
    original = evaluation_figures.Axes.axvspan
    monkeypatch.setattr(evaluation_figures.Axes, "axvspan",
                        lambda ax, *args, **kwargs: spans.append(args) or original(ax, *args,
                                                                                   **kwargs))
    colors = method_colors(["A", "B (3 seeds)"])
    seen = {"A": {"1-3": (200.0, 200.0, 200.0), "3-5": (250.0, 250.0, 250.0)},
            "B (3 seeds)": {"1-3": (180.0, 170.0, 190.0), "3-5": (230.0, 220.0, 240.0)}}
    unseen = {"A": {"5-8": (400.0, 400.0, 400.0)}, "B (3 seeds)": {"5-8": (380.0, 350.0, 420.0)}}
    path = plot_turn_rate({"test_a": seen, "test_b": unseen}, tmp_path / "rate.png", colors, 5.0)
    assert imread(path).shape[0] > 0
    assert spans and spans[-1][0] == 5.0 and spans[-1][1] > 6.5  # up to the right end
    spans.clear()
    plot_turn_rate({"test_a": seen}, tmp_path / "seen.png", colors, 5.0)
    assert not spans  # the axis ends before 5 deg/s: nothing to shade
    path = plot_condition(
        {"test_c_sigma125": 125.0, "test_a": 250.0},
        {"Overall": {"A": {"test_a": (200.0, 200.0, 200.0), "test_c_sigma125": (150.0, 150.0,
                                                                                150.0)}}},
        "Measurement noise (m)", tmp_path / "noise.png", colors,
    )
    assert imread(path).shape[0] > 0


def test_condition_figure_zooms_in_below_a_diverging_filter(tmp_path, monkeypatch):
    """A filter that diverges in one panel gets that panel a zoomed row without it; a panel
    where every filter stays near the others gets no zoom."""
    figures = []
    original = evaluation_figures.save
    monkeypatch.setattr(evaluation_figures, "save",
                        lambda figure, path: figures.append(figure) or original(figure, path))
    colors = method_colors(["A", "B", "C (3 seeds)"])
    values = {"test_a": 2.0, "test_d": 4.0}
    steady = {"A": {"test_a": (90.0, 90.0, 90.0), "test_d": (120.0, 120.0, 120.0)},
              "B": {"test_a": (230.0, 230.0, 230.0), "test_d": (330.0, 330.0, 330.0)}}
    diverging = {**steady, "C (3 seeds)": {"test_a": (160.0, 159.0, 161.0),
                                           "test_d": (2e30, 6e6, 6e30)}}
    path = plot_condition(values, {"Overall": diverging, "Turns": steady}, "T (s)",
                          tmp_path / "t.png", colors)
    assert imread(path).shape[0] > 0
    shown = {ax.get_title(loc="left"): ax.get_ylim()[1] for ax in figures[-1].axes
             if ax.get_visible()}
    # B's largest value (330 m) is under ten times A's (120 m): it stays in the zoom.
    assert list(shown) == ["Overall", "Turns", "Overall, zoom: 0 to 363 m"]  # by rows
    assert shown["Overall"] > 1e30
    assert shown["Overall, zoom: 0 to 363 m"] == pytest.approx(1.1 * 330.0)
    assert shown["Turns"] < 400.0
    plot_condition(values, {"Overall": steady}, "T (s)", tmp_path / "steady.png", colors)
    assert [ax.get_title(loc="left") for ax in figures[-1].axes] == ["Overall"]  # no zoom
