"""Raw ADS-B points of real flights, as exported from their source.

The points of all flights are stored back to back: the points of flight i are the rows
offsets[i] to offsets[i + 1] - 1, in time order. This module needs only NumPy, because the
real-data environment (requirements-real.txt) writes the file and the main environment reads
it.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from kalman_tracking.files import npz_bytes, write_bytes_atomically
from kalman_tracking.types import BoolArray, FloatArray, IntArray

RAW_FORMAT_VERSION = 1
KNOT_MPS = 1852.0 / 3600.0
_POINT_FIELDS = (
    "time_s",
    "latitude_deg",
    "longitude_deg",
    "altitude_ft",
    "groundspeed_mps",
    "track_deg",
    "onground",
)
_FLIGHT_FIELDS = ("flight_id", "source", "icao24", "callsign")


@dataclass(frozen=True)
class FlightPoints:
    """The raw points of one flight. Missing values are NaN; `onground` is False when the
    source does not say."""

    flight_id: str
    source: str
    icao24: str
    callsign: str
    time_s: FloatArray
    latitude_deg: FloatArray
    longitude_deg: FloatArray
    altitude_ft: FloatArray
    groundspeed_mps: FloatArray
    track_deg: FloatArray
    onground: BoolArray


@dataclass(frozen=True)
class RawFlights:
    """Raw points of many flights.

    Attributes:
        offsets: start row of every flight and the total, shape (n_flights + 1,).
        time_s: UTC time in seconds since 1970-01-01.
        latitude_deg, longitude_deg: WGS 84 position.
        altitude_ft: barometric altitude.
        groundspeed_mps: reported ground speed.
        track_deg: reported ground track, clockwise from north.
        onground: the source flags the point as on the ground.
        flight_id, source, icao24, callsign: one entry per flight.
        metadata: how the file was made (source versions, files read).
    """

    offsets: IntArray
    time_s: FloatArray
    latitude_deg: FloatArray
    longitude_deg: FloatArray
    altitude_ft: FloatArray
    groundspeed_mps: FloatArray
    track_deg: FloatArray
    onground: BoolArray
    flight_id: np.ndarray
    source: np.ndarray
    icao24: np.ndarray
    callsign: np.ndarray
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        n_points = int(self.offsets[-1])
        if self.offsets[0] != 0 or np.any(np.diff(self.offsets) < 0):
            raise ValueError("flight offsets must start at 0 and never decrease")
        for name in _POINT_FIELDS:
            if len(getattr(self, name)) != n_points:
                raise ValueError(f"'{name}' has {len(getattr(self, name))} points, expected {n_points}")
        for name in _FLIGHT_FIELDS:
            if len(getattr(self, name)) != self.n_flights:
                raise ValueError(f"'{name}' has {len(getattr(self, name))} flights, expected {self.n_flights}")

    @property
    def n_flights(self) -> int:
        return len(self.offsets) - 1

    def flight(self, index: int) -> FlightPoints:
        rows = slice(int(self.offsets[index]), int(self.offsets[index + 1]))
        return FlightPoints(
            flight_id=str(self.flight_id[index]),
            source=str(self.source[index]),
            icao24=str(self.icao24[index]),
            callsign=str(self.callsign[index]),
            **{name: getattr(self, name)[rows] for name in _POINT_FIELDS},
        )

    @classmethod
    def from_flights(
        cls, flights: Sequence[FlightPoints], metadata: Mapping[str, Any] | None = None
    ) -> "RawFlights":
        counts = [len(flight.time_s) for flight in flights]

        def joined(name: str, dtype: Any) -> np.ndarray:
            parts = [np.asarray(getattr(flight, name), dtype=dtype) for flight in flights]
            return np.concatenate(parts) if parts else np.zeros(0, dtype=dtype)

        return cls(
            offsets=np.concatenate([[0], np.cumsum(counts)]).astype(np.int64),
            **{name: joined(name, float) for name in _POINT_FIELDS if name != "onground"},
            onground=joined("onground", bool),
            **{name: np.array([getattr(f, name) for f in flights], dtype=str) for name in _FLIGHT_FIELDS},
            metadata=dict(metadata or {}),
        )


def raw_flight_arrays(raw: RawFlights) -> dict[str, np.ndarray]:
    """The arrays stored in the file, by name."""
    metadata = {**raw.metadata, "format_version": RAW_FORMAT_VERSION}
    arrays = {name: getattr(raw, name) for name in ("offsets", *_POINT_FIELDS, *_FLIGHT_FIELDS)}
    # Strings of one fixed width each, so that the file has no pickled objects.
    for name in _FLIGHT_FIELDS:
        arrays[name] = np.asarray(arrays[name], dtype=str)
    arrays["metadata"] = np.array(json.dumps(metadata, sort_keys=True))
    return arrays


def save_raw_flights(raw: RawFlights, path: str | Path) -> bytes:
    """Save raw flights; returns the bytes written."""
    content = npz_bytes(raw_flight_arrays(raw))
    write_bytes_atomically(path, content)
    return content


def load_raw_flights(path: str | Path) -> RawFlights:
    with np.load(path, allow_pickle=False) as stored:
        arrays = {name: stored[name] for name in stored.files}
    metadata = json.loads(arrays.pop("metadata").item())
    if metadata.get("format_version") != RAW_FORMAT_VERSION:
        raise ValueError(f"{path}: unsupported format version {metadata.get('format_version')}")
    metadata.pop("format_version")
    return RawFlights(**arrays, metadata=metadata)
