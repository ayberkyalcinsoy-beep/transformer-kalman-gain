"""Figures of the error analysis: the worst tracks of a method, each as its route and its
error over time (docs/analiz_plani.md, "Hata analizi")."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from matplotlib import rc_context
from matplotlib.figure import Figure

from kalman_tracking.types import FloatArray
from kalman_tracking.visualization.style import INK, INK_SECONDARY, SHADE, STYLE, save, tidy

KM = 1000.0


@dataclass(frozen=True)
class TrackPanel:
    """One track of the figure.

    Attributes:
        title: what the panel says about the track, e.g. its RMSE and tags.
        truth: true positions, shape (n_steps, 2), in m.
        estimate: positions estimated by the method analysed, shape (n_steps, 2), in m.
        errors: by method, the position error at every step, in m.
        turns: the start and end time of every turn of the track, in s.
    """

    title: str
    truth: FloatArray
    estimate: FloatArray
    errors: Mapping[str, FloatArray]
    turns: Sequence[tuple[float, float]]


def plot_worst_tracks(
    panels: Sequence[TrackPanel],
    times: FloatArray,
    burn_in_s: float,
    method: str,
    colors: Mapping[str, str],
    path: str | Path,
    title: str,
) -> Path:
    """Two tracks per row, each as its route (the truth and the estimate of `method`) and
    the error of every method over time, `method` drawn thicker; turns are shaded."""
    columns = 4
    rows = -(-len(panels) // 2)
    with rc_context(STYLE):
        figure = Figure(figsize=(11.0, 0.9 + 2.3 * rows), layout="constrained")
        axes = np.atleast_2d(figure.subplots(rows, columns,
                                             width_ratios=[1.0, 1.6, 1.0, 1.6]))
        for number, panel in enumerate(panels):
            route, error = axes[number // 2, 2 * (number % 2):2 * (number % 2) + 2]
            route.plot(panel.truth[:, 0] / KM, panel.truth[:, 1] / KM, color=INK,
                       linewidth=1.2, label="truth")
            route.plot(panel.estimate[:, 0] / KM, panel.estimate[:, 1] / KM,
                       color=colors[method], linewidth=1.0, label=method)
            route.plot(panel.truth[0, 0] / KM, panel.truth[0, 1] / KM, marker="o",
                       markersize=3.5, color=INK, linestyle="")
            route.set_aspect("equal", adjustable="datalim")
            route.set_title(panel.title, loc="left", fontsize=7.5)
            route.tick_params(labelsize=7.0)
            tidy(route, grid_axis="both")
            for start, end in panel.turns:
                error.axvspan(start, min(end, float(times[-1])), color=SHADE, linewidth=0)
            error.axvline(burn_in_s, color=INK_SECONDARY, linewidth=0.8, linestyle=":")
            for name, values in panel.errors.items():
                error.plot(times, values, color=colors[name],
                           linewidth=1.6 if name == method else 0.8,
                           zorder=3 if name == method else 2, label=name)
            error.set_xlim(0.0, float(times[-1]))
            error.set_ylim(0.0, None)
            error.tick_params(labelsize=7.0)
            tidy(error)
            route.set_ylabel("y (km)", fontsize=7.5)
            if number + 2 >= len(panels):  # no panel below
                route.set_xlabel("x (km)")
                error.set_xlabel("Time (s)")
        for ax in axes.ravel()[2 * len(panels):]:
            ax.set_visible(False)
        axes[0, 1].set_ylabel("Position error (m)")
        handles, labels = axes[0, 0].get_legend_handles_labels()
        more, names = axes[0, 1].get_legend_handles_labels()
        handles, labels = handles[:1] + more, labels[:1] + names  # the truth, then the methods
        figure.legend(handles, labels, loc="outside lower center", ncols=len(labels))
        figure.suptitle(title + "; the start of the route as a dot, turns shaded, the burn-in "
                        "dotted", x=0.01, ha="left", fontsize=9.0, color=INK)
        return save(figure, path)
