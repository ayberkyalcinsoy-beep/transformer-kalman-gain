"""Reading the readsb traces of the adsb.lol archive (Phase 6 addendum, decision 27).

A day of the archive (github.com/adsblol/globe_history_<year>) is one tar split into parts. It
holds one gzip-compressed JSON trace per aircraft, traces/<xx>/trace_full_<icao>.json. A trace
point is [dt, lat, lon, altitude_ft | "ground" | null, ground speed_kt, track_deg, flags,
vertical rate, aircraft object | null, source type, ...] (readsb README-json.md, "trace
jsons"). Traces are thinned: in level flight readsb saves a point at most every 30 s by
default, more often when the track, speed or altitude changes.

The rules of docs/analiz_plani_faz6_ek.md:
- only the aircraft's own ADS-B positions are kept (source type `adsb_icao`);
- a trace is cut into pieces at a stale point (no position for 20 s before it) and at the start
  of a new leg; each piece becomes one flight of RawFlights;
- points outside the UTC day of the archive, or farther than a radius from a centre, are
  dropped.

The archive is read as a stream: no file is written to disk and nothing in it is executed.
"""

import gzip
import io
import json
import re
import tarfile
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, BinaryIO

import numpy as np

from kalman_tracking.realdata.raw import KNOT_MPS, FlightPoints
from kalman_tracking.types import BoolArray, FloatArray

SOURCE = "adsb.lol"
FLAG_STALE = 1
FLAG_NEW_LEG = 2
EARTH_RADIUS_M = 6_371_008.8  # mean radius; enough to tell 200 km from 201 km
DAY_S = 86_400.0
_TRACE_NAME = re.compile(r"(^|/)traces/[0-9a-f]{2}/trace_full_[0-9a-f~]+\.json$")


class ConcatenatedFile(io.RawIOBase):
    """The parts of a split file, read one after the other as one stream."""

    def __init__(self, paths: Sequence[str | Path]) -> None:
        super().__init__()
        if not paths:
            raise ValueError("no parts given")
        self._paths = [Path(path) for path in paths]
        self._index = 0
        self._current: BinaryIO | None = open(self._paths[0], "rb")

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: Any) -> int:
        view = memoryview(buffer).cast("B")
        while self._current is not None:
            count = self._current.readinto(view)
            if count:
                return count
            self._current.close()
            self._index += 1
            self._current = (
                open(self._paths[self._index], "rb") if self._index < len(self._paths) else None
            )
        return 0

    def close(self) -> None:
        if self._current is not None:
            self._current.close()
            self._current = None
        super().close()


def iter_traces(parts: Sequence[str | Path]) -> Iterator[tuple[str, bytes]]:
    """(member name, raw bytes) of every trace_full file in the tar made of `parts`, in archive
    order. Other members (heatmaps, summaries, links) are skipped."""
    with ConcatenatedFile(parts) as stream, tarfile.open(fileobj=stream, mode="r|") as archive:
        for member in archive:
            if not (member.isfile() and _TRACE_NAME.search(member.name)):
                continue
            handle = archive.extractfile(member)
            if handle is not None:
                yield member.name, handle.read()


def decode_trace(content: bytes) -> Mapping[str, Any]:
    """A trace file as a dict; the archive stores them gzip-compressed, some readers not."""
    if content[:2] == b"\x1f\x8b":
        content = gzip.decompress(content)
    trace = json.loads(content)
    if not isinstance(trace, dict) or "trace" not in trace or "icao" not in trace:
        raise ValueError("not a readsb trace")
    return trace


@dataclass(frozen=True)
class Region:
    """A circle on the Earth: the points within `radius_m` of a centre (great-circle)."""

    latitude_deg: float
    longitude_deg: float
    radius_m: float

    def contains(self, latitude_deg: FloatArray, longitude_deg: FloatArray) -> BoolArray:
        lat0, lon0 = np.radians(self.latitude_deg), np.radians(self.longitude_deg)
        lat, lon = np.radians(latitude_deg), np.radians(longitude_deg)
        half = (
            np.sin((lat - lat0) / 2.0) ** 2
            + np.cos(lat0) * np.cos(lat) * np.sin((lon - lon0) / 2.0) ** 2
        )
        distance = 2.0 * EARTH_RADIUS_M * np.arcsin(np.sqrt(np.clip(half, 0.0, 1.0)))
        return distance <= self.radius_m


@dataclass(frozen=True)
class TracePoints:
    """The points of one trace as arrays (missing numbers are NaN)."""

    icao: str
    time_s: FloatArray
    latitude_deg: FloatArray
    longitude_deg: FloatArray
    altitude_ft: FloatArray
    onground: BoolArray
    groundspeed_mps: FloatArray
    track_deg: FloatArray
    flags: np.ndarray
    source_type: np.ndarray
    callsign: np.ndarray

    @classmethod
    def from_trace(cls, trace: Mapping[str, Any]) -> "TracePoints":
        rows = trace["trace"]
        start = float(trace["timestamp"])

        def column(index: int) -> list[Any]:
            return [row[index] if len(row) > index else None for row in rows]

        def numbers(values: list[Any]) -> FloatArray:
            def number(value: Any) -> float:
                is_number = isinstance(value, int | float) and not isinstance(value, bool)
                return float(value) if is_number else np.nan

            return np.array([number(value) for value in values], dtype=float)

        altitude = column(3)
        aircraft = column(8)
        return cls(
            icao=str(trace["icao"]),
            time_s=start + numbers(column(0)),
            latitude_deg=numbers(column(1)),
            longitude_deg=numbers(column(2)),
            altitude_ft=numbers(altitude),
            onground=np.array([value == "ground" for value in altitude], dtype=bool),
            groundspeed_mps=numbers(column(4)) * KNOT_MPS,
            track_deg=numbers(column(5)),
            flags=np.array([v if isinstance(v, int) else 0 for v in column(6)], dtype=np.int64),
            source_type=np.array([str(v) if v is not None else "" for v in column(9)], dtype=str),
            callsign=np.array(
                [
                    str(a.get("flight", "")).strip() if isinstance(a, dict) else ""
                    for a in aircraft
                ],
                dtype=str,
            ),
        )

    def pieces(self) -> np.ndarray:
        """Piece number of every point: a stale point or the start of a new leg begins a new
        piece (the first point always begins piece 0)."""
        starts = (self.flags & (FLAG_STALE | FLAG_NEW_LEG)) != 0
        if len(starts):
            starts[0] = False
        return np.cumsum(starts)


def day_bounds_s(day: str) -> tuple[float, float]:
    """UTC start and end of a day 'YYYY-MM-DD', in seconds since 1970-01-01."""
    start = datetime.combine(date.fromisoformat(day), datetime.min.time(), UTC).timestamp()
    return start, start + DAY_S


def flights_of_trace(
    trace: Mapping[str, Any],
    day: str,
    region: Region,
    source_types: Sequence[str],
    counts: Counter | None = None,
) -> list[FlightPoints]:
    """The pieces of one trace that keep at least two points after the rules above."""
    points = TracePoints.from_trace(trace)
    counts = counts if counts is not None else Counter()
    start, end = day_bounds_s(day)
    finite = np.isfinite(points.latitude_deg) & np.isfinite(points.longitude_deg)
    in_day = (points.time_s >= start) & (points.time_s < end)
    source = np.isin(points.source_type, list(source_types))
    inside = np.zeros(len(finite), dtype=bool)
    inside[finite] = region.contains(points.latitude_deg[finite], points.longitude_deg[finite])
    keep = finite & in_day & source & inside
    counts.update(
        traces=1,
        points=len(keep),
        points_outside_day=int(np.count_nonzero(finite & ~in_day)),
        points_outside_region=int(np.count_nonzero(finite & in_day & ~inside)),
        points_kept=int(np.count_nonzero(keep)),
    )
    sources = Counter(points.source_type[finite & in_day & inside])
    counts.update({f"source_{name or 'none'}": int(n) for name, n in sources.items()})
    if not np.any(keep):
        return []
    counts.update(traces_kept=1)
    pieces = points.pieces()
    flights = []
    for piece in np.unique(pieces[keep]):
        rows = keep & (pieces == piece)
        if np.count_nonzero(rows) < 2:
            continue
        callsigns = [name for name in points.callsign[pieces == piece] if name]
        flights.append(
            FlightPoints(
                flight_id=f"{points.icao}_{day}_{int(piece)}",
                source=SOURCE,
                icao24=points.icao,
                callsign=callsigns[0] if callsigns else "",
                time_s=points.time_s[rows],
                latitude_deg=points.latitude_deg[rows],
                longitude_deg=points.longitude_deg[rows],
                altitude_ft=points.altitude_ft[rows],
                groundspeed_mps=points.groundspeed_mps[rows],
                track_deg=points.track_deg[rows],
                onground=points.onground[rows],
            )
        )
    counts.update(pieces_kept=len(flights))
    return flights
