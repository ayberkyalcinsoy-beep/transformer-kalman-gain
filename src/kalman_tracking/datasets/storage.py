"""Saving and loading track sets as npz files.

The files are written byte for byte the same way every time: arrays in name order, no
compression and a fixed date in the zip headers. Two runs with the same seed and the same
software on the same machine therefore give identical files with identical SHA-256 sums.
"""

import io
import json
import os
import zipfile
from collections.abc import Mapping
from pathlib import Path

import numpy as np

from kalman_tracking.datasets.synthetic import TrackSet
from kalman_tracking.datasets.tables import SegmentTable, TurnTable

FORMAT_VERSION = 1
_ZIP_DATE = (1980, 1, 1, 0, 0, 0)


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


def npz_bytes(arrays: Mapping[str, np.ndarray]) -> bytes:
    """Deterministic npz file content for the given arrays."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name in sorted(arrays):
            info = zipfile.ZipInfo(f"{name}.npy", date_time=_ZIP_DATE)
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            with archive.open(info, "w", force_zip64=True) as stream:
                # np.asarray keeps 0-d arrays 0-d (np.ascontiguousarray would make them 1-d).
                np.lib.format.write_array(
                    stream, np.asarray(arrays[name], order="C"), allow_pickle=False
                )
    return buffer.getvalue()


def write_bytes_atomically(path: str | Path, content: bytes) -> None:
    """Write a file so that it is never left half written."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(content)
    os.replace(temporary, path)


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
