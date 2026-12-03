"""Ground-truth trajectories made of straight legs and coordinated turns.

Positions are computed in closed form: a straight leg is a line segment and a turn at a
constant rate is a circular arc. There is no numerical integration error.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from kalman_tracking.types import FloatArray


@dataclass(frozen=True)
class Segment:
    """A leg flown at constant speed and constant turn rate.

    A turn rate of zero is straight flight; a positive rate is a left (counter-clockwise)
    turn, a negative rate a right turn.
    """

    duration_s: float
    turn_rate_dps: float = 0.0

    def __post_init__(self) -> None:
        if not (math.isfinite(self.duration_s) and self.duration_s > 0.0):
            raise ValueError(f"segment duration must be positive, got {self.duration_s}")
        if not math.isfinite(self.turn_rate_dps):
            raise ValueError(f"turn rate must be finite, got {self.turn_rate_dps}")


@dataclass(frozen=True)
class Turn:
    """Time window of one turning segment."""

    start_s: float
    end_s: float
    turn_rate_dps: float


@dataclass(frozen=True)
class Trajectory:
    """A sampled ground-truth trajectory.

    Attributes:
        times: sample times in seconds, shape (n_steps + 1,); times[0] = 0 is the initial state.
        states: true states [px, py, vx, vy], shape (n_steps + 1, 4).
        turn_rates_dps: turn rate flown up to each sample time, shape (n_steps + 1,). A sample
            on a segment boundary carries the rate of the segment that ends there.
        segments: the segments the trajectory was built from.
        speed_mps: the constant speed.
        initial_heading_deg: heading at t = 0, counter-clockwise from the x (east) axis.

    The arrays are read-only, so a trajectory can be shared safely.
    """

    times: FloatArray
    states: FloatArray
    turn_rates_dps: FloatArray
    segments: tuple[Segment, ...]
    speed_mps: float
    initial_heading_deg: float

    @property
    def sampling_interval_s(self) -> float:
        """Time between two consecutive samples."""
        return float(self.times[1] - self.times[0])

    @property
    def turns(self) -> tuple[Turn, ...]:
        """Turning segments in time order."""
        return turn_windows(self.segments)


def turn_windows(segments: Sequence[Segment]) -> tuple[Turn, ...]:
    """Time windows of the turning segments of a flight that starts at t = 0."""
    turns = []
    start = 0.0
    for segment in segments:
        end = start + segment.duration_s
        if segment.turn_rate_dps != 0.0:
            turns.append(Turn(start, end, segment.turn_rate_dps))
        start = end
    return tuple(turns)


def _arc_displacement(
    speed_mps: float, heading_rad: FloatArray, turn_rate_rps: FloatArray, duration_s: FloatArray
) -> FloatArray:
    """Displacement after flying for a duration at constant speed and turn rate.

    The displacement is the chord of the flown arc: its length is
    speed * duration * sin(a) / a with a = turn_rate * duration / 2, and it points along the
    heading reached at the middle of the arc. For a = 0 this reduces to straight flight.
    """
    half_angle = 0.5 * turn_rate_rps * duration_s
    chord = speed_mps * duration_s * np.sinc(half_angle / np.pi)
    direction = heading_rad + half_angle
    return np.stack([chord * np.cos(direction), chord * np.sin(direction)], axis=-1)


def simulate_segments(
    segments: Sequence[Segment],
    speed_mps: float,
    dt_s: float,
    initial_position_m: tuple[float, float] = (0.0, 0.0),
    initial_heading_deg: float = 0.0,
) -> Trajectory:
    """Fly the given segments at constant speed and sample the exact state every dt_s seconds.

    The heading is measured counter-clockwise from the x (east) axis. The total duration
    must be a whole number of sampling intervals.
    """
    segments = tuple(segments)
    if not segments:
        raise ValueError("at least one segment is required")
    if not (math.isfinite(speed_mps) and speed_mps > 0.0):
        raise ValueError(f"speed must be positive, got {speed_mps}")
    if not (math.isfinite(dt_s) and dt_s > 0.0):
        raise ValueError(f"sampling interval must be positive, got {dt_s}")

    durations = np.array([segment.duration_s for segment in segments], dtype=float)
    rates_dps = np.array([segment.turn_rate_dps for segment in segments], dtype=float)
    rates_rps = np.deg2rad(rates_dps)
    ends = np.cumsum(durations)
    starts = ends - durations
    total = float(ends[-1])
    n_steps = int(round(total / dt_s))
    if n_steps < 1 or abs(n_steps * dt_s - total) > 1e-9 * total:
        raise ValueError(
            f"total duration {total} s is not a whole number of sampling intervals ({dt_s} s)"
        )
    times = dt_s * np.arange(n_steps + 1)

    # Exact position and heading at the start of every segment.
    start_positions = np.empty((len(segments), 2))
    start_headings = np.empty(len(segments))
    position = np.array(initial_position_m, dtype=float)
    heading = math.radians(initial_heading_deg)
    for index in range(len(segments)):
        start_positions[index] = position
        start_headings[index] = heading
        position = position + _arc_displacement(
            speed_mps, heading, rates_rps[index], durations[index]
        )
        heading = heading + rates_rps[index] * durations[index]

    # A sample time on a segment boundary belongs to the segment that ends there.
    index = np.minimum(np.searchsorted(ends, times, side="left"), len(segments) - 1)
    elapsed = times - starts[index]
    headings = start_headings[index] + rates_rps[index] * elapsed
    positions = start_positions[index] + _arc_displacement(
        speed_mps, start_headings[index], rates_rps[index], elapsed
    )
    velocities = speed_mps * np.stack([np.cos(headings), np.sin(headings)], axis=-1)
    states = np.concatenate([positions, velocities], axis=-1)
    turn_rates_dps = rates_dps[index]
    for array in (times, states, turn_rates_dps):
        array.setflags(write=False)
    return Trajectory(
        times=times,
        states=states,
        turn_rates_dps=turn_rates_dps,
        segments=segments,
        speed_mps=float(speed_mps),
        initial_heading_deg=float(initial_heading_deg),
    )
