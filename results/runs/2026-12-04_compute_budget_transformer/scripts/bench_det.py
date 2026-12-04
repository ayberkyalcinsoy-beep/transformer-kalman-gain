"""Scratch, as bench.py in deterministic mode with the fused attention of the package: time one training batch (forward + backward, 150 steps, 64 tracks) and one
validation pass (1000 tracks, no gradients) of the learned filter with every network."""
import json
import sys
import time

import torch

from kalman_tracking.experiments.factory import MEASUREMENT_MODELS, build_learned_filter

device = sys.argv[1]
threads = int(sys.argv[2])
from kalman_tracking.experiments.training import use_deterministic_torch
use_deterministic_torch(threads)  # as in training
torch.manual_seed(0)
measurement = MEASUREMENT_MODELS.build({"type": "position", "noise_std_m": 250.0})
base = {"type": "constant_velocity", "accel_std_mps2": 11.6}
features = {"position_scale_m": 250.0, "velocity_scale_mps": 125.0}
networks = {"gru_h128_l1": {"type": "gru", "hidden_size": 128, "layers": 1}}
for window in (8, 16, 32):
    for d in (32, 64):
        for layers in (1, 2):
            networks[f"tf_L{window}_d{d}_l{layers}"] = {
                "type": "transformer", "d_model": d, "layers": layers, "heads": d // 16,
                "window": window}

def tracks(batch, steps=150):
    t = torch.arange(1, steps + 1, dtype=torch.float32) * 2.0
    velocity = torch.randn(batch, 2) * 120.0
    truth = velocity[:, None, :] * t[None, :, None]
    z = truth + torch.randn(batch, steps, 2) * 250.0
    initial = torch.cat([torch.zeros(batch, 2), velocity], dim=1)
    return z.to(device), initial.to(device), truth.to(device)

z, x0, truth = tracks(64)
zv, x0v, _ = tracks(1000)
results = {}
only = sys.argv[4].split(",") if len(sys.argv) > 4 else None
for name, network in networks.items():
    if only and name not in only:
        continue
    model = build_learned_filter({"base": base, "features": features, "network": network}, 2.0, measurement).to(device)
    for p in model.network.decoder[-1].parameters():  # a non-zero output, as after training
        torch.nn.init.normal_(p, std=1e-3)
    params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)
    def train_batch():
        optimizer.zero_grad()
        out = model(z, x0).estimates
        loss = ((out[..., :2] - truth) ** 2).mean()
        loss.backward()
        optimizer.step()
    def validate():
        with torch.no_grad():
            model(zv, x0v)
    for fn in (train_batch, validate):  # warm-up
        fn()
    if device == "cuda":
        torch.cuda.synchronize()
    timings = {}
    for label, fn, repeats in (("train_batch_s", train_batch, 5), ("validation_s", validate, 2)):
        start = time.perf_counter()
        for _ in range(repeats):
            fn()
        if device == "cuda":
            torch.cuda.synchronize()
        timings[label] = (time.perf_counter() - start) / repeats
    epoch = 469 * timings["train_batch_s"] + timings["validation_s"]
    results[name] = {"parameters": params, **timings, "epoch_estimate_s": epoch}
    print(f"{name:22s} {params:7d} params  batch {timings['train_batch_s']:.3f} s  "
          f"validation {timings['validation_s']:.2f} s  epoch ~{epoch / 60:.1f} min", flush=True)
json.dump(results, open(sys.argv[3], "w"), indent=1)
