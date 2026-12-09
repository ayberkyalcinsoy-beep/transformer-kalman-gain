"""Starting a filter from the first measurements of a track."""

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np

from kalman_tracking.filters.base import GaussianState
from kalman_tracking.models.measurement import MeasurementModel, PositionConversion
from kalman_tracking.state import POSITION, STATE_DIM, VELOCITY
from kalman_tracking.types import FloatArray


@dataclass(frozen=True)
class Initialization:
    """The start of a track: estimates for its first steps and the state to filter on from.

    Attributes:
        means: estimates for the steps whose measurements were used, shape (..., n, state_dim).
        covariances: their covariances, shape (..., n, state_dim, state_dim). An infinite
            variance marks a component that the measurements say nothing about yet.
        state: the estimate after the last of these measurements; filtering continues from it.
    """

    means: FloatArray
    covariances: FloatArray
    state: GaussianState


class Initializer(ABC):
    """Builds the starting estimate of every track from its first measurements."""

    @property
    @abstractmethod
    def n_measurements(self) -> int:
        """How many measurements the start uses."""

    @abstractmethod
    def initialize(self, measurements: FloatArray) -> Initialization:
        """Start from the first `n_measurements` measurements of shape
        (..., n_steps, measurement_dim)."""


def two_point_covariances(first: FloatArray, second: FloatArray, dt_s: float) -> FloatArray:
    """Covariances (..., 2, 4, 4) of the two-point start from the covariances R0 and R1
    (..., 2, 2) of the two measured positions.

    After the first measurement: R0 on the position, an infinite velocity variance. After
    the second: the blocks R1 (position), R1 / T (between the two) and (R0 + R1) / T^2
    (velocity). With R0 = R1 = R these are R, R / T and 2 R / T^2.
    """
    first, second = np.asarray(first, dtype=float), np.asarray(second, dtype=float)
    shape = np.broadcast_shapes(first.shape, second.shape)[:-2]
    covariances = np.zeros((*shape, 2, STATE_DIM, STATE_DIM))
    covariances[..., 0, POSITION, POSITION] = first
    covariances[..., 0, VELOCITY, VELOCITY] = np.diag([math.inf, math.inf])
    covariances[..., 1, POSITION, POSITION] = second
    covariances[..., 1, POSITION, VELOCITY] = second / dt_s
    covariances[..., 1, VELOCITY, POSITION] = second / dt_s
    covariances[..., 1, VELOCITY, VELOCITY] = (first + second) / dt_s**2
    return covariances


class TwoPointInitializer(Initializer):
    """Two-point differencing (Bar-Shalom, Li and Kirubarajan, 2001).

    Each of the first two measurements is turned into a position (`PositionConversion`).
    The estimate after the second measurement has the second position and the velocity
    (p1 - p0) / T; its covariance follows from those of the two positions
    (`two_point_covariances`). After the first measurement alone, the estimate is that
    position with zero velocity, and the velocity variance is infinite.

    A position measurement has the same covariance R for every track, so all tracks share
    one covariance. A range and a bearing give a position whose covariance depends on where
    the target is, so every track has its own.

    Args:
        measurement: what the filters assume about the sensor.
        dt_s: sampling interval T of the tracks.
    """

    def __init__(self, measurement: MeasurementModel, dt_s: float) -> None:
        if not isinstance(measurement, PositionConversion):
            raise TypeError(
                f"two-point differencing needs measurements that give a position, "
                f"got {type(measurement)}"
            )
        if not (math.isfinite(dt_s) and dt_s > 0.0):
            raise ValueError(f"sampling interval must be positive, got {dt_s}")
        self._measurement = measurement
        self._dt = float(dt_s)
        fixed = measurement.fixed_position_covariance
        self._covariances = None if fixed is None else two_point_covariances(fixed, fixed, self._dt)
        if self._covariances is not None:
            self._covariances.setflags(write=False)

    @property
    def n_measurements(self) -> int:
        return 2

    @property
    def covariance(self) -> FloatArray:
        """Covariance of the estimate after the second measurement, shape (4, 4), shared by
        all tracks; only for measurements whose position covariance is fixed."""
        if self._covariances is None:
            raise ValueError("this start gives every track its own covariance")
        return self._covariances[1]

    def initialize(self, measurements: FloatArray) -> Initialization:
        measurements = np.asarray(measurements, dtype=float)
        if measurements.ndim < 2 or measurements.shape[-2] < 2:
            raise ValueError(f"need at least two measurements, got shape {measurements.shape}")
        first_z, first_covariance = self._measurement.position_of(measurements[..., 0, :])
        second_z, second_covariance = self._measurement.position_of(measurements[..., 1, :])
        batch_shape = measurements.shape[:-2]
        first = np.zeros((*batch_shape, STATE_DIM))
        first[..., POSITION] = first_z
        second = np.empty((*batch_shape, STATE_DIM))
        second[..., POSITION] = second_z
        second[..., VELOCITY] = (second_z - first_z) / self._dt
        shared = self._covariances
        if shared is None:
            own = two_point_covariances(first_covariance, second_covariance, self._dt)
            covariances, state_covariance = own, own[..., 1, :, :]
        else:
            covariances, state_covariance = shared, shared[1]
        return Initialization(
            means=np.stack([first, second], axis=-2),
            covariances=np.broadcast_to(covariances, (*batch_shape, 2, STATE_DIM, STATE_DIM)),
            state=GaussianState(second, state_covariance),
        )
