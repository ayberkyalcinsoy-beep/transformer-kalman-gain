"""From raw ADS-B points to real segments that the filters score like a synthetic set.

PLAN.md, Faz 6: clean the points, place them in local east-north metres, interpolate to 1 s,
smooth lightly, sample every 2 s, cut 300 s segments, label the turns from the change of
direction, sort the segments by speed and day, and add the radar noise of the synthetic sets.
The smoothed positions are only an approximate truth: ADS-B has its own position and timing
errors (a few tens of metres).
"""

import math
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import numpy as np

from kalman_tracking.datasets import TURN, TrackSet, label_phases
from kalman_tracking.datasets.synthetic import track_generators
from kalman_tracking.datasets.tables import SegmentTable, TurnTable
from kalman_tracking.realdata.cleaning import clean_points, continuous_runs
from kalman_tracking.realdata.geodesy import geodetic_to_east_north
from kalman_tracking.realdata.raw import FlightPoints, RawFlights
from kalman_tracking.realdata.segments import (
    find_turns,
    interval_turn_rates_dps,
    legs_of,
    window_starts,
)
from kalman_tracking.realdata.smoothing import Smoothing, path_residuals
from kalman_tracking.simulation import Radar, Turn
from kalman_tracking.types import FloatArray

IN_RANGE, SLOWER, FASTER = "in_range", "slower", "faster"
SPEED_CLASSES = (IN_RANGE, SLOWER, FASTER)


@dataclass(frozen=True)
class PipelineSettings:
    """The numbers of the pipeline (configs/realdata.yaml, `pipeline`).

    Attributes:
        ground_speed_mps: a point reported slower than this is a ground point.
        max_gap_s: a longer gap between points ends a continuous stretch.
        smoothing: interpolation grid and Savitzky-Golay window.
        segment_s: length of a segment; it has segment_s / sampling_interval_s steps.
        sampling_interval_s: radar update interval T.
        turn_threshold_dps: a step turning faster than this (in size) is a turn step.
        post_turn_window_s: steps up to this long after a turn are labelled post_turn.
        speed_range_mps: speeds of the training data; segments inside it form the main sets.
        max_across_m: a segment with a raw point farther than this across its smoothed path
            holds a position glitch (a jump, or one coordinate stuck for a while) and is not
            used.
        burn_in_s: steps up to this time enter no metric; a segment needs a turn step after it.
    """

    ground_speed_mps: float
    max_gap_s: float
    smoothing: Smoothing
    segment_s: float
    sampling_interval_s: float
    turn_threshold_dps: float
    post_turn_window_s: float
    speed_range_mps: tuple[float, float]
    max_across_m: float
    burn_in_s: float

    def __post_init__(self) -> None:
        steps = self.segment_s / self.sampling_interval_s
        if abs(steps - round(steps)) > 1e-9 or round(steps) < 2:
            raise ValueError("a segment must be a whole number (at least 2) of sampling intervals")
        stride = self.sampling_interval_s / self.smoothing.step_s
        if abs(stride - round(stride)) > 1e-9:
            raise ValueError("the sampling interval must be a whole number of grid steps")
        low, high = self.speed_range_mps
        if not 0.0 <= low < high:
            raise ValueError(f"invalid speed range {self.speed_range_mps}")

    @property
    def n_steps(self) -> int:
        return round(self.segment_s / self.sampling_interval_s)

    @property
    def stride(self) -> int:
        """Grid points per sampling interval."""
        return round(self.sampling_interval_s / self.smoothing.step_s)

    @property
    def times(self) -> FloatArray:
        """Step times of a segment, (k + 1) * T, as in the synthetic sets."""
        return self.sampling_interval_s * np.arange(1, self.n_steps + 1, dtype=float)

    @classmethod
    def from_config(cls, config: Mapping[str, Any], burn_in_s: float) -> "PipelineSettings":
        smoothing = config["smoothing"]
        return cls(
            ground_speed_mps=float(config["ground_speed_mps"]),
            max_gap_s=float(config["max_gap_s"]),
            smoothing=Smoothing(
                step_s=float(config["grid_step_s"]),
                window_s=float(smoothing["window_s"]),
                polyorder=int(smoothing["polyorder"]),
            ),
            segment_s=float(config["segment_s"]),
            sampling_interval_s=float(config["sampling_interval_s"]),
            turn_threshold_dps=float(config["turn_threshold_dps"]),
            post_turn_window_s=float(config["post_turn_window_s"]),
            speed_range_mps=(float(config["speed_mps"][0]), float(config["speed_mps"][1])),
            max_across_m=float(config["max_across_m"]),
            burn_in_s=float(burn_in_s),
        )


@dataclass(frozen=True)
class Residuals:
    """Offsets of the raw points of a segment from its smoothed path (sums, for pooling).

    `outward` is the offset across the path towards the outside of the turn, for the points
    inside turns: smoothing that flattens turns makes it positive on average.
    """

    points: int = 0
    along_sq: float = 0.0
    across_sq: float = 0.0
    across_max: float = 0.0
    turn_points: int = 0
    turn_across_sq: float = 0.0
    turn_outward: float = 0.0

    def __add__(self, other: "Residuals") -> "Residuals":
        return Residuals(
            points=self.points + other.points,
            along_sq=self.along_sq + other.along_sq,
            across_sq=self.across_sq + other.across_sq,
            across_max=max(self.across_max, other.across_max),
            turn_points=self.turn_points + other.turn_points,
            turn_across_sq=self.turn_across_sq + other.turn_across_sq,
            turn_outward=self.turn_outward + other.turn_outward,
        )

    def summary(self) -> dict[str, float | int]:
        def rms(total: float, count: int) -> float:
            return math.sqrt(total / count) if count else float("nan")

        return {
            "points": self.points,
            "along_rms_m": rms(self.along_sq, self.points),
            "across_rms_m": rms(self.across_sq, self.points),
            "total_rms_m": rms(self.along_sq + self.across_sq, self.points),
            "across_max_m": self.across_max,
            "turn_points": self.turn_points,
            "turn_across_rms_m": rms(self.turn_across_sq, self.turn_points),
            "turn_outward_mean_m": (
                self.turn_outward / self.turn_points if self.turn_points else float("nan")
            ),
        }


@dataclass(frozen=True)
class RealSegment:
    """One segment of a real flight.

    Attributes:
        flight_id, source, icao24, callsign: the flight it comes from.
        day: UTC date of the first kept point of the flight; a flight belongs to one day.
        start_utc_s: UTC time of the initial state (t = 0 of the segment).
        reference_deg: latitude and longitude of the origin of its east-north frame.
        states: approximate true states [px, py, vx, vy] at t = 0, T, ..., shape (n + 1, 4).
        turn_rates_dps: mean turn rate of every step interval, shape (n,).
        turns: the turns found in it.
        residuals: offsets of its raw points from the smoothed path.
    """

    flight_id: str
    source: str
    icao24: str
    callsign: str
    day: str
    start_utc_s: float
    reference_deg: tuple[float, float]
    states: FloatArray
    turn_rates_dps: FloatArray
    turns: tuple[Turn, ...]
    residuals: Residuals

    @property
    def speeds_mps(self) -> FloatArray:
        return np.linalg.norm(self.states[:, 2:], axis=1)

    def speed_class(self, speed_range_mps: tuple[float, float]) -> str:
        speeds = self.speeds_mps
        if speeds.max() > speed_range_mps[1]:
            return FASTER
        return SLOWER if speeds.min() < speed_range_mps[0] else IN_RANGE

    def has_turn_after(self, times: FloatArray, burn_in_s: float) -> bool:
        """True when a step after the burn-in is a turn step."""
        return any(
            np.any((times > max(turn.start_s, burn_in_s)) & (times <= turn.end_s))
            for turn in self.turns
        )

    def usable(self, settings: PipelineSettings) -> bool:
        """True when the segment turns after the burn-in and holds no position glitch."""
        return self.residuals.across_max <= settings.max_across_m and self.has_turn_after(
            settings.times, settings.burn_in_s
        )


@dataclass
class FlightCounts:
    """What happened to the points and stretches of the flights."""

    counts: Counter = field(default_factory=Counter)

    def add(self, **values: int) -> None:
        self.counts.update(values)


def _utc_day(time_s: float) -> str:
    return datetime.fromtimestamp(time_s, UTC).date().isoformat()


def segments_of_flight(
    flight: FlightPoints, settings: PipelineSettings, counts: FlightCounts | None = None
) -> list[RealSegment]:
    """All segments that fit in the continuous stretches of a flight."""
    counts = counts if counts is not None else FlightCounts()
    clean = clean_points(flight, settings.ground_speed_mps)
    counts.add(
        flights=1,
        points=len(flight.time_s),
        dropped_missing=clean.dropped_missing,
        dropped_ground=clean.dropped_ground,
        dropped_same_time=clean.dropped_same_time,
        dropped_repeated_position=clean.dropped_repeated_position,
    )
    if len(clean.time_s) < 2:
        return []
    day = _utc_day(float(clean.time_s[0]))
    smoothing, n = settings.smoothing, settings.n_steps
    margin = smoothing.margin_s
    segments = []
    for start, stop in continuous_runs(clean.time_s, settings.max_gap_s):
        time = clean.time_s[start:stop]
        counts.add(stretches=1)
        for t0 in window_starts(time[0], time[-1], settings.segment_s, margin, smoothing.step_s):
            grid = t0 - margin + smoothing.step_s * np.arange(
                round((settings.segment_s + 2 * margin) / smoothing.step_s) + 1
            )
            first = max(int(np.searchsorted(time, grid[0], side="right")) - 1, 0)
            last = min(int(np.searchsorted(time, grid[-1], side="left")) + 1, len(time))
            rows = slice(start + first, start + last)
            lat, lon = clean.latitude_deg[rows], clean.longitude_deg[rows]
            reference = int(np.searchsorted(time[first:last], t0))
            reference = min(reference, len(lat) - 1)
            ref = (float(lat[reference]), float(lon[reference]))
            positions = geodetic_to_east_north(lat, lon, *ref)
            smoothed, velocities = smoothing.apply(time[first:last], positions, grid)
            samples = round(margin / smoothing.step_s) + settings.stride * np.arange(n + 1)
            states = np.hstack([smoothed[samples], velocities[samples]])
            rates = interval_turn_rates_dps(velocities[samples], settings.sampling_interval_s)
            turns = find_turns(settings.times, rates, settings.turn_threshold_dps)
            inside = (time[first:last] >= t0) & (time[first:last] <= t0 + settings.segment_s)
            residuals = _residuals(
                time[first:last][inside] - t0,
                positions[inside],
                grid - t0,
                smoothed,
                velocities,
                turns,
            )
            segments.append(
                RealSegment(
                    flight_id=flight.flight_id,
                    source=flight.source,
                    icao24=flight.icao24,
                    callsign=flight.callsign,
                    day=day,
                    start_utc_s=float(t0),
                    reference_deg=ref,
                    states=states,
                    turn_rates_dps=rates,
                    turns=turns,
                    residuals=residuals,
                )
            )
            counts.add(segments=1)
    return segments


def _residuals(
    time_s: FloatArray,
    positions_m: FloatArray,
    grid_s: FloatArray,
    smoothed_m: FloatArray,
    velocities_mps: FloatArray,
    turns: Sequence[Turn],
) -> Residuals:
    if len(time_s) == 0:
        return Residuals()
    along, across = path_residuals(time_s, positions_m, grid_s, smoothed_m, velocities_mps)
    outward = np.zeros_like(across)
    in_turn = np.zeros(len(time_s), dtype=bool)
    for turn in turns:
        window = (time_s > turn.start_s) & (time_s <= turn.end_s)
        in_turn |= window
        # The centre of a left turn (positive rate) is on the left: outward is to the right.
        outward[window] = -np.sign(turn.turn_rate_dps) * across[window]
    return Residuals(
        points=len(time_s),
        along_sq=float(np.sum(along**2)),
        across_sq=float(np.sum(across**2)),
        across_max=float(np.max(np.abs(across))),
        turn_points=int(np.count_nonzero(in_turn)),
        turn_across_sq=float(np.sum(across[in_turn] ** 2)),
        turn_outward=float(np.sum(outward[in_turn])),
    )


def segments_of_flights(
    raw: RawFlights, settings: PipelineSettings
) -> tuple[list[RealSegment], Counter]:
    """The segments of every flight, in flight order, with the counts of what was dropped."""
    counts = FlightCounts()
    segments = []
    for index in range(raw.n_flights):
        segments.extend(segments_of_flight(raw.flight(index), settings, counts))
    return segments, counts.counts


def gaps_by_day(raw: RawFlights, settings: PipelineSettings) -> dict[str, FloatArray]:
    """Time between consecutive kept points of every flight (after cleaning), by UTC day of
    the flight. The gap rule of the Phase 6 addendum is checked against it
    (docs/analiz_plani_faz6_ek.md)."""
    gaps: dict[str, list[FloatArray]] = {}
    for index in range(raw.n_flights):
        time = clean_points(raw.flight(index), settings.ground_speed_mps).time_s
        if len(time) >= 2:
            gaps.setdefault(_utc_day(float(time[0])), []).append(np.diff(time))
    return {day: np.concatenate(parts) for day, parts in sorted(gaps.items())}


def select_segments(
    segments: Sequence[RealSegment],
    settings: PipelineSettings,
    days: Sequence[str],
    speed_class: str,
) -> list[RealSegment]:
    """The usable segments of the given days and speed class (`RealSegment.usable`)."""
    if speed_class not in SPEED_CLASSES:
        raise ValueError(f"unknown speed class '{speed_class}'; known: {', '.join(SPEED_CLASSES)}")
    wanted = set(days)
    return [
        segment
        for segment in segments
        if segment.day in wanted
        and segment.speed_class(settings.speed_range_mps) == speed_class
        and segment.usable(settings)
    ]


def check_day_split(parts: Mapping[str, Sequence[str]]) -> None:
    """Raise if a day belongs to two of the parts (fine-tuning train, validation, test)."""
    owner: dict[str, str] = {}
    for part, days in parts.items():
        for day in days:
            if day in owner and owner[day] != part:
                raise ValueError(f"day {day} is in both '{owner[day]}' and '{part}'")
            owner[day] = part


def real_track_set(
    name: str,
    segments: Sequence[RealSegment],
    settings: PipelineSettings,
    radar: Radar,
    seed: int,
    metadata: Mapping[str, Any] | None = None,
) -> TrackSet:
    """A track set of real segments with simulated radar measurements.

    Every segment gets its own noise stream from (seed, segment index), as the tracks of the
    synthetic sets do, so the measurements of a segment do not depend on the other segments.
    """
    if not segments:
        raise ValueError(f"set '{name}' has no segments")
    times = settings.times
    states = np.stack([segment.states for segment in segments])
    measurements = np.stack(
        [
            radar.measure(segment.states[1:], track_generators(seed, index)[1])
            for index, segment in enumerate(segments)
        ]
    )
    turns = [segment.turns for segment in segments]
    phases = np.stack([label_phases(times, track, settings.post_turn_window_s) for track in turns])
    rates = np.stack([segment.turn_rates_dps for segment in segments])
    velocities = states[:, 0, 2:]
    info = {
        **(metadata or {}),
        "name": name,
        "seed": seed,
        "n_tracks": len(segments),
        "n_steps": settings.n_steps,
        "sampling_interval_s": settings.sampling_interval_s,
        "post_turn_window_s": settings.post_turn_window_s,
        "segments": [
            {
                "flight_id": segment.flight_id,
                "source": segment.source,
                "icao24": segment.icao24,
                "callsign": segment.callsign,
                "day": segment.day,
                "start_utc_s": segment.start_utc_s,
                "reference_deg": list(segment.reference_deg),
            }
            for segment in segments
        ],
    }
    return TrackSet(
        name=name,
        times=times,
        initial_states=states[:, 0],
        states=states[:, 1:],
        measurements=measurements,
        turn_rates_dps=np.where(phases == TURN, rates, 0.0),
        phases=phases,
        speeds_mps=np.array([segment.speeds_mps.mean() for segment in segments]),
        initial_headings_deg=np.degrees(np.arctan2(velocities[:, 1], velocities[:, 0])) % 360.0,
        segments=SegmentTable.from_tracks([legs_of(track, settings.segment_s) for track in turns]),
        turns=TurnTable.from_tracks(turns, times),
        metadata=info,
    )
