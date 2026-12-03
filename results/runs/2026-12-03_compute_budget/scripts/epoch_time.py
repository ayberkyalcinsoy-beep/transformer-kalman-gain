"""Compute budget of Phase 3: time of one training epoch on the CPU and on the GPU.

Usage: python epoch_time.py <repo root>
One epoch = every training track once (10,000 tracks), batch 64, GRU with 64 units, plus the
validation pass over 1,000 tracks. Measured for whole tracks (150 steps) and 50-step pieces.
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

root = sys.argv[1]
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


print("threads", torch.get_num_threads())
for device, deterministic in (("cuda", True), ("cuda", False), ("cpu", True)):
    torch.use_deterministic_algorithms(deterministic)
    for steps, batch in ((None, 64), (50, 64), (None, 32)):
        torch.manual_seed(0)
        model = build_learned_filter(spec, 2.0, measurement)
        settings = TrainingSettings(
            batch_size=batch,
            learning_rate=1e-3,
            grad_clip_norm=1.0,
            stages=(Stage(piece_steps=steps, epochs=1),),
            validation_batch_size=1000,
        )
        started = time.perf_counter()
        result = fit(
            model, pieces, validation_data, settings, np.random.default_rng(0), device=device
        )
        record = result.history[0]
        print(
            f"{device:4s} deterministic={deterministic!s:5s} pieces={steps or 150:>3} batch={batch}: "
            f"epoch {record.seconds:6.1f} s (call {time.perf_counter() - started:6.1f} s), "
            f"train RMSE {record.train_rmse_m:6.1f}, validation RMSE {record.validation_rmse_m:6.1f}",
            flush=True,
        )
