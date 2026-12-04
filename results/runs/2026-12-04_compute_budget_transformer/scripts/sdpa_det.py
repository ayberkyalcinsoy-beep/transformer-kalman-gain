"""Scratch: does torch's fused attention run in deterministic mode, and give the same
gradients twice, on the CPU and on the GPU?"""
import os
import warnings

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
import torch
import torch.nn.functional as F

torch.use_deterministic_algorithms(True)
print("torch", torch.__version__, "cuda", torch.version.cuda)


def run(device, dtype):
    g = torch.Generator().manual_seed(0)
    q = torch.randn(64, 4, 1, 16, generator=g, dtype=dtype).to(device).requires_grad_()
    k = torch.randn(64, 4, 16, 16, generator=g, dtype=dtype).to(device).requires_grad_()
    v = torch.randn(64, 4, 16, 16, generator=g, dtype=dtype).to(device).requires_grad_()
    out = F.scaled_dot_product_attention(q, k, v)
    out.square().sum().backward()
    manual = torch.softmax(q @ k.transpose(-2, -1) / 4.0, dim=-1) @ v
    return out.detach().cpu(), [t.grad.cpu() for t in (q, k, v)], manual.detach().cpu()


for device in ("cpu", "cuda"):
    for dtype in (torch.float32, torch.float64):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                a = run(device, dtype)
                b = run(device, dtype)
            except Exception as error:  # noqa: BLE001
                print(device, dtype, "ERROR", type(error).__name__, str(error)[:200])
                continue
        same = torch.equal(a[0], b[0]) and all(torch.equal(x, y) for x, y in zip(a[1], b[1]))
        diff = (a[0] - a[2]).abs().max().item()
        print(device, dtype, "repeat identical:", same, " max |sdpa - manual|:", f"{diff:.2e}",
              " warnings:", [str(w.message)[:120] for w in caught])
