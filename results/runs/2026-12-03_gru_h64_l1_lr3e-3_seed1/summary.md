# Training run 2026-12-03_gru_h64_l1_lr3e-3_seed1

| | |
|---|---|
| Config | Phase 3: KalmanNet-style GRU gain, K = K0 + dK |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train: 10000 tracks; validation: 1000 tracks |
| Parameters | 30,472 |
| Validation RMSE before training (K0) | 234.0 m |
| Best validation RMSE | 172.7 m at epoch 67 of 87 |
| Learning rate | 0.003 at the start, 9.4e-05 in the last epoch |
| Training time | 38.6 min |
| Checkpoint | checkpoints/2026-12-03_gru_h64_l1_lr3e-3_seed1/model.pt |
| Git commit | 91509f760bd4fbfd2fdb4c4f9f2e625f9723d5d4 |
| Created | 2026-12-03T11:13:26+00:00 |

![Learning curve](figures/training_curve.png)
