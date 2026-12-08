"""The RQ3 answer, its summary and its figure, on hand-made rows."""

from types import SimpleNamespace

import matplotlib.axes

from kalman_tracking.evaluation import Interval
from kalman_tracking.experiments.data_need import (
    DataNeedPlan,
    data_need_markdown,
    fewest_tracks,
    memorization_panel,
    rmse_panels,
)
from kalman_tracking.visualization.evaluation import plot_data_need


def _row(method, tracks, set_name, verdict):
    spread = (100.0, 99.0, 101.0)
    return {"method": method, "tracks": tracks, "set": set_name,
            "rmse_m": {"overall": spread, "turn": spread}, "memorization_m": (1.0, 0.5, 1.5),
            "best_epoch": (10.0, 9.0, 11.0), "training_minutes": (60.0, 50.0, 70.0),
            "verdict": {"overall": verdict, "turn": "indistinguishable"}}


ROWS = [
    _row("T", 1000, "test_a", "worse"),
    _row("T", 3000, "test_a", "better"),
    _row("T", 10000, "test_a", "better"),
    _row("T", 1000, "validation", "better"),  # another set does not count
    _row("GRU", 1000, "test_a", "indistinguishable"),
    _row("GRU", 3000, "test_a", "worse"),
]


def test_the_answer_is_the_fewest_tracks_whose_seeds_all_win():
    assert fewest_tracks(ROWS, "test_a") == {"T": 3000, "GRU": None}
    assert fewest_tracks(ROWS, "validation") == {"T": 1000, "GRU": None}
    assert fewest_tracks(ROWS, "test_a", phase="turn") == {"T": None, "GRU": None}


def test_the_summary_names_the_answer():
    plan = DataNeedPlan({"T": {1000: "T 1k"}}, ("IMM",), "IMM", "test_a")
    text = data_need_markdown(ROWS, plan, fewest_tracks(ROWS, "test_a"))
    assert "| T | 3,000 | test_a | 100.0 [99.0, 101.0] |" in text
    assert "better / indistinguishable | 1.0 [0.5, 1.5] | 60 [50, 70] |" in text
    assert "- T: 3,000" in text and "- GRU: none" in text
    assert plan.verdicts({"T 1k": ["T s1", "T s2"]}) == {
        "T 1k vs IMM": [["T s1", "IMM"], ["T s2", "IMM"]]}


def test_the_figure_draws_bands_references_and_hides_a_spare_panel(tmp_path, monkeypatch):
    lines = []
    original = matplotlib.axes.Axes.axhline

    def axhline(self, y=0, *args, **kwargs):
        lines.append((kwargs.get("label"), y))
        return original(self, y, *args, **kwargs)

    monkeypatch.setattr(matplotlib.axes.Axes, "axhline", axhline)
    by_method = {"T": {500: (90.0, 85.0, 95.0), 3000: (80.0, 80.0, 80.0)},
                 "one seed": {500: (70.0, 70.0, 70.0)}}  # no band
    panels = {"a": by_method, "b": by_method, "c": by_method}
    path = plot_data_need(panels, tmp_path / "rq3.png",
                          {"T": "#000000", "one seed": "#222222", "IMM": "#111111"},
                          {"a": {"IMM": 120.0}})
    assert path.stat().st_size > 0
    assert ("IMM", 120.0) in lines


def test_the_panels_keep_every_set_apart():
    def result(name, value):
        scores = SimpleNamespace(rmse={phase: Interval(value, value, value)
                                       for phase in ("overall", "turn")})
        return SimpleNamespace(name=name, scores={"IMM": scores})

    rows = [_row("T", 1000, "test_a", "worse"), _row("T", 1000, "validation", "better")]
    rows[1]["rmse_m"] = {"overall": (90.0, 89.0, 91.0), "turn": (95.0, 94.0, 96.0)}
    panels, lines = rmse_panels(rows, [result("validation", 180.0), result("test_a", 190.0)],
                                ["IMM"])
    assert list(panels) == ["validation, overall", "validation, in the turns",
                            "test_a, overall", "test_a, in the turns"]
    assert panels["validation, in the turns"] == {"T": {1000: (95.0, 94.0, 96.0)}}
    assert panels["test_a, overall"] == {"T": {1000: (100.0, 99.0, 101.0)}}
    assert lines["test_a, in the turns"] == {"IMM": 190.0}
    assert memorization_panel(rows) == {"T": {1000: (1.0, 0.5, 1.5)}}
