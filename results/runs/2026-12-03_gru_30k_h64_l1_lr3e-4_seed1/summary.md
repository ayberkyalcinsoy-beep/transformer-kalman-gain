# Training run 2026-12-03_gru_30k_h64_l1_lr3e-4_seed1

| | |
|---|---|
| Config | Phase 3: KalmanNet-style GRU gain, K = K0 + dK, 30,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 30,472 |
| Validation RMSE before training (K0) | 234.0 m |
| Best validation RMSE | 176.0 m at epoch 103 of 111 |
| Training tracks, RMSE after the burn-in | 233.5 m before training (K0), 174.0 m with the kept weights |
| Memorization | 1.4 m: validation minus training RMSE +2.0 m with the kept weights, +0.5 m before training |
| Learning rate | 0.0003 at the start, 1e-05 in the last epoch |
| Training time | 132.1 min |
| Checkpoint | checkpoints/2026-12-03_gru_30k_h64_l1_lr3e-4_seed1/model.pt |
| Git commit | aa87b0fec6c9f182b753739eb6deee5f552eb7f2 |
| Created | 2026-12-03T17:40:16+00:00 |

![Learning curve](figures/training_curve.png)
