"""Figures of training runs: the learning curve of a learned-gain filter, and the error at
every step of filters compared on the same tracks."""

from collections.abc import Mapping
from pathlib import Path

from matplotlib import rc_context
from matplotlib.figure import Figure

from kalman_tracking.learned import TrainingResult
from kalman_tracking.types import FloatArray
from kalman_tracking.visualization.style import CATEGORICAL, INK, INK_SECONDARY, STYLE, save, tidy

_DASHED = (0, (3, 2))


def plot_step_curves(
    times: FloatArray,
    curves: Mapping[str, FloatArray],
    burn_in_s: float,
    path: str | Path,
    title: str,
) -> Path:
    """RMSE across tracks at every step, one line per filter, in the order given."""
    with rc_context(STYLE):
        figure = Figure(figsize=(7.2, 3.6), layout="constrained")
        ax = figure.subplots()
        ax.axvline(burn_in_s, color=INK_SECONDARY, linewidth=0.8, linestyle=":")
        for color, (name, curve) in zip(CATEGORICAL, curves.items(), strict=False):
            ax.plot(times, curve, color=color, linewidth=1.5, label=name)
        top = ax.get_ylim()[1]
        ax.set_ylim(0.0, top)
        ax.text(burn_in_s + 2.0, top * 0.97, "burn-in", color=INK_SECONDARY, va="top")
        ax.set_xlim(0.0, times[-1])
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("RMSE across tracks (m)")
        ax.set_title(title, loc="left")
        tidy(ax)
        handles, labels = ax.get_legend_handles_labels()
        figure.legend(handles, labels, loc="outside lower center", ncols=3)
        return save(figure, path)


def plot_training_curve(
    result: TrainingResult, path: str | Path, title: str, start: str = "before training (K0)"
) -> Path:
    """Training and validation RMSE after every epoch.

    The dashed line is the validation RMSE before training (the Kalman filter with the fixed
    gain K0; for a fine-tuning, the model it starts from, labelled `start`); the large dot
    marks the epoch whose weights were kept, at epoch 0 when no epoch beat the start. Dotted lines separate
    the training stages; small triangles at the bottom mark the first epoch of every lower
    learning rate. The training RMSE covers every filtered step of the training pieces, the
    validation RMSE only the steps after the burn-in.
    """
    history = result.history
    epochs = [record.epoch for record in history]
    pairs = list(zip(history, history[1:], strict=False))
    lowered = [after.epoch for before, after in pairs if after.learning_rate < before.learning_rate]
    with rc_context(STYLE):
        figure = Figure(figsize=(7.2, 3.6), layout="constrained")
        ax = figure.subplots()
        for before, after in pairs:
            if after.stage != before.stage:
                ax.axvline(after.epoch - 0.5, color=INK_SECONDARY, linewidth=0.8, linestyle=":")
        if lowered:
            ax.plot(lowered, [0.03] * len(lowered), transform=ax.get_xaxis_transform(),
                    marker="v", markersize=5, color=INK_SECONDARY, linestyle="none",
                    label="learning rate lowered")
        ax.axhline(result.initial_validation_rmse_m, color=INK, linewidth=0.9, linestyle=_DASHED)
        ax.text(epochs[-1], result.initial_validation_rmse_m, start,
                color=INK, va="bottom", ha="right", fontsize=7.5)
        ax.plot(epochs, [record.train_rmse_m for record in history], color=CATEGORICAL[0],
                linewidth=1.5, label="training pieces, all filtered steps")
        ax.plot(epochs, [record.validation_rmse_m for record in history], color=CATEGORICAL[1],
                linewidth=1.5, label="validation tracks, after the burn-in")
        ax.plot(result.best_epoch, result.best_validation_rmse_m, marker="o", markersize=7,
                color=CATEGORICAL[1], markeredgecolor="white", markeredgewidth=1.5,
                linestyle="none", label=f"kept: epoch {result.best_epoch}")
        ax.set_xlim(min(0.5, result.best_epoch - 0.5), epochs[-1] + 0.5)
        ax.set_xlabel("Epoch")
        ax.set_ylabel("Position RMSE (m)")
        ax.set_title(title, loc="left")
        tidy(ax)
        handles, labels = ax.get_legend_handles_labels()
        figure.legend(handles, labels, loc="outside lower center", ncols=3)
        return save(figure, path)
