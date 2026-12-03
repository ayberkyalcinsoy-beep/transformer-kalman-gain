"""Pooled RMSE per track and bootstrap confidence intervals over tracks."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from kalman_tracking.types import BoolArray, FloatArray, IntArray


@dataclass(frozen=True)
class TrackSums:
    """Squared position errors summed over the selected steps of every track.

    The pooled RMSE of any group of tracks follows from these sums, which is what the
    bootstrap needs.

    Attributes:
        squared_error: sum of the squared errors of each track, shape (n_tracks,).
        count: number of selected steps of each track, shape (n_tracks,).
    """

    squared_error: FloatArray
    count: IntArray

    @classmethod
    def from_errors(cls, squared_errors: FloatArray, mask: BoolArray) -> "TrackSums":
        """Sums of `squared_errors` (n_tracks, n_steps) over the steps where `mask` is True.

        The mask has shape (n_tracks, n_steps), or (n_steps,) when it is the same for
        every track.
        """
        squared_errors = np.asarray(squared_errors, dtype=float)
        if squared_errors.ndim != 2:
            raise ValueError(f"expected squared errors of shape (n_tracks, n_steps), got "
                             f"{squared_errors.shape}")
        mask = np.broadcast_to(np.asarray(mask, dtype=bool), squared_errors.shape)
        return cls(
            squared_error=np.where(mask, squared_errors, 0.0).sum(axis=1),
            count=mask.sum(axis=1),
        )

    @property
    def rmse(self) -> float:
        """Pooled RMSE: every selected step of every track has the same weight."""
        total = int(self.count.sum())
        if total == 0:
            raise ValueError("no steps selected for the RMSE")
        return float(np.sqrt(self.squared_error.sum() / total))


@dataclass(frozen=True)
class Interval:
    """A statistic on the full sample and its bootstrap confidence interval."""

    value: float
    low: float
    high: float

    def excludes(self, reference: float = 0.0) -> bool:
        """Whether the interval lies entirely on one side of `reference`."""
        return self.low > reference or self.high < reference


class Bootstrap:
    """Resampling of tracks with replacement; the same resamples serve every method.

    Resample b draws every track a random number of times, weights[b, i], with
    sum_i weights[b, i] = n_tracks (multinomial counts, the same as drawing tracks with
    replacement). Because all methods are scored on the same resamples, the interval of
    a difference between two methods is paired.

    Args:
        n_tracks: number of tracks (or runs) in the set.
        resamples: number of bootstrap resamples.
        confidence: coverage of the percentile intervals, e.g. 0.95.
        seed: seed of the resampling.
    """

    def __init__(self, n_tracks: int, resamples: int, confidence: float, seed: int) -> None:
        if n_tracks < 1 or resamples < 1:
            raise ValueError(f"need at least one track and one resample, got {n_tracks}, "
                             f"{resamples}")
        if not 0.0 < confidence < 1.0:
            raise ValueError(f"confidence must be in (0, 1), got {confidence}")
        rng = np.random.default_rng(seed)
        self.weights = rng.multinomial(
            n_tracks, np.full(n_tracks, 1.0 / n_tracks), size=resamples
        ).astype(float)
        self.confidence = float(confidence)

    @property
    def n_tracks(self) -> int:
        return int(self.weights.shape[1])

    def interval(self, value: float, samples: FloatArray) -> Interval:
        """Percentile interval of the bootstrap samples of a statistic.

        The bounds are order statistics of the samples (no interpolation), so a sample may
        be infinite, e.g. a recovery that never happens.
        """
        tail = (1.0 - self.confidence) / 2.0
        low, high = np.quantile(
            np.asarray(samples, dtype=float), [tail, 1.0 - tail], method="inverted_cdf"
        )
        return Interval(float(value), float(low), float(high))

    def rmse_samples(self, sums: TrackSums) -> FloatArray:
        """Pooled RMSE in every resample, shape (resamples,)."""
        self._check(sums)
        return np.sqrt((self.weights @ sums.squared_error) / (self.weights @ sums.count))

    def rmse(self, sums: TrackSums) -> Interval:
        return self.interval(sums.rmse, self.rmse_samples(sums))

    def rmse_difference(self, first: TrackSums, second: TrackSums) -> Interval:
        """RMSE of `first` minus RMSE of `second`, paired over the same resamples."""
        return self.interval(
            first.rmse - second.rmse, self.rmse_samples(first) - self.rmse_samples(second)
        )

    def step_rmse_samples(self, squared_errors: FloatArray) -> FloatArray:
        """RMSE across tracks at every step, in every resample: shape (resamples, n_steps)."""
        squared_errors = np.asarray(squared_errors, dtype=float)
        if squared_errors.shape[0] != self.n_tracks:
            raise ValueError(f"expected {self.n_tracks} tracks, got {squared_errors.shape[0]}")
        return np.sqrt((self.weights @ squared_errors) / self.n_tracks)

    def statistic(
        self,
        squared_errors: FloatArray,
        statistic: Callable[[FloatArray], float],
    ) -> tuple[float, FloatArray]:
        """A statistic of the step RMSE curve, on the full sample and in every resample.

        `statistic` maps a step RMSE curve of shape (n_steps,) to a number.
        """
        squared_errors = np.asarray(squared_errors, dtype=float)
        full = statistic(np.sqrt(squared_errors.mean(axis=0)))
        samples = np.array([statistic(curve) for curve in self.step_rmse_samples(squared_errors)])
        return full, samples

    def _check(self, sums: TrackSums) -> None:
        if sums.squared_error.shape != (self.n_tracks,):
            raise ValueError(
                f"expected sums for {self.n_tracks} tracks, got shape {sums.squared_error.shape}"
            )
