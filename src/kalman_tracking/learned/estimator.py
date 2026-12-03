"""A learned-gain filter behind the `StateEstimator` interface, so that the evaluation code
measures it like every other method."""

import numpy as np
import torch

from kalman_tracking.filters.base import GaussianState, StateEstimator, batch_shape_of
from kalman_tracking.learned.filter import LearnedGainFilter
from kalman_tracking.learned.frame import shift_positions, track_origins
from kalman_tracking.types import FloatArray


class LearnedGainEstimator(StateEstimator):
    """Runs a `LearnedGainFilter` on numpy arrays: on the CPU, without gradients, in the
    filter's dtype, each track in its local frame (see `frame`).

    The filter reports no covariance, so the evaluation gives it no NEES.
    """

    def __init__(self, model: LearnedGainFilter) -> None:
        self._model = model.to("cpu").eval()

    @property
    def model(self) -> LearnedGainFilter:
        return self._model

    def estimate(self, measurements: FloatArray, initial: GaussianState) -> FloatArray:
        measurements = np.asarray(measurements, dtype=float)
        batch_shape = batch_shape_of(measurements, initial)
        n_steps, measurement_dim = measurements.shape[-2:]
        state_dim = initial.mean.shape[-1]
        tracks = np.broadcast_to(measurements, (*batch_shape, n_steps, measurement_dim))
        tracks = tracks.reshape(-1, n_steps, measurement_dim)
        starts = np.broadcast_to(np.asarray(initial.mean, dtype=float), (*batch_shape, state_dim))
        starts = starts.reshape(-1, state_dim)
        origins = track_origins(starts)
        dtype = self._model.base_gain.dtype
        with torch.no_grad():
            output = self._model(
                torch.as_tensor(shift_positions(tracks, origins, -1.0), dtype=dtype),
                torch.as_tensor(shift_positions(starts, origins, -1.0), dtype=dtype),
            )
        estimates = shift_positions(output.estimates.double().numpy(), origins, 1.0)
        return estimates.reshape(*batch_shape, n_steps, state_dim)
