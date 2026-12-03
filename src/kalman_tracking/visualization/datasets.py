"""Figures of the synthetic datasets, for the data card (docs/veri_karti.md).

The figures are drawn with matplotlib's object interface (no pyplot), so they work without
a display and do not touch global state.
"""

import math
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from matplotlib import rc_context
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator

from kalman_tracking.datasets import POST_TURN, STRAIGHT, TURN, TrackSet
from kalman_tracking.simulation.maneuvers import STANDARD_GRAVITY_MPS2

INK = "#191919"
INK_SECONDARY = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SURFACE = "#ffffff"
SERIES = ("#257de0", "#f47230", "#00b894")  # categorical colours, always in this order
PHASE_COLORS = {STRAIGHT: SERIES[0], TURN: SERIES[1], POST_TURN: SERIES[2]}

_STYLE = {
    "font.size": 8.5,
    "axes.titlesize": 9.0,
    "axes.titlecolor": INK,
    "axes.labelcolor": INK,
    "axes.edgecolor": AXIS,
    "axes.linewidth": 0.8,
    "xtick.color": INK_SECONDARY,
    "ytick.color": INK_SECONDARY,
    "xtick.major.size": 2.5,
    "ytick.major.size": 2.5,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "legend.frameon": False,
    "figure.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "savefig.dpi": 150,
}


def _tidy(ax, grid_axis: str = "y") -> None:
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(True, axis=grid_axis)
    ax.set_axisbelow(True)


def _save(figure: Figure, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path)
    return path


def lateral_acceleration_g(track_set: TrackSet) -> np.ndarray:
    """Lateral acceleration speed x |turn rate| of every turn, in units of g."""
    turns = track_set.turns
    rates = np.radians(np.abs(turns.turn_rate_dps))
    return track_set.speeds_mps[turns.track] * rates / STANDARD_GRAVITY_MPS2


def plot_distributions(
    track_set: TrackSet, path: str | Path, max_lateral_accel_g: float
) -> Path:
    """Histograms of speed, turn rate, turn duration, share of turn steps, initial heading
    and lateral acceleration."""
    turns = track_set.turns
    panels = [
        ("Speed, per track", track_set.speeds_mps, "m/s", "tracks", 30),
        ("Turn rate, per turn", np.abs(turns.turn_rate_dps), "deg/s", "turns", 40),
        (
            "Turn duration, per complete turn",
            (turns.end_s - turns.start_s)[turns.complete],
            "s",
            "turns",
            25,
        ),
        (
            "Share of steps in a turn, per track",
            np.mean(track_set.phases == TURN, axis=1),
            "fraction of the track",
            "tracks",
            np.linspace(0.0, 1.0, 41),
        ),
        (
            "Initial heading, per track",
            track_set.initial_headings_deg,
            "deg (0 = east, 90 = north)",
            "tracks",
            np.linspace(0.0, 360.0, 25),
        ),
        ("Lateral acceleration, per turn", lateral_acceleration_g(track_set), "g", "turns", 40),
    ]
    with rc_context(_STYLE):
        figure = Figure(figsize=(9.6, 5.6), layout="constrained")
        axes = figure.subplots(2, 3)
        for ax, (title, values, unit, counted, bins) in zip(axes.flat, panels, strict=True):
            ax.hist(values, bins=bins, color=SERIES[0], edgecolor=SURFACE, linewidth=0.4)
            ax.set_title(title, loc="left")
            ax.set_xlabel(unit)
            ax.set_ylabel(counted)
            _tidy(ax)
        limit_ax = axes.flat[-1]
        limit_ax.axvline(max_lateral_accel_g, color=INK, linewidth=0.9, linestyle=(0, (3, 2)))
        limit_ax.annotate(
            f"limit {max_lateral_accel_g:g} g",
            xy=(max_lateral_accel_g, 1.0),
            xycoords=("data", "axes fraction"),
            xytext=(-3, -2),
            textcoords="offset points",
            ha="right",
            va="top",
            color=INK,
        )
        figure.suptitle(
            f"Set '{track_set.name}': {track_set.n_tracks:,} tracks, {len(turns):,} turns",
            x=0.01,
            ha="left",
            color=INK,
            fontsize=10,
        )
        return _save(figure, path)


def plot_speed_vs_turn_rate(
    entries: Sequence[tuple[TrackSet, float]], path: str | Path
) -> Path:
    """Speed against turn rate of every turn, one colour per set, with the curve
    turn rate = limit / speed of each set's lateral-acceleration limit."""
    if not 1 <= len(entries) <= len(SERIES):
        raise ValueError(f"expected 1 to {len(SERIES)} sets, got {len(entries)}")
    speeds = np.concatenate([track_set.speeds_mps for track_set, _ in entries])
    grid = np.linspace(0.95 * speeds.min(), 1.03 * speeds.max(), 200)
    with rc_context(_STYLE):
        figure = Figure(figsize=(6.6, 4.4), layout="constrained")
        ax = figure.subplots()
        top = 0.0
        for color, (track_set, limit_g) in zip(SERIES, entries, strict=False):
            turns = track_set.turns
            rates = np.abs(turns.turn_rate_dps)
            top = max(top, float(rates.max(initial=0.0)))
            ax.scatter(
                track_set.speeds_mps[turns.track],
                rates,
                s=2.0,
                color=color,
                alpha=0.35,
                linewidths=0,
                rasterized=True,
                label=f"{track_set.name}: {len(turns):,} turns, limit {limit_g:g} g",
            )
            curve = np.degrees(limit_g * STANDARD_GRAVITY_MPS2 / grid)
            ax.plot(grid, curve, color=INK, linewidth=0.9, linestyle=(0, (3, 2)))
            ax.annotate(
                f"{limit_g:g} g",
                xy=(grid[-1], curve[-1]),
                xytext=(0, 3),
                textcoords="offset points",
                ha="right",
                va="bottom",
                color=INK,
            )
        ax.set_xlim(grid[0], grid[-1])
        ax.set_ylim(0.0, 1.08 * max(top, 1.0))
        ax.set_xlabel("speed (m/s)")
        ax.set_ylabel("turn rate (deg/s)")
        ax.set_title(
            "Speed and turn rate of every turn; dashed: lateral-acceleration limit", loc="left"
        )
        figure.legend(loc="outside lower center", ncols=len(entries), markerscale=4.0)
        _tidy(ax, grid_axis="both")
        return _save(figure, path)


def plot_example_tracks(
    track_set: TrackSet, path: str | Path, count: int = 20, seed: int = 0, columns: int = 5
) -> Path:
    """True paths of `count` randomly chosen tracks, coloured by phase label.

    All panels share one scale, so speeds and turn radii can be compared by eye.
    """
    count = min(count, track_set.n_tracks)
    chosen = np.sort(np.random.default_rng(seed).choice(track_set.n_tracks, count, replace=False))
    paths_km = [
        np.vstack([track_set.initial_states[track, :2], track_set.states[track, :, :2]]) / 1e3
        for track in chosen
    ]
    half_span = 0.54 * max(float(np.ptp(points, axis=0).max()) for points in paths_km) + 1.0
    rows = math.ceil(count / columns)
    window = float(track_set.metadata.get("post_turn_window_s", 30.0))
    turns_per_track = np.bincount(track_set.turns.track, minlength=track_set.n_tracks)
    with rc_context(_STYLE):
        figure = Figure(figsize=(2.0 * columns, 2.05 * rows + 0.6), layout="constrained")
        axes = figure.subplots(rows, columns, squeeze=False).ravel()
        for ax, track, points in zip(axes, chosen, paths_km, strict=False):
            colors = [PHASE_COLORS[int(label)] for label in track_set.phases[track]]
            ax.add_collection(
                LineCollection(
                    np.stack([points[:-1], points[1:]], axis=1),
                    colors=colors,
                    linewidths=1.4,
                    capstyle="round",
                )
            )
            ax.plot(*points[0], marker="o", markersize=3.0, color=INK, linestyle="")
            centre = 0.5 * (points.min(axis=0) + points.max(axis=0))
            ax.set_xlim(centre[0] - half_span, centre[0] + half_span)
            ax.set_ylim(centre[1] - half_span, centre[1] + half_span)
            ax.set_aspect("equal")
            ax.xaxis.set_major_locator(MultipleLocator(10.0))
            ax.yaxis.set_major_locator(MultipleLocator(10.0))
            ax.tick_params(labelbottom=False, labelleft=False, length=0)
            ax.grid(True)
            ax.set_title(
                f"#{track}: {track_set.speeds_mps[track]:.0f} m/s, "
                f"{turns_per_track[track]} turn{'s' if turns_per_track[track] != 1 else ''}",
                loc="left",
                fontsize=7.5,
                color=INK_SECONDARY,
            )
        for ax in axes[count:]:
            ax.set_visible(False)
        handles = [
            Line2D([], [], color=PHASE_COLORS[STRAIGHT], linewidth=2.0, label="straight"),
            Line2D([], [], color=PHASE_COLORS[TURN], linewidth=2.0, label="turn"),
            Line2D(
                [], [], color=PHASE_COLORS[POST_TURN], linewidth=2.0,
                label=f"first {window:g} s after a turn",
            ),
            Line2D([], [], color=INK, marker="o", markersize=3.0, linestyle="", label="start"),
        ]
        figure.legend(handles=handles, loc="outside lower center", ncols=len(handles))
        figure.suptitle(
            f"{count} random tracks of set '{track_set.name}' (choice seed {seed}); "
            "same scale in every panel, grid lines every 10 km",
            x=0.01,
            ha="left",
            color=INK,
            fontsize=10,
        )
        return _save(figure, path)
