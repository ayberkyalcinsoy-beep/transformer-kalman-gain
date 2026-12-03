"""Synthetic track sets: simulated flights with noisy radar measurements."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

import numpy as np

from kalman_tracking.datasets.labels import label_phases
from kalman_tracking.datasets.tables import SegmentTable, TurnTable
from kalman_tracking.simulation import Radar, Trajectory, TrajectoryGenerator
from kalman_tracking.types import FloatArray, LabelArray

RngMode = Literal["per_track", "sequential"]
RNG_MODES = ("per_track", "sequential")


@dataclass(frozen=True)
class TrackSet:
    """Simulated tracks with noisy measurements.

    Step k of every track is at time times[k] = (k + 1) * T: the first measurement comes one
    sampling interval after the start. Per-step arrays have shape (n_tracks, n_steps, ...).
    The true state at t = 0 is kept in `initial_states`.

    Attributes:
        name: name of the set, e.g. "train".
        times: step times in seconds, shape (n_steps,).
        initial_states: true state [px, py, vx, vy] at t = 0, shape (n_tracks, 4).
        states: true states, shape (n_tracks, n_steps, 4).
        measurements: noisy radar measurements, shape (n_tracks, n_steps, 2).
        turn_rates_dps: turn rate flown up to each step, signed, shape (n_tracks, n_steps).
        phases: phase label of each step (see `labels`), shape (n_tracks, n_steps).
        speeds_mps: constant speed of each track, shape (n_tracks,).
        initial_headings_deg: heading at t = 0 of each track, shape (n_tracks,).
        segments: the legs flown by each track.
        turns: one row per turn.
        metadata: how the set was made (seed, configuration, ...).
    """

    name: str
    times: FloatArray
    initial_states: FloatArray
    states: FloatArray
    measurements: FloatArray
    turn_rates_dps: FloatArray
    phases: LabelArray
    speeds_mps: FloatArray
    initial_headings_deg: FloatArray
    segments: SegmentTable
    turns: TurnTable
    metadata: Mapping[str, Any] = field(default_factory=dict)

    @property
    def n_tracks(self) -> int:
        return int(self.states.shape[0])

    @property
    def n_steps(self) -> int:
        return int(self.states.shape[1])

    def head(self, n_tracks: int) -> "TrackSet":
        """The first n_tracks tracks, e.g. the nested training subsets of 1,000 and 3,000."""
        if not 1 <= n_tracks <= self.n_tracks:
            raise ValueError(f"expected 1 to {self.n_tracks} tracks, got {n_tracks}")
        return TrackSet(
            name=self.name,
            times=self.times,
            initial_states=self.initial_states[:n_tracks],
            states=self.states[:n_tracks],
            measurements=self.measurements[:n_tracks],
            turn_rates_dps=self.turn_rates_dps[:n_tracks],
            phases=self.phases[:n_tracks],
            speeds_mps=self.speeds_mps[:n_tracks],
            initial_headings_deg=self.initial_headings_deg[:n_tracks],
            segments=self.segments.head(n_tracks),
            turns=self.turns.head(n_tracks),
            metadata={**self.metadata, "n_tracks": n_tracks},
        )


@dataclass(frozen=True)
class DatasetSpec:
    """Everything needed to simulate one track set.

    `rng_mode` "per_track" gives every track its own random streams (see
    `track_generators`). "sequential" draws everything from one generator seeded with
    `seed`, in track order; the fixed scenario uses it to repeat the noise of the proposal's
    preliminary simulation exactly.
    """

    name: str
    generator: TrajectoryGenerator
    radar: Radar
    n_tracks: int
    seed: int
    post_turn_window_s: float
    rng_mode: RngMode = "per_track"
    metadata: Mapping[str, Any] = field(default_factory=dict)


def track_generators(seed: int, track: int) -> tuple[np.random.Generator, np.random.Generator]:
    """The two random streams of one track: (trajectory, measurement noise).

    They depend only on the seed and the track index, so the first n tracks of a set are
    the same whatever the number of tracks generated.
    """
    trajectory, noise = (
        np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(track, stream)))
        for stream in (0, 1)
    )
    return trajectory, noise


def _streams(spec: DatasetSpec) -> Iterator[tuple[np.random.Generator, np.random.Generator]]:
    if spec.rng_mode == "sequential":
        shared = np.random.default_rng(spec.seed)
        for _ in range(spec.n_tracks):
            yield shared, shared
    else:
        for track in range(spec.n_tracks):
            yield track_generators(spec.seed, track)


def simulate_track_set(spec: DatasetSpec) -> TrackSet:
    """Simulate the tracks of a set and measure them with the radar."""
    if spec.n_tracks < 1:
        raise ValueError(f"a set needs at least one track, got {spec.n_tracks}")
    if spec.rng_mode not in RNG_MODES:
        raise ValueError(f"unknown rng mode '{spec.rng_mode}'; known: {', '.join(RNG_MODES)}")
    trajectories: list[Trajectory] = []
    measurements: list[FloatArray] = []
    for trajectory_rng, noise_rng in _streams(spec):
        trajectory = spec.generator.generate(trajectory_rng)
        trajectories.append(trajectory)
        measurements.append(spec.radar.measure(trajectory.states[1:], noise_rng))
    return _assemble(spec, trajectories, measurements)


def _assemble(
    spec: DatasetSpec, trajectories: list[Trajectory], measurements: list[FloatArray]
) -> TrackSet:
    times = np.array(trajectories[0].times[1:])
    for trajectory in trajectories:
        if not np.array_equal(trajectory.times[1:], times):
            raise ValueError("all tracks of a set must share the same sample times")
    turns = [trajectory.turns for trajectory in trajectories]
    metadata = {
        **spec.metadata,
        "name": spec.name,
        "seed": spec.seed,
        "rng_mode": spec.rng_mode,
        "n_tracks": spec.n_tracks,
        "n_steps": len(times),
        "sampling_interval_s": float(times[0]),
        "post_turn_window_s": spec.post_turn_window_s,
    }
    return TrackSet(
        name=spec.name,
        times=times,
        initial_states=np.stack([trajectory.states[0] for trajectory in trajectories]),
        states=np.stack([trajectory.states[1:] for trajectory in trajectories]),
        measurements=np.stack(measurements),
        turn_rates_dps=np.stack([trajectory.turn_rates_dps[1:] for trajectory in trajectories]),
        phases=np.stack([label_phases(times, track, spec.post_turn_window_s) for track in turns]),
        speeds_mps=np.array([trajectory.speed_mps for trajectory in trajectories]),
        initial_headings_deg=np.array(
            [trajectory.initial_heading_deg for trajectory in trajectories]
        ),
        segments=SegmentTable.from_tracks([trajectory.segments for trajectory in trajectories]),
        turns=TurnTable.from_tracks(turns, times),
        metadata=metadata,
    )
