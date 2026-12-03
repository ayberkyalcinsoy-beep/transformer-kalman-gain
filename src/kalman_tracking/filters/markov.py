"""Markov chains over the modes of an IMM estimator."""

from collections.abc import Sequence

import numpy as np
from scipy.linalg import expm

from kalman_tracking.types import FloatArray


def check_probabilities(values: FloatArray, what: str) -> None:
    """Fail unless `values` is non-negative and sums to 1 along its last axis."""
    if np.any(values < 0.0) or not np.allclose(values.sum(axis=-1), 1.0):
        raise ValueError(f"{what} must be non-negative and sum to 1, got {values.tolist()}")


def sojourn_transition_matrix(
    sojourn_s: Sequence[float],
    dt_s: float,
    exit_probabilities: Sequence[Sequence[float]] | None = None,
) -> FloatArray:
    """Per-step transition matrix of a continuous-time Markov chain over the modes.

    Mode i lasts `sojourn_s[i]` seconds on average; when it ends, the chain moves to mode j
    with probability `exit_probabilities[i][j]` (default: equally likely to every other
    mode). Sampled every `dt_s` seconds, the chain has the transition matrix expm(dt_s * L),
    with the generator L[i, i] = -1 / sojourn_s[i] and L[i, j] = exit_probabilities[i][j] /
    sojourn_s[i]. One chain thus gives consistent matrices for every sampling interval:
    the matrix for 2 T is the square of the matrix for T.
    """
    sojourn = np.asarray(sojourn_s, dtype=float)
    if sojourn.ndim != 1 or sojourn.size < 1:
        raise ValueError(f"sojourn times must be a non-empty list, got {sojourn_s!r}")
    if not np.all(np.isfinite(sojourn) & (sojourn > 0.0)):
        raise ValueError(f"sojourn times must be positive, got {sojourn.tolist()}")
    if not (np.isfinite(dt_s) and dt_s > 0.0):
        raise ValueError(f"sampling interval must be positive, got {dt_s}")
    n_modes = sojourn.size
    if n_modes == 1:
        if exit_probabilities is not None:
            raise ValueError("a single mode has nowhere to exit to")
        return np.ones((1, 1))
    identity = np.eye(n_modes)
    if exit_probabilities is None:
        exits = (1.0 - identity) / (n_modes - 1)
    else:
        exits = np.array(exit_probabilities, dtype=float)
        if exits.shape != (n_modes, n_modes):
            raise ValueError(
                f"exit probabilities must have shape {(n_modes, n_modes)}, got {exits.shape}"
            )
        if np.any(np.diag(exits) != 0.0):
            raise ValueError("a mode cannot exit to itself: the diagonal must be 0")
        check_probabilities(exits, "each row of the exit probabilities")
    generator = (exits - identity) / sojourn[:, None]
    transition = expm(dt_s * generator)
    # expm of a generator is a stochastic matrix up to rounding.
    transition = np.clip(transition, 0.0, None)
    return transition / transition.sum(axis=1, keepdims=True)


def stationary_distribution(transition_matrix: FloatArray) -> FloatArray:
    """The mode probabilities the chain leaves unchanged: p = p P, with sum(p) = 1.

    For a chain with more than one such distribution, the least-squares solution is returned.
    """
    transition = np.asarray(transition_matrix, dtype=float)
    n_modes = transition.shape[0]
    system = np.vstack([transition.T - np.eye(n_modes), np.ones((1, n_modes))])
    target = np.zeros(n_modes + 1)
    target[-1] = 1.0
    solution, *_ = np.linalg.lstsq(system, target, rcond=None)
    solution = np.clip(solution, 0.0, None)
    return solution / solution.sum()
