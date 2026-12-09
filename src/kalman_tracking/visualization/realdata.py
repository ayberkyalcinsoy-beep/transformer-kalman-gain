"""Figures of the real sets of Phase 6: how the real flights compare with the simulator."""

from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
from matplotlib import rc_context
from matplotlib.figure import Figure

from kalman_tracking.datasets import TURN, TrackSet
from kalman_tracking.simulation.maneuvers import STANDARD_GRAVITY_MPS2
from kalman_tracking.visualization.style import (
    ALL_PAIRS_LIMIT,
    CATEGORICAL,
    INK,
    STYLE,
    save,
    tidy,
)

SERIES = CATEGORICAL[:ALL_PAIRS_LIMIT]


def step_speeds_mps(track_set: TrackSet) -> np.ndarray:
    """Speed at every step of every track."""
    return np.linalg.norm(track_set.states[..., 2:], axis=-1).ravel()


def turn_step_rates_dps(track_set: TrackSet) -> np.ndarray:
    """Size of the turn rate of every turn step."""
    return np.abs(track_set.turn_rates_dps[track_set.phases == TURN])


def turn_step_lateral_g(track_set: TrackSet) -> np.ndarray:
    """Lateral acceleration speed x |turn rate| of every turn step, in units of g."""
    turning = track_set.phases == TURN
    speeds = np.linalg.norm(track_set.states[..., 2:], axis=-1)
    rates = np.radians(np.abs(track_set.turn_rates_dps))
    return (speeds * rates)[turning] / STANDARD_GRAVITY_MPS2


def whole_turn_durations_s(track_set: TrackSet) -> np.ndarray:
    turns = track_set.turns
    return (turns.end_s - turns.start_s)[turns.seen_whole]


def distribution_summary(track_set: TrackSet) -> dict[str, float | int]:
    """The numbers behind the comparison figure, for the data card."""
    speeds, rates = step_speeds_mps(track_set), turn_step_rates_dps(track_set)
    lateral, durations = turn_step_lateral_g(track_set), whole_turn_durations_s(track_set)

    def quantile(values: np.ndarray, q: float) -> float:
        return float(np.quantile(values, q)) if len(values) else float("nan")

    return {
        "tracks": track_set.n_tracks,
        "speed_median_mps": quantile(speeds, 0.5),
        "speed_p10_mps": quantile(speeds, 0.1),
        "speed_p90_mps": quantile(speeds, 0.9),
        "turn_step_share": float(np.mean(track_set.phases == TURN)),
        "turns": len(track_set.turns),
        "turns_seen_whole": len(durations),
        "turn_rate_median_dps": quantile(rates, 0.5),
        "turn_rate_p90_dps": quantile(rates, 0.9),
        "turn_rate_max_dps": float(rates.max(initial=0.0)),
        "turn_duration_median_s": quantile(durations, 0.5),
        "turn_duration_p90_s": quantile(durations, 0.9),
        "lateral_p99_g": quantile(lateral, 0.99),
        "lateral_max_g": float(lateral.max(initial=0.0)),
    }


def plot_synthetic_vs_real(
    sets: Sequence[TrackSet], path: str | Path, labels: Mapping[str, str], limit_g: float
) -> Path:
    """Densities of speed, turn rate, turn duration and lateral acceleration, one line per
    set (PLAN.md, Faz 6: how close the simulator is to real flights)."""
    if not 1 <= len(sets) <= len(SERIES):
        raise ValueError(f"expected 1 to {len(SERIES)} sets, got {len(sets)}")
    panels = [
        ("Speed, per step", step_speeds_mps, "m/s", np.linspace(50.0, 300.0, 51)),
        ("Turn rate, per turn step", turn_step_rates_dps, "deg/s", np.linspace(0.0, 7.0, 57)),
        ("Turn duration, per turn seen whole", whole_turn_durations_s, "s",
         np.linspace(0.0, 300.0, 31)),
        ("Lateral acceleration, per turn step", turn_step_lateral_g, "g",
         np.linspace(0.0, 2.5, 51)),
    ]
    with rc_context(STYLE):
        figure = Figure(figsize=(9.6, 5.8), layout="constrained")
        axes = figure.subplots(2, 2)
        for ax, (title, measure, unit, bins) in zip(axes.flat, panels, strict=True):
            for color, track_set in zip(SERIES, sets, strict=False):
                values = np.clip(measure(track_set), bins[0], bins[-1])
                ax.hist(
                    values, bins=bins, density=True, histtype="step", color=color, linewidth=1.6,
                    label=f"{labels.get(track_set.name, track_set.name)}",
                )
            ax.set_title(title, loc="left")
            ax.set_xlabel(unit)
            ax.set_ylabel("density")
            tidy(ax)
        limit_ax = axes.flat[-1]
        limit_ax.axvline(limit_g, color=INK, linewidth=0.9, linestyle=(0, (3, 2)))
        limit_ax.annotate(
            f"simulator limit {limit_g:g} g",
            xy=(limit_g, 1.0),
            xycoords=("data", "axes fraction"),
            xytext=(-3, -2),
            textcoords="offset points",
            ha="right",
            va="top",
            color=INK,
        )
        handles, names = axes.flat[0].get_legend_handles_labels()
        figure.legend(handles, names, loc="outside lower center", ncols=len(sets))
        figure.suptitle(
            "Synthetic and real tracks ("
            + "; ".join(f"{labels.get(s.name, s.name)}: {s.n_tracks:,}" for s in sets)
            + ")\nA value beyond the end of an axis is counted in its last bin",
            x=0.01,
            ha="left",
            color=INK,
            fontsize=10,
        )
        return save(figure, path)
