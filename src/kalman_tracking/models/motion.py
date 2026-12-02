"""Motion models: how the target state evolves between two radar updates."""

import math
from abc import ABC, abstractmethod

import numpy as np

from kalman_tracking.types import FloatArray


class MotionModel(ABC):
    """Linear discrete-time motion model x[k+1] = F x[k] + w[k], with w[k] ~ N(0, Q).

    An instance is tied to one sampling interval, fixed at construction.
    """

    @property
    @abstractmethod
    def transition_matrix(self) -> FloatArray:
        """State transition matrix F, shape (state_dim, state_dim)."""

    @property
    @abstractmethod
    def process_noise(self) -> FloatArray:
        """Process noise covariance Q, shape (state_dim, state_dim)."""

    @property
    def state_dim(self) -> int:
        """Number of state components."""
        return int(self.transition_matrix.shape[0])


class ConstantVelocity(MotionModel):
    """Constant-velocity (CV) model driven by white-noise acceleration.

    The acceleration is constant during a sampling interval and independent between
    intervals, with standard deviation `accel_std_mps2` on each axis. For the state
    [px, py, vx, vy] and sampling interval T this gives Q = accel_std_mps2^2 * G G^T with
    G = [[T^2/2, 0], [0, T^2/2], [T, 0], [0, T]].
    """

    def __init__(self, dt_s: float, accel_std_mps2: float) -> None:
        if not (math.isfinite(dt_s) and dt_s > 0.0):
            raise ValueError(f"sampling interval must be positive, got {dt_s}")
        if not (math.isfinite(accel_std_mps2) and accel_std_mps2 >= 0.0):
            raise ValueError(f"acceleration std must be non-negative, got {accel_std_mps2}")
        t = float(dt_s)
        self._transition = np.array(
            [[1, 0, t, 0], [0, 1, 0, t], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float
        )
        noise_gain = np.array([[t**2 / 2, 0], [0, t**2 / 2], [t, 0], [0, t]], dtype=float)
        self._process_noise = accel_std_mps2**2 * noise_gain @ noise_gain.T
        self._transition.setflags(write=False)
        self._process_noise.setflags(write=False)

    @property
    def transition_matrix(self) -> FloatArray:
        return self._transition

    @property
    def process_noise(self) -> FloatArray:
        return self._process_noise
