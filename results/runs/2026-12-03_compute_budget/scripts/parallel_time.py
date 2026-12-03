"""Compute budget of Phase 3, part 2: one training epoch while other trainings run at once.

Usage: python parallel_time.py <repo root> <device> <threads> <label>
One epoch = 10,000 whole tracks, batch 64, GRU with 64 units, plus the validation pass.
"""

import os
import sys
import time

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np  # noqa: E402
import torch  # noqa: E402

from kalman_tracking.datasets import load_track_set  # noqa: E402
from kalman_tracking.experiments.factory import build_learned_filter  # noqa: E402
from kalman_tracking.filters import TwoPointInitializer  # noqa: E402
from kalman_tracking.learned import Stage, TrainingSettings, filter_data, fit  # noqa: E402
from kalman_tracking.models import PositionMeasurement  # noqa: E402

root, device, threads, label = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
torch.set_num_threads(threads)
torch.use_deterministic_algorithms(True)
train = load_track_set(f"{root}/data/synthetic/v1/train.npz")
validation = load_track_set(f"{root}/data/synthetic/v1/validation.npz")
measurement = PositionMeasurement(250.0)
initializer = TwoPointInitializer(measurement, 2.0)
spec = {
    "base": {"type": "constant_velocity", "accel_std_mps2": 11.6},
    "features": {"position_scale_m": 250.0, "velocity_scale_mps": 125.0},
    "network": {"type": "gru", "hidden_size": 64},
}
validation_data = filter_data(
    validation.measurements, validation.states, initializer, scored=validation.times > 20.0
)


def pieces(steps):
    return filter_data(train.measurements, train.states, initializer, steps)


torch.manual_seed(0)
model = build_learned_filter(spec, 2.0, measurement)
settings = TrainingSettings(
    batch_size=64,
    learning_rate=1e-3,
    grad_clip_norm=1.0,
    stages=(Stage(piece_steps=None, epochs=1),),
    validation_batch_size=1000,
)
started = time.perf_counter()
result = fit(model, pieces, validation_data, settings, np.random.default_rng(0), device=device)
record = result.history[0]
print(
    f"{label}: {device} threads={threads}: epoch {record.seconds:6.1f} s, "
    f"train RMSE {record.train_rmse_m:6.2f}, validation RMSE {record.validation_rmse_m:6.2f}",
    flush=True,
)
