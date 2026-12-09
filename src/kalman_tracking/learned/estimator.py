"""A learned-gain filter behind the `StateEstimator` interface, so that the evaluation code
measures it like every other method."""

import numpy as np
import torch

from kalman_tracking.filters.base import GaussianState, StateEstimator, batch_shape_of
from kalman_tracking.learned.filter import LearnedGainFilter
from kalman_tracking.learned.frame import shift_positions, track_origins
from kalman_tracking.learned.range_bearing import RangeBearingGainFilter
from kalman_tracking.types import FloatArray

GainFilter = LearnedGainFilter | RangeBearingGainFilter


class LearnedGainEstimator(StateEstimator):
    """Runs a learned-gain filter on numpy arrays: on the CPU, without gradients, in the
    filter's dtype, each track in its local frame (see `frame`) when the filter uses one.

    The filter reports no covariance, so the evaluation gives it no NEES.
    """

    def __init__(self, model: GainFilter) -> None:
        self._model = model.to("cpu").eval()

    @property
    def model(self) -> GainFilter:
        return self._model

    def estimate(self, measurements: FloatArray, initial: GaussianState) -> FloatArray:
        return self._run(measurements, initial, keep_gains=False)[0]

    def estimate_with_gains(
        self, measurements: FloatArray, initial: GaussianState
    ) -> tuple[FloatArray, FloatArray]:
        """As `estimate`, and the gain K0 + dK of every step, shape (..., n_steps, state_dim,
        measurement_dim). The gain comes from differences of positions only, so the local
        frame does not change it (PLAN.md, Faz 4, "Analiz")."""
        estimates, gains = self._run(measurements, initial, keep_gains=True)
        assert gains is not None
        return estimates, gains

    def _run(
        self, measurements: FloatArray, initial: GaussianState, keep_gains: bool
    ) -> tuple[FloatArray, FloatArray | None]:
        measurements = np.asarray(measurements, dtype=float)
        batch_shape = batch_shape_of(measurements, initial)
        n_steps, measurement_dim = measurements.shape[-2:]
        state_dim = initial.mean.shape[-1]
        tracks = np.broadcast_to(measurements, (*batch_shape, n_steps, measurement_dim))
        tracks = tracks.reshape(-1, n_steps, measurement_dim)
        starts = np.broadcast_to(np.asarray(initial.mean, dtype=float), (*batch_shape, state_dim))
        starts = starts.reshape(-1, state_dim)
        origins = track_origins(starts, self._model.local_frame)
        dtype = self._model.dtype
        with torch.no_grad():
            output = self._model(
                torch.as_tensor(shift_positions(tracks, origins, -1.0), dtype=dtype),
                torch.as_tensor(shift_positions(starts, origins, -1.0), dtype=dtype),
                keep_gains=keep_gains,
            )
        estimates = shift_positions(output.estimates.double().numpy(), origins, 1.0)
        gains = None
        if output.gains is not None:
            gains = output.gains.double().numpy().reshape(
                *batch_shape, n_steps, state_dim, measurement_dim
            )
        return estimates.reshape(*batch_shape, n_steps, state_dim), gains
