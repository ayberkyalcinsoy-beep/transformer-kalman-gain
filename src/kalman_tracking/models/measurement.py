"""Measurement models: what the sensor reports about the target state."""

import math
from abc import ABC, abstractmethod

import numpy as np

from kalman_tracking.state import POSITION, STATE_DIM
from kalman_tracking.types import FloatArray


class MeasurementModel(ABC):
    """Measurement model z[k] = h(x[k]) + v[k], with v[k] ~ N(0, R)."""

    @property
    @abstractmethod
    def noise_covariance(self) -> FloatArray:
        """Measurement noise covariance R, shape (measurement_dim, measurement_dim)."""

    @abstractmethod
    def observe(self, states: FloatArray) -> FloatArray:
        """Noise-free measurement h(x) for states of shape (..., state_dim)."""

    @abstractmethod
    def jacobian(self, states: FloatArray) -> FloatArray:
        """Jacobian H = dh/dx at the given states.

        Shape (..., measurement_dim, state_dim), or (measurement_dim, state_dim) when H
        does not depend on the state.
        """

    def residual(self, measurements: FloatArray, predicted: FloatArray) -> FloatArray:
        """Innovation z - h(x). Models with angles override this to wrap the difference."""
        return measurements - predicted

    def normalize(self, measurements: FloatArray) -> FloatArray:
        """Measurements as the sensor reports them, e.g. with angles in [-pi, pi). The radar
        simulator applies this after adding the noise; by default it changes nothing."""
        return measurements

    @property
    def measurement_dim(self) -> int:
        """Number of measurement components."""
        return int(self.noise_covariance.shape[0])


class PositionConversion(ABC):
    """A measurement that can be turned into a Cartesian position: what the two-point start
    of the filters needs (`TwoPointInitializer`)."""

    @abstractmethod
    def position_of(self, measurements: FloatArray) -> tuple[FloatArray, FloatArray]:
        """The positions (..., 2) the measurements (..., measurement_dim) point to, and the
        covariances (..., 2, 2) of their errors; the covariance may be one (2, 2) matrix
        shared by all (`fixed_position_covariance`)."""

    @property
    def fixed_position_covariance(self) -> FloatArray | None:
        """The covariance (2, 2) of every converted position when it does not depend on the
        measurement, else None."""
        return None


def wrap_angle(angles: FloatArray) -> FloatArray:
    """Angles in radians taken to [-pi, pi). A difference of two bearings near +-180 deg
    would otherwise jump by 360 deg (PLAN.md, Faz 7)."""
    return np.mod(np.asarray(angles, dtype=float) + math.pi, 2.0 * math.pi) - math.pi


class PositionMeasurement(MeasurementModel, PositionConversion):
    """The sensor reports the Cartesian position with independent noise on each axis."""

    def __init__(self, noise_std_m: float) -> None:
        if not (math.isfinite(noise_std_m) and noise_std_m > 0.0):
            raise ValueError(f"measurement noise std must be positive, got {noise_std_m}")
        self._jacobian = np.zeros((2, STATE_DIM))
        self._jacobian[0, 0] = self._jacobian[1, 1] = 1.0
        self._noise_covariance = noise_std_m**2 * np.eye(2)
        self._jacobian.setflags(write=False)
        self._noise_covariance.setflags(write=False)

    @property
    def noise_covariance(self) -> FloatArray:
        return self._noise_covariance

    def observe(self, states: FloatArray) -> FloatArray:
        return np.asarray(states, dtype=float)[..., POSITION]

    def jacobian(self, states: FloatArray) -> FloatArray:
        return self._jacobian

    def position_of(self, measurements: FloatArray) -> tuple[FloatArray, FloatArray]:
        return np.array(measurements, dtype=float), self._noise_covariance

    @property
    def fixed_position_covariance(self) -> FloatArray:
        return self._noise_covariance


class RangeBearingMeasurement(MeasurementModel, PositionConversion):
    """A radar at the origin reports the range r = sqrt(px^2 + py^2) and the bearing
    theta = atan2(py, px) of the target: the angle from the x axis (east), counterclockwise,
    in radians in [-pi, pi). The noise is independent between the two (PLAN.md, Faz 7).

    The model is not linear; the filters linearise it around their prediction (EKF). Its
    Jacobian has no limit at the radar itself, where no track passes.
    """

    def __init__(self, range_std_m: float, bearing_std_deg: float) -> None:
        for name, value in (("range std", range_std_m), ("bearing std", bearing_std_deg)):
            if not (math.isfinite(value) and value > 0.0):
                raise ValueError(f"{name} must be positive, got {value}")
        self._range_std_m = float(range_std_m)
        self._bearing_std_rad = math.radians(float(bearing_std_deg))
        self._noise_covariance = np.diag([self._range_std_m**2, self._bearing_std_rad**2])
        self._noise_covariance.setflags(write=False)

    @property
    def range_std_m(self) -> float:
        return self._range_std_m

    @property
    def bearing_std_rad(self) -> float:
        return self._bearing_std_rad

    @property
    def noise_covariance(self) -> FloatArray:
        return self._noise_covariance

    def observe(self, states: FloatArray) -> FloatArray:
        states = np.asarray(states, dtype=float)
        east, north = states[..., 0], states[..., 1]
        return np.stack([np.hypot(east, north), np.arctan2(north, east)], axis=-1)

    def jacobian(self, states: FloatArray) -> FloatArray:
        states = np.asarray(states, dtype=float)
        east, north = states[..., 0], states[..., 1]
        squared = east**2 + north**2
        distance = np.sqrt(squared)
        jacobian = np.zeros((*states.shape[:-1], 2, states.shape[-1]))
        jacobian[..., 0, 0] = east / distance
        jacobian[..., 0, 1] = north / distance
        jacobian[..., 1, 0] = -north / squared
        jacobian[..., 1, 1] = east / squared
        return jacobian

    def residual(self, measurements: FloatArray, predicted: FloatArray) -> FloatArray:
        difference = np.asarray(measurements, dtype=float) - predicted
        difference[..., 1] = wrap_angle(difference[..., 1])
        return difference

    def normalize(self, measurements: FloatArray) -> FloatArray:
        measurements = np.array(measurements, dtype=float)
        measurements[..., 1] = wrap_angle(measurements[..., 1])
        return measurements

    def position_of(self, measurements: FloatArray) -> tuple[FloatArray, FloatArray]:
        """The position r (cos theta, sin theta) and the covariance J R J^T of its error, with
        J the Jacobian of that conversion at the measurement. With a bearing std of 0.2 deg
        the bias of the conversion (a factor exp(-std^2 / 2) on the range) is below 1e-5 and
        is left out."""
        measurements = np.asarray(measurements, dtype=float)
        distance, bearing = measurements[..., 0], measurements[..., 1]
        cos, sin = np.cos(bearing), np.sin(bearing)
        positions = np.stack([distance * cos, distance * sin], axis=-1)
        conversion = np.empty((*measurements.shape[:-1], 2, 2))
        conversion[..., 0, 0] = cos
        conversion[..., 0, 1] = -distance * sin
        conversion[..., 1, 0] = sin
        conversion[..., 1, 1] = distance * cos
        covariances = conversion @ self._noise_covariance @ conversion.swapaxes(-1, -2)
        return positions, covariances
