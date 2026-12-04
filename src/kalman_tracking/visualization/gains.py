"""Figures of the gain analysis (PLAN.md, Faz 4, "Analiz"): the learned gain over a track, the
attention of the transformer gains, and the gain with the turn moved.

Every method or group keeps the colour that `method_colors` gives it in the order of the
config; ordered values (the age of a step, the start of a turn) use one hue, light to dark.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from matplotlib import rc_context
from matplotlib.axes import Axes
from matplotlib.colors import LinearSegmentedColormap, to_hex
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from kalman_tracking.datasets import POST_TURN, STRAIGHT, TURN
from kalman_tracking.evaluation import AFTER_TURN, BEFORE_TURN, IN_TURN
from kalman_tracking.types import FloatArray
from kalman_tracking.visualization.datasets import PHASE_COLORS
from kalman_tracking.visualization.style import (
    INK,
    INK_SECONDARY,
    SHADE,
    STYLE,
    SURFACE,
    save,
    tidy,
)

_DASHED = (0, (3, 2))
WINDOW_COLORS = {
    BEFORE_TURN: PHASE_COLORS[STRAIGHT],
    IN_TURN: PHASE_COLORS[TURN],
    AFTER_TURN: PHASE_COLORS[POST_TURN],
}
WINDOW_LABELS = {
    BEFORE_TURN: "before the turn",
    IN_TURN: "in the turn",
    AFTER_TURN: "after the turn",
}
RAMP = LinearSegmentedColormap.from_list("ramp", [SURFACE, "#257de0", "#0b3a75"])


@dataclass(frozen=True)
class Line:
    """A curve to draw: its values and, to shade around it, a range (e.g. over seeds)."""

    values: FloatArray
    low: FloatArray | None = None
    high: FloatArray | None = None


def ramp_colors(n: int) -> list[str]:
    """n colours of one hue from light to dark, for ordered values such as start times."""
    return [to_hex(RAMP(x)) for x in np.linspace(0.35, 1.0, n)]


def _limits_after(values: Sequence[FloatArray], scored: FloatArray) -> tuple[float, float]:
    """y limits that hold the values at the scored steps, with a margin."""
    kept = np.concatenate([np.asarray(value, dtype=float)[scored] for value in values])
    kept = kept[np.isfinite(kept)]
    low, high = float(kept.min()), float(kept.max())
    margin = 0.08 * (high - low) if high > low else 0.05 * max(abs(high), 1e-3)
    return low - margin, high + margin


def _label_turn(ax: Axes, start_s: float, burn_in_s: float | None = None) -> None:
    """Name the shaded turn and the dotted burn-in at the foot of a panel."""
    bottom = ax.get_ylim()[0]
    ax.text(start_s + 2.0, bottom, "turn", color=INK_SECONDARY, va="bottom", fontsize=7.5)
    if burn_in_s is not None:
        ax.text(burn_in_s - 2.0, bottom, "burn-in", color=INK_SECONDARY, va="bottom",
                ha="right", fontsize=7.5)


def plot_gain_parts(
    times: FloatArray,
    panels: Mapping[str, Mapping[str, Line]],
    base: Mapping[str, FloatArray],
    turn: tuple[float, float],
    path: str | Path,
    colors: Mapping[str, str],
    dashed: Sequence[str] = (),
    burn_in_s: float | None = None,
    title: str = "",
) -> Path:
    """Parts of the gain over the time of a track: one panel per part, two panels a row.

    Args:
        times: the step times (s).
        panels: by panel title, the line of every method or group.
        base: by panel title, the part of K0 at every step, drawn dashed in ink.
        turn: the start and the end of the turn (s), shaded.
        dashed: methods or groups drawn dashed, e.g. models trained on other data.
        burn_in_s: drawn dotted: steps up to it enter no window. The y axis holds the steps
            after it; the first steps, where the gain falls from its start, may run off it.
    """
    rows = (len(panels) + 1) // 2
    with rc_context(STYLE):
        figure = Figure(figsize=(7.6, 1.0 + 2.3 * rows), layout="constrained")
        axes = np.atleast_1d(figure.subplots(rows, 2, sharex=True)).ravel()
        for ax, (panel, lines) in zip(axes, panels.items(), strict=False):
            ax.axvspan(turn[0], turn[1], color=SHADE, linewidth=0)
            if burn_in_s is not None:
                ax.axvline(burn_in_s, color=INK_SECONDARY, linewidth=0.8, linestyle=":")
            for name, line in lines.items():
                if line.low is not None and line.high is not None:
                    ax.fill_between(times, line.low, line.high, color=colors[name], alpha=0.2,
                                    linewidth=0)
                ax.plot(times, line.values, color=colors[name], linewidth=1.5,
                        linestyle=_DASHED if name in dashed else "-", label=name)
            if panel in base:
                ax.plot(times, base[panel], color=INK, linewidth=0.9, linestyle=_DASHED,
                        label="K0")
            if burn_in_s is not None:
                drawn = [line.values for line in lines.values()]
                drawn += [band for line in lines.values() for band in (line.low, line.high)
                          if band is not None]
                drawn += [base[panel]] if panel in base else []
                ax.set_ylim(*_limits_after(drawn, times > burn_in_s))
            ax.set_title(panel, loc="left")
            tidy(ax)
            _label_turn(ax, turn[0], burn_in_s)
        for ax in axes[len(panels):]:
            ax.set_visible(False)
        for ax in axes[max(0, len(panels) - 2) : len(panels)]:
            ax.set_xlabel("Time (s)")
            ax.xaxis.set_tick_params(labelbottom=True)
        axes[0].set_xlim(0.0, float(times[-1]))
        handles, labels = axes[0].get_legend_handles_labels()
        figure.legend(handles, labels, loc="outside lower center", ncols=min(4, len(labels)))
        if title:
            figure.suptitle(title, x=0.01, ha="left", fontsize=9.0, color=INK)
        return save(figure, path)


def plot_attention(
    times: FloatArray,
    maps: Mapping[str, FloatArray],
    by_window: Mapping[str, Mapping[str, FloatArray]],
    turn: tuple[float, float],
    path: str | Path,
    burn_in_s: float = 0.0,
    title: str = "",
) -> Path:
    """Where the transformer gains look, one column per method: the weight with which the
    newest step reads the step of every age, at every step of the track (top), and its mean
    in the windows before, in and after the turn (bottom).

    Args:
        maps: by method, the weights (n_steps, window), age 0 first; NaN where the window
            does not reach back that far.
        by_window: by method and window, the mean weights over the window's steps (window,).
        turn: the start and the end of the turn (s), dotted in the top row.
        burn_in_s: the colour scale ends at the largest weight after it; the first steps,
            whose window holds the step itself alone, would take the whole scale.
    """
    names = list(maps)
    dt_s = float(times[1] - times[0]) if len(times) > 1 else 1.0
    scored = times > burn_in_s
    top = max(float(np.nanmax(weights[scored])) for weights in maps.values())
    with rc_context(STYLE):
        figure = Figure(figsize=(1.2 + 3.2 * len(names), 5.6), layout="constrained")
        axes = figure.subplots(2, len(names), squeeze=False)
        image = None
        for column, name in enumerate(names):
            weights = maps[name]
            window = weights.shape[1]
            ax = axes[0, column]
            image = ax.imshow(
                weights.T,
                origin="lower",
                aspect="auto",
                cmap=RAMP,
                vmin=0.0,
                vmax=top,
                interpolation="nearest",
                extent=(times[0] - dt_s / 2, times[-1] + dt_s / 2, -0.5, window - 0.5),
            )
            for edge in turn:
                ax.axvline(edge, color=INK, linewidth=0.8, linestyle=":")
            ax.text(turn[0] + 2.0, window - 0.7, "turn", color=INK, va="top", fontsize=7.5)
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
            ax.set_title(name, loc="left")
            ax.set_xlabel("Time (s)")
            ax = axes[1, column]
            for window_name, values in by_window[name].items():
                ax.plot(np.arange(len(values)), values, color=WINDOW_COLORS[window_name],
                        linewidth=1.5, marker="o", markersize=3.5,
                        label=WINDOW_LABELS[window_name])
            ax.set_ylim(0.0, None)
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))
            ax.set_xlabel("Age of the step read (steps)")
            tidy(ax)
        axes[0, 0].set_ylabel("Age of the step read (steps)")
        axes[1, 0].set_ylabel("Mean weight")
        assert image is not None
        figure.colorbar(image, ax=list(axes[0]), label="Weight", shrink=0.9, extend="max")
        handles, labels = axes[1, 0].get_legend_handles_labels()
        figure.legend(handles, labels, loc="outside lower center", ncols=3)
        if title:
            figure.suptitle(title, x=0.01, ha="left", fontsize=9.0, color=INK)
        return save(figure, path)


def plot_gain_by_turn_start(
    curves: Mapping[str, Mapping[str, Mapping[float, tuple[FloatArray, FloatArray]]]],
    turn_s: float,
    path: str | Path,
    base: Mapping[str, float] | None = None,
    title: str = "",
) -> Path:
    """Parts of the gain with the turn moved: one row per part, one column per method or
    group, one line per start of the turn, against the time from the start of the turn; the
    turn shaded. The panels of a row share their y axis.

    Args:
        curves: by part (the label of its row), by method or group, by the start of the turn
            (s): the time from the start of the turn (s) and the values.
        turn_s: how long the turn lasts (s).
        base: by part, the part of K0, drawn dashed in ink.
    """
    columns = list(next(iter(curves.values())))
    starts = sorted({start for row in curves.values() for lines in row.values() for start in lines})
    colors = dict(zip(starts, ramp_colors(len(starts)), strict=True))
    with rc_context(STYLE):
        figure = Figure(figsize=(max(7.0, 1.0 + 3.3 * len(columns)), 1.0 + 2.4 * len(curves)),
                        layout="constrained")
        axes = figure.subplots(len(curves), len(columns), sharex=True, sharey="row",
                               squeeze=False)
        for row, (part, by_name) in enumerate(curves.items()):
            for column, name in enumerate(columns):
                ax = axes[row, column]
                ax.axvspan(0.0, turn_s, color=SHADE, linewidth=0)
                for start_s, (offsets_s, values) in sorted(by_name[name].items()):
                    ax.plot(offsets_s, values, color=colors[start_s], linewidth=1.4,
                            label=f"turn at {start_s:g} s")
                if base is not None and part in base:
                    ax.axhline(base[part], color=INK, linewidth=0.9, linestyle=_DASHED,
                               label="K0")
                tidy(ax)
                if row == 0:
                    ax.set_title(name, loc="left")
                if row == len(curves) - 1:
                    ax.set_xlabel("Time from the start of the turn (s)")
            axes[row, 0].set_ylabel(part)
            for ax in axes[row]:
                _label_turn(ax, 0.0)
        handles, labels = axes[0, 0].get_legend_handles_labels()
        figure.legend(handles, labels, loc="outside lower center", ncols=min(4, len(labels)))
        if title:
            figure.suptitle(title, x=0.01, ha="left", fontsize=9.0, color=INK)
        return save(figure, path)
