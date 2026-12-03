# Training run 2026-12-03_gru_h128_l2_seed1

| | |
|---|---|
| Config | Phase 3: KalmanNet-style GRU gain, K = K0 + dK |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train: 10000 tracks; validation: 1000 tracks |
| Parameters | 217,352 |
| Validation RMSE before training (K0) | 234.0 m |
| Best validation RMSE | 174.9 m at epoch 33 of 53 |
| Learning rate | 0.001 at the start, 3.1e-05 in the last epoch |
| Training time | 46.6 min |
| Checkpoint | checkpoints/2026-12-03_gru_h128_l2_seed1/model.pt |
| Git commit | 91509f760bd4fbfd2fdb4c4f9f2e625f9723d5d4 |
| Created | 2026-12-03T10:26:50+00:00 |

![Learning curve](figures/training_curve.png)
