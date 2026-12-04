"""Random flights of straight legs and coordinated turns: the sources of the synthetic datasets.

The two generators differ only in the timing of the turns:
  - RandomManeuverGenerator (data v1): leg durations uniform in ranges, a first straight leg
    of its own range, and a share of tracks without any turn;
  - MemorylessManeuverGenerator (data v2, PLAN.md decision 17): exponential leg durations,
    so the time flown so far tells nothing about when the next turn starts or ends.
"""

import math
from abc import abstractmethod
from collections.abc import Callable, Sequence

import numpy as np

from kalman_tracking.simulation.generators import TrajectoryGenerator
from kalman_tracking.simulation.trajectory import Segment, Trajectory, simulate_segments

STANDARD_GRAVITY_MPS2 = 9.80665
_TIME_TOLERANCE_S = 1e-9

# Draws the duration of the next leg: (turning, number of legs drawn before) -> seconds.
LegDuration = Callable[[bool, int], float]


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


def _positive(name: str, value: float) -> float:
    """Check a positive, finite number and return it as a float."""
    value = float(value)
    if not (math.isfinite(value) and value > 0.0):
        raise ValueError(f"{name} must be positive, got {value}")
    return value


class ManeuverGenerator(TrajectoryGenerator):
    """Random flight at one constant speed, made of straight legs and coordinated turns.

    The random choices of one track are drawn in this order:
      1. the speed, uniform in `speed_mps`;
      2. the start: distance from the radar (at the origin) uniform in `initial_range_m`,
         bearing uniform in [0, 2 pi), initial heading uniform in [0, 360) degrees;
      3. the legs in time order, as the subclass draws them (`_draw_segments`).
    Straight legs and turns alternate; the leg that reaches the end of the track is cut
    there. Each leg draws its duration first; a turn then draws its direction (left or right,
    equally likely) and its rate. The rate is uniform in `turn_rate_dps` limited to the rates
    whose lateral acceleration, speed * rate, stays within `max_lateral_accel_g`; this is the
    same distribution as drawing again until the limit holds.
    """

    def __init__(
        self,
        *,
        duration_s: float,
        dt_s: float,
        speed_mps: Sequence[float],
        turn_rate_dps: Sequence[float],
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
        if not (math.isfinite(max_lateral_accel_g) and max_lateral_accel_g > 0.0):
            raise ValueError(
                f"lateral acceleration limit must be positive, got {max_lateral_accel_g}"
            )
        self._duration = float(duration_s)
        self._dt = float(dt_s)
        self._speed = _interval("speed_mps", speed_mps)
        self._rate = _interval("turn_rate_dps", turn_rate_dps)
        self._initial_range = _interval("initial_range_m", initial_range_m, positive=False)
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

    @abstractmethod
    def _draw_segments(self, rng: np.random.Generator, speed: float) -> list[Segment]:
        """The legs of one track, which together last the duration of the track."""

    def _alternate(
        self, rng: np.random.Generator, speed: float, turning: bool, duration_of: LegDuration
    ) -> list[Segment]:
        """Straight legs and turns in turn, the first one a turn if `turning`, until the end
        of the track."""
        segments: list[Segment] = []
        elapsed = 0.0
        while self._duration - elapsed > _TIME_TOLERANCE_S:
            length = duration_of(turning, len(segments))
            rate = self._turn_rate(rng, speed) if turning else 0.0
            length = min(length, self._duration - elapsed)
            segments.append(Segment(length, rate))
            elapsed += length
            turning = not turning
        return segments

    def _turn_rate(self, rng: np.random.Generator, speed: float) -> float:
        """Signed rate of one turn: its direction, then its rate."""
        direction = 1.0 if rng.random() < 0.5 else -1.0
        return direction * rng.uniform(self._rate[0], self.max_turn_rate_dps(speed))


class RandomManeuverGenerator(ManeuverGenerator):
    """The flights of data v1 (configs/datasets.yaml).

    With probability `straight_only_probability` the whole track is one straight leg.
    Otherwise a first straight leg (`first_leg_s`) comes first; then turns (`turn_duration_s`)
    and straight legs (`straight_leg_s`) alternate, each duration uniform in its range.

    These ranges tell when a turn comes: the first turn starts 30-60 s into a track, and a
    track with no turn in its first 60 s never turns. A network trained on such tracks
    learned that rule in Phase 3 (PLAN.md, decision 16); data v2 uses
    MemorylessManeuverGenerator instead.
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
        super().__init__(
            duration_s=duration_s,
            dt_s=dt_s,
            speed_mps=speed_mps,
            turn_rate_dps=turn_rate_dps,
            max_lateral_accel_g=max_lateral_accel_g,
            initial_range_m=initial_range_m,
        )
        if not 0.0 <= straight_only_probability <= 1.0:
            raise ValueError(
                f"straight-only probability must be in [0, 1], got {straight_only_probability}"
            )
        self._turn_duration = _interval("turn_duration_s", turn_duration_s)
        self._first_leg = _interval("first_leg_s", first_leg_s)
        self._straight_leg = _interval("straight_leg_s", straight_leg_s)
        self._straight_only = float(straight_only_probability)

    def _draw_segments(self, rng: np.random.Generator, speed: float) -> list[Segment]:
        if rng.random() < self._straight_only:
            return [Segment(self._duration)]

        def duration_of(turning: bool, drawn: int) -> float:
            if turning:
                return float(rng.uniform(*self._turn_duration))
            return float(rng.uniform(*(self._straight_leg if drawn else self._first_leg)))

        return self._alternate(rng, speed, False, duration_of)


class MemorylessManeuverGenerator(ManeuverGenerator):
    """The flights of data v2 (configs/datasets_v2.yaml, PLAN.md decision 17).

    Straight legs and turns alternate, and every duration is exponential: with mean
    `mean_straight_s` for a straight leg and `mean_turn_s` for a turn. The exponential is the
    one distribution without memory: however long the aircraft has flown straight, the chance
    that a turn starts in the next instant is the same, and however long it has turned, the
    chance that the turn ends is the same. The timing therefore tells nothing about what comes
    next, as in real traffic seen by a radar.

    A track is such a flight seen from a random moment. It starts in a turn with the long-run
    share of turning time, `turn_share`, and without memory the leg in progress at that
    moment lasts an exponential time of the same mean. So every moment of the track is alike:
    there is no first leg of its own and no class of tracks that never turn.
    """

    def __init__(
        self,
        *,
        duration_s: float,
        dt_s: float,
        speed_mps: Sequence[float],
        turn_rate_dps: Sequence[float],
        mean_straight_s: float,
        mean_turn_s: float,
        max_lateral_accel_g: float,
        initial_range_m: Sequence[float],
    ) -> None:
        super().__init__(
            duration_s=duration_s,
            dt_s=dt_s,
            speed_mps=speed_mps,
            turn_rate_dps=turn_rate_dps,
            max_lateral_accel_g=max_lateral_accel_g,
            initial_range_m=initial_range_m,
        )
        self._mean_straight = _positive("mean_straight_s", mean_straight_s)
        self._mean_turn = _positive("mean_turn_s", mean_turn_s)

    @property
    def mean_straight_s(self) -> float:
        """Mean duration of a straight leg."""
        return self._mean_straight

    @property
    def mean_turn_s(self) -> float:
        """Mean duration of a turn."""
        return self._mean_turn

    @property
    def turn_share(self) -> float:
        """Long-run share of the time spent turning, mean_turn / (mean_straight + mean_turn):
        the chance that a track starts in a turn and the expected share of turn steps."""
        return self._mean_turn / (self._mean_straight + self._mean_turn)

    @property
    def no_turn_probability(self) -> float:
        """Chance that a track has no turn at all: it starts straight, and its first leg
        outlasts the track."""
        return (1.0 - self.turn_share) * math.exp(-self._duration / self._mean_straight)

    def _draw_segments(self, rng: np.random.Generator, speed: float) -> list[Segment]:
        turning = bool(rng.random() < self.turn_share)

        def duration_of(turning: bool, drawn: int) -> float:
            mean = self._mean_turn if turning else self._mean_straight
            # A draw of exactly zero (chance about 1e-16) would be a leg without duration.
            return max(float(rng.exponential(mean)), _TIME_TOLERANCE_S)

        return self._alternate(rng, speed, turning, duration_of)
