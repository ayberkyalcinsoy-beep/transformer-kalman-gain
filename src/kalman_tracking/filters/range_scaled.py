"""The fixed-gain filter of the range and bearing stage: K0 of the learned filters there.

With a position measurement, K0 is one settled Kalman gain (`steady_state_gain`). With a
range and a bearing it cannot be one: the bearing noise, in metres across the line of sight,
grows with the distance (PLAN.md, Faz 7). Near the prediction the measurement is linear in a
local frame turned to the radar:

    radial        nu_r = z_r - r^                   noise std  sigma_r
    cross-range   nu_c = r^ wrap(z_theta - theta^)  noise std  r^ sigma_theta

and the motion model (constant velocity, white acceleration, the same on every axis) is the
same in any turned frame. Each axis is then a one-dimensional constant-velocity filter with
its own noise, whose settled gain is the alpha-beta gain [alpha, beta / T] of its tracking
index (`alpha_beta_gains`). K0 is that gain on both axes, computed at every step for the
predicted distance r^. The update is made in the local frame and turned back.
"""

import math

import numpy as np

from kalman_tracking.filters.base import GaussianState, StateEstimator, batch_shape_of
from kalman_tracking.models.measurement import RangeBearingMeasurement, wrap_angle
from kalman_tracking.models.motion import ConstantVelocity
from kalman_tracking.state import POSITION, STATE_DIM, VELOCITY
from kalman_tracking.types import FloatArray

# The cross-range noise std is kept above this, so that K0 stays finite at the radar itself.
MIN_NOISE_STD_M = 1.0


def alpha_beta_gains(tracking_index: FloatArray) -> tuple[FloatArray, FloatArray]:
    """The settled gains (alpha, beta) of a one-dimensional constant-velocity Kalman filter
    with white-noise acceleration, from its tracking index lambda = sigma_a T^2 / sigma_z
    (Bar-Shalom, Li and Kirubarajan, 2001, Section 6.5). The position gain is alpha and the
    velocity gain beta / T.

    The book gives alpha = -(l^2 + 8 l - (l + 4) s) / 8 and beta = (l^2 + 4 l - l s) / 4,
    with s = sqrt(l^2 + 8 l). The same values written without the differences of nearly
    equal numbers: alpha = 4 l s / (s + l)^2, beta = 8 l^2 / (s + l)^2.
    """
    index = np.asarray(tracking_index, dtype=float)
    root = np.sqrt(index**2 + 8.0 * index)
    total = (root + index) ** 2
    return 4.0 * index * root / total, 8.0 * index**2 / total


def range_scaled_gain(
    distance_m: FloatArray, accel_std_mps2: float, dt_s: float, measurement: RangeBearingMeasurement
) -> FloatArray:
    """K0 in the local frame of the radar, (..., 4, 2), for predicted distances (...).

    The rows are the radial and cross-range positions and velocities, the columns the
    radial and cross-range innovations in metres.
    """
    distance = np.asarray(distance_m, dtype=float)
    noise = np.stack(
        [
            np.full(distance.shape, measurement.range_std_m),
            np.maximum(distance * measurement.bearing_std_rad, MIN_NOISE_STD_M),
        ],
        axis=-1,
    )
    alpha, beta = alpha_beta_gains(accel_std_mps2 * dt_s**2 / noise)
    gain = np.zeros((*distance.shape, STATE_DIM, 2))
    for axis in (0, 1):
        gain[..., axis, axis] = alpha[..., axis]
        gain[..., 2 + axis, axis] = beta[..., axis] / dt_s
    return gain


def to_local(vectors: FloatArray, cos: FloatArray, sin: FloatArray) -> FloatArray:
    """Pairs of (east, north) components, (..., 2), in the frame turned to the radar:
    (radial, cross-range) for the bearing with this cosine and sine (...)."""
    east, north = vectors[..., 0], vectors[..., 1]
    return np.stack([cos * east + sin * north, -sin * east + cos * north], axis=-1)


def to_cartesian(vectors: FloatArray, cos: FloatArray, sin: FloatArray) -> FloatArray:
    """The inverse of `to_local`."""
    radial, cross = vectors[..., 0], vectors[..., 1]
    return np.stack([cos * radial - sin * cross, sin * radial + cos * cross], axis=-1)


class RangeScaledGainFilter(StateEstimator):
    """The constant-velocity filter with the gain K0 of the module docstring at every step:
    the learned filters of the range and bearing stage before training.

    It does not track a covariance; the covariance of `initial` is not used.
    """

    def __init__(
        self, accel_std_mps2: float, dt_s: float, measurement: RangeBearingMeasurement
    ) -> None:
        if not isinstance(measurement, RangeBearingMeasurement):
            raise TypeError(f"needs a range and bearing measurement, got {type(measurement)}")
        if not (math.isfinite(accel_std_mps2) and accel_std_mps2 > 0.0):
            raise ValueError(f"acceleration std must be positive, got {accel_std_mps2}")
        self._motion = ConstantVelocity(dt_s=dt_s, accel_std_mps2=accel_std_mps2)
        self._accel_std = float(accel_std_mps2)
        self._dt = float(dt_s)
        self._measurement = measurement

    def estimate(self, measurements: FloatArray, initial: GaussianState) -> FloatArray:
        measurements = np.asarray(measurements, dtype=float)
        n_steps = measurements.shape[-2]
        batch_shape = batch_shape_of(measurements, initial)
        transition = self._motion.transition_matrix
        model = self._measurement
        means = np.empty((*batch_shape, n_steps, STATE_DIM))
        mean = np.broadcast_to(np.asarray(initial.mean, dtype=float), (*batch_shape, STATE_DIM))
        for step in range(n_steps):
            predicted = mean @ transition.T
            distance, bearing = np.moveaxis(model.observe(predicted), -1, 0)
            measurement = measurements[..., step, :]
            innovation = np.stack(
                [measurement[..., 0] - distance, distance * wrap_angle(measurement[..., 1] - bearing)],
                axis=-1,
            )
            gain = range_scaled_gain(distance, self._accel_std, self._dt, model)
            local = (gain @ innovation[..., None])[..., 0]
            cos, sin = np.cos(bearing), np.sin(bearing)
            mean = np.array(predicted)
            mean[..., POSITION] += to_cartesian(local[..., POSITION], cos, sin)
            mean[..., VELOCITY] += to_cartesian(local[..., VELOCITY], cos, sin)
            means[..., step, :] = mean
        return means
