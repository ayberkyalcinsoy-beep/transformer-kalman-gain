"""Starting a filter from the first measurements of a track."""

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np

from kalman_tracking.filters.base import GaussianState
from kalman_tracking.models.measurement import MeasurementModel, PositionMeasurement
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


class TwoPointInitializer(Initializer):
    """Two-point differencing (Bar-Shalom, Li and Kirubarajan, 2001).

    The estimate after the second measurement has the position of that measurement and the
    velocity (z1 - z0) / T. With measurement noise covariance R, its covariance has the
    blocks R (position), 2 R / T^2 (velocity) and R / T (between the two). After the first
    measurement alone, the estimate is that position with zero velocity, and the velocity
    variance is infinite.

    Args:
        measurement: what the filters assume about the sensor; it must report the position.
        dt_s: sampling interval T of the tracks.
    """

    def __init__(self, measurement: MeasurementModel, dt_s: float) -> None:
        if not isinstance(measurement, PositionMeasurement):
            raise TypeError(
                f"two-point differencing needs a position measurement, got {type(measurement)}"
            )
        if not (math.isfinite(dt_s) and dt_s > 0.0):
            raise ValueError(f"sampling interval must be positive, got {dt_s}")
        noise = measurement.noise_covariance
        t = float(dt_s)
        covariance = np.zeros((STATE_DIM, STATE_DIM))
        covariance[POSITION, POSITION] = noise
        covariance[POSITION, VELOCITY] = noise / t
        covariance[VELOCITY, POSITION] = noise / t
        covariance[VELOCITY, VELOCITY] = 2.0 * noise / t**2
        first = np.zeros((STATE_DIM, STATE_DIM))
        first[POSITION, POSITION] = noise
        first[VELOCITY, VELOCITY] = np.diag([math.inf, math.inf])
        self._dt = t
        self._covariances = np.stack([first, covariance])
        self._covariances.setflags(write=False)

    @property
    def n_measurements(self) -> int:
        return 2

    @property
    def covariance(self) -> FloatArray:
        """Covariance of the estimate after the second measurement, shape (4, 4)."""
        return self._covariances[1]

    def initialize(self, measurements: FloatArray) -> Initialization:
        measurements = np.asarray(measurements, dtype=float)
        if measurements.ndim < 2 or measurements.shape[-2] < 2:
            raise ValueError(f"need at least two measurements, got shape {measurements.shape}")
        first_z, second_z = measurements[..., 0, :], measurements[..., 1, :]
        batch_shape = measurements.shape[:-2]
        first = np.zeros((*batch_shape, STATE_DIM))
        first[..., POSITION] = first_z
        second = np.empty((*batch_shape, STATE_DIM))
        second[..., POSITION] = second_z
        second[..., VELOCITY] = (second_z - first_z) / self._dt
        return Initialization(
            means=np.stack([first, second], axis=-2),
            covariances=np.broadcast_to(self._covariances, (*batch_shape, 2, STATE_DIM, STATE_DIM)),
            state=GaussianState(second, self.covariance),
        )
