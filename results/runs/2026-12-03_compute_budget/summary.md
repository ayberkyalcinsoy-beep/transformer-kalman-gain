# Run 2026-12-03_compute_budget

Compute budget of Phase 3 (PLAN.md, Faz 3, "Hesap bütçesi"): how long one training epoch of
the GRU gain takes on the CPU and on the GPU, alone and with other trainings at once.

One epoch = the 10,000 training tracks once in batches of 64 (GRU with 64 units, one layer),
plus the validation pass over the 1,000 validation tracks. The scripts and their output are in
`scripts/` and `logs/`. They ran on the code of commit 3b51adb just before it was committed;
the training loop measured is the one of that commit.

Machine: Intel Core i5-13450HX (10 cores), NVIDIA GeForce RTX 4050 Laptop GPU (6 GB), 15.7 GB
RAM; torch 2.15.0+cu132, Windows 11.

| Device | Trainings at once | CPU threads each | Training pieces | Batch | Epoch (s) | Validation RMSE after 1 epoch (m) |
|---|---|---|---|---|---|---|
| GPU | 1 | 10 | whole tracks (150 steps) | 64 | 45.0 | 202.0 |
| GPU | 1 | 10 | 50-step pieces | 64 | 44.9 | 200.6 |
| GPU | 1 | 10 | whole tracks | 32 | 97.5 | 201.5 |
| GPU, not deterministic | 1 | 10 | whole tracks | 64 | 46.0 | 202.0 |
| GPU, not deterministic | 1 | 10 | 50-step pieces | 64 | 44.7 | 200.6 |
| GPU, not deterministic | 1 | 10 | whole tracks | 32 | 94.4 | 201.5 |
| CPU | 1 | 10 | whole tracks | 64 | 26.3 | 201.4 |
| CPU | 1 | 10 | 50-step pieces | 64 | 23.8 | 199.8 |
| CPU | 1 | 10 | whole tracks | 32 | 42.4 | 202.3 |
| GPU | 3 | 2 | whole tracks | 64 | 72.7 to 73.1 | 202.0 |
| CPU | 1 | 3 | whole tracks | 64 | 24.5 | 202.8 |
| CPU | 3 | 3 | whole tracks | 64 | 32.4 to 33.4 | 202.8 |
| CPU | 2 | 5 | whole tracks | 64 | 32.8 to 33.2 | 202.3 |

Findings:

- The filter runs step by step, and one step of this small network is a few tiny operations,
  so the GPU waits for the processor that starts them: an epoch takes 45 s on the GPU and
  24 to 26 s on the CPU, and half the batch size doubles the GPU time.
- The most epochs per hour come from three CPU trainings at once on 3 threads each: 33 s per
  epoch each, about 11 s per epoch of one training. Three GPU trainings at once take 73 s each.
- Deterministic algorithms cost nothing on the GPU and give the same numbers.
- On the CPU the rounding depends on the number of threads (after one epoch 201.4 m with 10
  threads, 202.3 m with 5, 202.8 m with 3); with a fixed number it is the same in every
  process. The training config therefore fixes 3 threads (configs/train_gru.yaml).

Budget: a training of at most 70 epochs (10 on pieces, up to 60 on whole tracks) takes about
70 x 33 s = 40 min with three at once. The 30 to 40 trainings of the project (PLAN.md) need
about 40 x 70 x 11 s = 9 h of machine time, well within a week, so neither the search nor
the number of seeds is cut.
