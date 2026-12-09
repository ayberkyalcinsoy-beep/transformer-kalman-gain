"""Cleaning the raw points of a flight and finding its continuous stretches."""

from dataclasses import dataclass

import numpy as np

from kalman_tracking.realdata.raw import FlightPoints
from kalman_tracking.types import FloatArray


@dataclass(frozen=True)
class CleanPoints:
    """The kept points of a flight, in time order, and how many of each kind were dropped."""

    time_s: FloatArray
    latitude_deg: FloatArray
    longitude_deg: FloatArray
    dropped_missing: int
    dropped_ground: int
    dropped_same_time: int
    dropped_repeated_position: int


def clean_points(flight: FlightPoints, ground_speed_mps: float) -> CleanPoints:
    """Drop the points that do not describe the flight in the air, in this order:

    1. points without a finite time or position;
    2. ground points: flagged on the ground by the source, or reported slower than
       `ground_speed_mps` (a missing speed does not make a point a ground point);
    3. points with the time of an earlier point (the first one is kept);
    4. repeated positions: a position equal to the one before it. Sources repeat the last
       position until a new one arrives, under a later time than the one it was valid at.
    """
    time = np.asarray(flight.time_s, dtype=float)
    lat = np.asarray(flight.latitude_deg, dtype=float)
    lon = np.asarray(flight.longitude_deg, dtype=float)
    finite = np.isfinite(time) & np.isfinite(lat) & np.isfinite(lon)
    with np.errstate(invalid="ignore"):
        slow = np.asarray(flight.groundspeed_mps, dtype=float) < ground_speed_mps
    ground = finite & (np.asarray(flight.onground, dtype=bool) | slow)
    keep = finite & ~ground
    order = np.flatnonzero(keep)[np.argsort(time[keep], kind="stable")]
    time, lat, lon = time[order], lat[order], lon[order]
    same_time = _differs_not(time)
    time, lat, lon = time[~same_time], lat[~same_time], lon[~same_time]
    repeated = _differs_not(lat) & _differs_not(lon)
    return CleanPoints(
        time_s=time[~repeated],
        latitude_deg=lat[~repeated],
        longitude_deg=lon[~repeated],
        dropped_missing=int(np.count_nonzero(~finite)),
        dropped_ground=int(np.count_nonzero(ground)),
        dropped_same_time=int(np.count_nonzero(same_time)),
        dropped_repeated_position=int(np.count_nonzero(repeated)),
    )


def _differs_not(values: FloatArray) -> np.ndarray:
    """True where a value equals the one before it (never for the first value)."""
    same = np.zeros(len(values), dtype=bool)
    same[1:] = values[1:] == values[:-1]
    return same


def continuous_runs(time_s: FloatArray, max_gap_s: float) -> list[tuple[int, int]]:
    """Index ranges [start, stop) of the stretches whose points are at most `max_gap_s`
    apart; a gap longer than that ends a stretch."""
    if len(time_s) == 0:
        return []
    breaks = np.flatnonzero(np.diff(time_s) > max_gap_s) + 1
    bounds = np.concatenate([[0], breaks, [len(time_s)]])
    return [(int(start), int(stop)) for start, stop in zip(bounds[:-1], bounds[1:], strict=True)]
