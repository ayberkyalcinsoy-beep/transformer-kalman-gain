"""Interacting multiple model (IMM) estimator."""

from collections.abc import Sequence

import numpy as np

from kalman_tracking.filters.base import GaussianFilter, GaussianState, StateEstimator
from kalman_tracking.types import FloatArray


def _check_probabilities(values: FloatArray, what: str) -> None:
    if np.any(values < 0.0) or not np.allclose(values.sum(axis=-1), 1.0):
        raise ValueError(f"{what} must be non-negative and sum to 1, got {values.tolist()}")


def _outer(vectors: FloatArray) -> FloatArray:
    return vectors[..., :, None] * vectors[..., None, :]


def _posterior_probabilities(predicted: FloatArray, log_likelihoods: FloatArray) -> FloatArray:
    """Mode probabilities after the measurement, computed in the log domain."""
    with np.errstate(divide="ignore"):
        log_weights = log_likelihoods + np.log(predicted)
    log_weights = log_weights - log_weights.max(axis=-1, keepdims=True)
    weights = np.exp(log_weights)
    return weights / weights.sum(axis=-1, keepdims=True)


class InteractingMultipleModel(StateEstimator):
    """IMM estimator over a set of mode-matched filters.

    Each mode has its own filter. Before every step the mode estimates are mixed according
    to a Markov chain over the modes; after the step the mode probabilities are updated
    from the measurement likelihoods. The output is the probability-weighted mean.

    Args:
        mode_filters: one filter per mode.
        transition_matrix: entry [i, j] is the probability of switching from mode i to
            mode j in one step; every row sums to 1.
        initial_mode_probabilities: mode probabilities before the first measurement.
    """

    def __init__(
        self,
        mode_filters: Sequence[GaussianFilter],
        transition_matrix: FloatArray,
        initial_mode_probabilities: FloatArray,
    ) -> None:
        self._filters = tuple(mode_filters)
        n_modes = len(self._filters)
        if n_modes < 1:
            raise ValueError("at least one mode filter is required")
        transition = np.array(transition_matrix, dtype=float)
        initial = np.array(initial_mode_probabilities, dtype=float)
        if transition.shape != (n_modes, n_modes):
            raise ValueError(
                f"transition matrix must have shape {(n_modes, n_modes)}, got {transition.shape}"
            )
        if initial.shape != (n_modes,):
            raise ValueError(
                f"initial mode probabilities must have shape {(n_modes,)}, got {initial.shape}"
            )
        _check_probabilities(transition, "each row of the transition matrix")
        _check_probabilities(initial, "the initial mode probabilities")
        self._transition = transition
        self._initial_probabilities = initial

    def estimate(self, measurements: FloatArray, initial: GaussianState) -> FloatArray:
        measurements = np.asarray(measurements, dtype=float)
        n_steps = measurements.shape[-2]
        n_modes = len(self._filters)
        batch_shape = np.broadcast_shapes(
            measurements.shape[:-2], initial.mean.shape[:-1], initial.covariance.shape[:-2]
        )
        estimates = np.empty((*batch_shape, n_steps, initial.mean.shape[-1]))
        states = [initial] * n_modes
        probabilities = self._initial_probabilities
        for step in range(n_steps):
            predicted_probabilities, mixed = self._mix(states, probabilities)
            log_likelihoods = []
            for mode, mode_filter in enumerate(self._filters):
                states[mode], log_likelihood = mode_filter.update(
                    mode_filter.predict(mixed[mode]), measurements[..., step, :]
                )
                log_likelihoods.append(log_likelihood)
            probabilities = _posterior_probabilities(
                predicted_probabilities, np.stack(np.broadcast_arrays(*log_likelihoods), axis=-1)
            )
            estimates[..., step, :] = sum(
                probabilities[..., mode, None] * states[mode].mean for mode in range(n_modes)
            )
        return estimates

    def _mix(
        self, states: Sequence[GaussianState], probabilities: FloatArray
    ) -> tuple[FloatArray, list[GaussianState]]:
        """Predicted mode probabilities and the mixed starting estimate of every mode."""
        n_modes = len(states)
        # joint[..., i, j]: probability of mode i at the previous step and mode j now.
        joint = probabilities[..., :, None] * self._transition
        predicted = joint.sum(axis=-2)
        # A mode that cannot be reached has predicted probability 0. Its mixing weights are
        # set to 0; whatever it estimates then enters the output with weight 0.
        weights = joint / np.where(predicted > 0.0, predicted, 1.0)[..., None, :]
        mixed = []
        for target in range(n_modes):
            mean = sum(
                weights[..., source, target, None] * states[source].mean
                for source in range(n_modes)
            )
            covariance = sum(
                weights[..., source, target, None, None]
                * (states[source].covariance + _outer(states[source].mean - mean))
                for source in range(n_modes)
            )
            mixed.append(GaussianState(mean, covariance))
        return predicted, mixed
