"""Figures of the synthetic datasets, for the data card (docs/veri_karti.md).

The figures are drawn with matplotlib's object interface (no pyplot), so they work without
a display and do not touch global state.
"""

import math
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
from matplotlib import rc_context
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator

from kalman_tracking.datasets import POST_TURN, STRAIGHT, TURN, TrackSet
from kalman_tracking.datasets.timing import Legs, bin_edges, hazard
from kalman_tracking.simulation.maneuvers import STANDARD_GRAVITY_MPS2
from kalman_tracking.visualization.style import (
    ALL_PAIRS_LIMIT,
    CATEGORICAL,
    INK,
    INK_SECONDARY,
    STYLE,
    SURFACE,
    save,
    tidy,
)

SERIES = CATEGORICAL[:ALL_PAIRS_LIMIT]  # the data card figures use the first three colours
PHASE_COLORS = {STRAIGHT: SERIES[0], TURN: SERIES[1], POST_TURN: SERIES[2]}


def lateral_acceleration_g(track_set: TrackSet) -> np.ndarray:
    """Lateral acceleration speed x |turn rate| of every turn, in units of g."""
    turns = track_set.turns
    rates = np.radians(np.abs(turns.turn_rate_dps))
    return track_set.speeds_mps[turns.track] * rates / STANDARD_GRAVITY_MPS2


def whole_step_bins(n_steps: int, bins: int = 40) -> np.ndarray:
    """Bin edges over [0, 1] for shares k / n_steps of a track's steps, about `bins` bins.

    Every bin holds the same number of whole step counts k (the last one as many or fewer)
    and the edges fall half-way between two counts. Equal-width bins that hold three counts
    or four, by turns, would make the histogram alternate between short and tall bars.
    """
    per_bin = max(1, round(n_steps / bins))
    return (np.arange(0, n_steps + per_bin + 1, per_bin) - 0.5) / n_steps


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
            "Turn duration, per turn seen whole",
            (turns.end_s - turns.start_s)[turns.seen_whole],
            "s",
            "turns",
            25,
        ),
        (
            "Share of steps in a turn, per track",
            np.mean(track_set.phases == TURN, axis=1),
            "fraction of the track",
            "tracks",
            whole_step_bins(track_set.n_steps),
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
    with rc_context(STYLE):
        figure = Figure(figsize=(9.6, 5.6), layout="constrained")
        axes = figure.subplots(2, 3)
        for ax, (title, values, unit, counted, bins) in zip(axes.flat, panels, strict=True):
            ax.hist(values, bins=bins, color=SERIES[0], edgecolor=SURFACE, linewidth=0.4)
            ax.set_title(title, loc="left")
            ax.set_xlabel(unit)
            ax.set_ylabel(counted)
            tidy(ax)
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
        return save(figure, path)


def plot_speed_vs_turn_rate(
    entries: Sequence[tuple[TrackSet, float]], path: str | Path
) -> Path:
    """Speed against turn rate of every turn, one colour per set, with the curve
    turn rate = limit / speed of each set's lateral-acceleration limit."""
    if not 1 <= len(entries) <= len(SERIES):
        raise ValueError(f"expected 1 to {len(SERIES)} sets, got {len(entries)}")
    speeds = np.concatenate([track_set.speeds_mps for track_set, _ in entries])
    grid = np.linspace(0.95 * speeds.min(), 1.03 * speeds.max(), 200)
    with rc_context(STYLE):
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
        tidy(ax, grid_axis="both")
        return save(figure, path)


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
    with rc_context(STYLE):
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
        return save(figure, path)


TRACK_ROW_LABELS = ("straight", "turn", "start", "one_turn", "turns")


def plot_track_rows(
    rows: Sequence[tuple[str, TrackSet, Sequence[int]]],
    path: str | Path,
    labels: Mapping[str, str],
    size_in: tuple[float, float] = (6.6, 4.85),
    dpi: int = 200,
) -> Path:
    """Rows of chosen tracks on one scale, for a slide: each row is (title, set, track indices).

    Turn steps are drawn in the turn colour, every other step in the straight colour. All
    panels share one scale, with grid lines every 10 km, so tracks of different sets can be
    compared by eye. `labels` holds the words of the figure (TRACK_ROW_LABELS): `straight`,
    `turn` and `start` for the legend, `one_turn` and `turns` ("{n} turns") for the panel
    titles, which also give the speed.
    """
    missing = [key for key in TRACK_ROW_LABELS if key not in labels]
    if missing:
        raise ValueError(f"the figure needs the labels {', '.join(missing)}")
    if not rows or any(not tracks for _, _, tracks in rows):
        raise ValueError("every row needs at least one track")
    for title, track_set, tracks in rows:
        outside = [track for track in tracks if not 0 <= track < track_set.n_tracks]
        if outside:
            raise ValueError(f"row '{title}': set '{track_set.name}' has no track {outside}")
    paths_km = [
        [np.vstack([track_set.initial_states[track, :2], track_set.states[track, :, :2]]) / 1e3
         for track in tracks]
        for _, track_set, tracks in rows
    ]
    half_span = 0.54 * max(float(np.ptp(points, axis=0).max()) for row in paths_km for points in row) + 1.0
    columns = max(len(tracks) for _, _, tracks in rows)
    with rc_context({**STYLE, "savefig.dpi": dpi}):
        figure = Figure(figsize=size_in, layout="constrained")
        subfigures = np.atleast_1d(figure.subfigures(len(rows), 1))
        for subfigure, (title, track_set, tracks), row_paths in zip(subfigures, rows, paths_km, strict=True):
            subfigure.suptitle(title, x=0.01, ha="left", color=INK, fontsize=12, fontweight="bold")
            counts = np.bincount(track_set.turns.track, minlength=track_set.n_tracks)
            axes = subfigure.subplots(1, columns, squeeze=False).ravel()
            for ax, track, points in zip(axes, tracks, row_paths, strict=False):
                colors = [PHASE_COLORS[TURN] if int(label) == TURN else PHASE_COLORS[STRAIGHT]
                          for label in track_set.phases[track]]
                ax.add_collection(LineCollection(np.stack([points[:-1], points[1:]], axis=1),
                                                 colors=colors, linewidths=1.8, capstyle="round"))
                ax.plot(*points[0], marker="o", markersize=3.5, color=INK, linestyle="")
                centre = 0.5 * (points.min(axis=0) + points.max(axis=0))
                ax.set_xlim(centre[0] - half_span, centre[0] + half_span)
                ax.set_ylim(centre[1] - half_span, centre[1] + half_span)
                ax.set_aspect("equal")
                ax.xaxis.set_major_locator(MultipleLocator(10.0))
                ax.yaxis.set_major_locator(MultipleLocator(10.0))
                ax.tick_params(labelbottom=False, labelleft=False, length=0)
                ax.grid(True)
                count = int(counts[track])
                turns = labels["one_turn"] if count == 1 else labels["turns"].replace("{n}", str(count))
                ax.set_title(f"{track_set.speeds_mps[track]:.0f} m/s, {turns}", loc="left",
                             fontsize=10, color=INK_SECONDARY)
            for ax in axes[len(tracks):]:
                ax.set_visible(False)
        handles = [
            Line2D([], [], color=PHASE_COLORS[STRAIGHT], linewidth=2.0, label=labels["straight"]),
            Line2D([], [], color=PHASE_COLORS[TURN], linewidth=2.0, label=labels["turn"]),
            Line2D([], [], color=INK, marker="o", markersize=3.5, linestyle="", label=labels["start"]),
        ]
        figure.legend(handles=handles, loc="outside lower center", ncols=len(handles), fontsize=10.5)
        return save(figure, path)


def plot_turn_timing(
    track_set: TrackSet,
    path: str | Path,
    mean_straight_s: float,
    mean_turn_s: float,
    bin_s: float = 10.0,
    longest_s: float = 150.0,
    min_expected: float = 10.0,
) -> Path:
    """The chance that a turn starts within the next sampling interval, by the time flown
    straight, and that a turn ends, by the time turned (datasets/timing.py, "leg" clock).

    Data v2 has no memory, so both chances are flat at the dashed line, one over the mean
    duration. Points with a 95 % interval (normal approximation of the Poisson count); bins
    with fewer than `min_expected` expected ends and legs longer than `longest_s` are not
    drawn. The legend sits in the lower part of each panel, which the points leave empty.
    """
    legs = Legs.of(track_set)
    dt_s = float(track_set.metadata["sampling_interval_s"])
    edges = bin_edges(bin_s, longest_s)
    panels = [
        (False, mean_straight_s, "A turn starts, by the time flown straight",
         "time flown straight (s)"),
        (True, mean_turn_s, "A turn ends, by the time turned", "time turned (s)"),
    ]

    def chance(rate_per_s: np.ndarray | float) -> np.ndarray:
        return 100.0 * (1.0 - np.exp(-np.clip(rate_per_s, 0.0, None) * dt_s))

    with rc_context(STYLE):
        figure = Figure(figsize=(9.6, 3.8), layout="constrained")
        axes = figure.subplots(1, 2)
        for ax, (turning, mean, title, label) in zip(axes, panels, strict=True):
            found = hazard(legs, turning, "leg", edges)
            keep = found.exposure_s / mean >= min_expected
            exposure = np.maximum(found.exposure_s[keep], 1e-12)
            rate = found.ends[keep] / exposure
            spread = 1.96 * np.sqrt(np.maximum(found.ends[keep], 1)) / exposure
            middle, low, high = chance(rate), chance(rate - spread), chance(rate + spread)
            ax.errorbar(
                found.bin_start_s[keep] + 0.5 * bin_s,
                middle,
                yerr=np.stack([middle - low, high - middle]),
                fmt="o",
                color=SERIES[0],
                markersize=4.0,
                elinewidth=1.0,
                capsize=0.0,
                label="measured, with 95 % interval",
            )
            line = float(chance(1.0 / mean))
            ax.axhline(
                line,
                color=INK,
                linewidth=0.9,
                linestyle=(0, (3, 2)),
                label=f"no memory: {line:.1f} % at any time (mean {mean:g} s)",
            )
            ax.legend(loc="lower right")
            ax.set_xlim(0.0, longest_s)
            ax.set_ylim(0.0, 1.3 * max(float(np.max(high, initial=0.0)), line))
            ax.set_title(title, loc="left")
            ax.set_xlabel(label)
            ax.set_ylabel(f"chance within the next {dt_s:g} s (%)")
            tidy(ax)
        straight = int(np.count_nonzero(~legs.turning))
        figure.suptitle(
            f"Set '{track_set.name}': {straight:,} straight legs and "
            f"{len(legs.turning) - straight:,} turns",
            x=0.01,
            ha="left",
            color=INK,
            fontsize=10,
        )
        return save(figure, path)
