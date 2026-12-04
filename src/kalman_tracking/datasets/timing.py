"""When the turns of a track set start and end (data v2, PLAN.md decision 17).

For one kind of leg (straight legs or turns), the hazard in a bin of elapsed time is the
number of legs that ended in the bin over the time the legs of that kind spent in the bin:
the chance per second that a leg ends, given that it has lasted that long. A straight leg
that ends is a turn that starts. A leg cut by the end of the track does not end.

Without memory (exponential durations) the hazard is the same in every bin, one over the
mean duration. Elapsed time is counted on two clocks:
  - "leg": since the leg began; for the first leg of a track, since the track began, as
    nothing before the track is seen;
  - "track": since the track began.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np

from kalman_tracking.datasets.synthetic import TrackSet
from kalman_tracking.types import BoolArray, FloatArray, IntArray

Clock = Literal["leg", "track"]
CLOCKS: tuple[Clock, ...] = ("leg", "track")
_TIME_TOLERANCE_S = 1e-9


@dataclass(frozen=True)
class Legs:
    """The legs of every track of a set, one row per leg, in time order per track.

    Attributes:
        track: the track of each leg.
        start_s: when the leg begins, counted from the start of its track.
        duration_s: how long the leg lasts inside the track.
        turning: True for a turn, False for a straight leg.
        ended: True when the leg ends before the track does.
        first: True for the first leg of its track.
    """

    track: IntArray
    start_s: FloatArray
    duration_s: FloatArray
    turning: BoolArray
    ended: BoolArray
    first: BoolArray

    @classmethod
    def of(cls, track_set: TrackSet) -> "Legs":
        segments = track_set.segments
        offsets = segments.offsets
        durations = np.asarray(segments.durations_s, dtype=float)
        starts = np.empty_like(durations)
        ends = np.empty_like(durations)
        for track in range(track_set.n_tracks):
            rows = slice(int(offsets[track]), int(offsets[track + 1]))
            ends[rows] = np.cumsum(durations[rows])  # per track, as the trajectory sums them
            starts[rows] = ends[rows] - durations[rows]
        first = np.zeros(len(durations), dtype=bool)
        first[offsets[:-1][np.diff(offsets) > 0]] = True
        return cls(
            track=np.repeat(np.arange(track_set.n_tracks), np.diff(offsets)),
            start_s=starts,
            duration_s=durations,
            turning=np.asarray(segments.turn_rates_dps) != 0.0,
            ended=ends < float(track_set.times[-1]) - _TIME_TOLERANCE_S,
            first=first,
        )


@dataclass(frozen=True)
class Hazard:
    """Leg ends per second of time at risk, by bin of elapsed time.

    Attributes:
        bin_start_s: lower edge of each bin; a bin reaches the next lower edge, the last one
            `last_edge_s` (which may be infinite).
        last_edge_s: upper edge of the last bin.
        exposure_s: time the legs spent in each bin (time at risk).
        ends: number of legs that ended in each bin.
    """

    bin_start_s: FloatArray
    last_edge_s: float
    exposure_s: FloatArray
    ends: IntArray

    @property
    def rate_per_s(self) -> FloatArray:
        """Ends per second at risk; NaN in a bin without time at risk."""
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(self.exposure_s > 0.0, self.ends / self.exposure_s, np.nan)


def bin_edges(bin_s: float, last_edge_s: float, open_end: bool = False) -> FloatArray:
    """Edges 0, bin_s, 2 bin_s, ... up to `last_edge_s`; with `open_end` one more bin
    reaches from there to infinity."""
    if not (np.isfinite(bin_s) and bin_s > 0.0 and np.isfinite(last_edge_s) and last_edge_s > 0.0):
        raise ValueError(f"bins need a positive width and end, got {bin_s} and {last_edge_s}")
    edges = np.arange(0.0, last_edge_s + 0.5 * bin_s, bin_s)
    return np.append(edges, np.inf) if open_end else edges


def hazard(legs: Legs, turning: bool, clock: Clock, edges_s: Sequence[float]) -> Hazard:
    """The hazard of the straight legs (`turning` False) or of the turns, on one clock.

    A bin reaches from one edge, excluded, to the next, included: a leg is at risk until the
    moment it ends, so a leg that ends exactly on an edge ends in the bin that the edge
    closes, where it spent its time at risk.
    """
    edges = np.asarray(edges_s, dtype=float)
    if edges.ndim != 1 or len(edges) < 2 or edges[0] != 0.0 or np.any(np.diff(edges) <= 0.0):
        raise ValueError(f"edges must rise from 0, got {edges_s!r}")
    if clock not in CLOCKS:
        raise ValueError(f"unknown clock '{clock}'; known: {', '.join(CLOCKS)}")
    mine = legs.turning == turning
    if clock == "leg":
        begin = np.zeros(int(np.count_nonzero(mine)))
        finish = legs.duration_s[mine]
    else:
        begin = legs.start_s[mine]
        finish = begin + legs.duration_s[mine]
    lows, highs = edges[:-1], edges[1:]
    overlap = np.minimum(finish[:, None], highs) - np.maximum(begin[:, None], lows)
    exposure = np.clip(overlap, 0.0, None).sum(axis=0)
    index = np.searchsorted(edges, finish[legs.ended[mine]], side="left") - 1
    ends = np.bincount(index[(index >= 0) & (index < len(lows))], minlength=len(lows))
    return Hazard(bin_start_s=lows, last_edge_s=float(edges[-1]), exposure_s=exposure, ends=ends)
