"""Scratch: the GPU memory of one training batch (64 whole tracks, forward + backward) and of
one validation pass (1000 tracks, no gradients) of the learned filter, per network, in the
deterministic mode of training. Each network in its own process (argv[1])."""
import sys

import torch

from kalman_tracking.experiments.factory import MEASUREMENT_MODELS, build_learned_filter
from kalman_tracking.experiments.training import use_deterministic_torch

use_deterministic_torch(1)
name = sys.argv[1]
window, d, layers = (int(part[1:]) for part in name.split("_")[1:])
network = {"type": "transformer", "window": window, "d_model": d, "layers": layers, "heads": d // 16}
measurement = MEASUREMENT_MODELS.build({"type": "position", "noise_std_m": 250.0})
spec = {"base": {"type": "constant_velocity", "accel_std_mps2": 11.6},
        "features": {"position_scale_m": 250.0, "velocity_scale_mps": 125.0}, "network": network}
torch.manual_seed(0)
model = build_learned_filter(spec, 2.0, measurement).to("cuda")
for p in model.network.decoder[-1].parameters():
    torch.nn.init.normal_(p, std=1e-3)
optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)


def tracks(batch, steps=150):
    t = torch.arange(1, steps + 1, dtype=torch.float32) * 2.0
    velocity = torch.randn(batch, 2) * 120.0
    truth = velocity[:, None, :] * t[None, :, None]
    z = truth + torch.randn(batch, steps, 2) * 250.0
    return z.cuda(), torch.cat([torch.zeros(batch, 2), velocity], dim=1).cuda(), truth.cuda()


data = torch.zeros(30000 * 150 * 6, device="cuda")  # the training set on the GPU, as in fit()
z, x0, truth = tracks(64)
optimizer.zero_grad()
((model(z, x0).estimates[..., :2] - truth) ** 2).mean().backward()
optimizer.step()
torch.cuda.synchronize()
train_mib = torch.cuda.max_memory_allocated() / 2**20
torch.cuda.reset_peak_memory_stats()
zv, x0v, _ = tracks(1000)
with torch.no_grad():
    model(zv, x0v)
torch.cuda.synchronize()
import time
print(f"{name:12s} training batch {train_mib:6.0f} MiB  validation {torch.cuda.max_memory_allocated() / 2**20:5.0f} MiB  "
      f"reserved {torch.cuda.memory_reserved() / 2**20:6.0f} MiB", flush=True)

time.sleep(25)  # hold the memory while nvidia-smi reads the total
