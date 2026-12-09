"""Saving and loading track sets as npz files.

The files are written byte for byte the same way every time (kalman_tracking.files). Two runs
with the same seed and the same software on the same machine therefore give identical files
with identical SHA-256 sums.
"""

import json
from pathlib import Path

import numpy as np

from kalman_tracking.datasets.synthetic import TrackSet
from kalman_tracking.datasets.tables import SegmentTable, TurnTable
from kalman_tracking.files import npz_bytes, write_bytes_atomically

__all__ = [
    "FORMAT_VERSION",
    "load_track_set",
    "npz_bytes",
    "save_track_set",
    "track_set_arrays",
    "write_bytes_atomically",
]

FORMAT_VERSION = 1


def track_set_arrays(track_set: TrackSet) -> dict[str, np.ndarray]:
    """The arrays stored in the file, by name."""
    segments, turns = track_set.segments, track_set.turns
    metadata = {**track_set.metadata, "name": track_set.name, "format_version": FORMAT_VERSION}
    return {
        "times": track_set.times,
        "initial_states": track_set.initial_states,
        "states": track_set.states,
        "measurements": track_set.measurements,
        "turn_rates_dps": track_set.turn_rates_dps,
        "phases": track_set.phases,
        "speeds_mps": track_set.speeds_mps,
        "initial_headings_deg": track_set.initial_headings_deg,
        "segments_offsets": segments.offsets,
        "segments_durations_s": segments.durations_s,
        "segments_turn_rates_dps": segments.turn_rates_dps,
        "turns_track": turns.track,
        "turns_start_s": turns.start_s,
        "turns_end_s": turns.end_s,
        "turns_turn_rate_dps": turns.turn_rate_dps,
        "turns_first_step": turns.first_step,
        "turns_last_step": turns.last_step,
        "turns_complete": turns.complete,
        "metadata": np.array(json.dumps(metadata, sort_keys=True)),
    }


def save_track_set(track_set: TrackSet, path: str | Path) -> bytes:
    """Save a track set; returns the bytes written."""
    content = npz_bytes(track_set_arrays(track_set))
    write_bytes_atomically(path, content)
    return content


def load_track_set(path: str | Path, n_tracks: int | None = None) -> TrackSet:
    """Load a track set; with n_tracks, only its first n_tracks tracks."""
    with np.load(path, allow_pickle=False) as stored:
        arrays = {name: stored[name] for name in stored.files}
    metadata = json.loads(arrays["metadata"].item())
    if metadata.get("format_version") != FORMAT_VERSION:
        raise ValueError(f"{path}: unsupported format version {metadata.get('format_version')}")
    track_set = TrackSet(
        name=metadata["name"],
        times=arrays["times"],
        initial_states=arrays["initial_states"],
        states=arrays["states"],
        measurements=arrays["measurements"],
        turn_rates_dps=arrays["turn_rates_dps"],
        phases=arrays["phases"],
        speeds_mps=arrays["speeds_mps"],
        initial_headings_deg=arrays["initial_headings_deg"],
        segments=SegmentTable(
            arrays["segments_offsets"],
            arrays["segments_durations_s"],
            arrays["segments_turn_rates_dps"],
        ),
        turns=TurnTable(
            arrays["turns_track"],
            arrays["turns_start_s"],
            arrays["turns_end_s"],
            arrays["turns_turn_rate_dps"],
            arrays["turns_first_step"],
            arrays["turns_last_step"],
            arrays["turns_complete"],
        ),
        metadata={key: value for key, value in metadata.items() if key != "format_version"},
    )
    return track_set if n_tracks is None else track_set.head(n_tracks)
