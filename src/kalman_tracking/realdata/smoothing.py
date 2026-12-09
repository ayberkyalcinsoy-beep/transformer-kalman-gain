"""Approximate true positions and velocities from ADS-B points (PLAN.md, Faz 6, step 4).

The points are interpolated linearly to a uniform grid and smoothed lightly with a
Savitzky-Golay filter (a moving least-squares fit of a low-order polynomial), whose first
derivative gives the velocity. ADS-B time stamps are often whole seconds, so the position
error is mostly along the track (up to half a second of flight); the smoothing averages it.
"""

from dataclasses import dataclass

import numpy as np
from scipy.signal import savgol_filter

from kalman_tracking.types import FloatArray


@dataclass(frozen=True)
class Smoothing:
    """Savitzky-Golay smoothing on a grid of `step_s` seconds.

    Attributes:
        step_s: grid spacing of the interpolation.
        window_s: length of the fitting window; an odd number of grid steps.
        polyorder: order of the fitted polynomial.
    """

    step_s: float
    window_s: float
    polyorder: int

    def __post_init__(self) -> None:
        if not self.step_s > 0.0:
            raise ValueError(f"grid step must be positive, got {self.step_s}")
        points = self.window_s / self.step_s
        if abs(points - round(points)) > 1e-9 or round(points) % 2 == 0:
            raise ValueError(f"the window must be an odd number of grid steps, got {points:g}")
        if not 0 <= self.polyorder < round(points):
            raise ValueError(f"polynomial order must be in [0, {round(points) - 1}]")

    @property
    def window_points(self) -> int:
        return round(self.window_s / self.step_s)

    @property
    def margin_s(self) -> float:
        """Half a window: a grid point this far from the ends of the data has a full window."""
        return (self.window_points - 1) / 2 * self.step_s

    def apply(
        self, time_s: FloatArray, positions_m: FloatArray, grid_s: FloatArray
    ) -> tuple[FloatArray, FloatArray]:
        """Smoothed positions and velocities on `grid_s`, shapes (len(grid_s), 2).

        `grid_s` must be uniform with spacing `step_s` and lie inside the time span of the
        points; positions are interpolated linearly between the points.
        """
        if len(grid_s) < self.window_points:
            raise ValueError(f"need at least {self.window_points} grid points, got {len(grid_s)}")
        if not np.allclose(np.diff(grid_s), self.step_s):
            raise ValueError(f"the grid must have a spacing of {self.step_s} s")
        if grid_s[0] < time_s[0] or grid_s[-1] > time_s[-1]:
            raise ValueError("the grid must lie inside the time span of the points")
        on_grid = np.column_stack(
            [np.interp(grid_s, time_s, positions_m[:, axis]) for axis in range(2)]
        )
        window, order = self.window_points, self.polyorder
        positions = savgol_filter(on_grid, window, order, axis=0, mode="interp")
        velocities = savgol_filter(
            on_grid, window, order, deriv=1, delta=self.step_s, axis=0, mode="interp"
        )
        return positions, velocities


def heading_rate_dps(velocities_mps: FloatArray, step_s: float) -> FloatArray:
    """Rate of change of the direction of motion, degrees per second; positive is a left
    (counter-clockwise) turn, as in the simulator."""
    heading = np.unwrap(np.arctan2(velocities_mps[:, 1], velocities_mps[:, 0]))
    return np.degrees(np.gradient(heading, step_s))


def path_residuals(
    time_s: FloatArray,
    positions_m: FloatArray,
    grid_s: FloatArray,
    smoothed_m: FloatArray,
    velocities_mps: FloatArray,
) -> tuple[FloatArray, FloatArray]:
    """Offset of every raw point from the smoothed path, split into the part along the
    direction of motion and the part across it (positive to the left). Smoothing that
    flattens a turn shows in the part across."""
    at_points = np.column_stack(
        [np.interp(time_s, grid_s, smoothed_m[:, axis]) for axis in range(2)]
    )
    direction = np.column_stack(
        [np.interp(time_s, grid_s, velocities_mps[:, axis]) for axis in range(2)]
    )
    direction /= np.linalg.norm(direction, axis=1, keepdims=True)
    offset = positions_m - at_points
    along = offset[:, 0] * direction[:, 0] + offset[:, 1] * direction[:, 1]
    across = -offset[:, 0] * direction[:, 1] + offset[:, 1] * direction[:, 0]
    return along, across
