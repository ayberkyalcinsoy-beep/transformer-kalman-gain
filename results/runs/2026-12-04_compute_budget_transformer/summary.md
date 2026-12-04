# Run 2026-12-04_compute_budget_transformer

Compute budget of the transformer gain (PLAN.md, Faz 4; that of the GRU is
[2026-12-03_compute_budget](../2026-12-03_compute_budget/summary.md)): how long one training
batch and one epoch take for the networks of the setting search, on the CPU and on the GPU,
and how much GPU memory they need.

One batch = 64 whole tracks (150 steps), forward, backward and an Adam step; the validation
pass = 1,000 tracks without gradients. The epoch is estimated as 469 batches (30,000 tracks)
and one validation pass; the first stage of training, three 50-step pieces of every track,
costs about the same. The tracks are random straight lines: the time does not depend on what
the tracks hold. The scripts and their output are in `scripts/` and `logs/`; the networks are
named L (window) _ d (model size) _ l (layers), with d / 16 heads.

Every measurement ran while the GRU search on data v2 trained three networks on 3 CPU threads
each, the load that the CPU trainings of the transformer search will share. Machine: Intel
Core i5-13450HX (10 cores), NVIDIA GeForce RTX 4050 Laptop GPU (6 GB), 15.7 GB RAM;
torch 2.15.0+cu132, Windows 11.

## The networks of the search

The code committed with this record, in the deterministic mode of training
(`use_deterministic_torch`): `scripts/bench_det.py`, `logs/gpu_det.json`, `logs/cpu_det.json`.
The row with four trainings at once is `logs/par1.log` to `par4.log`: the same network with
the fused attention patched into the code of that morning (`scripts/sdpa_patch.py`), not in
deterministic mode.

| Network | Parameters | Device | Trainings at once | CPU threads | Batch (s) | Validation (s) | Epoch (min) |
|---|---|---|---|---|---|---|---|
| L16_d32_l1 | 14,504 | GPU | 1 | 1 | 0.70 | 0.22 | 5.5 |
| L16_d64_l2 | 105,608 | GPU | 1 | 1 | 0.98 | 0.50 | 7.7 |
| L32_d64_l2 | 105,608 | GPU | 1 | 1 | 0.96 | 0.65 | 7.5 |
| L16_d64_l2 | 105,608 | GPU | 4 | 1 | 1.30 to 1.41 | 1.82 to 1.94 | 10.2 to 11.0 |
| L16_d32_l1 | 14,504 | CPU | 1 | 3 | 0.36 | 0.53 | 2.8 |
| L16_d32_l2 | 27,208 | CPU | 1 | 3 | 0.77 | 1.75 | 6.0 |
| L16_d64_l1 | 55,624 | CPU | 1 | 3 | 0.51 | 1.09 | 4.0 |
| L8_d64_l2 | 105,608 | CPU | 1 | 3 | 0.84 | 2.17 | 6.6 |
| L16_d64_l2 | 105,608 | CPU | 1 | 3 | 1.08 | 4.11 | 8.5 |

The GRU chosen in Phase 3 (118,280 parameters; `logs/gpu_nomask.json`, `logs/cpu3.json`):
0.45 s per batch on the GPU and 0.25 s on 3 CPU threads, 3.5 and 2.0 min per epoch.

GPU memory (`scripts/memory.py`, `logs/memory.log`): the peak of one training batch is 676 MiB
for L16_d64_l2 and 1,290 MiB for L32_d64_l2 (the window holds twice the steps, and the
backward pass keeps every step), 380 MiB for L8_d64_l2 and 357 MiB for L16_d32_l2. With the
four GPU trainings of the search at once (three L16_d64_l2 and one L32_d64_l2, each with the
training set on the GPU; `scripts/memory_hold.py`), the GPU held 4,628 of its 6,141 MiB
(`logs/memory_four.log`; 303 MiB before).

## Fused against written-out attention

torch's fused kernel (scaled_dot_product_attention) against the attention written out (the
softmax of the scores), the network otherwise the same, not in deterministic mode:
`logs/gpu_nomask.json` and `logs/cpu3.json` against `logs/gpu_sdpa.json` and
`logs/cpu_sdpa.json`.

| Network | Device | Written out (s per batch) | Fused (s per batch) | Faster by (%) |
|---|---|---|---|---|
| L16_d32_l1 | GPU | 0.79 | 0.63 | 20 |
| L16_d64_l1 | GPU | 0.73 | 0.64 | 12 |
| L16_d64_l2 | GPU | 0.99 | 0.87 | 13 |
| L32_d64_l2 | GPU | 1.10 | 0.92 | 17 |
| L16_d32_l1 | CPU, 3 threads | 0.40 | 0.32 | 20 |
| L16_d64_l1 | CPU, 3 threads | 0.52 | 0.43 | 18 |
| L16_d64_l2 | CPU, 3 threads | 1.25 | 1.06 | 15 |

`logs/sdpa_det.log` (`scripts/sdpa_det.py`): in deterministic mode the fused kernel runs on
both devices, two runs give the same outputs and gradients bit for bit, and its output differs
from the written-out attention by at most 7.2e-7 in float32 (9e-16 in float64).

`logs/gpu.json` is a first version of the window, padded to its full length with the missing
steps masked, measured before it was replaced by the window that grows (the same outputs:
tests/test_transformer_gain.py).

## Findings

- One step of these small networks is many tiny operations, so the GPU waits for the processor
  that starts them. With 2 layers of d = 64 a batch takes 0.98 s on the GPU and 1.08 s on 3 CPU
  threads; the 1-layer networks are faster on the CPU (0.36 and 0.51 s; L16_d32_l1 takes
  0.70 s on the GPU).
- What the GPU adds is trainings at once: four share it at 1.30 to 1.41 s per batch each, about
  2.6 times the batches per hour of one alone (0.87 s in the same mode), and their memory fits.
- The fused attention is 12 to 20 % faster and gives one result per seed in deterministic mode,
  which costs 13 % on the GPU (L16_d64_l2 alone: 0.98 s against 0.87 s). The network uses the
  fused attention; it writes the attention out only to read the weights for the analysis
  (`TransformerGainNetwork.step_with_attention`).
- A transformer batch costs 1.4 to 4.3 times a GRU batch.

## Budget

configs/search_transformer_v2.yaml trains three settings at once on the CPU (3 threads each)
and four on the GPU. The CPU trains the 1-layer networks, the 2-layer one of d = 32 and the one
with L = 8; the GPU the other four 2-layer networks of d = 64 (L = 16 with three learning
rates, and L = 32). The trainings of the 30,000-track GRU search took 51 to 111 epochs; take
60 to 90. A GPU training among four then takes about 11 to 19 h (10.2 to 11.0 min per epoch,
13 % more in deterministic mode). On the CPU, the fourth setting (L8_d64_l2, 6.6 min per epoch)
starts when the first (L16_d32_l1, 2.8 min) ends after 3 to 4 h, and ends after 9 to 14 h. The
search therefore takes about 11 to 19 h. The three seeds of the selected setting train on its
device, three at once: 3 to 6 h for a 1-layer network on the CPU, up to about 16 h for a
2-layer one on the GPU. In all 14 to 35 h of machine time, within the week of PLAN.md (Faz 3,
"Hesap bütçesi"), so the search is not cut.
