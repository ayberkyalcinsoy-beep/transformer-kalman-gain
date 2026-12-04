"""Per-track tables of a track set: the legs flown and the turns."""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from kalman_tracking.simulation import Segment, Turn, turn_windows
from kalman_tracking.types import BoolArray, FloatArray, IntArray


@dataclass(frozen=True)
class SegmentTable:
    """The legs of all tracks, stored back to back.

    The legs of track i are the rows offsets[i] to offsets[i + 1] - 1. Together with the
    speed and the initial state they describe a track completely.
    """

    offsets: IntArray
    durations_s: FloatArray
    turn_rates_dps: FloatArray

    @classmethod
    def from_tracks(cls, segments_per_track: Sequence[Sequence[Segment]]) -> "SegmentTable":
        counts = [len(segments) for segments in segments_per_track]
        flat = [segment for segments in segments_per_track for segment in segments]
        return cls(
            offsets=np.concatenate([[0], np.cumsum(counts)]).astype(np.int64),
            durations_s=np.array([segment.duration_s for segment in flat], dtype=float),
            turn_rates_dps=np.array([segment.turn_rate_dps for segment in flat], dtype=float),
        )

    def of_track(self, track: int) -> tuple[Segment, ...]:
        """The legs of one track, in time order."""
        rows = range(int(self.offsets[track]), int(self.offsets[track + 1]))
        return tuple(
            Segment(float(self.durations_s[row]), float(self.turn_rates_dps[row])) for row in rows
        )

    def turns_of_track(self, track: int) -> tuple[Turn, ...]:
        """Time windows of the turns of one track."""
        return turn_windows(self.of_track(track))

    def head(self, n_tracks: int) -> "SegmentTable":
        """The table of the first n_tracks tracks."""
        stop = int(self.offsets[n_tracks])
        return SegmentTable(
            self.offsets[: n_tracks + 1], self.durations_s[:stop], self.turn_rates_dps[:stop]
        )


@dataclass(frozen=True)
class TurnTable:
    """One row per turn.

    Attributes:
        track: index of the track the turn belongs to.
        start_s, end_s: start and end time of the turn.
        turn_rate_dps: signed rate; positive is a left (counter-clockwise) turn.
        first_step, last_step: indices of the first and the last step inside the turn,
            that is of the steps whose time lies in (start_s, end_s].
        complete: False when the track ends before the turn does.
    """

    track: IntArray
    start_s: FloatArray
    end_s: FloatArray
    turn_rate_dps: FloatArray
    first_step: IntArray
    last_step: IntArray
    complete: BoolArray

    @classmethod
    def from_tracks(
        cls, turns_per_track: Sequence[Sequence[Turn]], times: FloatArray
    ) -> "TurnTable":
        rows = [(track, turn) for track, turns in enumerate(turns_per_track) for turn in turns]
        start = np.array([turn.start_s for _, turn in rows], dtype=float)
        end = np.array([turn.end_s for _, turn in rows], dtype=float)
        return cls(
            track=np.array([track for track, _ in rows], dtype=np.int64),
            start_s=start,
            end_s=end,
            turn_rate_dps=np.array([turn.turn_rate_dps for _, turn in rows], dtype=float),
            first_step=np.searchsorted(times, start, side="right").astype(np.int64),
            last_step=(np.searchsorted(times, end, side="right") - 1).astype(np.int64),
            complete=end < times[-1] - 1e-9,
        )

    def __len__(self) -> int:
        return len(self.track)

    @property
    def seen_whole(self) -> BoolArray:
        """True for the turns that start and end inside their track, whose whole duration is
        therefore known. A turn may be cut by the end of the track, and in data v2 also by
        its start (a track may start in a turn)."""
        return np.asarray(self.complete & (self.start_s > 0.0), dtype=bool)

    def head(self, n_tracks: int) -> "TurnTable":
        """The turns of the first n_tracks tracks."""
        keep = self.track < n_tracks
        return TurnTable(
            self.track[keep],
            self.start_s[keep],
            self.end_s[keep],
            self.turn_rate_dps[keep],
            self.first_step[keep],
            self.last_step[keep],
            self.complete[keep],
        )
