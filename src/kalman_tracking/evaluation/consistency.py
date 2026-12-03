"""Filter consistency: does the reported covariance match the actual error?"""

import numpy as np

from kalman_tracking.types import BoolArray, FloatArray


def nees(
    estimates: FloatArray, covariances: FloatArray, truth: FloatArray, mask: BoolArray
) -> FloatArray:
    """Normalised estimation error squared, e^T P^-1 e, at the selected steps.

    Args:
        estimates: state estimates, shape (n_tracks, n_steps, d).
        covariances: their covariances, shape (n_tracks, n_steps, d, d).
        truth: true states, shape (n_tracks, n_steps, d).
        mask: selected steps, shape (n_tracks, n_steps) or (n_steps,).

    Returns:
        One value per selected step, flattened. For a consistent filter the mean is d.
    """
    estimates = np.asarray(estimates, dtype=float)
    mask = np.broadcast_to(np.asarray(mask, dtype=bool), estimates.shape[:-1])
    errors = (estimates - np.asarray(truth, dtype=float))[mask]
    solved = np.linalg.solve(np.asarray(covariances, dtype=float)[mask], errors[..., None])
    return np.einsum("ni,ni->n", errors, solved[..., 0])
