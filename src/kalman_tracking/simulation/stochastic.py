"""Tracks drawn from a linear-Gaussian motion model itself.

Used only for the matched-model check: on such data the Kalman filter is the optimal
estimator, so its actual errors must agree with the covariance it computes.
"""

import numpy as np

from kalman_tracking.models.motion import MotionModel
from kalman_tracking.types import FloatArray


def covariance_root(covariance: FloatArray) -> FloatArray:
    """A matrix L with L L^T = covariance; also for singular covariances such as the Q of
    the constant-velocity model."""
    values, vectors = np.linalg.eigh(np.asarray(covariance, dtype=float))
    if values.min() < -1e-9 * max(values.max(), 1.0):
        raise ValueError("covariance must be positive semi-definite")
    return vectors * np.sqrt(np.clip(values, 0.0, None))


def simulate_linear_gaussian(
    motion: MotionModel,
    initial_mean: FloatArray,
    initial_covariance: FloatArray,
    n_tracks: int,
    n_steps: int,
    rng: np.random.Generator,
) -> FloatArray:
    """States x[1], ..., x[n_steps] of independent tracks, shape (n_tracks, n_steps, dim).

    x[0] ~ N(initial_mean, initial_covariance) and x[k+1] = F x[k] + w[k] with
    w[k] ~ N(0, Q), all draws independent.
    """
    dim = motion.state_dim
    transition = motion.transition_matrix
    noise_root = covariance_root(motion.process_noise)
    state = np.asarray(initial_mean, dtype=float) + rng.standard_normal(
        (n_tracks, dim)
    ) @ covariance_root(initial_covariance).T
    states = np.empty((n_tracks, n_steps, dim))
    for step in range(n_steps):
        state = state @ transition.T + rng.standard_normal((n_tracks, dim)) @ noise_root.T
        states[:, step] = state
    return states
