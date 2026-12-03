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


def _check_dt_and_accel(dt_s: float, accel_std_mps2: float) -> None:
    if not (math.isfinite(dt_s) and dt_s > 0.0):
        raise ValueError(f"sampling interval must be positive, got {dt_s}")
    if not (math.isfinite(accel_std_mps2) and accel_std_mps2 >= 0.0):
        raise ValueError(f"acceleration std must be non-negative, got {accel_std_mps2}")


def white_noise_acceleration(dt_s: float, accel_std_mps2: float) -> FloatArray:
    """Process noise Q = accel_std_mps2^2 * G G^T of a piecewise-constant white acceleration.

    The acceleration is constant during a sampling interval T and independent between
    intervals, with standard deviation `accel_std_mps2` on each axis; for the state
    [px, py, vx, vy], G = [[T^2/2, 0], [0, T^2/2], [T, 0], [0, T]].
    """
    t = float(dt_s)
    noise_gain = np.array([[t**2 / 2, 0], [0, t**2 / 2], [t, 0], [0, t]], dtype=float)
    return accel_std_mps2**2 * noise_gain @ noise_gain.T


class _FixedMatrices(MotionModel):
    """A motion model whose F and Q are computed once, at construction."""

    def __init__(self, transition: FloatArray, process_noise: FloatArray) -> None:
        self._transition = transition
        self._process_noise = process_noise
        self._transition.setflags(write=False)
        self._process_noise.setflags(write=False)

    @property
    def transition_matrix(self) -> FloatArray:
        return self._transition

    @property
    def process_noise(self) -> FloatArray:
        return self._process_noise


class ConstantVelocity(_FixedMatrices):
    """Constant-velocity (CV) model driven by white-noise acceleration.

    The acceleration is constant during a sampling interval and independent between
    intervals, with standard deviation `accel_std_mps2` on each axis. For the state
    [px, py, vx, vy] and sampling interval T this gives Q = accel_std_mps2^2 * G G^T with
    G = [[T^2/2, 0], [0, T^2/2], [T, 0], [0, T]].
    """

    def __init__(self, dt_s: float, accel_std_mps2: float) -> None:
        _check_dt_and_accel(dt_s, accel_std_mps2)
        t = float(dt_s)
        transition = np.array([[1, 0, t, 0], [0, 1, 0, t], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)
        super().__init__(transition, white_noise_acceleration(t, accel_std_mps2))


class CoordinatedTurn(_FixedMatrices):
    """Coordinated-turn (CT) model with a known, constant turn rate.

    The speed stays constant and the velocity turns at `turn_rate_dps` degrees per second;
    positive is a left (counter-clockwise) turn, as in the simulator. With w the turn rate
    in rad/s and T the sampling interval,

        F = [[1, 0,  sin(wT)/w,      -(1 - cos(wT))/w],
             [0, 1,  (1 - cos(wT))/w,  sin(wT)/w     ],
             [0, 0,  cos(wT),         -sin(wT)        ],
             [0, 0,  sin(wT),          cos(wT)        ]],

    which moves a target that turns at w exactly (the CT model with known turn rate in Li
    and Jilkov, 2003). The process noise is that of the CV model, Q = accel_std_mps2^2 G G^T;
    it absorbs the difference between w and the rate actually flown. With w = 0 the model is
    the CV model.
    """

    def __init__(self, dt_s: float, turn_rate_dps: float, accel_std_mps2: float) -> None:
        _check_dt_and_accel(dt_s, accel_std_mps2)
        if not math.isfinite(turn_rate_dps):
            raise ValueError(f"turn rate must be finite, got {turn_rate_dps}")
        t = float(dt_s)
        rate = math.radians(turn_rate_dps)
        angle = rate * t
        # sin(wT)/w and (1 - cos(wT))/w, written with sinc so that they stay exact at w = 0.
        sin_over_rate = t * float(np.sinc(angle / math.pi))
        one_minus_cos_over_rate = rate * t**2 / 2 * float(np.sinc(angle / (2 * math.pi))) ** 2
        cos, sin = math.cos(angle), math.sin(angle)
        transition = np.array(
            [
                [1, 0, sin_over_rate, -one_minus_cos_over_rate],
                [0, 1, one_minus_cos_over_rate, sin_over_rate],
                [0, 0, cos, -sin],
                [0, 0, sin, cos],
            ],
            dtype=float,
        )
        super().__init__(transition, white_noise_acceleration(t, accel_std_mps2))
        self._turn_rate_dps = float(turn_rate_dps)

    @property
    def turn_rate_dps(self) -> float:
        """The turn rate the model assumes, in degrees per second; positive is a left turn."""
        return self._turn_rate_dps
