"""Independent numerical reference for the closed-form trajectories.

Used only to check the simulator. The heading is integrated step by step and the position
by the midpoint rule: every small step moves along the heading reached at its middle. The
steps stop at every segment boundary and every sample time, so no step mixes two segments.
"""

import math
from collections.abc import Sequence

import numpy as np

from kalman_tracking.simulation.trajectory import Segment
from kalman_tracking.types import FloatArray


def integrate_midpoint(
    segments: Sequence[Segment],
    speed_mps: float,
    sample_times: FloatArray,
    initial_position_m: Sequence[float] = (0.0, 0.0),
    initial_heading_deg: float = 0.0,
    max_step_s: float = 0.01,
) -> FloatArray:
    """Positions at the sample times, shape (n_samples, 2), from small midpoint steps."""
    if not segments:
        raise ValueError("at least one segment is required")
    if not max_step_s > 0.0:
        raise ValueError(f"step must be positive, got {max_step_s}")
    durations = np.array([segment.duration_s for segment in segments], dtype=float)
    rates_rps = np.deg2rad([segment.turn_rate_dps for segment in segments])
    ends = np.cumsum(durations)
    total = float(ends[-1])
    sample_times = np.asarray(sample_times, dtype=float)
    if np.any(sample_times < 0.0) or np.any(sample_times > total * (1.0 + 1e-12)):
        raise ValueError(f"sample times must lie in [0, {total}]")

    regular = np.linspace(0.0, total, math.ceil(total / max_step_s) + 1)
    grid = np.union1d(np.union1d(regular, ends), sample_times)
    steps = np.diff(grid)
    middles = grid[:-1] + 0.5 * steps
    segment = np.minimum(np.searchsorted(ends, middles, side="left"), len(segments) - 1)
    turned = rates_rps[segment] * steps
    heading_at_start = math.radians(initial_heading_deg) + np.concatenate(
        [[0.0], np.cumsum(turned)[:-1]]
    )
    heading_at_middle = heading_at_start + 0.5 * turned
    moves = (speed_mps * steps)[:, None] * np.stack(
        [np.cos(heading_at_middle), np.sin(heading_at_middle)], axis=-1
    )
    start = np.asarray(initial_position_m, dtype=float)
    positions = np.vstack([start, start + np.cumsum(moves, axis=0)])
    return positions[np.searchsorted(grid, sample_times)]
