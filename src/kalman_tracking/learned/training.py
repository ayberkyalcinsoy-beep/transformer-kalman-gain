"""Training a learned-gain filter (PLAN.md, Faz 3).

The loss is the mean squared position error over the filtered steps of the training pieces.
Training runs in stages: first short pieces of the tracks, then whole tracks. After every
epoch the filter runs on the whole validation tracks; the weights with the lowest validation
RMSE after the burn-in (the tuning criterion of docs/olcutler.md) are kept. While that RMSE
stalls, the learning rate is lowered step by step, and a stage with a patience ends once it
has stopped improving. With `min_improvement_m`, an RMSE counts as an improvement for these
two rules only when it is that much below the last RMSE that counted; the kept weights are
still those of the lowest RMSE.
"""

import math
import time
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import torch
from torch import Tensor

from kalman_tracking.learned.data import FilterData, FilterTensors
from kalman_tracking.learned.filter import LearnedGainFilter
from kalman_tracking.state import POSITION


class TrainingDiverged(RuntimeError):
    """The loss or its gradient stopped being a finite number."""


@dataclass(frozen=True)
class Stage:
    """Training on pieces of `piece_steps` steps (whole tracks when None) for at most
    `epochs` epochs; with a `patience`, the stage ends early once the validation RMSE has
    not improved for that many epochs (see `TrainingSettings.min_improvement_m`)."""

    piece_steps: int | None
    epochs: int
    patience: int | None = None

    def __post_init__(self) -> None:
        if self.epochs < 1:
            raise ValueError(f"a stage needs at least one epoch, got {self.epochs}")
        if self.patience is not None and self.patience < 1:
            raise ValueError(f"patience must be at least 1, got {self.patience}")


@dataclass(frozen=True)
class LearningRateDecay:
    """Lower the learning rate while the validation RMSE stalls: after every `patience`
    epochs of a stage without a better validation RMSE, multiply it by `factor`, but not
    below `minimum`. It is not raised again."""

    factor: float
    patience: int
    minimum: float = 0.0

    def __post_init__(self) -> None:
        if not 0.0 < self.factor < 1.0:
            raise ValueError(f"the decay factor must be between 0 and 1, got {self.factor}")
        if self.patience < 1:
            raise ValueError(f"the decay patience must be at least 1, got {self.patience}")
        if self.minimum < 0.0:
            raise ValueError(f"the smallest learning rate must not be negative, got {self.minimum}")


@dataclass(frozen=True)
class TrainingSettings:
    """Optimizer and schedule: Adam with gradient clipping, mini-batches, stages, and an
    optional decay of the learning rate.

    `min_improvement_m`: for the patience of a stage and the decay of the learning rate, a
    validation RMSE is an improvement only when it is at least this much (metres) below the
    last RMSE that was one, so that a long crawl of tiny gains ends the training. 0 counts
    every gain. The kept weights are those of the lowest RMSE either way.
    """

    batch_size: int
    learning_rate: float
    grad_clip_norm: float
    stages: tuple[Stage, ...]
    validation_batch_size: int
    lr_decay: LearningRateDecay | None = None
    min_improvement_m: float = 0.0

    def __post_init__(self) -> None:
        if self.batch_size < 1 or self.validation_batch_size < 1:
            raise ValueError("batch sizes must be at least 1")
        if not self.min_improvement_m >= 0.0:
            raise ValueError(
                f"the smallest improvement must not be negative, got {self.min_improvement_m}"
            )
        if not (self.learning_rate > 0.0 and self.grad_clip_norm > 0.0):
            raise ValueError("the learning rate and the clipping norm must be positive")
        if not self.stages:
            raise ValueError("training needs at least one stage")


@dataclass(frozen=True)
class EpochRecord:
    """One epoch of training.

    Attributes:
        epoch: counted over all stages, from 1.
        stage: the stage it belongs to, from 1.
        pieces: number of training pieces.
        train_rmse_m: square root of the mean training loss of the epoch.
        validation_rmse_m: RMSE on the validation tracks after the burn-in, at the end of
            the epoch.
        grad_norm_median, grad_norm_max: gradient norms of the batches, before clipping.
        clipped_share: share of the batches whose gradient was clipped.
        learning_rate: the learning rate of the epoch.
        seconds: duration of the epoch, validation included.
    """

    epoch: int
    stage: int
    pieces: int
    train_rmse_m: float
    validation_rmse_m: float
    grad_norm_median: float
    grad_norm_max: float
    clipped_share: float
    learning_rate: float
    seconds: float


@dataclass(frozen=True)
class TrainingResult:
    """The history of a training and the epoch whose weights were kept.

    `initial_validation_rmse_m` is the validation RMSE before training: that of the Kalman
    filter with the fixed gain K0, when the network is new. `best_epoch` 0 means that no
    epoch beat the weights the training started from, which were kept (`fit`, `keep_start`).
    """

    history: tuple[EpochRecord, ...]
    best_epoch: int
    best_validation_rmse_m: float
    initial_validation_rmse_m: float


def squared_position_errors(estimates: Tensor, positions: Tensor) -> Tensor:
    """Squared distance between estimated and true positions at every step, (n, n_steps)."""
    return (estimates[..., POSITION] - positions).square().sum(dim=-1)


def validation_rmse(model: LearnedGainFilter, data: FilterTensors, batch_size: int) -> float:
    """Pooled position RMSE over the scored steps of all tracks (docs/olcutler.md)."""
    model.eval()
    total, count = 0.0, 0
    with torch.no_grad():
        for start in range(0, len(data), batch_size):
            rows = slice(start, start + batch_size)
            estimates = model(data.measurements[rows], data.initial[rows]).estimates
            errors = squared_position_errors(estimates, data.positions[rows])[:, data.scored]
            total += float(errors.double().sum())
            count += errors.numel()
    return math.sqrt(total / count)


def _train_epoch(
    model: LearnedGainFilter,
    optimizer: torch.optim.Optimizer,
    data: FilterTensors,
    settings: TrainingSettings,
    rng: np.random.Generator,
    epoch: int,
) -> tuple[float, list[float]]:
    """One pass over the pieces in a random order; returns the mean loss and the gradient norms."""
    model.train()
    order = torch.as_tensor(rng.permutation(len(data)), device=data.measurements.device)
    total, count, norms = 0.0, 0, []
    for start in range(0, len(data), settings.batch_size):
        rows = order[start : start + settings.batch_size]
        estimates = model(data.measurements[rows], data.initial[rows]).estimates
        loss = squared_position_errors(estimates, data.positions[rows])[:, data.scored].mean()
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        norm = float(torch.nn.utils.clip_grad_norm_(model.parameters(), settings.grad_clip_norm))
        value = loss.item()
        if not (math.isfinite(value) and math.isfinite(norm)):
            raise TrainingDiverged(
                f"epoch {epoch}: the loss ({value}) or its gradient norm ({norm}) is not finite"
            )
        optimizer.step()
        total += value * len(rows)
        count += len(rows)
        norms.append(norm)
    return total / count, norms


def fit(
    model: LearnedGainFilter,
    pieces: Callable[[int | None], FilterData],
    validation: FilterData,
    settings: TrainingSettings,
    rng: np.random.Generator,
    device: torch.device | str = "cpu",
    progress: Callable[[EpochRecord], None] | None = None,
    keep_start: bool = False,
) -> TrainingResult:
    """Train the network of `model` and leave the best weights in it.

    Args:
        model: the filter; its network is trained, F, H and K0 stay fixed.
        pieces: the training pieces of a given length (None: whole tracks), see `filter_data`.
        validation: whole validation tracks; `scored` marks the steps after the burn-in.
        settings: optimizer and stages.
        rng: the order of the pieces in every epoch.
        device: where to train.
        progress: called after every epoch.
        keep_start: the weights the training starts from are a candidate too (epoch 0), so
            they are kept if no epoch has a lower validation RMSE, and an epoch counts as an
            improvement only below their RMSE. For a fine-tuning of a trained network.
    """
    model.to(device)
    dtype = model.base_gain.dtype
    optimizer = torch.optim.Adam(model.parameters(), lr=settings.learning_rate)
    validation_tensors = validation.to(device, dtype)
    initial_rmse = validation_rmse(model, validation_tensors, settings.validation_batch_size)
    history: list[EpochRecord] = []
    best_rmse, best_epoch, best_state = math.inf, 0, None
    reference = math.inf  # the last validation RMSE that counted as an improvement
    if keep_start and math.isfinite(initial_rmse):
        best_rmse = reference = initial_rmse
        best_state = {name: value.clone() for name, value in model.state_dict().items()}
    epoch = 0
    for stage_number, stage in enumerate(settings.stages, start=1):
        data = pieces(stage.piece_steps).to(device, dtype)
        waited = 0
        for _ in range(stage.epochs):
            epoch += 1
            started = time.perf_counter()
            learning_rate = float(optimizer.param_groups[0]["lr"])
            loss, norms = _train_epoch(model, optimizer, data, settings, rng, epoch)
            rmse = validation_rmse(model, validation_tensors, settings.validation_batch_size)
            record = EpochRecord(
                epoch=epoch,
                stage=stage_number,
                pieces=len(data),
                train_rmse_m=math.sqrt(loss),
                validation_rmse_m=rmse,
                grad_norm_median=float(np.median(norms)),
                grad_norm_max=float(np.max(norms)),
                clipped_share=float(np.mean(np.asarray(norms) > settings.grad_clip_norm)),
                learning_rate=learning_rate,
                seconds=time.perf_counter() - started,
            )
            history.append(record)
            if progress is not None:
                progress(record)
            if rmse < best_rmse:
                best_rmse, best_epoch = rmse, epoch
                best_state = {name: value.clone() for name, value in model.state_dict().items()}
            if rmse < reference - settings.min_improvement_m:
                reference = rmse
                waited = 0
            else:
                waited += 1
                if stage.patience is not None and waited >= stage.patience:
                    break
                decay = settings.lr_decay
                if decay is not None and waited % decay.patience == 0:
                    for group in optimizer.param_groups:
                        group["lr"] = max(group["lr"] * decay.factor, decay.minimum)
    if best_state is None:
        raise TrainingDiverged("no epoch gave a finite validation RMSE")
    model.load_state_dict(best_state)
    return TrainingResult(tuple(history), best_epoch, best_rmse, initial_rmse)
