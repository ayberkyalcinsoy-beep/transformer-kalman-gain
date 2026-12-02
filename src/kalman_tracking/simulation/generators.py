"""Trajectory generators: the sources of ground-truth trajectories."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

import numpy as np

from kalman_tracking.simulation.trajectory import Segment, Trajectory, simulate_segments


class TrajectoryGenerator(ABC):
    """Produces ground-truth trajectories."""

    @abstractmethod
    def generate(self, rng: np.random.Generator) -> Trajectory:
        """Return one trajectory, drawing any random choices from the given generator."""


class FixedScenarioGenerator(TrajectoryGenerator):
    """Always returns the same trajectory, built from a fixed list of segments."""

    def __init__(
        self,
        segments: Sequence[Segment],
        speed_mps: float,
        dt_s: float,
        initial_position_m: tuple[float, float] = (0.0, 0.0),
        initial_heading_deg: float = 0.0,
    ) -> None:
        # Built once, so an invalid scenario fails at construction time.
        self._trajectory = simulate_segments(
            segments, speed_mps, dt_s, initial_position_m, initial_heading_deg
        )

    def generate(self, rng: np.random.Generator) -> Trajectory:
        # Deterministic: no random numbers are drawn.
        return self._trajectory
