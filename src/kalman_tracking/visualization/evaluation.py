"""Figures of the evaluation: error curves of the methods and the q search of the Kalman filter.

Every method keeps one colour in all figures: the colours follow the order of the methods
in the experiment config (see `method_colors`).
"""

from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
from matplotlib import rc_context
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, LogLocator, NullLocator

from kalman_tracking.datasets import PHASE_NAMES
from kalman_tracking.experiments.evaluate import (
    FIXED_SCENARIO,
    RANDOM,
    TURN_END,
    TURN_START,
    SetResult,
)
from kalman_tracking.visualization.datasets import PHASE_COLORS
from kalman_tracking.visualization.style import (
    CATEGORICAL,
    INK,
    INK_SECONDARY,
    SHADE,
    STYLE,
    save,
    tidy,
)

_DASHED = (0, (3, 2))
_BAND_ALPHA = 0.18
# A curve of a condition figure is left out of the zoom when its largest value is this many
# times the smallest curve's: far enough that the filters which do not diverge all stay in.
_CONDITION_SPREAD = 10.0
Bands = Mapping[str, Mapping[str, tuple[np.ndarray, np.ndarray]]]


def method_colors(methods: Sequence[str]) -> dict[str, str]:
    """A fixed colour per method, in the order the methods are listed."""
    if len(methods) > len(CATEGORICAL):
        raise ValueError(f"at most {len(CATEGORICAL)} methods per figure, got {len(methods)}")
    return dict(zip(methods, CATEGORICAL, strict=False))


def zoom_limit(maxima: Sequence[float], spread: float = 2.5, margin: float = 1.1) -> float | None:
    """Upper limit of a zoomed view that leaves out curves far above the others.

    Curves whose maximum exceeds `spread` times the smallest maximum are left out of the
    zoom; returns None when no curve is left out, so that no zoom is needed.
    """
    maxima = [value for value in maxima if np.isfinite(value)]
    if not maxima:
        return None
    kept = [value for value in maxima if value <= spread * min(maxima)]
    if len(kept) == len(maxima):
        return None
    return margin * max(kept)


def _legend_below(figure: Figure, ax: Axes) -> None:
    """One legend under all panels, with the methods drawn in `ax`.

    A legend attached to one panel would make the layout widen that panel's column.
    """
    handles, labels = ax.get_legend_handles_labels()
    figure.legend(handles, labels, loc="outside lower center", ncols=3)


def plot_step_rmse(
    result: SetResult, path: str | Path, colors: Mapping[str, str], bands: Bands | None = None
) -> Path:
    """Step RMSE of every method on the fixed scenario, with the turn and the threshold.

    When one method's error is far above the others, a second panel zooms in on the rest.
    `bands` shades, by method, the band under the key "step" (e.g. the seeds of a group).
    """
    bands = bands or {}
    if result.kind != FIXED_SCENARIO or result.times is None:
        raise ValueError(f"set '{result.name}' is not a fixed scenario")
    details = result.details
    times = result.times
    scored = times > details["burn_in_s"]
    zoom = zoom_limit([float(np.max(curve[scored])) for curve in result.step_rmse.values()])
    threshold = details["recovery_threshold_m"]
    with rc_context(STYLE):
        rows = 1 if zoom is None else 2
        figure = Figure(figsize=(7.2, 2.0 + 2.2 * rows), layout="constrained")
        axes = np.atleast_1d(figure.subplots(rows, 1, sharex=True))
        for row, ax in enumerate(axes):
            ax.axvspan(details["turn_start_s"], details["turn_end_s"], color=SHADE, linewidth=0)
            ax.axvline(details["burn_in_s"], color=INK_SECONDARY, linewidth=0.8, linestyle=":")
            for name, curve in result.step_rmse.items():
                if "step" in bands.get(name, {}):
                    low, high = bands[name]["step"]
                    ax.fill_between(times, low, high, color=colors[name], alpha=_BAND_ALPHA,
                                    linewidth=0)
                ax.plot(times, curve, color=colors[name], linewidth=1.5, label=name)
            ax.axhline(threshold, color=INK, linewidth=0.9, linestyle=_DASHED)
            top = ax.get_ylim()[1] if row == 0 else zoom
            ax.set_ylim(0.0, top)
            ax.text(details["turn_start_s"] + 2.0, top * 0.97, "turn", color=INK_SECONDARY,
                    va="top")
            ax.text(details["burn_in_s"] - 2.0, top * 0.97, "burn-in", color=INK_SECONDARY,
                    va="top", ha="right")
            ax.text(times[-1], threshold, " recovery\n threshold", color=INK, va="center",
                    ha="left", fontsize=7.5)
            ax.set_ylabel("RMSE across runs (m)")
            tidy(ax)
        axes[0].set_xlim(0.0, times[-1])
        axes[0].set_title(f"{result.name}: error at every step, {result.n_tracks} runs",
                          loc="left")
        if zoom is not None:
            axes[1].set_title(f"Zoom: 0 to {zoom:.0f} m", loc="left")
        axes[-1].set_xlabel("Time (s)")
        _legend_below(figure, axes[-1])
        return save(figure, path)


def plot_aligned_curves(
    result: SetResult, path: str | Path, colors: Mapping[str, str], bands: Bands | None = None
) -> Path:
    """RMSE around the first and the last step of the turns of a random set.

    When one method's error is far above the others, a second row zooms in on the rest.
    `bands` shades, by method and anchor, a band (e.g. the seeds of a group).
    """
    bands = bands or {}
    if result.kind != RANDOM:
        raise ValueError(f"set '{result.name}' is not a random set")
    panels = (
        (TURN_START, "Aligned to the first step of each turn"),
        (TURN_END, "Aligned to the last step of each complete turn"),
    )
    zoom = zoom_limit(
        [float(np.nanmax(curves[anchor].rmse)) for curves in result.aligned.values()
         for anchor, _ in panels]
    )
    with rc_context(STYLE):
        rows = 1 if zoom is None else 2
        figure = Figure(figsize=(9.0, 1.4 + 2.4 * rows), layout="constrained")
        axes = np.atleast_2d(figure.subplots(rows, 2, sharex=True, sharey="row"))
        for row in range(rows):
            for column, (anchor, title) in enumerate(panels):
                ax = axes[row, column]
                ax.axvline(0.0, color=INK_SECONDARY, linewidth=0.8, linestyle=":")
                for name, curves in result.aligned.items():
                    curve = curves[anchor]
                    if anchor in bands.get(name, {}):
                        low, high = bands[name][anchor]
                        ax.fill_between(curve.offsets * result.dt_s, low, high,
                                        color=colors[name], alpha=_BAND_ALPHA, linewidth=0)
                    ax.plot(curve.offsets * result.dt_s, curve.rmse, color=colors[name],
                            linewidth=1.5, label=name)
                if row == 0:
                    ax.set_title(title, loc="left")
                tidy(ax)
            axes[row, 0].set_ylabel("RMSE across turns (m)")
            axes[row, 0].set_ylim(0.0, None if row == 0 else zoom)
        if zoom is not None:
            axes[1, 0].set_title(f"Zoom: 0 to {zoom:.0f} m", loc="left")
        for ax in axes[-1]:
            ax.set_xlabel("Time from the anchor step (s)")
        _legend_below(figure, axes[-1, 0])
        figure.suptitle(f"{result.name}: error around the turns", x=0.01, ha="left",
                        fontsize=9.0, color=INK)
        return save(figure, path)


Spreads = Mapping[str, Mapping[str, tuple[float, float, float]]]


def plot_turn_rate(
    by_set: Mapping[str, Spreads],
    path: str | Path,
    colors: Mapping[str, str],
    unseen_from_dps: float | None = None,
) -> Path:
    """Turn RMSE against the turn rate, the sets side by side on one axis (RQ2).

    Args:
        by_set: by set, by method or group, by bin label "low-high" (deg/s): the RMSE as
            (mean, smallest, largest); a single method has the same three values.
        unseen_from_dps: shades the rates from here on, e.g. those not seen in training.
    """
    with rc_context(STYLE):
        figure = Figure(figsize=(7.2, 4.0), layout="constrained")
        ax = figure.subplots()
        labelled: set[str] = set()
        for number, spreads in enumerate(by_set.values()):
            for name, bins in spreads.items():
                centres = [sum(float(edge) for edge in label.split("-")) / 2 for label in bins]
                mean, low, high = (np.array(values) for values in zip(*bins.values(), strict=True))
                if np.any(high > low):
                    ax.fill_between(centres, low, high, color=colors[name], alpha=_BAND_ALPHA,
                                    linewidth=0)
                ax.plot(centres, mean, color=colors[name], linewidth=1.5, marker="o",
                        markersize=3.5, linestyle="-" if number == 0 else _DASHED,
                        label=None if name in labelled else name)
                labelled.add(name)
        ax.set_ylim(0.0, None)
        left, right = ax.get_xlim()
        if unseen_from_dps is not None and right > unseen_from_dps:
            ax.axvspan(unseen_from_dps, right, color=SHADE, linewidth=0, zorder=0)
            ax.text(unseen_from_dps, ax.get_ylim()[1], " not in training", color=INK_SECONDARY,
                    va="top", fontsize=7.5)
            ax.set_xlim(left, right)
        ax.set_xlabel("Turn rate (deg/s); " + ", then ".join(
            f"{name} ({'solid' if number == 0 else 'dashed'})"
            for number, name in enumerate(by_set)))
        ax.set_ylabel("RMSE of the turn steps (m)")
        ax.set_title("Error in the turns by turn rate", loc="left")
        tidy(ax)
        _legend_below(figure, ax)
        return save(figure, path)


def plot_condition(
    values: Mapping[str, float],
    panels: Mapping[str, Spreads],
    label: str,
    path: str | Path,
    colors: Mapping[str, str],
) -> Path:
    """RMSE against a condition of the sets, e.g. the measurement noise (RQ2).

    When a method's error in a panel is far above the others (e.g. a filter that diverges),
    a second row zooms in on the rest of that panel.

    Args:
        values: by set, the value of the condition (the x axis).
        panels: by panel title, by method or group, by set: the RMSE as (mean, smallest,
            largest).
        label: the axis label of the condition.
    """
    sets = sorted(values, key=lambda name: values[name])
    x = [values[name] for name in sets]
    curves = {
        title: {name: tuple(np.array(v) for v in zip(*(by_set[s] for s in sets), strict=True))
                for name, by_set in spreads.items()}
        for title, spreads in panels.items()
    }
    zooms = [zoom_limit([float(np.max(high)) for _, _, high in by_name.values()],
                        spread=_CONDITION_SPREAD) for by_name in curves.values()]
    rows = 1 if all(zoom is None for zoom in zooms) else 2
    with rc_context(STYLE):
        figure = Figure(figsize=(3.7 * len(panels), 3.6 if rows == 1 else 6.0),
                        layout="constrained")
        axes = figure.subplots(rows, len(panels), squeeze=False)
        for column, (title, by_name) in enumerate(curves.items()):
            for row in range(rows):
                ax = axes[row, column]
                if row == 1 and zooms[column] is None:
                    ax.set_visible(False)
                    continue
                for name, (mean, low, high) in by_name.items():
                    if np.any(high > low):
                        ax.fill_between(x, low, high, color=colors[name], alpha=_BAND_ALPHA,
                                        linewidth=0)
                    ax.plot(x, mean, color=colors[name], linewidth=1.5, marker="o",
                            markersize=3.5, label=name)
                ax.set_xticks(x, [f"{value:g}\n{name}"
                                  for value, name in zip(x, sets, strict=True)])
                ax.set_ylim(0.0, None if row == 0 else zooms[column])
                ax.set_title(title if row == 0 else f"{title}, zoom: 0 to {zooms[column]:.0f} m",
                             loc="left")
                ax.set_xlabel(label)
                ax.set_ylabel("RMSE (m)")
                tidy(ax)
        _legend_below(figure, axes[0, 0])
        return save(figure, path)


def _tracks_label(tracks: float) -> str:
    return f"{tracks / 1000:g}k" if tracks >= 1000 else f"{tracks:g}"


def plot_data_need(
    panels: Mapping[str, Mapping[str, Mapping[int, tuple[float, float, float]]]],
    path: str | Path,
    colors: Mapping[str, str],
    references: Mapping[str, Mapping[str, float]] | None = None,
    ylabel: str = "RMSE (m)",
) -> Path:
    """A score of the learned filters against the number of training tracks (RQ3).

    Args:
        panels: by panel title, by method, by number of tracks: the score over the seeds as
            (mean, smallest, largest); two panels per row.
        references: by panel title, by method: a score drawn as a dashed horizontal line,
            e.g. the RMSE of the IMM.
    """
    references = references or {}
    columns = min(2, len(panels))
    rows = -(-len(panels) // columns)
    with rc_context(STYLE):
        figure = Figure(figsize=(3.7 * columns, 0.8 + 2.8 * rows), layout="constrained")
        axes = np.atleast_1d(figure.subplots(rows, columns, sharex=True)).ravel()
        for ax, (title, by_method) in zip(axes, panels.items(), strict=False):
            ax.set_xscale("log")
            for name, by_size in by_method.items():
                x = sorted(by_size)
                mean, low, high = (np.array(v) for v in zip(*(by_size[n] for n in x),
                                                            strict=True))
                if np.any(high > low):
                    ax.fill_between(x, low, high, color=colors[name], alpha=_BAND_ALPHA,
                                    linewidth=0)
                ax.plot(x, mean, color=colors[name], linewidth=1.5, marker="o", markersize=4.0,
                        label=name)
            for name, value in references.get(title, {}).items():
                ax.axhline(value, color=colors[name], linewidth=1.2, linestyle=_DASHED,
                           label=name)
            sizes = sorted({n for by_size in by_method.values() for n in by_size})
            ax.set_xticks(sizes, [_tracks_label(n) for n in sizes])
            ax.xaxis.set_minor_locator(NullLocator())
            ax.set_ylim(min(0.0, ax.get_ylim()[0]), None)
            ax.set_title(title, loc="left")
            ax.set_ylabel(ylabel)
            tidy(ax)
        for ax in axes[len(panels):]:
            ax.set_visible(False)
        for ax in axes[max(0, len(panels) - columns):len(panels)]:
            ax.set_xlabel("Training tracks (log scale)")
        _legend_below(figure, axes[0])
        return save(figure, path)


def plot_turn_sweep(
    start_times_s: Sequence[float],
    panels: Mapping[str, Mapping[str, Sequence[float]]],
    path: str | Path,
    colors: Mapping[str, str],
    dashed: Sequence[str] = (),
    band: tuple[float, float, str] | None = None,
    marker: tuple[float, str] | None = None,
) -> Path:
    """Scores of every method against the start of the turn, one panel per score.

    Args:
        start_times_s: when the turn starts, in seconds after the start of the track.
        panels: by panel title, the values of every method at the start times.
        dashed: methods drawn dashed, e.g. models trained on other data.
        band: a span of start times to shade, with its label.
        marker: a start time to mark with a dotted line, with its label (e.g. that of Test-E).
    """
    with rc_context(STYLE):
        figure = Figure(figsize=(3.7 * len(panels), 3.6), layout="constrained")
        axes = np.atleast_1d(figure.subplots(1, len(panels), sharex=True))
        for ax, (title, values) in zip(axes, panels.items(), strict=True):
            if band is not None:
                ax.axvspan(band[0], band[1], color=SHADE, linewidth=0)
            if marker is not None:
                ax.axvline(marker[0], color=INK_SECONDARY, linewidth=0.8, linestyle=":")
            for name, points in values.items():
                ax.plot(start_times_s, points, color=colors[name], linewidth=1.5,
                        linestyle=_DASHED if name in dashed else "-", marker="o",
                        markersize=4.0, label=name)
            ax.set_ylim(0.0, None)
            top = ax.get_ylim()[1]
            if band is not None:
                ax.text((band[0] + band[1]) / 2.0, top * 0.97, band[2], ha="center", va="top",
                        fontsize=7.0, color=INK_SECONDARY)
            if marker is not None:
                ax.text(marker[0] + 2.0, top * 0.03, marker[1], ha="left", va="bottom",
                        fontsize=7.0, color=INK_SECONDARY)
            ax.set_xticks(list(start_times_s))
            ax.set_title(title, loc="left")
            ax.set_xlabel("Start of the turn (s after the start of the track)")
            tidy(ax)
        _legend_below(figure, axes[0])
        return save(figure, path)


def plot_q_search(
    values: Sequence[float],
    rmse: Mapping[str, Sequence[float]],
    best: float,
    path: str | Path,
    marked: Mapping[str, float] | None = None,
) -> Path:
    """Validation RMSE of the Kalman filter against its process noise (acceleration std).

    Args:
        values: the acceleration std values searched.
        rmse: RMSE per phase ("overall", "straight", "turn", "post_turn") at each value.
        best: the value with the lowest overall RMSE.
        marked: other values to mark, by label (e.g. the low and the high q of the proposal).
    """
    line_colors = {"overall": INK}
    line_colors.update({name: PHASE_COLORS[code] for code, name in PHASE_NAMES.items()})
    labels = {"overall": "overall", "straight": "straight", "turn": "in turn",
              "post_turn": "after turn (30 s)"}
    values = np.asarray(values, dtype=float)
    with rc_context(STYLE):
        figure = Figure(figsize=(6.4, 3.8), layout="constrained")
        ax = figure.add_subplot()
        for phase, color in line_colors.items():
            if phase in rmse:
                width = 2.0 if phase == "overall" else 1.5
                ax.plot(values, rmse[phase], color=color, linewidth=width, label=labels[phase])
        for label, value in (marked or {}).items():
            ax.axvline(value, color=INK_SECONDARY, linewidth=0.8, linestyle=":")
            ax.text(value, 1.0, f" {label}", transform=ax.get_xaxis_transform(),
                    color=INK_SECONDARY, va="top", fontsize=7.5)
        best_rmse = float(np.interp(np.log(best), np.log(values), rmse["overall"]))
        ax.plot([best], [best_rmse], marker="o", markersize=5.0, color=INK, linestyle="")
        ax.annotate(f"best {best:g} m/s²: {best_rmse:.0f} m", (best, best_rmse),
                    xytext=(6, -12), textcoords="offset points", color=INK, fontsize=7.5)
        # Both axes are logarithmic: low q values give errors ten times larger than the
        # best one, and a linear axis would flatten the region around the optimum.
        ax.set_xscale("log")
        ax.set_yscale("log")
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_major_locator(LogLocator(base=10.0, subs=(1.0, 2.0, 5.0)))
            axis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
            axis.set_minor_locator(NullLocator())
        ax.set_xlabel("Acceleration std of the CV model, σa (m/s²)")
        ax.set_ylabel("Validation position RMSE (m), log scale")
        ax.set_title("Kalman filter: one q for straight flight and turns", loc="left")
        ax.legend(loc="upper right")
        tidy(ax, grid_axis="both")
        return save(figure, path)

