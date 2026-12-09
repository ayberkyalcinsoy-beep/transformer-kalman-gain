"""Cutting a flight into fixed-length segments and finding the turns in them."""

import math
from collections.abc import Sequence

import numpy as np

from kalman_tracking.simulation import Segment, Turn
from kalman_tracking.types import FloatArray


def window_starts(
    start_s: float, end_s: float, length_s: float, margin_s: float, step_s: float
) -> list[float]:
    """Start times of back-to-back windows of `length_s` inside [start_s, end_s].

    Every window keeps `margin_s` from both ends, so that the smoothing has full data around
    it, and starts on the grid of `step_s`. A window ends where the next one starts.
    """
    if not (length_s > 0.0 and step_s > 0.0 and margin_s >= 0.0):
        raise ValueError("length and step must be positive and the margin non-negative")
    first = math.ceil((start_s + margin_s) / step_s - 1e-9) * step_s
    starts = []
    t0 = first
    while t0 + length_s + margin_s <= end_s + 1e-9:
        starts.append(t0)
        t0 += length_s
    return starts


def interval_turn_rates_dps(velocities_mps: FloatArray, dt_s: float) -> FloatArray:
    """Mean turn rate over each interval between samples, degrees per second.

    `velocities_mps` has shape (n + 1, 2), one row per sample from the initial state on; the
    result has n entries, the k-th for the interval that ends at sample k + 1. As in the
    synthetic sets, a step belongs to the flight in the interval that ends at that step, and
    a positive rate is a left (counter-clockwise) turn.
    """
    heading = np.unwrap(np.arctan2(velocities_mps[:, 1], velocities_mps[:, 0]))
    return np.degrees(np.diff(heading)) / dt_s


def find_turns(times: FloatArray, rates_dps: FloatArray, threshold_dps: float) -> tuple[Turn, ...]:
    """The turns of a segment: runs of steps whose turn rate exceeds the threshold in size,
    with one sign. Step k covers the interval (times[k] - dt, times[k]]; a turn over the
    steps a to b therefore lasts from times[a] - dt to times[b] and its rate is the mean of
    theirs."""
    dt = float(times[0]) if len(times) < 2 else float(times[1] - times[0])
    sign = np.where(rates_dps > threshold_dps, 1, np.where(rates_dps < -threshold_dps, -1, 0))
    turns = []
    k, n = 0, len(sign)
    while k < n:
        if sign[k] == 0:
            k += 1
            continue
        end = k
        while end + 1 < n and sign[end + 1] == sign[k]:
            end += 1
        start_s = max(float(times[k]) - dt, 0.0)
        turns.append(Turn(start_s, float(times[end]), float(np.mean(rates_dps[k : end + 1]))))
        k = end + 1
    return tuple(turns)


def legs_of(turns: Sequence[Turn], duration_s: float) -> tuple[Segment, ...]:
    """The legs of a segment of `duration_s`: the turns and the straight legs between them.
    Real turns do not have a constant rate; each leg keeps the mean rate of its turn."""
    legs = []
    time = 0.0
    for turn in turns:
        if turn.start_s > time + 1e-9:
            legs.append(Segment(turn.start_s - time, 0.0))
        legs.append(Segment(turn.end_s - turn.start_s, turn.turn_rate_dps))
        time = turn.end_s
    if duration_s > time + 1e-9:
        legs.append(Segment(duration_s - time, 0.0))
    return tuple(legs)
