"""Random flights of straight legs and coordinated turns: the source of the synthetic dataset."""

import math
from collections.abc import Sequence

import numpy as np

from kalman_tracking.simulation.generators import TrajectoryGenerator
from kalman_tracking.simulation.trajectory import Segment, Trajectory, simulate_segments

STANDARD_GRAVITY_MPS2 = 9.80665
_TIME_TOLERANCE_S = 1e-9


def _interval(name: str, values: Sequence[float], positive: bool = True) -> tuple[float, float]:
    """Check an interval given as [low, high] and return it as two floats."""
    if len(values) != 2:
        raise ValueError(f"{name} must be given as [low, high], got {values!r}")
    low, high = float(values[0]), float(values[1])
    valid_low = low > 0.0 if positive else low >= 0.0
    if not (math.isfinite(low) and math.isfinite(high) and valid_low and low <= high):
        relation = "<" if positive else "<="
        raise ValueError(f"{name} must satisfy 0 {relation} low <= high, got {values!r}")
    return low, high


class RandomManeuverGenerator(TrajectoryGenerator):
    """Random flight at one constant speed, made of straight legs and coordinated turns.

    The random choices of one track are drawn in this order:
      1. the speed, uniform in `speed_mps`;
      2. the start: distance from the radar (at the origin) uniform in `initial_range_m`,
         bearing uniform in [0, 2 pi), initial heading uniform in [0, 360) degrees;
      3. with probability `straight_only_probability`, the whole track is one straight leg;
      4. otherwise a first straight leg (`first_leg_s`), then turns and straight legs
         (`straight_leg_s`) alternate; the leg that reaches the end of the track is cut there.
    Each turn draws its duration (`turn_duration_s`), its direction (left or right, equally
    likely) and its rate. The rate is uniform in `turn_rate_dps` limited to the rates whose
    lateral acceleration, speed * rate, stays within `max_lateral_accel_g`; this is the same
    distribution as drawing again until the limit holds.
    """

    def __init__(
        self,
        *,
        duration_s: float,
        dt_s: float,
        speed_mps: Sequence[float],
        turn_rate_dps: Sequence[float],
        turn_duration_s: Sequence[float],
        first_leg_s: Sequence[float],
        straight_leg_s: Sequence[float],
        straight_only_probability: float,
        max_lateral_accel_g: float,
        initial_range_m: Sequence[float],
    ) -> None:
        if not (math.isfinite(dt_s) and dt_s > 0.0):
            raise ValueError(f"sampling interval must be positive, got {dt_s}")
        steps = round(duration_s / dt_s)
        if not (math.isfinite(duration_s) and steps >= 2 and abs(steps * dt_s - duration_s) < 1e-9):
            raise ValueError(
                f"duration {duration_s} s must be at least two sampling intervals of {dt_s} s"
            )
        if not 0.0 <= straight_only_probability <= 1.0:
            raise ValueError(
                f"straight-only probability must be in [0, 1], got {straight_only_probability}"
            )
        if not (math.isfinite(max_lateral_accel_g) and max_lateral_accel_g > 0.0):
            raise ValueError(
                f"lateral acceleration limit must be positive, got {max_lateral_accel_g}"
            )
        self._duration = float(duration_s)
        self._dt = float(dt_s)
        self._speed = _interval("speed_mps", speed_mps)
        self._rate = _interval("turn_rate_dps", turn_rate_dps)
        self._turn_duration = _interval("turn_duration_s", turn_duration_s)
        self._first_leg = _interval("first_leg_s", first_leg_s)
        self._straight_leg = _interval("straight_leg_s", straight_leg_s)
        self._initial_range = _interval("initial_range_m", initial_range_m, positive=False)
        self._straight_only = float(straight_only_probability)
        self._max_accel = float(max_lateral_accel_g) * STANDARD_GRAVITY_MPS2
        if self.max_turn_rate_dps(self._speed[1]) < self._rate[0]:
            raise ValueError(
                f"at {self._speed[1]} m/s the limit of {max_lateral_accel_g} g allows at most "
                f"{self.max_turn_rate_dps(self._speed[1]):.3f} deg/s, below the slowest rate "
                f"{self._rate[0]} deg/s"
            )

    @property
    def max_lateral_accel_mps2(self) -> float:
        """Highest lateral acceleration of any turn."""
        return self._max_accel

    def max_turn_rate_dps(self, speed_mps: float) -> float:
        """Highest turn rate drawn at this speed."""
        return min(self._rate[1], math.degrees(self._max_accel / speed_mps))

    def generate(self, rng: np.random.Generator) -> Trajectory:
        speed = rng.uniform(*self._speed)
        distance = rng.uniform(*self._initial_range)
        bearing = rng.uniform(0.0, 2.0 * math.pi)
        heading_deg = rng.uniform(0.0, 360.0)
        segments = self._draw_segments(rng, speed)
        start = (distance * math.cos(bearing), distance * math.sin(bearing))
        return simulate_segments(segments, speed, self._dt, start, heading_deg)

    def _draw_segments(self, rng: np.random.Generator, speed: float) -> list[Segment]:
        if rng.random() < self._straight_only:
            return [Segment(self._duration)]
        segments: list[Segment] = []
        elapsed = 0.0
        turning = False
        while self._duration - elapsed > _TIME_TOLERANCE_S:
            remaining = self._duration - elapsed
            if turning:
                length = rng.uniform(*self._turn_duration)
                direction = 1.0 if rng.random() < 0.5 else -1.0
                rate = direction * rng.uniform(self._rate[0], self.max_turn_rate_dps(speed))
            else:
                length = rng.uniform(*(self._straight_leg if segments else self._first_leg))
                rate = 0.0
            length = min(length, remaining)
            segments.append(Segment(length, rate))
            elapsed += length
            turning = not turning
        return segments
