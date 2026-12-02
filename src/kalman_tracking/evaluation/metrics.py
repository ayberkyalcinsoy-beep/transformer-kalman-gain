"""Position-error metrics."""

from dataclasses import dataclass

import numpy as np

from kalman_tracking.state import POSITION
from kalman_tracking.types import BoolArray, FloatArray


def squared_position_error(estimates: FloatArray, truth: FloatArray) -> FloatArray:
    """Squared Euclidean position error in m^2, shape (..., n_steps)."""
    difference = estimates[..., POSITION] - truth[..., POSITION]
    return np.sum(difference**2, axis=-1)


def rmse(squared_errors: FloatArray, step_mask: BoolArray | None = None) -> float:
    """Root mean square error over all tracks and the selected steps."""
    selected = squared_errors if step_mask is None else squared_errors[..., step_mask]
    if selected.size == 0:
        raise ValueError("no steps selected for the RMSE")
    return float(np.sqrt(selected.mean()))


def stepwise_rmse(squared_errors: FloatArray) -> FloatArray:
    """RMSE across tracks at every step, shape (n_steps,)."""
    per_track = squared_errors.reshape(-1, squared_errors.shape[-1])
    return np.sqrt(per_track.mean(axis=0))


@dataclass(frozen=True)
class PeakError:
    """Largest step RMSE and the time at which it occurs."""

    value_m: float
    time_s: float


def peak_error(
    step_rmse: FloatArray, times: FloatArray, step_mask: BoolArray | None = None
) -> PeakError:
    """Largest step RMSE among the selected steps."""
    candidates = step_rmse if step_mask is None else np.where(step_mask, step_rmse, -np.inf)
    index = int(np.argmax(candidates))
    return PeakError(value_m=float(step_rmse[index]), time_s=float(times[index]))


def recovery_time(
    step_rmse: FloatArray,
    times: FloatArray,
    start_time_s: float,
    threshold_m: float,
    consecutive_steps: int = 1,
) -> float | None:
    """Time from `start_time_s` until the step RMSE has dropped below the threshold.

    The error counts as recovered at the first step after `start_time_s` that begins a run
    of `consecutive_steps` steps below `threshold_m`. Returns None if that never happens.
    """
    if consecutive_steps < 1:
        raise ValueError(f"consecutive_steps must be at least 1, got {consecutive_steps}")
    below = (step_rmse < threshold_m) & (times > start_time_s)
    run_length = 0
    for index, is_below in enumerate(below):
        run_length = run_length + 1 if is_below else 0
        if run_length == consecutive_steps:
            return float(times[index - consecutive_steps + 1] - start_time_s)
    return None
